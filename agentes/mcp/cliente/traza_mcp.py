import json
import pathlib

RAIZ = pathlib.Path(__file__).resolve().parents[3]
TRAZA_JSONL = RAIZ / "agentes" / "mcp" / "trazas" / "mcp_trafico.jsonl"
SALIDA_MD = RAIZ / "agentes" / "mcp" / "trazas" / "analisis_traza.md"


def resumir_mensaje(msg: dict) -> tuple[str, str]:
    metodo = msg.get("method")
    if metodo:
        params = msg.get("params") or {}
        if metodo == "tools/call":
            return metodo, f"{params.get('name')}({json.dumps(params.get('arguments', {}), ensure_ascii=False)})"
        if metodo == "resources/read":
            return metodo, str(params.get("uri", ""))
        return metodo, json.dumps(params, ensure_ascii=False)[:80]
    if "result" in msg:
        res = msg["result"]
        if isinstance(res, dict) and "tools" in res:
            return "result (tools/list)", f"{len(res['tools'])} herramientas descubiertas"
        if isinstance(res, dict) and "isError" in res:
            return "result (tools/call)", f"isError={res['isError']}"
        if isinstance(res, dict) and "protocolVersion" in res:
            return "result (initialize)", f"protocolVersion={res['protocolVersion']}"
        return "result", json.dumps(res, ensure_ascii=False)[:80]
    if "error" in msg:
        return "error", str(msg["error"].get("message", ""))[:80]
    return "otro", ""


def main() -> None:
    lineas = [json.loads(l) for l in TRAZA_JSONL.read_text(encoding="utf-8").splitlines() if l.strip()]
    total_bytes = sum(x["bytes"] for x in lineas)
    bytes_tools_list = sum(
        x["bytes"]
        for x in lineas
        if isinstance(x.get("mensaje"), dict)
        and isinstance(x["mensaje"].get("result"), dict)
        and "tools" in x["mensaje"]["result"]
    )

    filas = []
    mermaid = [
        "```mermaid",
        "sequenceDiagram",
        "    participant A as Agente Lab 10",
        "    participant C as Adapter + Espía",
        "    participant S as Servidor rutasit_mcp",
    ]

    for idx, item in enumerate(lineas, 1):
        direccion = item["direccion"]
        msg = item["mensaje"]
        tipo, detalle = resumir_mensaje(msg)
        filas.append(f"| {idx} | {item['t_ms']} | `{direccion}` | `{tipo}` | {item['bytes']} B | {detalle} |")
        if "->" in direccion:
            mermaid.append(f"    C->>S: {tipo} ({detalle[:45]})")
        else:
            mermaid.append(f"    S-->>C: {tipo} ({item['bytes']} B)")

    mermaid.append("```")

    contenido = [
        "# Análisis de Traza JSON-RPC MCP (`mcp_trafico.jsonl`)",
        "",
        f"- **Total de mensajes capturados:** {len(lineas)}",
        f"- **Tráfico total:** {total_bytes} bytes (~{total_bytes // 4} tokens aprox.)",
        f"- **Costo de descubrimiento (`tools/list` response):** {bytes_tools_list} bytes (~{bytes_tools_list // 4} tokens aprox.)",
        "",
        "## Tabla de mensajes intercambiados",
        "",
        "| # | t (ms) | Dirección | Método / Tipo | Bytes | Detalle |",
        "|---|---:|---|---|---:|---|",
        *filas,
        "",
        "## Diagrama de secuencia de la sesión MCP",
        "",
        *mermaid,
        "",
    ]

    SALIDA_MD.write_text("\n".join(contenido), encoding="utf-8")
    print(f"Generado {SALIDA_MD} ({len(lineas)} mensajes, {total_bytes} bytes, tools/list={bytes_tools_list} bytes)")


if __name__ == "__main__":
    main()
