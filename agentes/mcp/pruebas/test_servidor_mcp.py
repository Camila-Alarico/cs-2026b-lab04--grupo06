import asyncio
import pathlib
import sys

import pytest
from mcp import Client

RAIZ_PROYECTO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ_PROYECTO / "agentes" / "mcp" / "servidor_mcp"))

import rutasit_mcp as srv  # noqa: E402


def correr(coro_fn):
    async def _run():
        async with Client(srv.mcp) as c:
            return await coro_fn(c)

    return asyncio.run(_run())


def test_catalogo_estable_y_documentado():
    tools = correr(lambda c: c.list_tools()).tools
    assert [t.name for t in tools] == [
        "buses_en_ruta",
        "paraderos_de_ruta",
        "tiempo_llegada",
        "reportar_desvio",
    ]
    for t in tools:
        assert t.description and len(t.description.strip()) > 25, f"{t.name} sin descripción útil"
        assert t.input_schema["type"] == "object"


def test_minimo_privilegio_una_sola_herramienta_de_escritura():
    tools = correr(lambda c: c.list_tools()).tools
    escritura = [t.name for t in tools if not (t.annotations and t.annotations.read_only_hint)]
    assert escritura == ["reportar_desvio"]


def test_salida_estructurada_tiempo_llegada():
    r = correr(lambda c: c.call_tool("tiempo_llegada", {"id_viaje": "V1", "codigo_paradero": "P3"}))
    assert not r.is_error
    assert r.structured_content is not None
    assert r.structured_content["id_viaje"] == "V1"
    assert r.structured_content["codigo_paradero"] == "P3"
    assert r.structured_content["estado"] == "ACTUALIZADO"
    assert isinstance(r.structured_content["minutos"], int)


def test_paradero_ya_pasado_devuelve_no_disponible():
    r = correr(lambda c: c.call_tool("tiempo_llegada", {"id_viaje": "V1", "codigo_paradero": "P1"}))
    assert not r.is_error
    assert r.structured_content is not None
    assert r.structured_content["estado"] == "NO_DISPONIBLE"


def test_error_util_paradero_invalido():
    r = correr(lambda c: c.call_tool("tiempo_llegada", {"id_viaje": "V1", "codigo_paradero": "P9"}))
    assert r.is_error
    texto = " ".join(getattr(b, "text", "") for b in r.content)
    assert "P1" in texto and "P2" in texto and "P3" in texto


def test_error_util_ruta_inexistente():
    r = correr(lambda c: c.call_tool("paraderos_de_ruta", {"codigo_ruta": "R99"}))
    assert r.is_error
    texto = " ".join(getattr(b, "text", "") for b in r.content)
    assert "R1" in texto and "R2" in texto


def test_reportar_desvio_solo_crea_sin_sobrescribir(tmp_path, monkeypatch):
    if hasattr(srv, "RAIZ"):
        monkeypatch.setattr(srv, "RAIZ", tmp_path)
    carpeta = (tmp_path if hasattr(srv, "RAIZ") else RAIZ_PROYECTO) / "reportes" / "desvios"
    antes = set(carpeta.glob("DESVIO-*.md")) if carpeta.exists() else set()

    try:
        r1 = correr(
            lambda c: c.call_tool(
                "reportar_desvio",
                {"id_viaje": "V3", "descripcion": "Bus desviado 150 m fuera de la Av. Ejército."},
            )
        )
        r2 = correr(
            lambda c: c.call_tool(
                "reportar_desvio",
                {"id_viaje": "V3", "descripcion": "Segundo reporte de desvío confirmado en campo."},
            )
        )
        assert not r1.is_error and not r2.is_error
        nuevos = sorted(set(carpeta.glob("DESVIO-*.md")) - antes)
        assert len(nuevos) == 2
        assert nuevos[0].name != nuevos[1].name
    finally:
        if not hasattr(srv, "RAIZ") and carpeta.exists():
            for f in set(carpeta.glob("DESVIO-*.md")) - antes:
                f.unlink()


def test_recurso_plantilla_adr_valido_y_rechazo_traversal():
    ok = correr(lambda c: c.read_resource("rutasit://adr/005"))
    texto = "\n".join(getattr(x, "text", "") for x in ok.contents)
    assert "ADR-005" in texto

    with pytest.raises(Exception):
        correr(lambda c: c.read_resource("rutasit://adr/../../secretos"))


def test_prompt_aviso_a_usuarios():
    res = correr(lambda c: c.get_prompt("aviso_a_usuarios", {"id_viaje": "V3", "motivo": "desvío por obras"}))
    texto = " ".join(getattr(m.content, "text", str(m.content)) for m in res.messages)
    assert "V3" in texto
    assert "280" in texto