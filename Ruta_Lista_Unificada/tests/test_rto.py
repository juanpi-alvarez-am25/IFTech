"""Renovación de RTO y vigencia por fecha en la ficha de flota."""
import sqlite3
from datetime import date

import pytest

from nucleo import db, reglas_l05, reloj


@pytest.fixture
def con():
    c = db.conectar(':memory:')
    db.inicializar(c, semillas=False)
    reloj.fijar(c, '2026-12-08T23:35')
    c.execute("INSERT INTO unidad (id_unidad, patente) VALUES (1, 'AA000AA'), (2, 'BB000BB')")
    c.commit()
    yield c
    c.close()


def rto(c):
    return next(d for d in reglas_l05.ficha(c, 1)['documentos'] if d['tipo'] == 'rto')


def test_nueva_rto_con_fecha_futura_es_vigente(con):
    reglas_l05.registrar_rto(con, 1, date(2027, 12, 8))
    assert (rto(con)['vence'], rto(con)['estado']) == ('2027-12-08', 'vigente')


def test_rto_vigente_proxima_a_vencer_conserva_aviso(con):
    reglas_l05.registrar_rto(con, 1, '2026-12-09')
    assert (rto(con)['estado'], rto(con)['aviso_por_vencer']) == ('vigente', 1)


def test_vigencia_incluye_el_dia_del_vencimiento(con):
    reglas_l05.registrar_rto(con, 1, '2026-12-08')
    assert rto(con)['estado'] == 'vigente'
    reloj.fijar(con, '2026-12-09T00:00')
    assert rto(con)['estado'] == 'vencido'


def test_renovar_reemplaza_rto_vencida_y_actualiza_ranking(con):
    con.execute("INSERT INTO documento (unidad_id, tipo, vence) VALUES (1, 'rto', '2026-01-01')")
    con.commit()
    assert reglas_l05.ficha(con, 1)['puntaje']['no_puede_salir'] == 1
    reglas_l05.registrar_rto(con, 1, '2027-12-08')
    assert con.execute("SELECT COUNT(*) FROM documento WHERE unidad_id=1 AND tipo='rto'").fetchone()[0] == 1
    assert reglas_l05.ficha(con, 1)['puntaje']['no_puede_salir'] == 0
    assert reglas_l05.ficha(con, 1)['puntaje']['puntaje'] == 0


def test_no_modifica_otros_documentos_ni_unidades(con):
    con.execute("INSERT INTO documento (unidad_id, tipo, vence) VALUES (1, 'seguro', '2026-01-01'), (2, 'rto', '2026-02-01')")
    con.commit()
    reglas_l05.registrar_rto(con, 1, '2027-12-08')
    assert [tuple(f) for f in con.execute("SELECT unidad_id, tipo, vence FROM documento WHERE tipo='seguro' OR unidad_id=2 ORDER BY unidad_id")] == [(1, 'seguro', '2026-01-01'), (2, 'rto', '2026-02-01')]
    assert reglas_l05.ficha(con, 1)['puntaje']['no_puede_salir'] == 1


@pytest.mark.parametrize('fecha', ['2026-12-07', '2026-02-30', '', None])
def test_rechaza_fecha_vencida_o_invalida_sin_escrituras(con, fecha):
    with pytest.raises(ValueError):
        reglas_l05.registrar_rto(con, 1, fecha)
    assert con.execute('SELECT COUNT(*) FROM documento').fetchone()[0] == 0


def test_rechaza_unidad_inexistente(con):
    with pytest.raises(ValueError, match='unidad no existe'):
        reglas_l05.registrar_rto(con, 99, '2027-12-08')
    assert con.execute('SELECT COUNT(*) FROM documento').fetchone()[0] == 0


def test_reintentos_no_duplican_documentos(con):
    reglas_l05.registrar_rto(con, 1, '2027-12-08')
    reglas_l05.registrar_rto(con, 1, '2027-12-08')
    assert con.execute("SELECT COUNT(*) FROM documento WHERE unidad_id=1 AND tipo='rto'").fetchone()[0] == 1


def test_renovacion_elimina_rto_obsoleta_duplicada(con):
    con.execute("INSERT INTO documento (unidad_id, tipo, vence) VALUES (1, 'rto', '2026-01-01'), (1, 'rto', '2026-02-01')")
    con.commit()
    reglas_l05.registrar_rto(con, 1, '2027-12-08')
    assert [tuple(f) for f in con.execute("SELECT tipo, vence FROM documento")] == [('rto', '2027-12-08')]


def test_fallo_revierte_la_renovacion_completa(con):
    con.execute("INSERT INTO documento (unidad_id, tipo, vence) VALUES (1, 'rto', '2026-01-01'), (1, 'rto', '2026-02-01')")
    con.commit()
    con.execute("CREATE TRIGGER impedir_borrado BEFORE DELETE ON documento BEGIN SELECT RAISE(ABORT, 'fallo simulado'); END")
    with pytest.raises(sqlite3.DatabaseError, match='fallo simulado'):
        reglas_l05.registrar_rto(con, 1, '2027-12-08')
    assert [f[0] for f in con.execute('SELECT vence FROM documento ORDER BY id_documento')] == ['2026-01-01', '2026-02-01']
