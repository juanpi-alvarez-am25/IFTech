"""Publica el estado de los caminos como un JSON versionado (H13).

    python -m servidor.publicar

- Arma el estado completo (tramos con color y geometría, eventos activos con su fuente,
  antecedentes y rutas recomendadas) a partir de las vistas de la base.
- Calcula un hash del contenido. Si no cambió nada, NO crea versión nueva.
- Si cambió, guarda la versión en estado_version (+ tramos y eventos para comparar)
  y escribe servidor/salida/estado_vN.json y servidor/salida/ultimo.json.
El dispositivo descarga ultimo.json y lo guarda como copia local para usar sin señal.
"""
import hashlib
import json
from pathlib import Path

from nucleo import config, reloj
from nucleo.db import filas


def _tramos(con) -> list[dict]:
    salida = []
    for t in filas(con, """
            SELECT t.id_tramo, t.nombre, t.ruta_vial, t.km_inicio, t.km_fin, t.superficie, t.locacion_id,
                   t.geojson, v.color, v.ultima_verificacion
            FROM tramo t JOIN v_tramo_estado v ON v.id_tramo = t.id_tramo ORDER BY t.id_tramo"""):
        geo = t.pop("geojson")
        t["id"] = f"tramo-{t['id_tramo']}"
        t["geometria"] = json.loads(geo) if geo else None
        salida.append(t)
    return salida


def _eventos(con) -> list[dict]:
    reportes = filas(con, """
        SELECT 'rep-' || r.id_reporte AS ref, r.tramo_id, r.tipo,
               CASE WHEN r.estado = 'pendiente' THEN 'amarillo' ELSE 'rojo' END AS nivel,
               'chofer' AS origen, r.estado, r.km, r.creado_en AS fecha, r.vence_en AS vence, r.comentario, r.foto,
               c.nombre || COALESCE(', ' || (SELECT group_concat(ch.nombre, ', ') FROM confirmacion cf
                         JOIN chofer ch ON ch.id_chofer = cf.chofer_id WHERE cf.reporte_id = r.id_reporte), '') AS choferes,
               (SELECT group_concat(ch.nombre, ', ') FROM liberacion l JOIN chofer ch ON ch.id_chofer = l.chofer_id
                 WHERE l.reporte_id = r.id_reporte) AS liberado_por
        FROM reporte r JOIN chofer c ON c.id_chofer = r.chofer_id, v_ahora a
        WHERE r.estado IN ('pendiente','confirmado','posiblemente_liberado') AND datetime(r.vence_en) > a.ahora
        ORDER BY datetime(r.creado_en)""")
    noticias = filas(con, """
        SELECT e.id_evento AS ref, e.tramo_id, e.tipo, 'rojo' AS nivel, 'noticia' AS origen, e.estado, e.km,
               e.fecha_fuente AS fecha, e.url_fuente, e.cita_textual, e.extraido_por, f.nombre AS medio
        FROM evento_fuente e LEFT JOIN fuente f ON f.id_fuente = e.fuente_id
        WHERE e.id_evento IN (SELECT ref FROM v_evento_activo WHERE origen = 'noticia')
        ORDER BY e.fecha_fuente""")
    return reportes + noticias


def _antecedentes(con) -> list[dict]:
    return filas(con, """SELECT id_evento AS ref, tramo_id, tipo, fecha_fuente AS fecha, url_fuente, cita_textual
                         FROM v_antecedente ORDER BY fecha_fuente DESC""")


def _rutas(con) -> list[dict]:
    extra = float(con.execute("SELECT valor FROM parametro WHERE clave = 'tiempo_extra_aceptable_min'").fetchone()[0])
    salida = []
    for loc in filas(con, "SELECT id_locacion, nombre, lat, lon FROM locacion ORDER BY id_locacion"):
        rutas = filas(con, """SELECT id_ruta, nombre, tiempo_base_min, penalizacion_min, bloqueada, tiempo_total_min
                              FROM v_ruta_tiempo WHERE locacion_id = ? ORDER BY bloqueada, tiempo_total_min""",
                      (loc["id_locacion"],))
        for r in rutas:
            r["tramos"] = [f[0] for f in con.execute(
                "SELECT tramo_id FROM ruta_tramo WHERE ruta_id = ? ORDER BY orden", (r["id_ruta"],))]
            r["bloqueada"] = bool(r["bloqueada"])
        reco = filas(con, "SELECT id_ruta, nombre, tiempo_total_min, extra_min, supera_extra_aceptable "
                          "FROM v_ruta_recomendada WHERE locacion_id = ?", (loc["id_locacion"],))
        if reco:
            reco[0]["supera_extra_aceptable"] = bool(reco[0]["supera_extra_aceptable"])
        salida.append({"locacion_id": loc["id_locacion"], "locacion": loc["nombre"],
                       "lat": loc["lat"], "lon": loc["lon"], "extra_aceptable_min": extra,
                       "rutas": rutas, "recomendada": reco[0] if reco else None})
    return salida


def construir_estado(con) -> dict:
    """Contenido sin versión ni fecha de generación (eso no entra en el hash)."""
    return {"tramos": _tramos(con), "eventos": _eventos(con),
            "antecedentes": _antecedentes(con), "rutas": _rutas(con)}


def _hash(contenido: dict) -> str:
    return hashlib.sha256(json.dumps(contenido, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def publicar(con, dir_salida: Path | None = None) -> dict:
    dir_salida = Path(dir_salida or config.DIR_SALIDA)
    dir_salida.mkdir(parents=True, exist_ok=True)
    contenido = construir_estado(con)
    h = _hash(contenido)
    ultima = con.execute("SELECT version, hash, contenido FROM estado_version ORDER BY version DESC LIMIT 1").fetchone()
    ultimo_json = dir_salida / "ultimo.json"

    if ultima and ultima["hash"] == h:
        if not ultimo_json.exists():
            ultimo_json.write_text(ultima["contenido"], encoding="utf-8")
        return {"version": ultima["version"], "cambio": False}

    version = (ultima["version"] + 1) if ultima else 1
    estado = {"contrato": config.VERSION_CONTRATO, "version": version,
              "generado": reloj.ahora_txt(con), "hash": h, **contenido}
    texto = json.dumps(estado, ensure_ascii=False, indent=1)
    con.execute("INSERT INTO estado_version (version, generado, cant_eventos, hash, contenido) VALUES (?, ?, ?, ?, ?)",
                (version, estado["generado"], len(contenido["eventos"]), h, texto))
    con.executemany("INSERT INTO estado_version_tramo (version, tramo_id, color) VALUES (?, ?, ?)",
                    [(version, t["id_tramo"], t["color"]) for t in contenido["tramos"]])
    con.executemany("INSERT INTO estado_version_evento (version, ref, tramo_id, nivel) VALUES (?, ?, ?, ?)",
                    [(version, e["ref"], e["tramo_id"], e["nivel"]) for e in contenido["eventos"]])
    con.commit()
    (dir_salida / f"estado_v{version}.json").write_text(texto, encoding="utf-8")
    ultimo_json.write_text(texto, encoding="utf-8")
    return {"version": version, "cambio": True}


if __name__ == "__main__":
    from nucleo import db
    r = publicar(db.asegurar())
    print(f"Versión {r['version']} ({'nueva' if r['cambio'] else 'sin cambios'})")
