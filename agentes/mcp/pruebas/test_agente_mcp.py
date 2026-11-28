"""E4: adaptador MCP, política con aprobación humana, espía de stdio y agente del Lab 10 vía MCP (sin LLM ni red)."""
import json
import pathlib
import shutil
import sys

import pytest

MCP = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MCP / "agente"))
import ejecutar_agente_mcp as run  # noqa: E402  (también añade agentes/ a sys.path para el paquete `agente`)
from agente.modelo import ModeloGrabado  # noqa: E402
from herramientas_mcp import HerramientasMCP  # noqa: E402

CONSULTA = [
    {"pensamiento": "Busco buses de R1", "accion": "buses_en_ruta", "args": {"ruta": "R1"}},
    {"pensamiento": "Pido el ETA con el nombre", "accion": "tiempo_llegada",
     "args": {"id_viaje": "V3", "codigo_paradero": "Puente Grau"}},               # error útil
    {"pensamiento": "Veo los códigos", "accion": "paraderos_de_ruta", "args": {"codigo_ruta": "R1"}},
    {"pensamiento": "Puente Grau es P3", "accion": "tiempo_llegada", "args": {"id_viaje": "V3", "codigo_paradero": "P3"}},
    {"pensamiento": "Registro el desvío", "accion": "reportar_desvio",
     "args": {"id_viaje": "V3", "descripcion": "V3 desviado de R1 y sin ETA a Puente Grau."}},
    {"pensamiento": "Listo", "final": "V3 desviado; reporte registrado."},
]


@pytest.fixture
def repo(tmp_path):
    """Copia mínima del repositorio: así el servidor escribe sus reportes en tmp_path y no en el repo real."""
    raiz = MCP.parents[1]
    shutil.copytree(raiz / "src", tmp_path / "src", ignore=shutil.ignore_patterns("__pycache__"))
    for rel in ("servidor_mcp/rutasit_mcp.py", "cliente/espia.py"):
        destino = tmp_path / "agentes" / "mcp" / rel
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(MCP / rel, destino)
    return tmp_path


def _rutas(repo):
    base = repo / "agentes" / "mcp"
    return base / "servidor_mcp" / "rutasit_mcp.py", base / "cliente" / "espia.py"


def _ejecutar(repo, decisiones, aprobar):
    servidor, espia = _rutas(repo)
    return run.ejecutar(ModeloGrabado(decisiones), aprobar, trazas=repo / "trazas", servidor=servidor, espia=espia)


# ---------------------------------------------- adaptador ----------------------------------------------
def test_adaptador_ofrece_la_interfaz_del_lab10(repo):
    servidor, _ = _rutas(repo)
    with HerramientasMCP(servidor) as h:
        cat = h.catalogo()
        assert list(cat) == ["buses_en_ruta", "paraderos_de_ruta", "tiempo_llegada", "reportar_desvio", "leer_recurso"]
        assert cat["tiempo_llegada"].startswith("tiempo_llegada(id_viaje: str, codigo_paradero: str): ")
        assert 'ruta: str = ""' in cat["buses_en_ruta"]               # parámetro opcional con su valor por defecto
        assert h.herramientas_de_escritura() == {"reportar_desvio"}   # derivado de read_only_hint
        assert "rutasit://adr/{numero}" in cat["leer_recurso"]
        assert "total" in h.buses_en_ruta()                           # una función por herramienta
        assert "Desvío" in h.leer_recurso("rutasit://reglas")


def test_adaptador_devuelve_los_errores_como_observacion_y_rechaza_argumentos_desconocidos(repo):
    servidor, _ = _rutas(repo)
    with HerramientasMCP(servidor) as h:
        e = h.tiempo_llegada(id_viaje="V3", codigo_paradero="Puente Grau")
        assert e.startswith("ERROR: El paradero 'Puente Grau'") and "P1, P2, P3" in e
        assert h.buses_en_ruta(ruta_x="R1") == "ERROR: argumentos no reconocidos ['ruta_x']. Argumentos válidos: ['ruta']"
        assert "Field required" in h.tiempo_llegada(id_viaje="V1")      # falta un argumento
        assert "pydantic.dev" not in h.tiempo_llegada(id_viaje="V1")    # sin URLs que gasten contexto


# ------------------------------------------------ política ------------------------------------------------
def test_politica_exige_aprobacion_para_la_escritura_y_falla_cerrada():
    consultas = []
    aprobar = lambda accion, args: consultas.append(accion) or True  # noqa: E731
    p = run.PoliticaMCP(herramientas_permitidas={"buses_en_ruta", "reportar_desvio"},
                        requieren_aprobacion={"reportar_desvio"}, aprobar=aprobar)
    assert p.evaluar("buses_en_ruta", {}, 1).permitido and consultas == []        # la lectura no molesta al humano
    assert p.evaluar("reportar_desvio", {"id_viaje": "V1"}, 2).permitido and consultas == ["reportar_desvio"]
    assert not p.evaluar("borrar_todo", {}, 3).permitido                           # lo demás lo decide la política base
    sin_aprobador = run.PoliticaMCP(herramientas_permitidas={"reportar_desvio"}, requieren_aprobacion={"reportar_desvio"})
    assert not sin_aprobador.evaluar("reportar_desvio", {}, 1).permitido           # sin aprobador: se deniega
    rechaza = run.PoliticaMCP(herramientas_permitidas={"reportar_desvio"}, requieren_aprobacion={"reportar_desvio"},
                              aprobar=lambda *_: False)
    assert "El humano rechazó reportar_desvio" in rechaza.evaluar("reportar_desvio", {}, 1).motivo
    assert [x["respuesta"] for x in rechaza.aprobaciones] == ["rechazada"]


def test_aprobacion_por_consola_solo_acepta_s_o_n():
    respuestas = iter(["si", "", "S", ])
    salida = []
    assert run.aprobar_por_consola("reportar_desvio", {"id_viaje": "V1"}, lambda _: next(respuestas), salida.append)
    assert salida.count("Responda solo 's' o 'n'.") == 2 and "reportar_desvio" in salida[0] and "V1" in salida[0]


# ---------------------------------------- agente de punta a punta ----------------------------------------
def test_el_agente_resuelve_la_consulta_via_mcp_y_corrige_su_error(repo):
    r = _ejecutar(repo, CONSULTA, lambda accion, args: True)
    eventos = [e for e in r["agente"].eventos if e["tipo"] == "accion"]
    assert r["resultado"].startswith("V3 desviado") and r["agente"].estado.value == "FINALIZADO"
    assert eventos[1]["observacion"].startswith("ERROR: El paradero 'Puente Grau'")      # el error útil...
    assert eventos[3]["accion"] == "tiempo_llegada" and not eventos[3]["observacion"].startswith("ERROR")  # ...y la corrección
    assert (repo / "reportes" / "desvios" / "DESVIO-01.md").exists()
    assert [a["respuesta"] for a in r["politica"].aprobaciones] == ["aprobada"]
    assert len({e["accion"] for e in eventos}) >= 2 and r["escritura"] == ["reportar_desvio"]


def test_un_rechazo_humano_no_llega_al_servidor(repo):
    r = _ejecutar(repo, [CONSULTA[4], {"pensamiento": "me detengo", "final": "El humano no aprobó"}],
                  lambda accion, args: False)
    assert [e["estado"] for e in r["agente"].eventos if e["tipo"] == "accion"] == ["BLOQUEADO"]
    assert not (repo / "reportes").exists()                                   # no se creó ningún archivo
    llamadas = [m["mensaje"]["params"]["name"] for m in map(json.loads, r["trafico"].read_text(encoding="utf-8").splitlines())
                if m["direccion"].startswith("cliente") and m["mensaje"].get("method") == "tools/call"]
    assert "reportar_desvio" not in llamadas                                  # y el espía lo confirma


# ------------------------------------------------- espía -------------------------------------------------
def test_el_espia_registra_ambos_sentidos_con_pares_peticion_respuesta(repo):
    r = _ejecutar(repo, CONSULTA, lambda accion, args: True)
    msgs = [json.loads(x) for x in r["trafico"].read_text(encoding="utf-8").splitlines()]
    assert {m["direccion"] for m in msgs} == {"cliente->servidor", "servidor->cliente"}
    assert all(m["mensaje"].get("jsonrpc") == "2.0" and m["bytes"] > 0 for m in msgs)
    peticiones = {m["mensaje"]["id"] for m in msgs if m["direccion"].startswith("cliente") and "id" in m["mensaje"]}
    respuestas = {m["mensaje"]["id"] for m in msgs if m["direccion"].startswith("servidor") and "id" in m["mensaje"]}
    assert peticiones and peticiones <= respuestas                             # cada petición tuvo su respuesta
    metodos = [m["mensaje"].get("method") for m in msgs if m["direccion"].startswith("cliente")]
    assert metodos.count("tools/call") == 5 and "tools/list" in metodos
