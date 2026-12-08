"""Pruebas del esquema completo de la ficha. Correr con: pytest test_ficha.py -v"""
import sqlite3
from pathlib import Path

import pytest

NUCLEO = Path(__file__).resolve().parent.parent / "nucleo"
ESQUEMA = (NUCLEO / "schema.sql").read_text(encoding="utf-8")
SEMILLA = (NUCLEO / "semillas.sql").read_text(encoding="utf-8")
AHORA = "2026-12-09T09:00"

CONSULTA_COINCIDENCIA = """
SELECT id_reporte FROM reporte r
WHERE r.tramo_id = :tramo AND r.tipo = :tipo
  AND r.estado IN ('pendiente','confirmado','posiblemente_liberado')
  AND datetime(r.vence_en) > datetime(:ahora)
  AND r.chofer_id <> :chofer
  AND NOT EXISTS (SELECT 1 FROM confirmacion c WHERE c.reporte_id = r.id_reporte AND c.chofer_id = :chofer)
  AND (:km IS NULL OR r.km IS NULL
       OR abs(r.km - :km) <= (SELECT CAST(valor AS REAL) FROM parametro WHERE clave = 'coincidencia_km'))
ORDER BY r.creado_en
LIMIT 1
"""


def base_vacia():
    con = sqlite3.connect(":memory:")
    con.executescript(ESQUEMA)
    con.execute("UPDATE parametro SET valor = ? WHERE clave = 'ahora_demo'", (AHORA,))
    con.executescript("""
        INSERT INTO locacion (id_locacion, nombre) VALUES (1, 'Pad');
        INSERT INTO tramo (id_tramo, locacion_id, nombre, km_inicio, km_fin) VALUES (1, 1, 'T1', 0, 10);
        INSERT INTO chofer (id_chofer, nombre) VALUES (1, 'Ana'), (2, 'Beto'), (3, 'Caro'), (4, 'Dani');
        INSERT INTO chofer (id_chofer, nombre, rol) VALUES (9, 'Julieta', 'validador');
        INSERT INTO unidad (id_unidad, patente) VALUES (1, 'AA000AA');
    """)
    return con


def base_semilla():
    con = sqlite3.connect(":memory:")
    con.executescript(ESQUEMA)
    con.executescript(SEMILLA)
    return con


def reportar(con, chofer, tipo, creado, km=None, unidad=None, tramo=1):
    cur = con.execute(
        "INSERT INTO reporte (tramo_id, chofer_id, unidad_id, tipo, km, creado_en) VALUES (?,?,?,?,?,?)",
        (tramo, chofer, unidad, tipo, km, creado),
    )
    return cur.lastrowid


def confirmar(con, reporte, chofer, fecha):
    con.execute("INSERT INTO confirmacion (reporte_id, chofer_id, fecha) VALUES (?,?,?)", (reporte, chofer, fecha))


def noticia(con, id_evento, tipo, clase, fecha, validado=1):
    texto = "Texto de la nota sobre el tramo del kilómetro 5."
    con.execute(
        """INSERT INTO evento_fuente (id_evento, tramo_id, tipo, clase, fecha_fuente, url_fuente,
               texto_original, cita_textual, validado, revisado_por, revisado_en)
           VALUES (?, 1, ?, ?, ?, 'https://ejemplo.org', ?, 'tramo del kilómetro 5', ?, ?, ?)""",
        (id_evento, tipo, clase, fecha, texto, validado,
         9 if validado else None, "2026-12-08T12:00" if validado else None),
    )


def color(con, tramo=1):
    return con.execute("SELECT color FROM v_tramo_estado WHERE id_tramo = ?", (tramo,)).fetchone()[0]


def estado(con, reporte):
    return con.execute("SELECT estado FROM reporte WHERE id_reporte = ?", (reporte,)).fetchone()[0]


# ---------- L18: los 15 casos de PRE-08 ----------

def test_01_tramo_sin_datos_es_gris():
    assert color(base_vacia()) == "gris"


def test_02_sin_novedad_reciente_es_verde():
    con = base_vacia()
    reportar(con, 1, "sin_novedad", "2026-12-09T07:00")
    assert color(con) == "verde"


def test_03_sin_novedad_de_hace_14_horas_es_gris():
    con = base_vacia()
    reportar(con, 1, "sin_novedad", "2026-12-08T19:00")
    assert color(con) == "gris"


def test_04_un_solo_reporte_es_amarillo_nunca_rojo():
    con = base_vacia()
    reportar(con, 1, "corte", "2026-12-09T08:00")
    assert color(con) == "amarillo"


def test_05_confirmacion_de_otro_chofer_es_rojo():
    con = base_vacia()
    r = reportar(con, 1, "corte", "2026-12-09T08:00")
    confirmar(con, r, 2, "2026-12-09T08:30")
    assert color(con) == "rojo"


def test_06_el_mismo_chofer_no_puede_confirmar():
    con = base_vacia()
    r = reportar(con, 1, "corte", "2026-12-09T08:00")
    with pytest.raises(sqlite3.DatabaseError, match="propio reporte"):
        confirmar(con, r, 1, "2026-12-09T08:30")


def test_07_no_se_confirma_dos_veces():
    con = base_vacia()
    r = reportar(con, 1, "corte", "2026-12-09T08:00")
    confirmar(con, r, 2, "2026-12-09T08:30")
    with pytest.raises(sqlite3.DatabaseError):
        confirmar(con, r, 2, "2026-12-09T08:40")


def test_08_viento_pendiente_vence_a_las_12_horas():
    con = base_vacia()
    r = reportar(con, 1, "viento", "2026-12-08T19:00")
    assert con.execute("SELECT vence_en FROM reporte WHERE id_reporte=?", (r,)).fetchone()[0] == "2026-12-09 07:00:00"
    assert color(con) == "gris"


def test_09_una_liberacion_sobre_rojo_es_posiblemente_liberado():
    con = base_vacia()
    r = reportar(con, 1, "corte", "2026-12-09T07:00")
    confirmar(con, r, 2, "2026-12-09T07:30")
    reportar(con, 3, "sin_novedad", "2026-12-09T08:30")
    assert estado(con, r) == "posiblemente_liberado"
    assert color(con) == "amarillo"


def test_10_dos_liberaciones_distintas_cierran_el_evento():
    con = base_vacia()
    r = reportar(con, 1, "corte", "2026-12-09T07:00")
    confirmar(con, r, 2, "2026-12-09T07:30")
    reportar(con, 3, "sin_novedad", "2026-12-09T08:30")
    reportar(con, 4, "liberado", "2026-12-09T08:45")
    assert estado(con, r) == "cerrado"
    assert con.execute("SELECT motivo_cierre FROM reporte WHERE id_reporte=?", (r,)).fetchone()[0] == "liberado_por_choferes"
    assert color(con) == "verde"


def test_11_nueva_confirmacion_vuelve_a_rojo_y_vacia_liberaciones():
    con = base_vacia()
    r = reportar(con, 1, "corte", "2026-12-09T07:00")
    confirmar(con, r, 2, "2026-12-09T07:30")
    reportar(con, 3, "sin_novedad", "2026-12-09T08:30")
    confirmar(con, r, 4, "2026-12-09T08:50")
    assert estado(con, r) == "confirmado"
    assert con.execute("SELECT COUNT(*) FROM liberacion").fetchone()[0] == 0
    assert color(con) == "rojo"


def test_12_rojo_con_dato_viejo_sigue_rojo_con_antiguedad():
    con = base_vacia()
    r = reportar(con, 1, "mal_estado", "2026-12-08T18:00")
    confirmar(con, r, 2, "2026-12-08T19:00")
    fila = con.execute("SELECT color, horas_desde_ultima FROM v_tramo_estado WHERE id_tramo=1").fetchone()
    assert fila == ("rojo", 14.0)


def test_13_noticia_estructural_validada_pinta_30_dias():
    con = base_vacia()
    noticia(con, "ev-001", "mal_estado", "estructural", "2026-11-20T10:00")
    assert color(con) == "rojo"


def test_14_noticia_coyuntural_vieja_es_antecedente():
    con = base_vacia()
    noticia(con, "ev-002", "protesta", "coyuntural", "2026-11-18T08:30")
    assert color(con) == "gris"
    assert con.execute("SELECT id_evento FROM v_antecedente").fetchall() == [("ev-002",)]


def test_15_noticia_sin_validar_no_pinta():
    con = base_vacia()
    noticia(con, "ev-003", "mal_estado", "estructural", "2026-12-08T10:00", validado=0)
    assert color(con) == "gris"


# ---------- Reglas extra ----------

def test_dos_choferes_cierran_noticia_estructural():
    con = base_vacia()
    noticia(con, "ev-001", "mal_estado", "estructural", "2026-12-01T10:00")
    reportar(con, 1, "liberado", "2026-12-09T07:00")
    assert color(con) == "rojo"
    reportar(con, 2, "sin_novedad", "2026-12-09T08:00")
    assert color(con) == "verde"


def test_regla_de_coincidencia_km():
    con = base_vacia()
    r = reportar(con, 1, "corte", "2026-12-09T08:00", km=5)
    q = lambda chofer, km, tipo="corte": con.execute(
        CONSULTA_COINCIDENCIA, {"tramo": 1, "tipo": tipo, "ahora": AHORA, "chofer": chofer, "km": km}).fetchone()
    assert q(2, 6.5) == (r,)
    assert q(2, 8) is None          # a más de 2 km: evento nuevo
    assert q(2, 6, "lluvia") is None  # otro tipo: evento nuevo
    assert q(1, 5) is None          # el mismo chofer no suma
    assert q(2, None) == (r,)       # sin km: coincide


def test_dano_unidad_exige_unidad():
    con = base_vacia()
    with pytest.raises(sqlite3.DatabaseError):
        reportar(con, 1, "dano_unidad", "2026-12-09T08:00")


def test_cita_tiene_que_estar_en_el_texto():
    con = base_vacia()
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("""INSERT INTO evento_fuente (id_evento, tramo_id, tipo, clase, fecha_fuente, url_fuente,
                       texto_original, cita_textual) VALUES ('ev-9', 1, 'corte', 'coyuntural',
                       '2026-12-09T08:00', 'https://x', 'texto real', 'frase inventada')""")


def test_componente_y_origen_van_juntos():
    con = base_vacia()
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("""INSERT INTO registro_unidad (unidad_id, origen, componente, fecha)
                       VALUES (1, 'taller', 'frenos', '2026-12-01')""")


# ---------- Datos de demo ----------

def test_semilla_colores():
    con = base_semilla()
    colores = dict(con.execute("SELECT id_tramo, color FROM v_tramo_estado").fetchall())
    assert colores == {1: "rojo", 2: "verde", 3: "amarillo", 4: "gris", 5: "gris"}


def test_semilla_rutas_y_corte_cambia_la_recomendacion():
    con = base_semilla()
    rec = dict(con.execute("SELECT locacion_id, id_ruta FROM v_ruta_recomendada").fetchall())
    assert rec == {1: 1, 2: 3}
    r = reportar(con, 1, "corte", "2026-12-09T08:40", tramo=1)
    confirmar(con, r, 3, "2026-12-09T08:50")
    fila = con.execute("SELECT id_ruta, tiempo_total_min, extra_min, supera_extra_aceptable "
                       "FROM v_ruta_recomendada WHERE locacion_id = 1").fetchone()
    assert fila == (2, 130, 35, 0)


def test_semilla_puntaje_de_las_4_unidades():
    con = base_semilla()
    filas = {p: (pts, banda) for p, pts, banda in
             con.execute("SELECT patente, puntaje, banda FROM v_unidad_puntaje").fetchall()}
    assert filas == {
        "AB123CD": (80, "Revisar antes del próximo viaje"),
        "AC456EF": (40, "No puede salir"),
        "AD789GH": (35, "Revisar en el próximo servicio"),
        "AE012IJ": (0, "Sin acción"),
    }
    motivo = con.execute("SELECT motivos FROM v_unidad_puntaje WHERE patente='AB123CD'").fetchone()[0]
    assert "frenos: 3 registros en 180 días" in motivo
    assert con.execute("SELECT COUNT(*) FROM v_registro_sin_clasificar").fetchone()[0] == 1


def test_comparacion_de_versiones():
    con = base_semilla()

    def foto(version):
        con.execute("INSERT INTO estado_version (version, generado) VALUES (?, ?)", (version, AHORA))
        con.execute("INSERT INTO estado_version_tramo SELECT ?, id_tramo, color FROM v_tramo_estado", (version,))
        con.execute("INSERT INTO estado_version_evento SELECT ?, ref, tramo_id, nivel FROM v_evento_activo", (version,))

    foto(1)
    r = reportar(con, 1, "corte", "2026-12-09T08:40", tramo=2)
    confirmar(con, r, 3, "2026-12-09T08:50")
    foto(2)
    cambios = con.execute("""SELECT b.tramo_id, a.color, b.color FROM estado_version_tramo a
                             JOIN estado_version_tramo b ON a.tramo_id = b.tramo_id
                             WHERE a.version = 1 AND b.version = 2 AND a.color <> b.color""").fetchall()
    nuevos = con.execute("""SELECT ref FROM estado_version_evento WHERE version = 2
                            EXCEPT SELECT ref FROM estado_version_evento WHERE version = 1""").fetchall()
    assert cambios == [(2, "verde", "rojo")]
    assert nuevos == [(f"rep-{r}",)]


def test_cola_local_exige_json():
    con = base_vacia()
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("INSERT INTO cola_local (operacion, payload, creado_en) VALUES ('reporte', 'no es json', ?)", (AHORA,))
