"""E4: el agente del Lab 10 resuelve una consulta de negocio de RutaSIT a través del servidor MCP.

Todo el JSON-RPC pasa por el espía (trazas/mcp_trafico.jsonl). La escritura (reportar_desvio) exige aprobación humana.
Uso (desde la raíz del repositorio):
    python agentes/mcp/agente/ejecutar_agente_mcp.py                   # interactivo: usted pega las respuestas de su asistente
    python agentes/mcp/agente/ejecutar_agente_mcp.py --modo grabado    # reproduce trayectorias/consulta_desvio.json
"""
import argparse
import json
import pathlib
import sys
from dataclasses import dataclass, field

AQUI = pathlib.Path(__file__).resolve().parent
MCP = AQUI.parent
sys.path.insert(0, str(AQUI))                # herramientas_mcp (este adaptador)
sys.path.insert(0, str(MCP.parent))          # paquete `agente` del Lab 10 (agentes/agente), sin modificarlo

from herramientas_mcp import HerramientasMCP  # noqa: E402
from agente.modelo import ModeloGrabado, ModeloInteractivo  # noqa: E402
from agente.nucleo import Agente  # noqa: E402
from agente.politica import Decision, Politica  # noqa: E402
from agente.traza import generar  # noqa: E402

SERVIDOR = MCP / "servidor_mcp" / "rutasit_mcp.py"
ESPIA = MCP / "cliente" / "espia.py"
TRAZAS = MCP / "trazas"
TRAYECTORIA = MCP / "trayectorias" / "consulta_desvio.json"

OBJETIVO = ("Eres analista de operaciones de RutaSIT. Consulta qué buses de la ruta R1 están desviados y, para el "
            "bus desviado, averigua cuánto falta para que llegue al paradero 'Puente Grau'. Si encuentras un bus "
            "desviado, registra un reporte de desvío con lo observado (viaje, estado y ETA). Usa solo las "
            "herramientas del catálogo y termina con un resumen.")


@dataclass
class PoliticaMCP(Politica):
    """Política ampliada: las herramientas de escritura (derivadas de las anotaciones) exigen aprobación humana.
    Sin aprobador configurado, la escritura se deniega (falla cerrada)."""
    requieren_aprobacion: set = field(default_factory=set)
    aprobar: object = None                      # función(accion, args) -> bool
    aprobaciones: list = field(default_factory=list)

    def evaluar(self, accion: str, args: dict, paso: int) -> Decision:
        veredicto = super().evaluar(accion, args, paso)
        if veredicto.permitido and accion in self.requieren_aprobacion:
            aprobada = bool(self.aprobar(accion, args)) if self.aprobar else False
            self.aprobaciones.append({"paso": paso, "accion": accion, "args": args,
                                      "respuesta": "aprobada" if aprobada else "rechazada"})
            if not aprobada:
                return Decision(False, f"El humano rechazó {accion}")
        return veredicto


def aprobar_por_consola(accion, args, entrada=input, salida=print) -> bool:
    """Muestra la herramienta y sus argumentos y exige 's' o 'n'; cualquier otra respuesta se vuelve a preguntar."""
    salida(f"\n=== ESCRITURA PROPUESTA: {accion} ===\n{json.dumps(args, ensure_ascii=False, indent=1)}")
    while True:
        respuesta = entrada(f"¿Aprueba ejecutar {accion}? (s/n): ").strip().lower()
        if respuesta in ("s", "n"):
            return respuesta == "s"
        salida("Responda solo 's' o 'n'.")


def ejecutar(modelo, aprobar, objetivo=OBJETIVO, trazas=TRAZAS, max_pasos=10, servidor=SERVIDOR, espia=ESPIA) -> dict:
    trazas = pathlib.Path(trazas)
    trafico = trazas / "mcp_trafico.jsonl"
    with HerramientasMCP(servidor, espia=espia, trafico=trafico) as h:
        politica = PoliticaMCP(herramientas_permitidas=set(h.catalogo()), max_pasos=max_pasos,
                               requieren_aprobacion=h.herramientas_de_escritura(), aprobar=aprobar)
        agente = Agente("analista", modelo, h, politica, objetivo, trazas / "agente_mcp.jsonl")
        resultado = agente.ejecutar()
        escritura = sorted(politica.requieren_aprobacion)
    (trazas / "mcp_aprobaciones.jsonl").write_text(
        "".join(json.dumps(a, ensure_ascii=False) + "\n" for a in politica.aprobaciones), encoding="utf-8")
    return {"resultado": resultado, "agente": agente, "politica": politica, "trafico": trafico,
            "escritura": escritura}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modo", choices=["interactivo", "grabado"], default="interactivo")
    ap.add_argument("--max-pasos", type=int, default=10)
    a = ap.parse_args()
    if a.modo == "grabado":
        modelo = ModeloGrabado.desde_archivo(TRAYECTORIA)
        aprobar = lambda accion, args: print(f"(modo grabado: {accion} aprobada automáticamente)") or True  # noqa: E731
    else:
        if TRAYECTORIA.exists():
            TRAYECTORIA.replace(TRAYECTORIA.with_suffix(".json.anterior"))
        TRAYECTORIA.parent.mkdir(parents=True, exist_ok=True)
        modelo = ModeloInteractivo(TRAYECTORIA, MCP.parent / "contexto_actual.txt", "analista · ")
        aprobar = aprobar_por_consola
    r = ejecutar(modelo, aprobar, max_pasos=a.max_pasos)
    agente = r["agente"]
    print("\nRESULTADO DEL AGENTE:", r["resultado"])
    print("\n=== ERRORES DE HERRAMIENTA OBSERVADOS (documente cuál corrigió el agente solo) ===")
    errores = [e for e in agente.eventos if str(e.get("observacion", "")).startswith("ERROR")]
    for e in errores:
        print(f"  paso {e['paso']}: {e['accion']}({json.dumps(e['args'], ensure_ascii=False)}) → {e['observacion'][:140]}")
    if not errores:
        print("  (ninguno: provoque uno pegando una decisión con un argumento inválido; ver instrucciones)")
    print("\n=== APROBACIONES HUMANAS ===")
    for x in r["politica"].aprobaciones:
        print(f"  paso {x['paso']}: {x['accion']} → {x['respuesta']}")
    print("\n=== MÉTRICAS ===")
    for clave, valor in generar(agente.traza_archivo).items():
        if not clave.startswith("ediciones_"):   # ese contador del Lab 10 solo cuenta editar_archivo
            print(f"  {clave}: {valor}")
    respuestas = [x["respuesta"] for x in r["politica"].aprobaciones]
    print(f"  escrituras_aprobadas_por_humano: {respuestas.count('aprobada')}")
    print(f"  escrituras_rechazadas_por_humano: {respuestas.count('rechazada')}")
    mensajes = len(r["trafico"].read_text(encoding="utf-8").splitlines())
    print(f"\nTráfico JSON-RPC: {mensajes} mensajes en {r['trafico']}")


if __name__ == "__main__":
    main()
