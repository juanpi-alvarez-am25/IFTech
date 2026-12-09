-- Datos de demo. Los nombres de lugares son de referencia: reemplazarlos por los tramos reales que arme PRE-05.
-- La hora de la demo queda fija para que los resultados sean siempre los mismos.

UPDATE parametro SET valor = '2026-12-09T09:00' WHERE clave = 'ahora_demo';

INSERT INTO locacion (id_locacion, nombre, yacimiento, lat, lon) VALUES
  (1, 'Pad LC-12', 'Loma Campana', -38.25, -68.90),
  (2, 'Planta de tratamiento AÑ', 'Añelo', -38.35, -68.79);

INSERT INTO tramo (id_tramo, locacion_id, nombre, ruta_vial, km_inicio, km_fin, superficie, geojson) VALUES
  (1, 1, 'RP7 km 20-25 (ripio)', 'RP7', 20, 25, 'ripio', NULL),
  (2, 1, 'Acceso LC-12 (último km)', 'Acceso privado', 0, 1, 'tierra', NULL),
  (3, 1, 'RP17 desvío norte', 'RP17', 40, 52, 'asfalto', NULL),
  (4, 2, 'RP7 km 5-12', 'RP7', 5, 12, 'asfalto', NULL),
  (5, 2, 'Camino de servicio sur', 'Camino interno', 0, 8, 'ripio', NULL);

INSERT INTO ruta (id_ruta, locacion_id, nombre, tiempo_base_min, es_principal) VALUES
  (1, 1, 'Por RP7', 95, 1),
  (2, 1, 'Por RP17 (alternativa)', 120, 0),
  (3, 2, 'Por RP7', 60, 1),
  (4, 2, 'Por camino de servicio', 80, 0);

INSERT INTO ruta_tramo (ruta_id, tramo_id, orden) VALUES
  (1, 1, 1), (1, 2, 2),
  (2, 3, 1), (2, 2, 2),
  (3, 4, 1),
  (4, 5, 1);

INSERT INTO chofer (id_chofer, nombre, legajo, vence_licencia, rol) VALUES
  (1, 'Ana', 'L-001', '2027-06-30', 'chofer'),
  (2, 'Beto', 'L-002', '2027-03-15', 'chofer'),
  (3, 'Caro', 'L-003', '2027-09-01', 'chofer'),
  (4, 'Julieta', 'L-010', NULL, 'validador'),
  (5, 'Jefe de logística', 'L-020', NULL, 'jefe');

-- 4 unidades, una por banda de acción
INSERT INTO unidad (id_unidad, patente, marca_modelo, km_actual, km_ultimo_servicio, km_por_dia) VALUES
  (1, 'AB123CD', 'Scania R450', 182000, 175000, 160),   -- U1: falla repetida en frenos
  (2, 'AC456EF', 'Iveco Stralis', 98000, 90000, 140),   -- U2: RTO vencida
  (3, 'AD789GH', 'Mercedes Actros', 141000, 124000, 180),  -- U3: km alto + falta botiquín
  (4, 'AE012IJ', 'Volvo FH', 45000, 42000, 120);        -- U4: sin novedades

INSERT INTO documento (unidad_id, tipo, vence) VALUES
  (1, 'seguro', '2027-05-01'), (1, 'rto', '2027-02-10'),
  (2, 'seguro', '2027-04-01'), (2, 'rto', '2026-12-01'),
  (3, 'seguro', '2027-08-01'), (3, 'rto', '2027-03-20'),
  (4, 'seguro', '2027-07-01'), (4, 'rto', '2027-06-15');

INSERT INTO checklist (id_checklist, unidad_id, chofer_id, fecha, tiene_gato, tiene_rueda_aux, tiene_botiquin, tiene_matafuego, docs_ok) VALUES
  (1, 1, 1, '2026-12-09T06:30', 1, 1, 1, 1, 1),
  (2, 2, 2, '2026-12-09T06:40', 1, 1, 1, 1, 1),
  (3, 3, 3, '2026-12-09T06:50', 1, 1, 0, 1, 1),
  (4, 4, 1, '2026-12-08T07:00', 1, 1, 1, 1, 1);

-- U1: el mismo problema contado tres veces y de tres formas distintas (H12). La IA lo clasificó como frenos.
INSERT INTO reporte (id_reporte, tramo_id, chofer_id, unidad_id, tipo, creado_en, comentario) VALUES
  (1, 1, 2, 1, 'dano_unidad', '2026-12-05T17:20', 'frena largo bajando la cuesta');

INSERT INTO registro_unidad (unidad_id, reporte_id, checklist_id, origen, componente, componente_origen, fecha, descripcion, estado) VALUES
  (1, NULL, NULL, 'taller', 'frenos', 'ia', '2026-07-14', 'cambio pastillas tren delantero', 'cerrado'),
  (1, NULL, NULL, 'taller', 'frenos', 'ia', '2026-10-02', 'ruido al frenar, se ajusta cinta', 'cerrado'),
  (1, 1, NULL, 'chofer', 'frenos', 'ia', '2026-12-05', 'frena largo bajando la cuesta', 'abierto'),
  (3, NULL, 3, 'checklist', 'equipamiento_seguridad', 'manual', '2026-12-09', 'Falta botiquín', 'abierto'),
  (4, NULL, NULL, 'taller', NULL, NULL, '2026-12-07', 'revisado tablero, testigo intermitente, sin falla', 'cerrado');  -- sin clasificar todavía (lo toma IA-2)

INSERT INTO fuente (id_fuente, nombre, url, tipo) VALUES
  (1, 'Medio regional (reemplazar)', 'https://ejemplo.org/medio', 'medio'),
  (2, 'Vialidad Provincial (reemplazar)', 'https://ejemplo.org/vialidad', 'comunicado');

-- Una noticia estructural reciente (pinta) y una coyuntural vieja (antecedente)
INSERT INTO evento_fuente (id_evento, tramo_id, fuente_id, km, tipo, clase, fecha_fuente, url_fuente,
                           texto_original, cita_textual, extraido_por, validado, revisado_por, revisado_en) VALUES
  ('ev-001', 1, 2, 22, 'mal_estado', 'estructural', '2026-12-01T10:00', 'https://ejemplo.org/vialidad/nota-1',
   'Vialidad informó que el tramo de ripio entre el kilómetro 20 y 25 de la RP7 presenta serias deformaciones.',
   'el tramo de ripio entre el kilómetro 20 y 25', 'ia', 1, 4, '2026-12-08T15:00'),
  ('ev-002', 4, 1, 8, 'protesta', 'coyuntural', '2026-11-18T08:30', 'https://ejemplo.org/medio/nota-2',
   'Un grupo de trabajadores cortó la RP7 a la altura del kilómetro 8 durante seis horas.',
   'cortó la RP7 a la altura del kilómetro 8', 'ia', 1, 4, '2026-12-08T15:05');

-- Reportes de hoy
INSERT INTO reporte (id_reporte, tramo_id, chofer_id, tipo, km, creado_en) VALUES
  (2, 2, 1, 'sin_novedad', NULL, '2026-12-09T07:10'),   -- acceso LC-12: verde
  (3, 3, 3, 'viento', 45, '2026-12-09T08:00'),          -- RP17: amarillo (1 solo chofer)
  (4, 5, 2, 'sin_novedad', NULL, '2026-12-08T17:00');   -- camino sur: 16 h, gris

-- Geometría de referencia para el mapa (GeoJSON LineString, [longitud, latitud]).
-- Son trazos APROXIMADOS para la demo: PRE-05 los reemplaza por los tramos reales.
UPDATE tramo SET geojson = '{"type":"LineString","coordinates":[[-68.80,-38.34],[-68.83,-38.31],[-68.86,-38.27]]}' WHERE id_tramo = 1;
UPDATE tramo SET geojson = '{"type":"LineString","coordinates":[[-68.86,-38.27],[-68.88,-38.26],[-68.90,-38.25]]}' WHERE id_tramo = 2;
UPDATE tramo SET geojson = '{"type":"LineString","coordinates":[[-68.76,-38.31],[-68.81,-38.28],[-68.86,-38.27]]}' WHERE id_tramo = 3;
UPDATE tramo SET geojson = '{"type":"LineString","coordinates":[[-68.70,-38.40],[-68.74,-38.38],[-68.79,-38.35]]}' WHERE id_tramo = 4;
UPDATE tramo SET geojson = '{"type":"LineString","coordinates":[[-68.71,-38.43],[-68.76,-38.40],[-68.79,-38.35]]}' WHERE id_tramo = 5;
