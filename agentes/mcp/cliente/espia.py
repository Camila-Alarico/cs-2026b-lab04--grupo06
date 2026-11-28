"""Espía de stdio (E4): se coloca entre el cliente MCP y el servidor, reenvía cada línea SIN cambiarla y
guarda una copia en un archivo JSONL (un objeto por mensaje JSON-RPC).

Uso:  python espia.py [--salida trazas/mcp_trafico.jsonl] -- python servidor_mcp/rutasit_mcp.py
"""
import json
import pathlib
import subprocess
import sys
import threading
import time

SALIDA = pathlib.Path(__file__).resolve().parent.parent / "trazas" / "mcp_trafico.jsonl"


def main() -> int:
    argumentos = sys.argv[1:]
    if "--" not in argumentos:
        sys.exit("Uso: espia.py [--salida archivo.jsonl] -- <comando del servidor>")
    corte = argumentos.index("--")
    opciones, comando = argumentos[:corte], argumentos[corte + 1:]
    salida = pathlib.Path(opciones[opciones.index("--salida") + 1]) if "--salida" in opciones else SALIDA
    salida.parent.mkdir(parents=True, exist_ok=True)
    registro = open(salida, "w", encoding="utf-8")
    candado, t0 = threading.Lock(), time.perf_counter()

    def anotar(direccion: str, linea: bytes) -> None:
        texto = linea.decode("utf-8", errors="replace").rstrip("\r\n")
        try:
            mensaje = json.loads(texto)
        except json.JSONDecodeError:
            mensaje = {"no_json": texto}
        with candado:
            registro.write(json.dumps({"t_ms": round((time.perf_counter() - t0) * 1000, 1), "direccion": direccion,
                                       "bytes": len(linea), "mensaje": mensaje}, ensure_ascii=False) + "\n")
            registro.flush()

    servidor = subprocess.Popen(comando, stdin=subprocess.PIPE, stdout=subprocess.PIPE)   # stderr pasa directo

    def cliente_a_servidor() -> None:
        while linea := sys.stdin.buffer.readline():
            anotar("cliente->servidor", linea)
            try:
                servidor.stdin.write(linea)
                servidor.stdin.flush()
            except (BrokenPipeError, OSError):
                break
        try:
            servidor.stdin.close()   # el cliente cerró: el servidor termina solo
        except OSError:
            pass

    def servidor_a_cliente() -> None:
        while linea := servidor.stdout.readline():
            anotar("servidor->cliente", linea)
            sys.stdout.buffer.write(linea)
            sys.stdout.buffer.flush()

    hilo = threading.Thread(target=cliente_a_servidor, daemon=True)
    hilo.start()
    salida_hilo = threading.Thread(target=servidor_a_cliente)
    salida_hilo.start()
    salida_hilo.join()
    codigo = servidor.wait()
    registro.close()
    return codigo


if __name__ == "__main__":
    sys.exit(main())
