"""Índice común de expedientes, con versiones inmutables y lecturas consistentes."""

import json
from datetime import datetime, timezone
import os
import sqlite3
import tempfile
import threading
import unicodedata
from contextlib import closing
from pathlib import Path
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parents[1]
COLECCIONES = {
    "placsp": "proyectos-placsp.json",
    "boe": "proyectos.json",
    "radar": "proyectos-radar.json",
}
_lock = threading.Lock()
_listo = None
_temporal = None


def ruta():
    global _temporal
    if os.getenv("DATOS"):
        return Path(os.environ["DATOS"]) / "proyectos" / "v1.sqlite3"
    if _temporal is None:
        _temporal = tempfile.TemporaryDirectory(prefix="openinfra-proyectos-")
    return Path(_temporal.name) / "v1.sqlite3"


def normal(s):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", s.casefold())
        if not unicodedata.combining(c)
    )


def guardar(db, fuente, filas):
    """El llamante controla la transacción. Acepta versiones desordenadas y repetidas."""
    fts = db.execute("SELECT 1 FROM sqlite_master WHERE name='busqueda'").fetchone()
    for h in filas:
        if (
            fuente == "radar"
            and db.execute(
                "SELECT 1 FROM versiones WHERE fuente='boe' AND id=?", (h["id"],)
            ).fetchone()
        ):
            continue
        clave = (
            json.dumps([h["entidad"], h["clave"]])
            if fuente == "boe" and h.get("clave")
            else h["id"]
        )
        fecha = h.get("actualizado", h["fecha"])
        texto = normal(" ".join(map(str, h.values())))
        contenido = json.dumps(
            h, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        )
        cur = db.execute(
            "INSERT OR IGNORE INTO versiones(fuente,id,fecha,clave,contenido,texto) VALUES(?,?,?,?,?,?)",
            (fuente, h["id"], fecha, clave, contenido, texto),
        )
        if not cur.rowcount:
            continue
        if fts:
            db.execute(
                "INSERT INTO busqueda(rowid,texto) VALUES(?,?)", (cur.lastrowid, texto)
            )
        db.execute(
            """INSERT INTO actuales VALUES(?,?,?,?,?,?,?, ?,1)
            ON CONFLICT(fuente,clave) DO UPDATE SET cantidad=cantidad+1""",
            (
                fuente,
                clave,
                fecha,
                cur.lastrowid,
                h.get("nuts") or "",
                h["sector"],
                h["hito"],
                h.get("zona"),
            ),
        )
        db.execute(
            """UPDATE actuales SET fecha=?, version=?, nuts=?, sector=?, hito=?, zona=?
                    WHERE fuente=? AND clave=? AND fecha<?""",
            (
                fecha,
                cur.lastrowid,
                h.get("nuts") or "",
                h["sector"],
                h["hito"],
                h.get("zona"),
                fuente,
                clave,
                fecha,
            ),
        )


def conectar():
    global _listo
    with _lock:
        path = ruta()
        if path != _listo or not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(path, timeout=15)) as db:
                db.executescript("""
                    PRAGMA journal_mode=WAL;
                    CREATE TABLE IF NOT EXISTS versiones(pk INTEGER PRIMARY KEY,fuente TEXT,id TEXT,fecha TEXT,clave TEXT,
                      contenido TEXT,texto TEXT,UNIQUE(fuente,id,fecha));
                    CREATE INDEX IF NOT EXISTS historia ON versiones(fuente,clave,fecha DESC);
                    CREATE TABLE IF NOT EXISTS actuales(fuente TEXT,clave TEXT,fecha TEXT,version INTEGER,
                      nuts TEXT,sector TEXT,hito TEXT,zona TEXT,cantidad INTEGER,PRIMARY KEY(fuente,clave));
                    CREATE INDEX IF NOT EXISTS recientes ON actuales(fuente,fecha,nuts,sector,zona);
                    CREATE INDEX IF NOT EXISTS orden ON actuales(fuente,fecha DESC,clave);
                    CREATE INDEX IF NOT EXISTS territorio ON actuales(fuente,nuts,fecha DESC,clave);
                    CREATE INDEX IF NOT EXISTS sectores ON actuales(fuente,sector,nuts);
                    CREATE INDEX IF NOT EXISTS zonas ON actuales(fuente,nuts,zona);
                    CREATE TABLE IF NOT EXISTS control(origen TEXT PRIMARY KEY,dia TEXT);
                """)
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    if not db.execute(
                        "SELECT 1 FROM sqlite_master WHERE name='busqueda'"
                    ).fetchone():
                        try:
                            db.execute(
                                """CREATE VIRTUAL TABLE busqueda USING fts5(
                                texto,content='versiones',content_rowid='pk',tokenize='trigram',detail=none)"""
                            )
                        except sqlite3.OperationalError as exc:
                            if "no such" not in str(exc):
                                raise
                        else:
                            db.execute(
                                "INSERT INTO busqueda(busqueda) VALUES('rebuild')"
                            )
                    for fuente, nombre in COLECCIONES.items():
                        guardar(
                            db,
                            fuente,
                            json.loads((ROOT / nombre).read_text(encoding="utf8")),
                        )
                    db.execute("""DELETE FROM actuales WHERE fuente='radar' AND clave IN
                               (SELECT id FROM versiones WHERE fuente='boe')""")
            _listo = path
    return sqlite3.connect(path, timeout=5)


def corte(periodo):
    if periodo == "todo":
        return ""
    if periodo not in ("12", "24", "60"):
        raise ValueError("Periodo no válido")
    hoy = datetime.now(timezone.utc).date()
    anio = hoy.year - int(periodo) // 12
    try:
        return hoy.replace(year=anio).isoformat()
    except ValueError:  # 29 de febrero
        return hoy.replace(year=anio, day=28).isoformat()


def consultar(args, visor=False):
    fuente = args.get("fuente", "placsp")
    inicio = int(args.get("inicio", 0))
    limite = min(25, max(1, int(args.get("limite", 10))))
    q = normal(args.get("buscar", "").strip())
    if fuente not in COLECCIONES or not 0 <= inicio <= 100000000 or len(q) > 150:
        raise ValueError("Consulta fuera de rango")
    periodo = args.get("periodo", "24")
    desde = corte(periodo)
    where = "a.fuente=? AND a.fecha>=?"
    params = [fuente, desde]
    for k in ("sector", "hito", "clave"):
        if args.get(k):
            where += f" AND a.{k}=?"
            params.append(args[k])
    salida = dict(fuente=fuente, inicio=inicio, periodo=periodo, desde=desde)
    with closing(conectar()) as db:
        db.execute("BEGIN")
        if q:
            # Todos los términos deben figurar en la misma versión. Usar el más
            # largo en el índice y verificar literalmente el resto.
            palabras = sorted(set(q.split()), key=lambda x: (-len(x), x))
            primera = palabras[0]
            tabla = "versiones v"
            if len(primera) >= 3 and not any(c in primera for c in "%_") and db.execute(
                "SELECT 1 FROM sqlite_master WHERE name='busqueda'"
            ).fetchone():
                tabla = "busqueda b CROSS JOIN versiones v ON v.pk=b.rowid"
                condicion = "b.texto LIKE ?"
                params.append("%" + primera + "%")
            else:
                condicion = "instr(v.texto,?)>0"
                params.append(primera)
            condicion += " AND instr(v.texto,?)>0" * (len(palabras)-1)
            params.extend(palabras[1:])
            where += f" AND a.clave IN (SELECT v.clave FROM {tabla} WHERE {condicion} AND v.fuente=? AND v.fecha>=?)"
            params.extend([fuente, desde])
        if visor:
            salida["control"] = dict(db.execute("SELECT origen,dia FROM control"))
            salida["zonas"] = list(
                db.execute(
                    "SELECT nuts,max(zona) FROM actuales WHERE fuente=? AND fecha>=? AND nuts<>'' GROUP BY nuts",
                    (fuente, desde),
                )
            )
            salida["hitos"] = [r[0] for r in db.execute(
                "SELECT DISTINCT hito FROM actuales WHERE fuente=? AND fecha>=? ORDER BY hito",
                (fuente, desde))]
            salida["sectores"] = [
                r[0]
                for r in db.execute(
                    "SELECT DISTINCT sector FROM actuales WHERE fuente=? AND fecha>=? ORDER BY sector",
                    (fuente, desde),
                )
            ]
            salida["mapa"] = dict(
                db.execute(
                    "SELECT nuts,count(*) FROM actuales a"
                    + " WHERE "
                    + where
                    + " GROUP BY nuts",
                    params,
                )
            )
        zonas = sorted({z.strip().upper() for z in args.get("nuts", "").split(",") if z.strip()})
        if len(zonas)>100:
            raise ValueError("Demasiadas zonas")
        if zonas:
            where += " AND a.nuts IN (" + ",".join("?" for _ in zonas) + ")"
            params.extend(zonas)
        if visor:
            salida["total"] = sum(salida["mapa"].get(k,0) for k in zonas) if zonas else sum(salida["mapa"].values())
        else:
            salida["total"] = db.execute(
                "SELECT count(*) FROM actuales a WHERE " + where, params
            ).fetchone()[0]
        rows = db.execute(
            """SELECT a.clave,a.cantidad,v.contenido FROM actuales a
            JOIN versiones v ON v.rowid=a.version WHERE """
            + where
            + " ORDER BY a.fecha DESC,a.clave LIMIT ? OFFSET ?",
            [*params, limite, inicio],
        )
        resultados = []
        for clave, cantidad, contenido in rows:
            h = json.loads(contenido)
            if fuente != "placsp":
                h["url"] = "https://www.boe.es/diario_boe/txt.php?id=" + h["id"]
            h["versiones"] = cantidad
            if visor:
                h["grupo"] = clave
            resultados.append(h)
        salida["resultados"] = resultados
        return salida


def api(query):
    try:
        p = parse_qs(query, max_num_fields=10)
        args = {k: v[0] for k, v in p.items()}
        if "historial" not in args:
            return consultar(args, visor=True), 200
        fuente = args.get("fuente", "placsp")
        inicio = int(args.get("inicio", 0))
        if fuente not in COLECCIONES or not 0 <= inicio <= 100000000:
            raise ValueError()
        with closing(conectar()) as db:
            filas = db.execute(
                """SELECT contenido FROM versiones WHERE fuente=? AND clave=?
                ORDER BY fecha DESC,id LIMIT 25 OFFSET ?""",
                (fuente, args["historial"], inicio),
            )
            return {"resultados": [json.loads(r[0]) for r in filas]}, 200
    except (ValueError, OverflowError):
        return {"error": "Filtros no válidos"}, 400
    except (sqlite3.Error, OSError):
        return {"error": "Índice temporalmente no disponible"}, 503
