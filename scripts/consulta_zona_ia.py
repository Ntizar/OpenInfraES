"""Consultas del asistente limitadas al polígono y filtros que eligió el usuario."""
import json


def completar(modelo, mensajes, seleccion, capas):
    permitidas = [seleccion["capa"]] if seleccion.get("capa") else list(capas)
    herramienta = {"type": "function", "function": {
        "name": "es_proyectos_buscar",
        "description": "Consulta otra página o busca fichas en el perímetro y periodo seleccionados.",
        "parameters": {"type": "object", "additionalProperties": False, "properties": {
            "capa": {"type": "string", "enum": permitidas},
            "inicio": {"type": "integer", "minimum": 0},
            "buscar": {"type": "string", "maxLength": 120}
        }}
    }}
    respuesta = modelo.llamar_modelo(mensajes, tools=[herramienta], max_tokens=1600)
    msg = respuesta["choices"][0]["message"]
    llamadas = msg.get("tool_calls") or []
    if not llamadas:
        return (msg.get("content") or "").strip(), []
    if len(llamadas) > 3:
        raise ValueError("Demasiadas consultas")
    mensajes.append({"role":"assistant", "content":"", "tool_calls":llamadas})
    traza = []
    for llamada in llamadas:
        fn = llamada["function"]
        filtros = json.loads(fn.get("arguments") or "{}")
        if (fn["name"] != "es_proyectos_buscar" or not isinstance(filtros, dict)
                or set(filtros) - {"capa", "buscar", "inicio"}
                or ("capa" in filtros and filtros["capa"] not in permitidas)
                or type(filtros.get("inicio", 0)) is not int
                or not 0 <= filtros.get("inicio", 0) <= 1000000
                or not isinstance(filtros.get("buscar", ""), str)):
            raise ValueError("Consulta fuera del ámbito")
        args = {k: seleccion[k] for k in ("poligono", "periodo", "capa") if k in seleccion}
        args.update(filtros, limite=12)
        args["buscar"] = " ".join([str(seleccion.get("buscar", "")), filtros.get("buscar","")[:120]]).strip()
        resultado = modelo.mcp.t_proyectos(args)
        if resultado.get("isError"):
            raise ValueError("Consulta no disponible")
        datos = resultado["structuredData"]
        traza.append({"herramienta":"es.proyectos.buscar", "total":datos["total"],
                      "inicio":datos["inicio"], "capa":args.get("capa"), "omitidas":datos["omitidas"]})
        mensajes.append({"role":"tool", "tool_call_id":llamada["id"],
                         "content":json.dumps(datos, ensure_ascii=False)})
    final = modelo.llamar_modelo(mensajes, con_herramientas=False, max_tokens=1600)
    return final["choices"][0]["message"]["content"].strip(), traza
