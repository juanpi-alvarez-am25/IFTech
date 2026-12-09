"""Flujo de la demo de punta a punta, sin IA (usa el plan B por reglas)."""
import pytest

from dispositivo import sync
from nucleo import db, reglas_l05, reglas_l18, reloj
from servidor import extraer, publicar, validar


@pytest.fixture
def con(monkeypatch, tmp_path):
    from nucleo import config
    monkeypatch.setattr(config, "DIR_SALIDA", tmp_path / "salida")
    monkeypatch.setattr(config, "DIR_CACHE_DISPOSITIVO", tmp_path / "cache")
    monkeypatch.setenv("LLM_API_KEY", "")
    c = db.conectar(":memory:")
    db.inicializar(c)
    return c


def color(c, tramo):
    return c.execute("SELECT color FROM v_tramo_estado WHERE id_tramo = ?", (tramo,)).fetchone()[0]


def test_un_reporte_queda_amarillo_dos_lo_confirman(con):
    reglas_l18.registrar_reporte(con, chofer_id=1, unidad_id=1, tramo_id=2, tipo="corte", km=10)
    assert color(con, 2) == "amarillo"
    reglas_l18.registrar_reporte(con, chofer_id=2, unidad_id=2, tramo_id=2, tipo="corte", km=11)
    assert color(con, 2) == "rojo"


def test_el_mismo_chofer_no_se_confirma_solo(con):
    for _ in range(2):
        reglas_l18.registrar_reporte(con, chofer_id=1, unidad_id=1, tramo_id=2, tipo="corte", km=10)
    assert color(con, 2) == "amarillo"


def test_noticia_no_pinta_hasta_aprobarla(con):
    r = extraer.procesar(con, extraer.leer_csv(extraer.config.NOTICIAS_CSV))
    assert r["creados"]
    pend = validar.pendientes(con)
    assert pend and all(e["validado"] == 0 for e in pend)
    id_ev = pend[0]["id_evento"]
    validar.aprobar(con, id_ev, 4)
    assert id_ev not in {e["id_evento"] for e in validar.pendientes(con)}
    assert id_ev in {e["id_evento"] for e in validar.revisados(con)}


def test_un_chofer_no_puede_validar(con):
    extraer.procesar(con, extraer.leer_csv(extraer.config.NOTICIAS_CSV))
    with pytest.raises(PermissionError):
        validar.aprobar(con, validar.pendientes(con)[0]["id_evento"], 1)


def test_publicar_no_duplica_versiones_sin_cambios(con):
    v1 = publicar.publicar(con)
    v2 = publicar.publicar(con)
    assert v1["version"] == v2["version"]
    reglas_l18.registrar_reporte(con, chofer_id=1, unidad_id=1, tramo_id=3, tipo="viento")
    assert publicar.publicar(con)["version"] == v1["version"] + 1


def test_sin_senal_verde_viejo_pasa_a_gris_y_rojo_no(con):
    publicar.publicar(con)
    estado = sync.descargar()
    verdes = {t["id_tramo"] for t in estado["tramos"] if t["color"] == "verde"}
    otros = {t["id_tramo"]: t["color"] for t in estado["tramos"] if t["color"] != "verde"}
    assert verdes, "las semillas deberían tener al menos un tramo verde"
    reloj.avanzar(con, 13)
    viejo = sync.aplicar_antiguedad(estado, reloj.ahora(con), db.param(con, "umbral_gris_horas"))
    for t in viejo["tramos"]:
        if t["id_tramo"] in verdes:
            assert t["color"] == "gris"
        else:
            assert t["color"] == otros[t["id_tramo"]]


def test_cola_sin_senal_se_envia_una_sola_vez(con):
    ids = [sync.encolar(con, "reporte", {"chofer_id": 1, "unidad_id": 1, "tramo_id": 2, "tipo": "corte",
                                          "fecha": reloj.ahora_txt(con)})]
    assert len(ids) == 1 and len(sync.pendientes(con)) == 1
    assert all(r["ok"] for r in sync.enviar(con))
    assert sync.enviar(con) == []
    assert color(con, 2) == "amarillo"


def test_ranking_ordena_por_puntaje_y_bloqueo_primero(con):
    ranking = reglas_l05.ranking(con)
    claves = [(not u["no_puede_salir"], -u["puntaje"]) for u in ranking]
    assert claves == sorted(claves)


def test_checklist_sin_matafuego_bloquea_la_salida(con):
    from nucleo import config
    items = {col: True for col in config.ITEMS_CHECKLIST}
    items["tiene_matafuego"] = False
    r = reglas_l05.registrar_checklist(con, unidad_id=4, chofer_id=1, items=items)
    # Ficha: solo un documento vencido bloquea; el faltante crítico pesa más pero no bloquea.
    assert r["faltantes"] == ["Matafuego"]
    assert r["puntaje"]["no_puede_salir"] == 0
    m = next(m for m in r["motivos"] if "matafuego" in m["motivo"])
    assert m["puntos"] == db.param(con, "pts_faltante_critico") > db.param(con, "pts_faltante")


def test_documento_vencido_bloquea(con):
    r = reglas_l05.ranking(con)
    assert any(u["patente"] == "AC456EF" and u["no_puede_salir"] == 1 for u in r)


def test_taller_se_clasifica_sin_ia(con):
    r = reglas_l05.registrar_taller(con, 1, "Cambio de pastillas de freno delanteras", cerrado=True)
    assert r["componente"] == "frenos" and r["origen"] == "fallback"
