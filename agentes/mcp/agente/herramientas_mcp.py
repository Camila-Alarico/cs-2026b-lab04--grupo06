"""Adapter (Lab 07) del agente del Lab 10: expone un servidor MCP con la MISMA interfaz que las herramientas
locales (catalogo() y una función por herramienta), así que el núcleo ReAct y el contrato no cambian.

El núcleo es síncrono y el cliente MCP es asíncrono: la sesión vive en un hilo propio con su bucle de eventos.
"""
import asyncio
import concurrent.futures
import json
import pathlib
import sys
import threading

from mcp import Client, StdioServerParameters

ESPERA_MAX = 60   # segundos por llamada
_TIPOS = {"string": "str", "integer": "int", "number": "float", "boolean": "bool", "array": "list", "object": "dict"}


def _firma(nombre: str, esquema: dict) -> str:
    requeridos = set(esquema.get("required", []))
    partes = []
    for p, d in esquema.get("properties", {}).items():
        extra = "" if p in requeridos else f" = {json.dumps(d.get('default'), ensure_ascii=False)}"
        partes.append(f"{p}: {_TIPOS.get(d.get('type'), 'any')}{extra}")
    return f"{nombre}({', '.join(partes)})"


class HerramientasMCP:
    def __init__(self, servidor, espia=None, trafico=None, exponer_recursos=True):
        """servidor: ruta del .py del servidor. espia/trafico: si se indican, todo el JSON-RPC pasa por el espía."""
        servidor = pathlib.Path(servidor).resolve()
        argumentos = [str(servidor)]
        if espia:
            argumentos = [str(pathlib.Path(espia).resolve()), "--salida", str(trafico), "--", sys.executable,
                          str(servidor)]
        self._parametros = StdioServerParameters(command=sys.executable, args=argumentos)
        self._exponer_recursos = exponer_recursos   # decisión del HOST: los recursos los controla la aplicación
        self._tools, self._recursos, self.servidor = {}, [], ""
        self._listo: concurrent.futures.Future = concurrent.futures.Future()
        self._bucle = asyncio.new_event_loop()
        threading.Thread(target=self._bucle.run_forever, daemon=True).start()
        self._vida = asyncio.run_coroutine_threadsafe(self._vivir(), self._bucle)
        self._listo.result(timeout=ESPERA_MAX)   # si el servidor no arranca, el error sube aquí

    async def _vivir(self) -> None:
        """Una sola tarea abre y cierra la sesión (lo exige anyio); las llamadas usan el cliente desde otras."""
        self._cerrar = asyncio.Event()
        try:
            async with Client(self._parametros) as cliente:
                self._cliente = cliente
                self._tools = {t.name: t for t in (await cliente.list_tools()).tools}
                self._recursos = ([str(r.uri) for r in (await cliente.list_resources()).resources]
                                  + [r.uri_template for r in (await cliente.list_resource_templates()).resource_templates])
                self.servidor = cliente.server_info.name
                self._listo.set_result(True)
                await self._cerrar.wait()
        except BaseException as e:
            if not self._listo.done():
                self._listo.set_exception(e)
            else:
                raise

    def _llamar(self, corrutina):
        return asyncio.run_coroutine_threadsafe(corrutina, self._bucle).result(timeout=ESPERA_MAX)

    def cerrar(self) -> None:
        self._bucle.call_soon_threadsafe(self._cerrar.set)
        try:
            self._vida.result(timeout=15)
        except Exception:
            pass
        self._bucle.call_soon_threadsafe(self._bucle.stop)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.cerrar()

    # ---------------- interfaz del Lab 10 ----------------
    def catalogo(self) -> dict:
        cat = {n: f"{_firma(n, t.input_schema)}: {' '.join((t.description or '').split())}"
               for n, t in self._tools.items()}
        if self._exponer_recursos and self._recursos:
            cat["leer_recurso"] = ("leer_recurso(uri: str): Lee un recurso MCP por URI. Disponibles: "
                                   + ", ".join(self._recursos))
        return cat

    def herramientas_de_escritura(self) -> set:
        """Las anotaciones son PISTAS del servidor, no garantías: úselas solo con servidores de confianza."""
        return {n for n, t in self._tools.items() if not (t.annotations and t.annotations.read_only_hint)}

    def leer_recurso(self, uri: str) -> str:
        r = self._llamar(self._cliente.read_resource(uri))
        return "\n".join(getattr(c, "text", "") for c in r.contents)

    def __getattr__(self, nombre):
        if nombre.startswith("_") or nombre not in self.__dict__.get("_tools", {}):
            raise AttributeError(nombre)

        def invocar(**args):
            validos = set(self._tools[nombre].input_schema.get("properties", {}))
            if set(args) - validos:   # el SDK ignora argumentos desconocidos: el host debe rechazarlos
                return (f"ERROR: argumentos no reconocidos {sorted(set(args) - validos)}. "
                        f"Argumentos válidos: {sorted(validos)}")
            r = self._llamar(self._cliente.call_tool(nombre, args))
            if r.is_error:   # el error vuelve al agente como observación y puede corregirse
                texto = " ".join(getattr(c, "text", "") for c in r.content)
                texto = " ".join(x.strip() for x in texto.splitlines() if "errors.pydantic.dev" not in x)
                return "ERROR: " + texto.removeprefix(f"Error executing tool {nombre}: ")
            if r.structured_content is None:
                return " ".join(getattr(c, "text", "") for c in r.content)
            datos = r.structured_content
            datos = datos["result"] if set(datos) == {"result"} else datos   # el SDK envuelve listas y textos
            return datos if isinstance(datos, str) else json.dumps(datos, ensure_ascii=False)
        return invocar
