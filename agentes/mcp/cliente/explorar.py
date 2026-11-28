"""Explora un servidor MCP como lo haría un host: descubre el catálogo y prueba cada primitiva (solo lectura).

Uso (desde la raíz del repositorio):
    python agentes/mcp/cliente/explorar.py                     # servidor rutasit
    python agentes/mcp/cliente/explorar.py ruta/otro_servidor.py
"""
import asyncio
import json
import pathlib
import sys

from mcp import Client, StdioServerParameters

SERVIDOR = pathlib.Path(__file__).resolve().parent.parent / "servidor_mcp" / "rutasit_mcp.py"


def _texto(resultado) -> str:
    if resultado.structured_content is not None:
        return json.dumps(resultado.structured_content, ensure_ascii=False)
    return " ".join(getattr(c, "text", "") for c in resultado.content)


def _corto(texto: str, largo: int = 150) -> str:
    texto = " ".join(str(texto).split())
    return texto if len(texto) <= largo else texto[:largo] + " …"


async def explorar(servidor: pathlib.Path) -> None:
    parametros = StdioServerParameters(command=sys.executable, args=[str(servidor)])
    async with Client(parametros) as c:
        print(f"Servidor: {c.server_info.name} | protocolo {c.protocol_version}")
        print("\nHERRAMIENTAS (las elige el modelo):")
        herramientas = (await c.list_tools()).tools
        for t in herramientas:
            solo_lectura = bool(t.annotations and t.annotations.read_only_hint)
            print(f"  - {t.name}({', '.join(t.input_schema.get('properties', {}))}) "
                  f"[{'solo lectura' if solo_lectura else 'ESCRITURA'}]")
        print("\nRECURSOS (los elige la aplicación):")
        for r in (await c.list_resources()).resources:
            print(f"  - {r.uri}  {r.title or r.name}")
        for r in (await c.list_resource_templates()).resource_templates:
            print(f"  - {r.uri_template}  {r.title or r.name} (plantilla)")
        print("\nPROMPTS (los elige el usuario):")
        prompts = (await c.list_prompts()).prompts
        for p in prompts:
            print(f"  - {p.name}({', '.join(a.name for a in (p.arguments or []))})")

        print("\nPRUEBAS DE USO:")
        nombres = {t.name for t in herramientas}
        if "buses_en_ruta" in nombres:   # pruebas específicas de rutasit; en otros servidores solo se lista el catálogo
            r = await c.call_tool("buses_en_ruta", {})
            print("  buses_en_ruta →", _corto(_texto(r)))
            r = await c.call_tool("paraderos_de_ruta", {"codigo_ruta": "R1"})
            print("  paraderos_de_ruta(R1) →", _corto(_texto(r)))
            r = await c.call_tool("tiempo_llegada", {"id_viaje": "V1", "codigo_paradero": "P3"})
            print("  tiempo_llegada(V1, P3) →", _corto(_texto(r)))
            r = await c.call_tool("tiempo_llegada", {"id_viaje": "V1", "codigo_paradero": "P9"})
            print(f"  tiempo_llegada(V1, P9) → is_error = {r.is_error} |", _corto(_texto(r)))
            r = await c.read_resource("rutasit://reglas")
            print("  read_resource(reglas) →", _corto(r.contents[0].text))
            try:
                r = await c.read_resource("rutasit://adr/005")
                print("  read_resource(adr/005) →", _corto(r.contents[0].text, 60))
            except Exception as e:   # el ADR depende de los archivos de docs/ de su repositorio
                print("  read_resource(adr/005) → error:", _corto(e, 100))
            r = await c.get_prompt("aviso_a_usuarios", {"id_viaje": "V3", "motivo": "desvío por obras"})
            print("  get_prompt(aviso_a_usuarios) →", _corto(r.messages[0].content.text))
            print("  (reportar_desvio es de escritura: no se prueba aquí)")


if __name__ == "__main__":
    asyncio.run(explorar(pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else SERVIDOR))
