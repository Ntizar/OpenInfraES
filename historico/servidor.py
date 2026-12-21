"""Servidor MCP local de solo lectura. Ejecutar con el SDK oficial mcp."""
import json
from pathlib import Path
from urllib.parse import quote

DATA = json.loads(Path(__file__).with_name('series.json').read_text())
FIELDS = 'anio imd ligeros pesados pct_pesados dias funcionamiento referencia crec_total crec_ligeros crec_pesados'.split()


def buscar_aforos(texto: str = '', solo_series: bool = True, pagina: int = 1) -> dict:
    """Busca por código, vía, provincia o localidad. Páginas de 50 estaciones de 2022."""
    if pagina < 1:
        raise ValueError('Página inválida')
    hits = [{'codigo':code,'provincia':v[0],'via':v[1],'pk':v[2],'localidad':v[3],'filas':len(v[6])}
            for code,v in DATA.items() if (not solo_series or v[6])
            and texto.casefold() in ' '.join(map(str,[code,*v[:4]])).casefold()]
    return {'total':len(hits),'resultados':hits[50*(pagina-1):50*pagina]}


def serie_aforo(codigo: str, desde: int = 1960, hasta: int = 2022) -> dict:
    """IMD en vehículos/día. Revisar NC, duplicados, referencias y días antes de comparar."""
    code = codigo.strip().upper()
    if code not in DATA or desde > hasta:
        raise ValueError('Código o intervalo inválido')
    province, road, pk, town, x, y, rows = DATA[code]
    return dict(codigo=code, provincia=province, via=road, pk=pk, localidad=town,
                ubicacion_2022=[x,y], disponible=bool(rows),
                fuente='https://mapatrafico.mitma.es/2022/informes/estaciones/Hist%C3%B3ricos/'+quote(code)+'_Total.pdf',
                serie=[dict(zip(FIELDS,r)) for r in rows if desde<=r[0]<=hasta])


def informe_dgc(codigo: str) -> dict:
    """Consulta un PDF oficial por código cuando falte la serie local. Requiere pdftotext."""
    import subprocess
    from generar import descargar, extraer
    result = serie_aforo(codigo)
    code = result['codigo']
    if not result['disponible']:
        pdf = descargar('informes/estaciones/Históricos/'+code+'_Total.pdf')
        text = subprocess.run(['pdftotext','-layout','-','-'],input=pdf,
                              capture_output=True,check=True,timeout=10).stdout.decode()
        result['serie'] = [dict(zip(FIELDS,r)) for r in extraer(code,text)]
        result['disponible'] = True
    return result


if __name__ == '__main__':
    from mcp.server.fastmcp import FastMCP
    app = FastMCP('OpenInfraES Aforos DGC')
    app.tool()(buscar_aforos)
    app.tool()(serie_aforo)
    app.tool()(informe_dgc)
    app.run(transport='stdio')
