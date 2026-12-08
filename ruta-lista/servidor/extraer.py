"""Procesa noticias con IA-1 y las deja PENDIENTES de validación humana.

    python -m servidor.extraer                 # usa datos/noticias.csv
    python -m servidor.extraer otra_ruta.csv

CSV con columnas: fecha, medio, url, texto. La URL y la fecha salen del CSV, nunca de la IA.
Un evento nuevo entra con validado = 0: no pinta el mapa hasta que alguien lo aprueba.
"""
import csv
import sys
from pathlib import Path
from urllib.parse import urlsplit

from nucleo import config, db, ia


def _fuente(con, medio: str, url_nota: str) -> int:
    f = con.execute("SELECT id_fuente FROM fuente WHERE nombre = ?", (medio,)).fetchone()
    if f:
        return f[0]
    partes = urlsplit(url_nota)
    url_medio = f"{partes.scheme}://{partes.netloc}" if partes.netloc else "sin-url"
    return con.execute("INSERT INTO fuente (nombre, url, tipo) VALUES (?, ?, 'medio')",
                       (medio, url_medio)).lastrowid


def leer_csv(ruta: Path) -> list[dict]:
    with open(ruta, encoding="utf-8", newline="") as f:
        return [fila for fila in csv.DictReader(f) if (fila.get("texto") or "").strip()]


def procesar(con, noticias: list[dict]) -> dict:
    resumen = {"procesadas": 0, "ya_vistas": 0, "creados": [], "revision_manual": [], "descartes": [], "sin_eventos": 0}
    for n in noticias:
        texto, url = n["texto"].strip(), (n.get("url") or "").strip()
        if url and con.execute("SELECT 1 FROM evento_fuente WHERE url_fuente = ?", (url,)).fetchone():
            resumen["ya_vistas"] += 1
            continue
        resumen["procesadas"] += 1
        eventos, origen, descartes = ia.extraer_noticia(con, texto)
        resumen["descartes"] += [f"{url}: {d}" for d in descartes]
        if not eventos:
            resumen["sin_eventos"] += 1
        for ev in eventos:
            if ev.tramo_id is None:
                resumen["revision_manual"].append({"url": url, "tipo": ev.tipo, "cita": ev.cita_textual})
                continue
            id_evento = db.siguiente_id_evento(con)
            con.execute(
                """INSERT INTO evento_fuente (id_evento, tramo_id, fuente_id, km, tipo, clase, fecha_fuente,
                                              url_fuente, texto_original, cita_textual, extraido_por, validado, estado)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 'vigente')""",
                (id_evento, ev.tramo_id, _fuente(con, n.get("medio") or "Sin medio", url), ev.km, ev.tipo,
                 config.clase_de(ev.tipo), n.get("fecha"), url or None, texto, ev.cita_textual, origen))
            resumen["creados"].append({"id": id_evento, "tramo_id": ev.tramo_id, "tipo": ev.tipo, "origen": origen})
    con.commit()
    return resumen


def main(ruta: str | None = None) -> None:
    con = db.asegurar()
    r = procesar(con, leer_csv(Path(ruta) if ruta else config.NOTICIAS_CSV))
    print(f"Procesadas {r['procesadas']} (ya vistas {r['ya_vistas']}). Pendientes de validar: {len(r['creados'])}.")
    for c in r["creados"]:
        print(f"  {c['id']} tramo {c['tramo_id']} {c['tipo']} ({c['origen']})")
    for m in r["revision_manual"]:
        print(f"  A revisión manual (sin tramo): {m['tipo']} — {m['cita']}")
    for d in r["descartes"]:
        print(f"  Descartado: {d}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
