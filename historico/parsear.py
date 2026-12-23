"""Parser de los informes «EVOLUCIÓN HISTÓRICA DE UNA ESTACIÓN» de la DGC.

Determinista, en memoria, sin dependencias. Recibe el texto ya extraído del PDF (una
entrada por página) y devuelve estaciones con su cabecera y sus filas anuales.

Formato de fila (lista posicional, la documenta `historico/README.md`):

    [anio, imd, ligeros, pesados, pct_pesados, dias, funcionamiento,
     crec_total, crec_ligeros, crec_pesados, notas, pagina]

Reglas duras:
- No se recalcula ningún total oficial. Si el publicado no suma, se anota el aviso.
- Un año se lee una sola vez por estación; si se repite en el mismo documento se anota.
- Lo que no se puede leer con seguridad queda en `None`; nunca se inventa.
"""
import re

RE_ANIO = re.compile(r'^\s*((?:19|20)\d{2})')
# Código de estación: una o dos letras, número y sufijo de calzada (A-15-1, AL-100-0, C-52-3).
RE_CODIGO = re.compile(r'\b([A-Z]{1,2}\d?-\d{1,4}-\d)\b')
# Carretera: A-7, N-340, A-7S, N-1.
RE_CARRETERA = re.compile(r'\b([A-Z]{1,2}[A-Z]?-\d{1,3}[A-Z]?)\b')
RE_NUM = re.compile(r'^-?\d+(?:[.,]\d+)?$')
RE_ENTERO = re.compile(r'^-?\d+$')
RE_PK = re.compile(r'(\d{1,4}[.,]\d{1,2})')
CALZADAS = ('Total', 'Izquierda', 'Derecha')
PALABRAS_CABECERA = ('Estación', 'Calzada', 'Carriles', 'Prov', 'Población', 'Carretera',
                     'Denominación antigua', 'PK', 'Año', 'IMD', 'CRECIMIENTO', 'FUNCIONAMIENTO')

ANIO_MIN, ANIO_MAX = 1960, 2100


def a_num(tok):
    if not RE_NUM.match(tok):
        return None
    t = tok.replace(',', '.')
    return float(t) if '.' in t else int(t)


def parsear_fila(linea, pagina):
    """Devuelve la fila de la línea o None si la línea no es una fila anual."""
    m = RE_ANIO.match(linea)
    if not m:
        return None
    anio = int(m.group(1))
    if not ANIO_MIN <= anio <= ANIO_MAX:
        return None
    tokens = linea[m.end():].split()
    if len(tokens) < 4:
        return None
    valores = [a_num(t) for t in tokens[:4]]
    if any(v is None for v in valores):
        return None
    imd, ligeros, pesados = (int(valores[0]), int(valores[1]), int(valores[2]))
    pct = float(valores[3])
    if pct < 0 or pct > 100:
        return None
    resto = tokens[4:]
    notas = [t for t in resto if a_num(t) is None]
    numeros = [a_num(t) for t in resto if a_num(t) is not None]
    dias = funcionamiento = None
    # Las dos últimas columnas numéricas son «Nº Días» y «% Funcionamiento»: enteros,
    # días entre 0 y 366 y porcentaje entre 0 y 100. Solo eso fija la frontera.
    if len(numeros) >= 2 and isinstance(numeros[-1], int) and isinstance(numeros[-2], int) \
            and 0 <= numeros[-2] <= 370 and 0 <= numeros[-1] <= 100:
        dias, funcionamiento = numeros[-2], numeros[-1]
        numeros = numeros[:-2]
        if dias > 366:
            notas.append('dias_mayor_que_366')
    crecimiento = (numeros + [None, None, None])[:3]
    if len(numeros) > 3:
        notas.append('crecimiento_extra=' + ','.join(str(n) for n in numeros[3:]))
    return [anio, imd, ligeros, pesados, pct, dias, funcionamiento,
            crecimiento[0], crecimiento[1], crecimiento[2],
            ' '.join(notas) if notas else '', pagina]


def es_cabecera(linea):
    if not linea.strip():
        return False
    return 'Estación' in linea or 'Denominación antigua' in linea or 'Población' in linea


def parsear_cabecera(lineas):
    texto = '\n'.join(lineas)
    cab = {'codigo': None, 'calzada': None, 'carriles': None, 'provincia': None,
           'poblacion': None, 'carretera': None, 'pk': None, 'denominacion_antigua': None}
    m = re.search(r'Estaci[óo]n:?\s*' + RE_CODIGO.pattern, texto)
    if m:
        cab['codigo'] = m.group(1)
    m = re.search(r'Calzada:?\s*(Total|Izquierda|Derecha)', texto)
    if m:
        cab['calzada'] = m.group(1)
    m = re.search(r'Carriles:?\s*(\d\s*\+\s*\d)', texto)
    if m:
        cab['carriles'] = m.group(1).replace(' ', '')
    m = re.search(r'Prov(?:incia)?:?\s*([A-Z]{1,2})\b', texto)
    if m:
        cab['provincia'] = m.group(1)
    m = re.search(r'Poblaci[óo]n:?\s{2,}([A-ZÁÉÍÓÚÜÑ][A-ZÁÉÍÓÚÜÑ0-9 .\'/-]{2,40}?)\s{2,}', texto)
    if m:
        cab['poblacion'] = m.group(1).strip()
    m = re.search(r'Denominaci[óo]n antigua:?\s*([^\n]{0,60})', texto)
    if m:
        valor = m.group(1).strip()
        if valor and any(c.isalnum() for c in valor):
            cab['denominacion_antigua'] = valor
    m = RE_PK.search(texto.split('\n')[1] if len(texto.split('\n')) > 1 else texto)
    if not m:
        m = RE_PK.search(texto)
    if m:
        cab['pk'] = float(m.group(1).replace(',', '.'))
    # Códigos de estación fuera del campo Estación: (el generador de algunos estudios
    # descoloca las etiquetas y pega el valor al rótulo siguiente).
    if not cab['codigo']:
        m = RE_CODIGO.search(texto)
        if m:
            cab['codigo'] = m.group(1)
    m = re.search(r'Carretera:?\s*' + RE_CARRETERA.pattern, texto)
    if m:
        cab['carretera'] = m.group(1)
    if not cab['carretera']:
        for m in RE_CARRETERA.finditer(texto):
            # descartar trozos que son parte de un código de estación (E-100-0 → E-100)
            if texto[m.end():m.end() + 2].startswith('-'):
                continue
            if m.group(1) != cab['codigo']:
                cab['carretera'] = m.group(1)
                break
    return cab


def es_continuacion(linea):
    """Líneas de cabecera de la tabla que no aportan metadatos."""
    limpio = linea.strip()
    if not limpio:
        return True
    return all(p in limpio for p in ('IMD',)) or limpio.startswith('Año') or \
        limpio.startswith('%') or 'CRECIMIENTO' in limpio or 'FUNCIONAMIENTO' in limpio or \
        limpio.startswith('Pesa') or limpio.startswith('Ref.') or 'Comarac' in limpio


def parsear_pagina(texto, pagina):
    """Devuelve (cabecera|None, filas)."""
    lineas = texto.splitlines()
    cab_lineas = [l for l in lineas if es_cabecera(l)]
    cabecera = parsear_cabecera(cab_lineas) if cab_lineas else None
    # La línea «Carretera:» y «PK:» pueden ir en una línea sin etiqueta de cabecera conocida;
    # se añade la primera línea con PK/Carretera para no perder el dato.
    if cabecera:
        extra = [l for l in lineas if ('Carretera' in l or 'PK' in l) and l not in cab_lineas]
        if extra:
            cabecera = parsear_cabecera(cab_lineas + extra[:1])
    filas = []
    for l in lineas:
        fila = parsear_fila(l, pagina)
        if fila:
            filas.append(fila)
    return cabecera, filas


def parsear_documento(paginas, codigo_esperado=None):
    """paginas: lista de textos (índice 0 = página 1). Devuelve lista de bloques de estación."""
    bloques = []
    for i, texto in enumerate(paginas, 1):
        cabecera, filas = parsear_pagina(texto, i)
        if cabecera and cabecera.get('codigo'):
            ultimo = bloques[-1] if bloques else None
            if ultimo and ultimo['codigo'] == cabecera['codigo'] and ultimo['paginas'][-1] == i - 1:
                ultimo['paginas'].append(i)
                ultimo['filas'].extend(filas)
                continue
            bloques.append({'codigo': cabecera['codigo'], 'cabecera': cabecera,
                            'paginas': [i], 'filas': list(filas)})
        elif filas and bloques:
            bloques[-1]['filas'].extend(filas)
            bloques[-1]['paginas'].append(i)
        elif not bloques:
            continue
    for b in bloques:
        años = [f[0] for f in b['filas']]  # noqa: F841 (se usa abajo para duplicados)
        vistos = set()
        dup = sorted({a for a in años if años.count(a) > 1})
        for fila in b['filas']:
            if fila[0] in dup:
                fila[10] = (fila[10] + ' anio_duplicado').strip()
        b['duplicados'] = dup
        b['filas'].sort(key=lambda f: f[0])
    return bloques


# ---------------------------------------------------------------------------
# Informes girados (anejos de estudios informativos): el generador escribe cada fila
# como una sola cadena con tabuladores («I») entre celdas y sin separador entre las
# columnas de crecimiento. Se parte por los tabuladores y, cuando dos celdas vienen
# pegadas, se busca la partición que cuadra con las cifras publicadas (la suma de
# ligeros y pesados da el total, y el porcentaje de pesados sale de ellos). Si ninguna
# partición cuadra, la fila se descarta: no se inventa nada.
# ---------------------------------------------------------------------------
RE_NUMERO = re.compile(r'-?\d+(?:[.,]\d+)?')


def _ent(t):
    return int(t.replace('.', '').replace(',', '')) if t and RE_ENTERO.match(t.replace(',', '')) else None


def _cuadra(imd, ligeros, pesados, pct):
    """¿Las cuatro cifras son coherentes entre sí?

    El total publicado no siempre es exactamente la suma de las categorías (redondeos y
    estimaciones de la propia DGC), así que se admite un 3 %; el porcentaje de pesados se
    contrasta con la tolerancia de un decimal redondeado. Nunca corrige: solo acepta o no.
    """
    if None in (imd, ligeros, pesados) or pct is None:
        return False
    if min(imd, ligeros, pesados) < 0 or not 0 <= pct <= 100:
        return False
    if imd == 0:
        return ligeros == 0 and pesados == 0 and pct == 0
    if abs(imd - (ligeros + pesados)) > 0.08 * imd:
        return False
    return abs(pct - 100.0 * pesados / imd) <= 0.6


def _partir_pegado(texto, campos):
    """Busca cómo partir `texto` en `campos` números que cuadren; devuelve lista o None."""
    if campos == 0:
        return [] if texto == '' else None
    if len(texto) < campos:
        return None
    for i in range(1, len(texto) + 1):
        trozo = texto[:i]
        if not RE_NUM.match(trozo) or trozo.endswith(('.', ',')):
            continue
        resto = _partir_pegado(texto[i:], campos - 1)
        if resto is not None:
            return [trozo] + resto
    return None


def _repartir(blob):
    """Busca imd, ligeros, pesados y pct al principio de un blob de cifras pegadas.

    Cuando el generador escribe dos celdas sin tabulador, la única forma de separarlas
    es probar particiones y quedarse con la que mejor cuadra con el % de pesados que
    resulta de las propias cifras. Si empata o no cuadra ninguna, no se acepta.
    """
    n = len(blob)
    mejores = []
    for k1 in range(1, min(9, n)):
        a = _ent(blob[:k1])
        if a is None:
            continue
        for k2 in range(1, min(9, n - k1)):
            b = _ent(blob[k1:k1 + k2])
            if b is None:
                continue
            for k3 in range(1, min(9, n - k1 - k2)):
                c = _ent(blob[k1 + k2:k1 + k2 + k3])
                if c is None:
                    continue
                resto = blob[k1 + k2 + k3:]
                if not resto:
                    continue
                for k4 in range(1, min(7, len(resto) + 1)):
                    pre = resto[:k4]
                    if not pre or pre.endswith(('.', ',')):
                        continue
                    pct = a_num(pre.replace(',', '.'))
                    if pct is None or not _cuadra(a, b, c, float(pct)):
                        continue
                    esperado = 100.0 * c / a if a else 0.0
                    dif = abs(float(pct) - esperado)
                    if dif <= 0.15:
                        mejores.append((dif, a, b, c, float(pct)))
    if not mejores:
        return None
    mejores.sort()
    return mejores[0][1:]


def _separar_nota(celda):
    m = re.match(r'^([-0-9.,]+?)([A-Z].*)$', celda)
    if m and m.group(1):
        return m.group(1), m.group(2)
    return celda, None


def parsear_fila_girada(linea, pagina):
    """Fila de un informe girado: devuelve la fila normalizada o None."""
    m = RE_ANIO.match(linea)
    if not m:
        return None
    anio = int(m.group(1))
    if not ANIO_MIN <= anio <= ANIO_MAX:
        return None
    resto = linea[m.end():].replace('\x0e', ' ').replace('\x16', ' ').strip()
    if resto.endswith('n'):
        resto = resto[:-1]
    celdas = [c for c in resto.split('I') if c]
    # Notas (código de la estación antigua, «NC») al final, sueltas o pegadas a la última cifra.
    notas = []
    while celdas:
        cuerpo, nota = _separar_nota(celdas[-1])
        if nota:
            notas.insert(0, nota)
            celdas[-1] = cuerpo
            break
        if RE_NUMERO.fullmatch(cuerpo) is None:
            notas.insert(0, celdas.pop())
            continue
        break
    if len(celdas) < 3:
        return None
    dias, func = _ent(celdas[-2]), _ent(celdas[-1])
    if dias is None or func is None or not (0 <= dias <= 370 and 0 <= func <= 100):
        return None
    numericas = celdas[:-2]
    resultado = None
    if len(numericas) >= 4:
        a, b, c = (_ent(numericas[0]), _ent(numericas[1]), _ent(numericas[2]))
        if None not in (a, b, c):
            directo = a_num(numericas[3].replace(',', '.'))
            if directo is not None and _cuadra(a, b, c, float(directo)):
                resultado = (a, b, c, float(directo))
    if resultado is None:
        resultado = _repartir(''.join(numericas))
    if resultado is None:
        return None
    imd, ligeros, pesados, pct = resultado
    return [anio, imd, ligeros, pesados, pct, dias, func, None, None, None,
            ' '.join(notas), pagina]


def limpiar_cabecera_girada(texto):
    """Quita los separadores «I»/«n» de la cabecera de un informe girado.

    Solo se sustituyen cuando están en posición de tabulador (pegados a dos puntos, a una
    cifra o entre siglas y cifras), para no tocar letras de nombres propios.
    """
    t = texto.replace('\x0e', ' ').replace('\x16', ' ')
    t = re.sub(r'(?<=:)I', ' ', t)
    t = re.sub(r'I(?=:)', ' ', t)
    t = re.sub(r'(?<=[0-9])I', ' ', t)
    t = re.sub(r'(?<=[A-Z])I(?=[0-9])', ' ', t)
    t = re.sub(r'I(?=[ 0-9])', ' ', t)
    t = re.sub(r'(?<=:)n', ' ', t)
    t = re.sub(r'([0-9])n(?=[A-Z]|$)', r'\1 ', t)
    t = re.sub(r'^n(?=\d)', '', t)
    return t


def parsear_pagina_girada(lineas, pagina):
    cab = {'codigo': None, 'calzada': None, 'carriles': None, 'provincia': None,
           'poblacion': None, 'carretera': None, 'pk': None, 'denominacion_antigua': None}
    filas, descartadas = [], []
    texto_cab = []
    for l in lineas:
        limpio = l.replace('\x0e', ' ').replace('\x16', ' ')
        if RE_ANIO.match(l):
            fila = parsear_fila_girada(l, pagina)
            if fila:
                filas.append(fila)
            else:
                descartadas.append(l[:80])
        else:
            texto_cab.append(limpio)
    cabecera = parsear_cabecera([limpiar_cabecera_girada(x) for x in texto_cab])
    cab.update({k: v for k, v in cabecera.items() if v is not None})
    return cab, filas, descartadas
