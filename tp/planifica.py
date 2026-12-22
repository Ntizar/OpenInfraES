#!/usr/bin/env python3
"""Planificador de viaje sobre los indices estaticos del GTFS. Modelo de frecuencias.

    python3 planifica.py --de "40.4168,-3.7038" --a "40.4936,-3.5668" --hora 08:00

Algoritmo: RAPTOR de 3 rondas. Cada ronda anade un transbordo. Las aristas son:
  - a pie: entre paradas a menos de 200 m, aunque sean de redes distintas (EMT <-> Metro)
  - en linea: paradas consecutivas del recorrido de una linea, con su velocidad por modo
La espera al subir se estima como medio intervalo de esa linea en ese perfil de dia.
"""
import argparse
import bisect
import collections
import datetime as dt
import json
import math
import os

AQUI = os.path.dirname(os.path.abspath(__file__))


def _indices():
    """Dónde están paradas/, lineas/ y horarios/.

    Si están al lado del módulo, se usan. Si no (producción sirve solo el repo), se
    descomprime indices.tar.gz en ~/.cache/openinfraes-gtfs una vez y se tira de ahí.
    """
    # Siempre el destino gestionado (DATOS/gtfs), nunca una carpeta paradas/ suelta al lado del
    # módulo: el contenedor arrastraba un /app/tp/paradas de una extracción vieja y, como existía,
    # se usaba en vez del tar actual. Había redes sin índice y el chat decía «no hay horarios».
    import tarfile
    # En el contenedor esto tiene que caer en /data, que es lo único que sobrevive a un
    # despliegue. En ~/.cache se descomprimía en cada arranque y, si dos peticiones llegaban
    # a la vez, las dos extraían el mismo tar: de ahí los 84 s de la primera consulta a
    # Barcelona y el riesgo de dejar los índices a medias.
    destino = (os.environ.get("OPENINFRAES_GTFS")
               or os.path.join(os.environ.get("DATOS") or os.path.expanduser("~/.cache"),
                               "gtfs"))
    listo = os.path.join(destino, ".listo")
    # El marcador guarda la firma del tar (mtime:tamaño). Antes solo guardaba «ok», así que un
    # contenedor con /data persistente se quedaba con los índices viejos para siempre: había
    # redes en el tar nuevo que no existían en disco y el chat decía «no hay horarios».
    tar = os.path.join(os.path.dirname(os.path.abspath(__file__)), "indices.tar.gz")
    try:
        firma = f"{os.path.getmtime(tar):.0f}:{os.path.getsize(tar)}"
    except OSError:
        firma = "sin-tar"
    al_dia = False
    if os.path.exists(listo):
        try:
            al_dia = open(listo, encoding="utf-8").read().strip() == firma
        except OSError:
            al_dia = False
    if not al_dia:
        os.makedirs(destino, exist_ok=True)
        # cerrojo por fichero: el que llegue segundo espera y no vuelve a extraer
        cerrojo = os.path.join(destino, ".lock")
        try:
            fd = os.open(cerrojo, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            with tarfile.open(tar, "r:gz") as t:
                t.extractall(destino)
            open(listo, "w").write(firma)
        except FileExistsError:
            import time as _t
            for _ in range(600):
                if os.path.exists(listo):
                    break
                _t.sleep(0.2)
        finally:
            if os.path.exists(cerrojo):
                try:
                    os.unlink(cerrojo)
                except OSError:
                    pass
    return destino


AQUI = _indices()
VEL = {0: 20, 900: 20, 1: 32, 2: 55, 3: 14, 4: 26, 7: 18, 200: 60, 704: 20, 715: 18, -1: 700}
PARADA_S = 40
CAMINA = 1.35
ANTES_VUELO = 45  # facturacion y embarque
MAX_RONDAS = 5
RADIO = 900
PIE_M = 200
AEREO = "920"


def hav(a, b, c, d):
    R = 6371000.0
    p1, p2 = math.radians(a), math.radians(c)
    x = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(d - b) / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(x))


def perfil_de_dia(dia=None):
    """Día de la semana (0 lunes … 6 domingo) → perfil del índice: 0 laborable, 1 sábado, 2 domingo.

    El índice guarda tres perfiles por línea (`L[2]`), no siete. Antes el planificador pasaba
    siempre 0, así que un sábado o un domingo se servía con el horario de un martes: frecuencias de
    laborable en días sin cole, y líneas que no circulan el domingo aparecían como si lo hicieran.
    """
    if dia is None:
        import datetime
        dia = datetime.date.today().weekday()
    if not isinstance(dia, int) or not 0 <= dia <= 6:
        return 0
    return 0 if dia <= 4 else (1 if dia == 5 else 2)


def hmm(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def fmt(x):
    x = int(round(x)) % 1440
    return "%02d:%02d" % (x // 60, x % 60)


def _firma(cid):
    """Huella de los tres JSON de una red: si cambia, la copia rápida ya no vale."""
    trozos = []
    for carpeta in ("horarios", "lineas", "paradas"):
        f = os.path.join(AQUI, carpeta, cid + ".json")
        try:
            st = os.stat(f)
            trozos.append(f"{int(st.st_mtime)}:{st.st_size}")
        except OSError:
            trozos.append("x")
    return "|".join(trozos)


_MODULO = os.path.dirname(os.path.abspath(__file__))
_FREC = {"datos": None, "mtime": 0.0}


def _sin_tildes(s):
    import unicodedata
    s = unicodedata.normalize("NFD", (s or "").strip().upper())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _frecuencias_crtm():
    """Frecuencias oficiales del metro (las escribe `scripts/horarios_frecuencia.py`).

    Se leen del repo/despliegue, no de la carpeta de índices (que se extrae en caché)."""
    ruta = (os.environ.get("OPENINFRAES_METRO_FREC")
            or os.path.join(os.environ.get("OPENINFRAES_DATOS")
                            or os.path.dirname(_MODULO), "datos", "horarios", "metro-madrid.json"))
    try:
        marca = os.path.getmtime(ruta)
    except OSError:
        return None
    if _FREC["datos"] is None or _FREC["mtime"] != marca:
        try:
            with open(ruta, encoding="utf-8") as f:
                _FREC["datos"] = json.load(f)
            _FREC["mtime"] = marca
        except Exception:  # noqa: BLE001
            return None
    return _FREC["datos"]


def _parche_metro(red):
    """Rellena el día que el índice del NAP no trae, con las frecuencias del CRTM.

    El NAP publica el servicio dominical de Madrid por `calendar_dates`, no por `calendar`, y el
    índice se quedó sin el tercer perfil: los domingos NADIE podía subirse al metro (ni el chat,
    ni una ruta). Se rellena solo lo que falta: lo que el índice ya dice no se toca."""
    if str(red.cid) != "933":
        return
    d = _frecuencias_crtm()
    if not d:
        return
    paradas = d.get("paradas") or {}
    for sid, v in red.pm.items():
        est = paradas.get(_sin_tildes(v[0] if isinstance(v, (list, tuple)) else v))
        if not est:
            continue
        acum = {}   # (línea, perfil) -> [inicio_seg, fin_seg, [cada...], n]
        for f in est.values():
            dia = f.get("dia") or ""
            fr = [x for x in (f.get("franjas") or []) if len(x) >= 3 and x[2]]
            if not fr:
                continue
            off = int(f.get("offset") or 0)
            for perfil in (0, 1, 2):
                if perfil == 0:
                    hoy = any(dia[i] == "1" for i in range(min(5, len(dia))))
                else:
                    hoy = len(dia) > perfil + 4 and dia[perfil + 4] == "1"
                if not hoy:
                    continue
                g = acum.setdefault((str(f.get("linea") or ""), perfil), [10 ** 9, 0, [], 0])
                g[0] = min(g[0], min(x[0] for x in fr) + off)
                g[1] = max(g[1], max(x[1] for x in fr) + off)
                g[2] += [x[2] for x in fr]
                g[3] += 1
        if not acum:
            continue
        hor = red.hor.setdefault(sid, [])
        for (linea, perfil), g in acum.items():
            if not linea:
                continue
            cada = max(1, round(sum(g[2]) / len(g[2]) / 60))
            # formato del índice: minutos desde medianoche, con 25:00 para el búho (fmt() lo
            # daría la vuelta a 01:00 y el planificador leería un fin anterior al inicio)
            ini, fin = int(round(g[0] / 60)), int(round(g[1] / 60))
            per = [g[3], "%02d:%02d" % (ini // 60, ini % 60), "%02d:%02d" % (fin // 60, fin % 60), cada]
            fila = next((L for L in hor if isinstance(L, list) and L and L[0] == linea), None)
            if fila is None:
                perfiles = [None, None, None]
                perfiles[perfil] = per
                hor.append([linea, 1, perfiles])
            elif isinstance(fila[2], list) and len(fila[2]) > perfil and not fila[2][perfil]:
                fila[2][perfil] = per


class Red:
    def __init__(self, cid):
        self.cid = cid
        # JSON -> estructuras de Python cuesta segundos por red en el contenedor y se repetía en
        # cada arranque. Se guarda el objeto ya hecho al lado de los índices (que viven en /data y
        # sobreviven al despliegue), con la huella de los tres ficheros para no servir algo viejo.
        copia = os.path.join(AQUI, "cache", cid + ".pkl")
        firma = _firma(cid)
        if os.path.exists(copia):
            try:
                import pickle
                with open(copia, "rb") as f:
                    firma_vieja, datos = pickle.load(f)
                if firma_vieja == firma:
                    self.__dict__.update(datos)
                    # las cachés internas NO se guardan (se llenan solas) pero tienen que existir
                    self._cache_dist = {}
                    self._largo = {}
                    self._lineas = {}
                    _parche_metro(self)
                    return
            except Exception:
                pass
        self.hor = json.load(open(os.path.join(AQUI, "horarios", cid + ".json"), encoding="utf-8"))
        self.lin = json.load(open(os.path.join(AQUI, "lineas", cid + ".json"), encoding="utf-8"))
        self.pm = json.load(open(os.path.join(AQUI, "paradas", cid + ".json"), encoding="utf-8"))
        # linea -> [(stop, idx)] y recorridos por nombre corto
        self.por_sh = {}
        self.pos = {}
        for rid, v in self.lin.items():
            if not v:
                continue
            # por route_id (horarios nuevos, sin colisiones) y por nombre (horarios viejos)
            self.por_sh[rid] = v[2]
            self.pos[rid] = {st: i for i, st in enumerate(v[2])}
            if v[0] not in self.por_sh:
                self.por_sh[v[0]] = v[2]
                self.pos[v[0]] = self.pos[rid]
        self._cache_dist = {}
        self._largo = {}
        self._lineas = {}
        try:
            import pickle
            os.makedirs(os.path.dirname(copia), exist_ok=True)
            tmp = copia + ".tmp"
            with open(tmp, "wb") as f:
                pickle.dump((firma, {"cid": cid, "hor": self.hor, "lin": self.lin, "pm": self.pm,
                                     "por_sh": self.por_sh, "pos": self.pos}), f, protocol=4)
            os.replace(tmp, copia)
        except Exception:
            pass
        # después de la copia rápida a propósito: la copia es el índice tal cual, y el parche del
        # domingo se recalcula al cargar (las frecuencias del CRTM cambian sin tocar el índice)
        _parche_metro(self)

    def lineas_de(self, sid, dia=None):
        """Líneas que paran en `sid` con servicio ese día. `dia` = 0 lunes … 6 domingo."""
        # Se llamaba 40.000 veces por plan y cada vez formateaba las horas de todas sus líneas
        # (596.000 `hmm` por consulta). El resultado solo depende de la parada y del día.
        clave_l = (sid, dia)
        hecho = self._lineas.get(clave_l)
        if hecho is not None:
            return hecho
        perfil = perfil_de_dia(dia)
        out = {}
        for L in self.hor.get(sid, []):
            perfiles = L[2]
            if perfil >= len(perfiles):
                continue
            per = perfiles[perfil]
            if not per:
                continue
            if len(per) > 1 and isinstance(per[1], str):
                # formato viejo: [n, "HH:MM", "HH:MM", intervalo]
                if len(per) < 4:
                    continue
                out[L[0]] = (L[1], per[0], hmm(per[1]), hmm(per[2]), per[3])
            else:
                # Horario por RUTA y con horas exactas (scripts/horarios_rutas.py): Renfe, Ouigo,
                # buses interurbanos. Sin esto, los 70 recorridos que se llaman «AVE» se pisaban
                # entre sí y solo se podía usar uno.
                out[L[0]] = (L[1], len(per), per[0], per[-1], 0, per)
        if len(self._lineas) < 200000:
            self._lineas[clave_l] = out
        return out

    def nombre(self, sh):
        """Nombre visible de una línea: el route_id («0321617000AV006») no se le enseña a nadie."""
        v = self.lin.get(sh)
        return (v[0] if v and v[0] else str(sh))

    def _acumuladas(self, sh):
        """Metros desde la primera parada. Un recorrido se mide una sola vez."""
        if sh not in self._cache_dist:
            rec = self.por_sh.get(sh) or []
            metros = [0.0]
            for a, b in zip(rec, rec[1:]):
                p1, p2 = self.pm.get(a), self.pm.get(b)
                paso = hav(p1[1], p1[2], p2[1], p2[2]) if p1 and p2 else 0
                metros.append(metros[-1] + paso)
            self._cache_dist[sh] = metros
        return self._cache_dist[sh]

    def largo(self, sh):
        return self._acumuladas(sh)[-1] / 1000.0

    def vel_de(self, sh, modo):
        """Velocidad media estimada según el modo y el largo del recorrido.

        Las tablas por modo solas dan 14 km/h a un bus interurbano y convierten Madrid-Toledo
        en 4 horas. El bus urbano va a 14; el de carretera, a 70. Se interpola entre 15 y 40 km
        de recorrido y se deja el valor de la tabla para lo corto.
        """
        L = self.largo(sh)
        if modo == 2:
            # El tren no va a la misma velocidad en un cercanías que en un AVE. Con 55 km/h para
            # todo, Madrid-Valencia salía en 7 h y el plan prefería un bus de siete transbordos.
            if L > 200:
                return 190
            if L > 80:
                return 120
            if L > 25:
                return 70
            return VEL.get(modo, 55)
        if modo == -1:                 # avión: velocidad de crucero + tiempos de aeropuerto
            return VEL.get(modo, 55)
        urbano, interurbano = (VEL.get(modo, 18), 20)
        if modo in (0, 900):           # tranvía
            urbano, interurbano = 20, 22
        elif modo == 1:                # metro
            urbano, interurbano = 32, 40
        elif modo == 4:                # ferry
            urbano, interurbano = 26, 30
        elif modo in (3, 200, 704, 715):
            urbano, interurbano = VEL.get(modo, 18), 70
        if L <= 15:
            return urbano
        if L >= 40:
            return interurbano
        f = (L - 15) / 25.0
        return urbano + f * (interurbano - urbano)

    def tramo_min(self, sh, i, j, modo):
        """minutos entre dos indices del recorrido, sumando distancias reales"""
        metros = self._acumuladas(sh)
        a, b = min(i, j), max(i, j)
        dist = metros[b] - metros[a]
        v = self.vel_de(sh, modo)
        mins = (dist / 1000.0) / v * 60 + (b - a) * PARADA_S / 60.0
        return mins


class RedVuelos:
    """Red virtual de vuelos reales, montada desde `datos/vuelos/aena.json`.

    El NAP solo trae los *slots* de AECFA (franjas de coordinación, sin horas ni destino real), y
    con eso el planificador inventaba cadenas absurdas (Madrid-Sevilla vía Barcelona). Esto sí son
    vuelos: salida y llegada de cada aeropuerto español, con la aerolínea. Se agrupa por corredor
    (aerolínea + origen + destino) y se guarda la duración media real de esos vuelos.

    Mismo interfaz que `Red` para que RAPTOR no sepa que esto no es GTFS.
    """

    cid = "AENA"

    def __init__(self, datos):
        from zoneinfo import ZoneInfo
        self.fecha = dt.datetime.now(ZoneInfo("Europe/Madrid")).date()
        self.pm, self.lin, self.hor = {}, {}, {}
        self.por_sh, self.pos, self._dur, self._largo = {}, {}, {}, {}
        self.nums = collections.defaultdict(dict)   # clave -> {minuto de salida: nº de vuelo}
        self._c = {k: (a["lat"], a["lon"]) for k, a in (datos.get("aeropuertos") or {}).items()}
        for k, a in (datos.get("aeropuertos") or {}).items():
            self.pm[k] = [a.get("nombre") or k, a["lat"], a["lon"]]
        salidas, durs = collections.defaultdict(list), collections.defaultdict(list)
        vuelos = []
        for v in datos.get("vuelos") or []:
            try:
                t0 = dt.datetime.strptime(v["salida"], "%d/%m/%Y %H:%M")
                t1 = dt.datetime.strptime(v["llega"], "%d/%m/%Y %H:%M")
            except Exception:
                continue
            if t1 <= t0 or v["de"] not in self._c or v["a"] not in self._c:
                continue
            vuelos.append((t0, t1, v))
        for t0, t1, v in vuelos:
            clave = (v.get("aerolinea") or v["vuelo"][:2]) + "/" + v["de"] + v["a"]
            # El índice de vuelos mezcla varios días. No repetirlos a diario.
            if t0.date() != self.fecha:
                continue
            minutos = t0.hour * 60 + t0.minute
            salidas[(v["de"], clave)].append(minutos)
            self.nums[clave][minutos] = v["vuelo"]
            if not v.get("est"):
                durs[clave].append((t1 - t0).total_seconds() / 60.0)
        for (o, clave), mins in salidas.items():
            d = clave[-3:]
            self.lin.setdefault(clave, [clave.replace("/", " "), -1, [o, d]])
            if durs.get(clave):
                self._dur[clave] = sum(durs[clave]) / len(durs[clave])
            else:
                km = hav(self._c[o][0], self._c[o][1], self._c[d][0], self._c[d][1]) / 1000.0
                self._dur[clave] = 25 + 60 * km / 700.0
            mins = sorted(set(mins))
            self.hor.setdefault(o, []).append([clave, -1, [mins, mins, mins]])
        for rid, v in self.lin.items():
            self.por_sh[rid] = v[2]
            self.pos[rid] = {st: i for i, st in enumerate(v[2])}
        self._cache_dist, self._lineas = {}, {}

    def nombre(self, sh):
        """«Vuelo IB SDR→MAD»: la línea se llama por lo que es. Antes decía «IB SDRMAD» y ni el
        modelo ni el usuario veían un avión ahí: el chat contestaba que no tenía vuelos."""
        rec = self.por_sh.get(sh) or []
        if len(rec) == 2:
            return "Vuelo %s %s→%s" % (sh.split("/")[0], rec[0], rec[1])
        return sh.replace("/", " ")

    def vuelo_de(self, sh, minuto):
        """Número de vuelo que sale en ese minuto por ese corredor (None si no hay)."""
        try:
            return self.nums.get(sh, {}).get(int(minuto))
        except (TypeError, ValueError):
            return None

    def lineas_de(self, sid, dia=None):
        perfil = perfil_de_dia(dia)
        out = {}
        for L in self.hor.get(sid, []):
            per = L[2][min(perfil, 2)]
            if per:
                out[L[0]] = (L[1], len(per), per[0], per[-1], 0, per)
        return out

    def tramo_min(self, sh, i, j, modo=None):
        return self._dur.get(sh, 60)

    def largo(self, sh):
        if sh not in self._largo:
            rec = self.por_sh.get(sh) or []
            self._largo[sh] = (hav(self._c[rec[0]][0], self._c[rec[0]][1],
                                   self._c[rec[1]][0], self._c[rec[1]][1]) / 1000.0
                               if len(rec) == 2 and rec[0] in self._c and rec[1] in self._c else 800)
        return self._largo[sh]

    def vel_de(self, sh, modo=None):
        return VEL.get(-1, 700)


class Planificador:
    def __init__(self, radio=RADIO):
        self.radio = radio
        self.idx = []
        self.celda = collections.defaultdict(list)
        for f in os.listdir(os.path.join(AQUI, "paradas")):
            cid = f[:-5]
            for sid, (nom, lat, lon) in json.load(
                    open(os.path.join(AQUI, "paradas", f), encoding="utf-8")).items():
                nodo = (cid, sid)
                self.idx.append((nodo, nom, lat, lon))
                self.celda[(int(lat / 0.003), int(lon / 0.003))].append((nodo, nom, lat, lon))
        self.aeropuertos = [(la, lo) for nodo, _, la, lo in self.idx if nodo[0] == AEREO]
        self.vuelos = self._carga_vuelos()
        self.cache = {AEREO: None}
        if self.vuelos is not None:
            self._añade_vuelos()
        self._vec = {}          # nodo -> [(m, vecino, nombre)] de transbordo andando
        self._celdas_aer = None

    def _carga_vuelos(self):
        """El snapshot de vuelos vive en el repo (datos/vuelos/aena.json). En producción el cwd
        cambia, así que se prueban las tres rutas posibles y, si no está, el plan sigue sin vuelos
        en vez de romperse."""
        # OJO: `AQUI` no es la carpeta del módulo, es la de los índices (se reasigna al importar).
        modulo = os.path.dirname(os.path.abspath(__file__))
        candidatos = [os.path.join(os.environ.get("DATOS") or "", "vuelos", "aena.json"),
                      os.path.join(os.path.dirname(modulo), "datos", "vuelos", "aena.json"),
                      os.path.join(modulo, "datos", "vuelos", "aena.json")]
        for f in candidatos:
            try:
                with open(f, encoding="utf-8") as fh:
                    return json.load(fh)
            except (OSError, ValueError):
                continue
        return None

    def _añade_vuelos(self):
        """Mete los aeropuertos en el índice con las coordenadas del transporte que SÍ llega a la
        terminal: el nodo del vuelo tiene que caer a menos de 200 m de una parada de metro,
        cercanías o bus, o el plan nunca encadenaría «llegar al aeropuerto y volar»."""
        for iata, a in (self.vuelos.get("aeropuertos") or {}).items():
            nodo = ("AENA", iata)
            mejor, dist = None, 4.0
            for fila in self.cerca(a["lat"], a["lon"], 4000):
                n, nom, la, lo = fila[1], fila[2], fila[3], fila[4]
                if n[0] in ("AENA", AEREO):
                    continue
                d = hav(a["lat"], a["lon"], la, lo) / 1000.0
                if d < dist:
                    mejor, dist = (la, lo), d
            la, lo = mejor or (a["lat"], a["lon"])
            fila = (nodo, a.get("nombre") or iata, la, lo)
            self.idx.append(fila)
            self.celda[(int(la / 0.003), int(lo / 0.003))].append(fila)
        self.cache["AENA"] = RedVuelos(self.vuelos)
        self.cache[AEREO] = None          # los slots de AECFA no son vuelos: fuera del plan

    def red(self, cid):
        if cid not in self.cache:
            try:
                self.cache[cid] = Red(cid)
            except FileNotFoundError:
                self.cache[cid] = None
        return self.cache[cid]

    def cerca(self, lat, lon, radio=None):
        radio = radio or self.radio
        cy, cx = int(lat / 0.003), int(lon / 0.003)
        r = int(radio / 300.0) + 1
        out = []
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                for nodo, nom, la, lo in self.celda.get((cy + dy, cx + dx), ()):
                    # Descartar solo si el arco de meridiano ya supera el radio.
                    if abs(lat - la) * 111000 > radio:
                        continue
                    # En la península e islas, un grado de longitud supera 65 km.
                    if abs(lat) <= 50 and abs(lon - lo) * 65000 > radio and abs(lon - lo) <= 1:
                        continue
                    d = hav(lat, lon, la, lo)
                    if d <= radio:
                        out.append((d, nodo, nom, la, lo))
        out.sort()
        return out

    def _celdas_aeropuerto(self):
        """Celdas de la rejilla a menos de 3 km de un aeropuerto, calculadas una vez.

        Antes se recorrían los aeropuertos para CADA parada del plan: 4,4 millones de haversines
        por consulta solo para decidir si el radio de transbordo era 200 m o 2,5 km.
        """
        if self._celdas_aer is None:
            s = set()
            for la, lo in self.aeropuertos:
                cy, cx = int(la / 0.003), int(lo / 0.003)
                r = 11  # 3 km / 300 m por celda, con margen
                for dy in range(-r, r + 1):
                    for dx in range(-r, r + 1):
                        s.add((cy + dy, cx + dx))
            self._celdas_aer = s
        return self._celdas_aer

    def vecinos_pie(self, nodo, lat, lon):
        """Transbordo andando. Los aeropuertos del feed aereo quedan lejos de la parada de
        bus, asi que para ellos el radio es de 1,2 km; en ciudad sigue siendo 200 m."""
        hecho = self._vec.get(nodo)
        if hecho is not None:
            return hecho
        aereo = nodo[0] == AEREO
        celda = (int(lat / 0.003), int(lon / 0.003))
        cerca_de_aeropuerto = aereo or (celda in self._celdas_aeropuerto())
        out = []
        for d, n, nom, la, lo in self.cerca(lat, lon, 2500 if cerca_de_aeropuerto else PIE_M):
            if n == nodo:
                continue
            if aereo or n[0] == AEREO or d <= PIE_M:
                out.append((d, n, nom))
        if len(self._vec) < 400000:
            self._vec[nodo] = out
        return out

    def tramo_geom(self, cid, sh, i, j):
        """Coordenadas [lon, lat] del recorrido entre los índices i y j (los del plan)."""
        red = self.red(cid)
        if not red:
            return []
        rec = red.por_sh.get(sh) or []
        if i is None or j is None or i >= len(rec) or j >= len(rec):
            return []
        # El recorrido se guarda en un sentido; si la bajada tiene índice menor que la subida,
        # el viaje va al revés y hay que recorrer la lista invertida.
        tramo = list(reversed(rec[j:i + 1])) if j < i else rec[i:j + 1]
        out = []
        for st in tramo:
            info = red.pm.get(st)
            if info:
                out.append([info[2], info[1]])
        return out

    def plan(self, origen, destino, hora, dia=None, ampliar=False):
        t0 = hmm(hora)
        if self.vuelos is not None:
            from zoneinfo import ZoneInfo
            hoy = dt.datetime.now(ZoneInfo("Europe/Madrid")).date()
            if self.cache["AENA"].fecha != hoy:
                self.cache["AENA"] = RedVuelos(self._carga_vuelos() or {})
        # El radio se abre por pasos: en ciudad basta 1,2 km / 3 km, pero si el destino es el
        # centroide de un municipio (o una pedanía), la estación puede estar a 5 km del punto y
        # el plan devolvía «no hay combinación» para Madrid-Alicante teniendo el AVE en el índice.
        O = D = None
        # A escala de ciudad pequeña (Madrid-Alicante) el destino es un centroide y las estaciones
        # están a 4-5 km: con 3 km no entraba Joaquín Sorolla y el AVE era invisible.
        escala = (2500, 10000) if hav(origen[0], origen[1], destino[0], destino[1]) > 50_000 else (1200, 3000)
        for r_o, r_d in (escala, (2500, 6000), (4000, 12000), (6000, 16000)):
            O = self.cerca(origen[0], origen[1], r_o)
            if not D:
                D = {n: (nom, la, lo) for _, n, nom, la, lo in self.cerca(destino[0], destino[1], r_d)}
            if O and D:
                break
        if not O or not D:
            return []

        # llegada minima por nodo y padre
        mejor = {}
        padre = {}
        for d, nodo, nom, la, lo in O:
            t = t0 + d / CAMINA / 60
            if t < mejor.get(nodo, 9e9):
                mejor[nodo] = t
                padre[nodo] = ("origen", nom, None, d / CAMINA / 60, d)

        frontera = dict(mejor)
        for ronda in range(8 if ampliar else MAX_RONDAS):
            # una linea se procesa UNA vez por ronda, desde su parada mas temprana
            porlinea = collections.defaultdict(list)
            for nodo, t in frontera.items():
                cid, sid = nodo
                red = self.red(cid)
                if not red:
                    continue
                for sh, info in red.lineas_de(sid, dia).items():
                    modo, n, ini_h, fin_h, iv = info[:5]
                    tiempos = info[5] if len(info) > 5 else None
                    i = red.pos.get(sh, {}).get(sid)
                    if i is None:
                        continue
                    porlinea[(cid, sh)].append((t, i, nodo, modo, iv, fin_h, tiempos))

            siguiente = {}
            for (cid, sh), v in porlinea.items():
                v.sort()
                t_mejor, i_mejor, nodo_mejor, modo, iv, fin_h, tiempos = v[0]
                red = self.red(cid)
                rec = red.por_sh.get(sh) or []
                if tiempos:
                    # Horas exactas: se sube al primer tren/bus que sale DESPUÉS de estar en la
                    # parada, no «medio intervalo» de una frecuencia que en un AVE no existe.
                    # En un vuelo el margen va HACIA ATRÁS: hay que estar en la terminal
                    # ANTES de que salga. Sumándolo a la salida, el plan decía «sale 10:50» de
                    # un vuelo que sale a las 10:05 y el viaje entero se leía 45 min tarde.
                    margen = ANTES_VUELO if modo == -1 else 0.5
                    k = bisect.bisect_left(tiempos, t_mejor + margen)
                    if k >= len(tiempos):
                        continue                      # ya no queda servicio hoy en esta ruta
                    salida = tiempos[k]
                    espera = max(0.0, salida - margen - t_mejor)
                else:
                    salida = t_mejor + max(2, (iv or 15) / 2) + (ANTES_VUELO if modo == -1 else 0)
                    espera = max(2, (iv or 15) / 2) + (ANTES_VUELO if modo == -1 else 0)
                if not tiempos and salida > fin_h:
                    continue
                for j, stop in enumerate(rec):
                    if j == i_mejor:
                        continue
                    q = (cid, stop)
                    llegada = salida + red.tramo_min(sh, i_mejor, j, modo)
                    if llegada < mejor.get(q, 9e9) - 0.01:
                        mejor[q] = llegada
                        padre[q] = ("linea", sh, (nodo_mejor, salida, modo, i_mejor),
                                    espera, None, j)
                        siguiente[q] = llegada

            # transbordo andando entre redes distintas
            for nodo, t in list(frontera.items()):
                cid, sid = nodo
                red = self.red(cid)
                if not red:
                    continue
                info = red.pm.get(sid)
                if not info:
                    continue
                for d, vecino, nom in self.vecinos_pie(nodo, info[1], info[2]):
                    t2 = t + d / CAMINA / 60
                    if t2 < mejor.get(vecino, 9e9) - 0.01:
                        mejor[vecino] = t2
                        padre[vecino] = ("pie", nom, (nodo, t, None), d / CAMINA / 60, d)
                        siguiente.setdefault(vecino, t2)

            if not siguiente:
                break
            frontera = dict(sorted(siguiente.items(), key=lambda kv: kv[1])[:200000])

        self.mejor = mejor
        # reconstruir las mejores llegadas al destino
        res = []
        # Conservar también un aeropuerto alcanzado para calcular el último tramo
        # por carretera fuera de RAPTOR. No equivale a una llegada al destino.
        enlace = None
        if ampliar:
            candidatos = []
            for nodo, paso in padre.items():
                if paso[0] == "linea" and paso[2][2] == -1 and nodo not in D:
                    info = self.red(nodo[0]).pm[nodo[1]]
                    distancia = hav(info[1], info[2], *destino)
                    if distancia <= 120000:
                        candidatos.append((distancia, nodo, info[:3]))
            if candidatos:
                _, enlace, info = min(candidatos, key=lambda x: x[0])
                D[enlace] = info
        for nodo, (nom_d, la, lo) in D.items():
            if nodo not in mejor:
                continue
            llegada = mejor[nodo]
            d_fin = 0 if nodo == enlace else hav(la, lo, destino[0], destino[1])
            llegada += d_fin / CAMINA / 60
            if llegada <= t0:
                continue
            # reconstruir cadena
            cadena = []
            cur = nodo
            guarda = 0
            while cur is not None and guarda < 20:
                guarda += 1
                p = padre.get(cur)
                if not p:
                    break
                if p[0] == "linea":
                    prev, salida, modo, i_sub = p[2]
                    cadena.append((p[1], prev, cur, salida, mejor[cur], modo, p[3],
                                   self.tramo_geom(cur[0], p[1], i_sub, p[5])))
                    cur = prev
                elif p[0] == "pie":
                    cur = p[2][0]
                else:
                    break
            if not p or p[0] != "origen":
                continue
            cadena.reverse()
            res.append(dict(total=llegada - t0, llega=llegada, destino=nom_d, cadena=cadena,
                            caminata=d_fin / CAMINA / 60, acceso=p[3],
                            aeropuerto=(la, lo) if nodo == enlace else None))
        # deduplicar por combinacion de lineas: quedarse con la llegada mas temprana
        vistos = {}
        for r in res:
            firma = tuple((c[1][0], c[0]) for c in r["cadena"])
            if firma not in vistos or r["total"] < vistos[firma]["total"]:
                vistos[firma] = r
        out = sorted(vistos.values(), key=lambda r: r["total"])
        return out if ampliar else out[:4]


def resumen(p, r):
    lineas = [c[0] for c in r["cadena"]]
    return " → ".join(lineas) if lineas else "a pie"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--de", required=True)
    ap.add_argument("--a", required=True)
    ap.add_argument("--hora", default="08:00")
    ap.add_argument("--dia", type=int, default=None,
                    help="0 lunes … 6 domingo; por defecto, hoy")
    a = ap.parse_args()
    p = Planificador()
    print("indice: %d paradas, %d celdas" % (len(p.idx), len(p.celda)))
    o = tuple(float(x) for x in a.de.split(","))
    d = tuple(float(x) for x in a.a.split(","))
    res = p.plan(o, d, a.hora, a.dia)
    if not res:
        print("sin ruta")
        return
    for i, r in enumerate(res, 1):
        print("\n%d) %.0f min — llegada %s" % (i, r["total"], fmt(r["llega"])))
        print("   " + resumen(p, r))
        for sh, prev, cur, salida, llegada, modo, espera, _g in r["cadena"]:
            pn = (p.red(prev[0]).pm.get(prev[1]) or ["?"])[0]
            cn = (p.red(cur[0]).pm.get(cur[1]) or ["?"])[0]
            print("   %-10s %-30s %s  (espera %.0f min)" % (sh[:10], pn[:30], fmt(salida), espera))
        print("   llegada a %s a las %s (andando %.0f min)" % (
            r["destino"][:30], fmt(r["llega"]), r["caminata"]))


if __name__ == "__main__":
    main()
