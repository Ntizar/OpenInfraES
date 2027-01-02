"""Registro MCP de proyectos con el contrato común de respuesta."""


def registrar(herramientas, responder, error):
    def t_proyectos(args):
        from scripts.consulta_proyectos import consultar
        nombre = "es.proyectos.buscar"
        if "poligono" in args:
            from scripts.zona_dibujada import consultar as zona
            if any(args.get(k) for k in ("nuts","fuente","sector","hito")):
                return error(nombre,"Para polígonos usa capa, buscar y periodo sin filtros de contratación.")
            try:
                r=zona(args)
            except (ValueError,TypeError,OSError,AttributeError,OverflowError):
                return error(nombre,"Revisa el polígono WGS84 y las capas disponibles.")
            texto=[r["nota"],"Desde "+(r["desde"] or "todo el histórico")]
            texto.extend(f"{r['capas'][k]}: {v}" for k,v in r["recuento"].items())
            texto.extend(f"{f['nombre']} · {f['fecha'] or 'sin fecha'}" if f.get("fecha") else f["nombre"] for f in r["resultados"])
            if r["omitidas"]:
                texto.append("Sin datos: "+", ".join(r["omitidas"]))
            return responder(nombre,"\n".join(texto),r,list(r["recuento"]))
        try:
            datos = consultar(args)
        except (ValueError, KeyError, TypeError, OSError, AttributeError):
            return error(nombre, "Revisa los filtros y la disponibilidad de la colección.")
        filas = datos["resultados"]
        texto = [f"Muestra parcial, no equivale al total nacional · {datos['fuente']} · {datos['desde'] or 'Todo el histórico'} · {datos['total']} resultados. "
                 "Última publicación recogida, sin garantía de vigencia. El radar es tentativo."]
        fuentes = []
        for h in filas:
            texto.append(f"{h['fecha']} · {h['titulo']} · {h['hito']} · {h.get('url') or h['id']}")
        placsp = datos["fuente"] == "placsp"
        fuentes.append(dict(capa="proyectos", organismo="PLACSP" if placsp else "AEBOE",
                            producto="Contratación pública" if placsp else "Sumarios BOE",
                            url="https://contrataciondelestado.es/" if placsp else "https://www.boe.es/",
                            licencia=None, licencia_url=None))
        return responder(nombre,"\n".join(texto),datos,[],vivos=fuentes)


    herramientas.append({
        "name":"es.proyectos.buscar","fn":t_proyectos,"ejemplo":{"fuente":"boe","buscar":"14-S-6050","periodo":"todo"},
        "description":"Busca expedientes PLACSP, BOE o radar. Con poligono consulta actuaciones Hermes, restauración fluvial MITECO, redes CRTM, geología y equipamientos georreferenciados. Últimos 24 meses por defecto. Usa periodo todo solo si se pide histórico. Indica siempre cobertura parcial y periodo. Muestra parcial, sin sumar importes.",
        "inputSchema":{"type":"object","properties":{
            "poligono":{"type":"array","description":"Anillo simple WGS84 de 3 a 120 pares [longitud, latitud]. No mezclar con fuente, nuts, sector o hito.","minItems":3,"maxItems":121,"items":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number"}}},
            "capa":{"type":"string","description":"ID opcional de capa para el polígono."},
            "fuente":{"type":"string","enum":["placsp","boe","radar"]},
            "periodo":{"type":"string","enum":["12","24","60","todo"],"default":"24","description":"Meses desde la última actividad o todo el histórico."},
            "buscar":{"type":"string","description":"Todas las palabras, en cualquier orden."},"sector":{"type":"string"},"nuts":{"type":"string","description":"Zona de ejecución exacta. Para varias, separar códigos con comas, por ejemplo ES300,ES130."},
            "hito":{"type":"string"},"inicio":{"type":"integer","minimum":0},
            "limite":{"type":"integer","minimum":1,"maximum":25}
        }}
    })
    return t_proyectos
