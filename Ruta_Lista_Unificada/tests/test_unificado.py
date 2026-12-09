"""Lo que suma la versión unificada: usuarios y permisos, administración de logística,
calculadora pura de estado, cola sin señal sin duplicados y checklist que bloquea la salida."""
import json
import sqlite3

import pytest

from dispositivo import sync
from nucleo import auth, db, estado_tramo, fotos, gestion, reglas_l05, reglas_l18, reloj
from servidor import publicar


@pytest.fixture
def con(monkeypatch, tmp_path):
    from nucleo import config
    monkeypatch.setattr(config, "DIR_SALIDA", tmp_path / "salida")
    monkeypatch.setattr(config, "DIR_CACHE_DISPOSITIVO", tmp_path / "cache")
    monkeypatch.setattr(config, "DIR_FOTOS", tmp_path / "fotos")
    monkeypatch.setattr(auth, "ITERACIONES", 100_000)
    monkeypatch.setenv("LLM_API_KEY", "")
    c = db.conectar(":memory:")
    db.inicializar(c)
    return c


def uid(con, nombre):
    return con.execute("SELECT id_usuario FROM usuario WHERE usuario = ?", (nombre,)).fetchone()[0]


def color(c, tramo):
    return c.execute("SELECT color FROM v_tramo_estado WHERE id_tramo = ?", (tramo,)).fetchone()[0]


# ---------------- Usuarios y contraseñas ----------------

def test_ingresa_con_la_clave_correcta_y_devuelve_el_rol(con):
    assert auth.autenticar(con, "logistica", "Logistica2026")["rol"] == "logistica"
    assert auth.autenticar(con, " Chofer1 ", "Chofer2026a")["rol"] == "chofer"


def test_clave_incorrecta_y_usuario_inexistente_dan_el_mismo_mensaje(con):
    with pytest.raises(auth.ErrorAcceso) as mala:
        auth.autenticar(con, "chofer1", "otra-clave-1")
    with pytest.raises(auth.ErrorAcceso) as nadie:
        auth.autenticar(con, "no-existe", "otra-clave-1")
    assert str(mala.value) == str(nadie.value) == auth.MENSAJE_GENERICO


def test_la_clave_no_se_guarda_en_texto_y_cada_usuario_tiene_su_sal(con):
    filas = con.execute("SELECT clave_hash, clave_sal FROM usuario").fetchall()
    volcado = json.dumps([dict(f) for f in con.execute("SELECT * FROM usuario")])
    assert "Logistica2026" not in volcado and "Chofer2026a" not in volcado
    assert len({f["clave_sal"] for f in filas}) == len(filas)


def test_cinco_intentos_fallidos_bloquean_aunque_despues_la_clave_sea_buena(con):
    for _ in range(auth.MAX_INTENTOS):
        with pytest.raises(auth.ErrorAcceso):
            auth.autenticar(con, "chofer1", "equivocada1")
    with pytest.raises(auth.ErrorAcceso, match="Demasiados intentos"):
        auth.autenticar(con, "chofer1", "Chofer2026a")


@pytest.mark.parametrize("clave", ["corta1", "sololetrasss", "12345678", ""])
def test_rechaza_claves_debiles(con, clave):
    with pytest.raises(ValueError):
        gestion.crear_chofer(con, uid(con, "logistica"), "Dario", usuario="dario", clave=clave)
    assert con.execute("SELECT COUNT(*) FROM chofer WHERE nombre = 'Dario'").fetchone()[0] == 0


def test_sesion_se_recupera_con_el_token_y_muere_al_cerrarla(con):
    token = auth.abrir_sesion(con, uid(con, "chofer1"))
    assert auth.usuario_de_sesion(con, token)["usuario"] == "chofer1"
    assert token not in json.dumps([dict(f) for f in con.execute("SELECT * FROM sesion")])
    auth.cerrar_sesion(con, token)
    assert auth.usuario_de_sesion(con, token) is None
    assert auth.usuario_de_sesion(con, "inventado") is None


def test_cambiar_clave_exige_la_actual(con):
    u = uid(con, "chofer1")
    with pytest.raises(ValueError):
        auth.cambiar_clave(con, u, "no-es-la-actual1", "NuevaClave77")
    auth.cambiar_clave(con, u, "Chofer2026a", "NuevaClave77")
    assert auth.autenticar(con, "chofer1", "NuevaClave77")
    with pytest.raises(auth.ErrorAcceso):
        auth.autenticar(con, "chofer1", "Chofer2026a")


# ---------------- Logística crea choferes y usuarios ----------------

def test_logistica_crea_chofer_con_usuario_y_debe_cambiar_la_clave(con):
    r = gestion.crear_chofer(con, uid(con, "logistica"), "Dario Paz", "L-030", "2028-01-10", usuario="dpaz", clave="Inicial123")
    u = auth.autenticar(con, "dpaz", "Inicial123")
    assert u["rol"] == "chofer" and u["chofer_id"] == r["id_chofer"] and u["debe_cambiar_clave"] == 1
    auth.cambiar_clave(con, u["id_usuario"], "Inicial123", "Propia4567")
    assert auth.obtener(con, u["id_usuario"])["debe_cambiar_clave"] == 0


def test_un_chofer_no_puede_administrar(con):
    chofer = uid(con, "chofer1")
    for intento in (
        lambda: gestion.crear_chofer(con, chofer, "Intruso", usuario="intruso", clave="Clave1234"),
        lambda: gestion.crear_unidad(con, chofer, "AF345KL"),
        lambda: gestion.crear_tramo(con, chofer, "Tramo trucho", 1, "ripio", (-38.3, -68.8), (-38.2, -68.9)),
        lambda: gestion.activar_chofer(con, chofer, 2, False),
        lambda: auth.restablecer_clave(con, chofer, uid(con, "logistica"), "Robada1234"),
    ):
        with pytest.raises(PermissionError):
            intento()
    assert con.execute("SELECT COUNT(*) FROM chofer WHERE nombre = 'Intruso'").fetchone()[0] == 0
    assert auth.autenticar(con, "logistica", "Logistica2026")


def test_usuario_repetido_no_deja_un_chofer_a_medias(con):
    with pytest.raises(ValueError):
        gestion.crear_chofer(con, uid(con, "logistica"), "Otro", usuario="chofer1", clave="Clave1234")
    assert con.execute("SELECT COUNT(*) FROM chofer WHERE nombre = 'Otro'").fetchone()[0] == 0


def test_baja_de_chofer_corta_el_acceso_y_la_sesion_pero_conserva_historial(con):
    token = auth.abrir_sesion(con, uid(con, "chofer2"))
    reportes = con.execute("SELECT COUNT(*) FROM reporte WHERE chofer_id = 2").fetchone()[0]
    gestion.activar_chofer(con, uid(con, "logistica"), 2, False)
    assert auth.usuario_de_sesion(con, token) is None
    with pytest.raises(auth.ErrorAcceso, match="dado de baja"):
        auth.autenticar(con, "chofer2", "Chofer2026b")
    with pytest.raises(ValueError):
        reglas_l18.registrar_reporte(con, chofer_id=2, tramo_id=2, tipo="corte")
    assert con.execute("SELECT COUNT(*) FROM reporte WHERE chofer_id = 2").fetchone()[0] == reportes


def test_restablecer_clave_cierra_sesiones_y_obliga_a_cambiarla(con):
    chofer = uid(con, "chofer1")
    token = auth.abrir_sesion(con, chofer)
    auth.restablecer_clave(con, uid(con, "logistica"), chofer, "Temporal123")
    assert auth.usuario_de_sesion(con, token) is None
    assert auth.autenticar(con, "chofer1", "Temporal123")["debe_cambiar_clave"] == 1


# ---------------- Unidades y tramos ----------------

def test_alta_de_unidad_normaliza_patente_y_entra_al_ranking(con):
    logistica = uid(con, "logistica")
    nueva = gestion.crear_unidad(con, logistica, "af 345-kl", "Ford Cargo", 12000, 10000, {"rto": "2027-08-01"})
    fila = next(u for u in reglas_l05.ranking(con) if u["id_unidad"] == nueva)
    assert fila["patente"] == "AF345KL" and not fila["no_puede_salir"]
    with pytest.raises(ValueError, match="ya está cargada"):
        gestion.crear_unidad(con, logistica, "AF345KL")


@pytest.mark.parametrize("patente", ["", "123", "ABCD123", "A1B2C3D"])
def test_rechaza_patentes_invalidas(con, patente):
    with pytest.raises(ValueError, match="patente"):
        gestion.crear_unidad(con, uid(con, "logistica"), patente)


def test_unidad_dada_de_baja_sale_del_ranking(con):
    gestion.activar_unidad(con, uid(con, "logistica"), 4, False)
    assert 4 not in [u["id_unidad"] for u in reglas_l05.ranking(con)]


def test_tramo_nuevo_tiene_trazo_aparece_publicado_en_gris_y_se_puede_reportar(con):
    r = gestion.crear_tramo(con, uid(con, "logistica"), "RP7 km 25-30", 1, "ripio", (-38.27, -68.86), (-38.22, -68.91),
                            ruta_vial="RP7", km_inicio=25, km_fin=30, ruta_id=1)
    publicar.publicar(con)
    tramo = next(t for t in sync.descargar()["tramos"] if t["id_tramo"] == r["id_tramo"])
    assert tramo["color"] == "gris"
    assert tramo["geometria"]["coordinates"] == [[-68.86, -38.27], [-68.91, -38.22]]
    assert con.execute("SELECT orden FROM ruta_tramo WHERE ruta_id = 1 AND tramo_id = ?", (r["id_tramo"],)).fetchone()[0] == 3
    reglas_l18.registrar_reporte(con, chofer_id=1, tramo_id=r["id_tramo"], tipo="lluvia")
    assert color(con, r["id_tramo"]) == "amarillo"


def test_tramo_invalido_no_deja_nada_a_medias(con):
    logistica = uid(con, "logistica")
    antes = con.execute("SELECT COUNT(*) FROM tramo").fetchone()[0], con.execute("SELECT COUNT(*) FROM ruta").fetchone()[0]
    with pytest.raises(ValueError):
        gestion.crear_tramo(con, logistica, "Mismo punto", 1, "ripio", (-38.3, -68.8), (-38.3, -68.8))
    with pytest.raises(ValueError):
        gestion.crear_tramo(con, logistica, "Fuera de rango", 1, "ripio", (-98.3, -68.8), (-38.2, -68.9))
    with pytest.raises(ValueError):
        gestion.crear_tramo(con, logistica, "Ruta sin tiempo", 1, "ripio", (-38.3, -68.8), (-38.2, -68.9),
                            nueva_ruta={"nombre": "Por el norte", "tiempo_base_min": 0})
    assert antes == (con.execute("SELECT COUNT(*) FROM tramo").fetchone()[0], con.execute("SELECT COUNT(*) FROM ruta").fetchone()[0])


# ---------------- Calculadora pura de estado ----------------

@pytest.mark.parametrize("niveles, horas, esperado", [
    (["amarillo", "rojo"], 1, "rojo"), (["amarillo"], 100, "amarillo"),
    ([], 12, "verde"), ([], 12.1, "gris"), ([], None, "gris"),
])
def test_precedencia_rojo_amarillo_gris_verde(niveles, horas, esperado):
    ultima = None if horas is None else "2026-12-09T09:00"
    ahora = reloj.a_fecha("2026-12-09T09:00") if horas is None else reloj.a_fecha("2026-12-09T09:00") + __import__("datetime").timedelta(hours=horas)
    assert estado_tramo.calcular_color(niveles, ultima, ahora, 12) == esperado


def test_la_calculadora_pura_da_lo_mismo_que_el_servidor(con):
    """Mismo resultado con la base del servidor y con la copia del dispositivo, en varios momentos."""
    reglas_l18.registrar_reporte(con, chofer_id=1, tramo_id=4, tipo="corte", km=8)
    reglas_l18.registrar_reporte(con, chofer_id=2, tramo_id=4, tipo="corte", km=9)
    for horas in (0, 5, 8, 20):
        reloj.avanzar(con, horas)
        publicar.publicar(con)
        local = sync.aplicar_antiguedad(sync.descargar(), reloj.ahora(con), db.param(con, "umbral_gris_horas"))
        assert {t["id_tramo"]: t["color"] for t in local["tramos"]} == \
               {f["id_tramo"]: f["color"] for f in con.execute("SELECT id_tramo, color FROM v_tramo_estado")}


# ---------------- Sin señal ----------------

def test_reporte_propio_en_cola_pinta_amarillo_solo_en_ese_dispositivo(con):
    publicar.publicar(con)
    ana, beto = uid(con, "chofer1"), uid(con, "chofer2")
    copia_ana, copia_beto = sync.descargar(ana), sync.descargar(beto)
    sync.encolar(con, "reporte", {"chofer_id": 1, "tramo_id": 2, "tipo": "lluvia", "fecha": reloj.ahora_txt(con)}, ana)
    ahora, umbral = reloj.ahora(con), db.param(con, "umbral_gris_horas")
    ve = lambda copia, quien: {t["id_tramo"]: t["color"] for t in
                               sync.aplicar_antiguedad(copia, ahora, umbral, sync.pendientes(con, quien))["tramos"]}
    assert ve(copia_ana, ana)[2] == "amarillo"
    assert ve(copia_beto, beto)[2] == "verde"
    assert color(con, 2) == "verde"          # el servidor todavía no se enteró


def test_copia_vieja_sin_senal_verde_pasa_a_gris_y_rojo_se_mantiene(con):
    reglas_l18.registrar_reporte(con, chofer_id=1, tramo_id=4, tipo="corte", km=8)
    reglas_l18.registrar_reporte(con, chofer_id=2, tramo_id=4, tipo="corte", km=9)
    publicar.publicar(con)
    copia = sync.descargar(1)
    viejo = sync.aplicar_antiguedad(copia, reloj.ahora(con) + __import__("datetime").timedelta(hours=30), 12)
    colores = {t["id_tramo"]: t["color"] for t in viejo["tramos"]}
    assert colores[2] == "gris" and colores[4] == "rojo" and colores[3] == "amarillo"


def test_reenviar_la_misma_carga_no_duplica(con):
    ana = uid(con, "chofer1")
    sync.encolar(con, "reporte", {"chofer_id": 1, "tramo_id": 2, "tipo": "corte", "fecha": reloj.ahora_txt(con)}, ana)
    item = sync.pendientes(con, ana)[0]
    assert [r["ok"] for r in sync.enviar(con, ana)] == [True]
    # El servidor la recibió pero el dispositivo no se enteró (se cortó la señal): vuelve a enviarla.
    con.execute("UPDATE cola_local SET enviado_en = NULL WHERE id_cola = ?", (item["id_cola"],))
    assert [r["ok"] for r in sync.enviar(con, ana)] == [True]
    assert con.execute("SELECT COUNT(*) FROM reporte WHERE tramo_id = 2 AND tipo = 'corte'").fetchone()[0] == 1
    assert con.execute("SELECT COUNT(*) FROM operacion_sync").fetchone()[0] == 1


def test_la_cola_se_envia_en_orden_con_la_hora_original_y_no_mezcla_usuarios(con):
    ana, beto = uid(con, "chofer1"), uid(con, "chofer2")
    sync.encolar(con, "reporte", {"chofer_id": 1, "tramo_id": 5, "tipo": "corte", "km": 3, "fecha": "2026-12-09T09:10"}, ana)
    sync.encolar(con, "reporte", {"chofer_id": 2, "tramo_id": 5, "tipo": "corte", "km": 3, "fecha": "2026-12-09T09:20"}, beto)
    reloj.avanzar(con, 2)
    assert len(sync.enviar(con, ana)) == 1 and len(sync.pendientes(con, beto)) == 1
    assert color(con, 5) == "amarillo"
    sync.enviar(con, beto)
    assert color(con, 5) == "rojo"
    assert con.execute("SELECT creado_en FROM reporte WHERE tramo_id = 5 AND tipo = 'corte'").fetchone()[0] == "2026-12-09T09:10"


def test_carga_rechazada_no_deja_recibo_ni_datos_y_no_frena_a_las_demas(con):
    ana = uid(con, "chofer1")
    sync.encolar(con, "reporte", {"chofer_id": 1, "tramo_id": 999, "tipo": "corte", "fecha": reloj.ahora_txt(con)}, ana)
    sync.encolar(con, "reporte", {"chofer_id": 1, "tramo_id": 2, "tipo": "lluvia", "fecha": reloj.ahora_txt(con)}, ana)
    assert [r["ok"] for r in sync.enviar(con, ana)] == [False, True]
    assert con.execute("SELECT COUNT(*) FROM operacion_sync").fetchone()[0] == 1
    assert con.execute("SELECT COUNT(*) FROM reporte WHERE tramo_id = 999").fetchone()[0] == 0
    pendiente = sync.pendientes(con, ana)
    assert len(pendiente) == 1 and pendiente[0]["error"]
    assert sync.enviar(con, ana, reintentar_errores=False) == []


def test_si_falla_el_recibo_se_revierte_el_reporte(con):
    ana = uid(con, "chofer1")
    sync.encolar(con, "reporte", {"chofer_id": 1, "tramo_id": 2, "tipo": "corte", "fecha": reloj.ahora_txt(con)}, ana)
    con.execute("CREATE TRIGGER rompe_recibo BEFORE INSERT ON operacion_sync BEGIN SELECT RAISE(ABORT, 'sin disco'); END")
    assert [r["ok"] for r in sync.enviar(con, ana)] == [False]
    assert con.execute("SELECT COUNT(*) FROM reporte WHERE tramo_id = 2 AND tipo = 'corte'").fetchone()[0] == 0
    con.execute("DROP TRIGGER rompe_recibo")
    assert [r["ok"] for r in sync.enviar(con, ana)] == [True]
    assert con.execute("SELECT COUNT(*) FROM reporte WHERE tramo_id = 2 AND tipo = 'corte'").fetchone()[0] == 1


# ---------------- Checklist y documentos ----------------

@pytest.mark.parametrize("item", ["frenos_ok", "luces_ok", "neumaticos_ok"])
def test_falla_mecanica_critica_en_el_checklist_impide_salir(con, item):
    todo_bien = {k: True for k in reglas_l05.config.ITEMS_CHECKLIST}
    r = reglas_l05.registrar_checklist(con, 4, 1, {**todo_bien, item: False})
    assert r["puntaje"]["no_puede_salir"] == 1
    assert reglas_l05.registrar_checklist(con, 4, 1, todo_bien, fecha="2026-12-09T10:00")["puntaje"]["no_puede_salir"] == 0


def test_faltante_comun_suma_puntos_pero_no_bloquea(con):
    todo_bien = {k: True for k in reglas_l05.config.ITEMS_CHECKLIST}
    r = reglas_l05.registrar_checklist(con, 4, 1, {**todo_bien, "tiene_gato": False, "fluidos_ok": False})
    assert r["puntaje"]["no_puede_salir"] == 0 and r["puntaje"]["puntaje"] == 40


def test_renovar_seguro_reemplaza_solo_ese_documento(con):
    reglas_l05.registrar_documento(con, 2, "seguro", "2028-04-01")
    docs = {d["tipo"]: d["vence"] for d in reglas_l05.ficha(con, 2)["documentos"]}
    assert docs == {"seguro": "2028-04-01", "rto": "2026-12-01"}
    with pytest.raises(ValueError):
        reglas_l05.registrar_documento(con, 2, "seguro", "2026-01-01")


# ---------------- Fotos ----------------

def test_foto_valida_se_guarda_y_las_invalidas_se_rechazan(con):
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 100
    relativa = fotos.guardar(png)
    assert fotos.ruta(relativa).read_bytes() == png
    with pytest.raises(ValueError, match="PNG o JPG"):
        fotos.guardar(b"<html>no soy una foto</html>")
    with pytest.raises(ValueError, match="5 MB"):
        fotos.guardar(b"\xff\xd8\xff" + b"0" * (5 * 1024 * 1024))
    assert fotos.ruta("../nucleo/schema.sql") is None


def test_reiniciar_en_sitio_vuelve_a_la_demo(con):
    gestion.crear_unidad(con, uid(con, "logistica"), "AF345KL")
    db.reiniciar_en_sitio(con)
    assert con.execute("SELECT COUNT(*) FROM unidad").fetchone()[0] == 4
    assert auth.autenticar(con, "logistica", "Logistica2026")
