-- Ficha técnica: esquema de datos · Hackathon Vaca Muerta · L18 + L05 · SQLite
-- Versión completa. Las líneas marcadas con "NUEVO" o "CAMBIA" no estaban en la ficha original.

PRAGMA foreign_keys = ON;

-- ============================================================
-- PARÁMETROS (supuestos editables, H8 y H10)
-- ============================================================

CREATE TABLE parametro (
  clave TEXT PRIMARY KEY,
  valor TEXT NOT NULL,
  descripcion TEXT
);

-- ============================================================
-- L18: TRAMOS, RUTAS Y REPORTES
-- ============================================================

CREATE TABLE locacion (
  id_locacion INTEGER PRIMARY KEY,
  nombre TEXT NOT NULL,
  yacimiento TEXT,
  lat REAL,
  lon REAL
);

CREATE TABLE tramo (
  id_tramo INTEGER PRIMARY KEY,
  locacion_id INTEGER REFERENCES locacion(id_locacion),
  nombre TEXT NOT NULL,
  ruta_vial TEXT,                                   -- CAMBIA: antes "ruta", para no confundir con la tabla ruta
  km_inicio REAL,
  km_fin REAL,
  superficie TEXT CHECK (superficie IN ('asfalto','ripio','tierra')),
  geojson TEXT,
  CHECK (km_inicio IS NULL OR km_fin IS NULL OR km_fin > km_inicio)   -- NUEVO
);

-- NUEVO (H1): una ruta es una lista ordenada de tramos hacia una locación, con un tiempo base
CREATE TABLE ruta (
  id_ruta INTEGER PRIMARY KEY,
  locacion_id INTEGER NOT NULL REFERENCES locacion(id_locacion),
  nombre TEXT NOT NULL,
  tiempo_base_min INTEGER NOT NULL CHECK (tiempo_base_min BETWEEN 1 AND 1440),
  es_principal INTEGER NOT NULL DEFAULT 0 CHECK (es_principal IN (0,1))
);

-- NUEVO (H1)
CREATE TABLE ruta_tramo (
  ruta_id INTEGER NOT NULL REFERENCES ruta(id_ruta),
  tramo_id INTEGER NOT NULL REFERENCES tramo(id_tramo),
  orden INTEGER NOT NULL CHECK (orden >= 1),
  PRIMARY KEY (ruta_id, orden),
  UNIQUE (ruta_id, tramo_id)
);

CREATE TABLE chofer (
  id_chofer INTEGER PRIMARY KEY,
  nombre TEXT NOT NULL,
  legajo TEXT UNIQUE,
  vence_licencia DATE,
  rol TEXT NOT NULL DEFAULT 'chofer' CHECK (rol IN ('chofer','jefe','validador')),  -- NUEVO (H6, H13)
  activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0,1))   -- UNIFICADO: baja lógica, no se borra historial
);

-- ============================================================
-- L05: UNIDADES
-- ============================================================

CREATE TABLE unidad (
  id_unidad INTEGER PRIMARY KEY,
  patente TEXT NOT NULL UNIQUE,
  marca_modelo TEXT,
  km_actual INTEGER NOT NULL DEFAULT 0,
  km_ultimo_servicio INTEGER NOT NULL DEFAULT 0,
  km_por_dia REAL,                                  -- NUEVO (H11, opcional)
  activa INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0,1)),   -- UNIFICADO: baja lógica
  CHECK (km_actual >= km_ultimo_servicio)           -- NUEVO
);

CREATE TABLE documento (
  id_documento INTEGER PRIMARY KEY,
  unidad_id INTEGER NOT NULL REFERENCES unidad(id_unidad),
  tipo TEXT NOT NULL CHECK (tipo IN ('seguro','rto','habilitacion','otro')),
  vence DATE NOT NULL
);

-- ============================================================
-- FUENTES, NOTICIAS Y VERSIONES
-- ============================================================

CREATE TABLE fuente (
  id_fuente INTEGER PRIMARY KEY,
  nombre TEXT NOT NULL,
  url TEXT NOT NULL,
  tipo TEXT CHECK (tipo IN ('medio','comunicado'))
);

CREATE TABLE estado_version (
  version INTEGER PRIMARY KEY,
  generado TIMESTAMP NOT NULL,
  cant_eventos INTEGER NOT NULL DEFAULT 0,
  hash TEXT,                                        -- NUEVO (PRE-12): si el hash es igual, no hay cambios
  contenido TEXT                                    -- NUEVO (PRE-12): el estado.json completo
);

-- NUEVO (PRE-12): foto del color de cada tramo en cada versión, para comparar al reconectar
CREATE TABLE estado_version_tramo (
  version INTEGER NOT NULL REFERENCES estado_version(version),
  tramo_id INTEGER NOT NULL REFERENCES tramo(id_tramo),
  color TEXT NOT NULL CHECK (color IN ('verde','amarillo','rojo','gris')),
  PRIMARY KEY (version, tramo_id)
);

-- NUEVO (PRE-12): qué eventos activos tenía cada versión
CREATE TABLE estado_version_evento (
  version INTEGER NOT NULL REFERENCES estado_version(version),
  ref TEXT NOT NULL,                                -- 'rep-12' o el id_evento de la noticia
  tramo_id INTEGER NOT NULL REFERENCES tramo(id_tramo),
  nivel TEXT NOT NULL CHECK (nivel IN ('rojo','amarillo')),
  PRIMARY KEY (version, ref)
);

CREATE TABLE evento_fuente (
  id_evento TEXT PRIMARY KEY,
  tramo_id INTEGER NOT NULL REFERENCES tramo(id_tramo),
  fuente_id INTEGER REFERENCES fuente(id_fuente),
  version INTEGER REFERENCES estado_version(version),
  km REAL,
  tipo TEXT NOT NULL CHECK (tipo IN ('mal_estado','corte','viento','lluvia','nieve','protesta')),  -- CAMBIA: + nieve
  clase TEXT NOT NULL CHECK (clase IN ('estructural','coyuntural')),          -- NUEVO (H2)
  fecha_fuente TIMESTAMP NOT NULL,                  -- CAMBIA: fecha y hora real de la nota (H2)
  url_fuente TEXT NOT NULL,
  texto_original TEXT NOT NULL,                     -- NUEVO (IA-1): lo que leyó la IA
  cita_textual TEXT NOT NULL,                       -- NUEVO (IA-1): frase literal que respalda el evento
  extraido_por TEXT NOT NULL DEFAULT 'ia' CHECK (extraido_por IN ('ia','fallback','manual')),   -- NUEVO (+ fallback: reglas sin IA)
  validado INTEGER NOT NULL DEFAULT 0 CHECK (validado IN (0,1)),
  revisado_por INTEGER REFERENCES chofer(id_chofer),                          -- NUEVO (H13)
  revisado_en TIMESTAMP,                            -- NUEVO (H13)
  estado TEXT NOT NULL DEFAULT 'vigente' CHECK (estado IN ('vigente','cerrado')),    -- NUEVO (H5)
  motivo_cierre TEXT CHECK (motivo_cierre IN ('liberado_por_choferes','reparacion','descartado')),  -- NUEVO
  CHECK ((tipo = 'mal_estado' AND clase = 'estructural') OR (tipo <> 'mal_estado' AND clase = 'coyuntural')),
  CHECK (validado = 0 OR (revisado_por IS NOT NULL AND revisado_en IS NOT NULL)),
  CHECK ((estado = 'cerrado') = (motivo_cierre IS NOT NULL)),
  CHECK (instr(texto_original, cita_textual) > 0)   -- la cita tiene que estar en el texto (anti invención)
);

-- ============================================================
-- VIAJES, CHECKLISTS, REPORTES Y CONFIRMACIONES
-- ============================================================

CREATE TABLE viaje (
  id_viaje INTEGER PRIMARY KEY,
  chofer_id INTEGER NOT NULL REFERENCES chofer(id_chofer),
  unidad_id INTEGER NOT NULL REFERENCES unidad(id_unidad),
  tramo_destino_id INTEGER NOT NULL REFERENCES tramo(id_tramo),
  ruta_id INTEGER REFERENCES ruta(id_ruta),         -- NUEVO (H1): la ruta elegida
  salida TIMESTAMP,
  llegada TIMESTAMP,
  estado TEXT NOT NULL DEFAULT 'planificado' CHECK (estado IN ('planificado','en_curso','finalizado'))
);

CREATE TABLE checklist (
  id_checklist INTEGER PRIMARY KEY,
  unidad_id INTEGER NOT NULL REFERENCES unidad(id_unidad),
  chofer_id INTEGER NOT NULL REFERENCES chofer(id_chofer),
  viaje_id INTEGER UNIQUE REFERENCES viaje(id_viaje),   -- CAMBIA: UNIQUE, un viaje tiene como máximo un checklist
  fecha TIMESTAMP NOT NULL,
  tiene_gato INTEGER NOT NULL CHECK (tiene_gato IN (0,1)),
  tiene_rueda_aux INTEGER NOT NULL CHECK (tiene_rueda_aux IN (0,1)),
  tiene_botiquin INTEGER NOT NULL CHECK (tiene_botiquin IN (0,1)),
  tiene_matafuego INTEGER NOT NULL CHECK (tiene_matafuego IN (0,1)),   -- NUEVO (H10: faltante crítico)
  docs_ok INTEGER NOT NULL CHECK (docs_ok IN (0,1)),
  -- UNIFICADO: revisión mecánica antes de salir. Frenos, luces y neumáticos bloquean la salida.
  frenos_ok INTEGER NOT NULL DEFAULT 1 CHECK (frenos_ok IN (0,1)),
  luces_ok INTEGER NOT NULL DEFAULT 1 CHECK (luces_ok IN (0,1)),
  neumaticos_ok INTEGER NOT NULL DEFAULT 1 CHECK (neumaticos_ok IN (0,1)),
  cinturones_ok INTEGER NOT NULL DEFAULT 1 CHECK (cinturones_ok IN (0,1)),
  fluidos_ok INTEGER NOT NULL DEFAULT 1 CHECK (fluidos_ok IN (0,1))
);

CREATE TABLE reporte (
  id_reporte INTEGER PRIMARY KEY,
  tramo_id INTEGER NOT NULL REFERENCES tramo(id_tramo),
  chofer_id INTEGER NOT NULL REFERENCES chofer(id_chofer),
  unidad_id INTEGER REFERENCES unidad(id_unidad),
  tipo TEXT NOT NULL CHECK (tipo IN
    ('mal_estado','corte','viento','lluvia','nieve','protesta',      -- crean evento
     'sin_novedad','liberado','dano_unidad')),                       -- NUEVO (H3, H5): no crean evento
  km REAL,                                          -- NUEVO (H4): para la regla de ±2 km
  estado TEXT NOT NULL DEFAULT 'pendiente' CHECK (estado IN
    ('pendiente','confirmado','posiblemente_liberado','cerrado','vencido','informativo')),  -- CAMBIA (H5)
  motivo_cierre TEXT CHECK (motivo_cierre IN ('liberado_por_choferes','reparacion','descartado')),  -- NUEVO
  creado_en TIMESTAMP NOT NULL,
  vence_en TIMESTAMP,                               -- CAMBIA: lo completa un trigger según el tipo (H8)
  foto TEXT,
  comentario TEXT,
  CHECK (tipo <> 'dano_unidad' OR unidad_id IS NOT NULL),
  CHECK ((tipo IN ('sin_novedad','liberado','dano_unidad') AND estado IN ('pendiente','informativo'))
      OR (tipo NOT IN ('sin_novedad','liberado','dano_unidad') AND estado <> 'informativo')),
  CHECK ((estado = 'cerrado') = (motivo_cierre IS NOT NULL))
);

CREATE TABLE confirmacion (
  id_confirmacion INTEGER PRIMARY KEY,
  reporte_id INTEGER NOT NULL REFERENCES reporte(id_reporte),
  chofer_id INTEGER NOT NULL REFERENCES chofer(id_chofer),
  fecha TIMESTAMP NOT NULL,
  UNIQUE (reporte_id, chofer_id)
);

-- NUEVO (H5): espejo de confirmacion, para salir del rojo
CREATE TABLE liberacion (
  id_liberacion INTEGER PRIMARY KEY,
  reporte_id INTEGER NOT NULL REFERENCES reporte(id_reporte),       -- el evento que se libera
  chofer_id INTEGER NOT NULL REFERENCES chofer(id_chofer),
  reporte_origen_id INTEGER NOT NULL REFERENCES reporte(id_reporte),  -- el "sin novedad" o "liberado" que la generó
  fecha TIMESTAMP NOT NULL,
  UNIQUE (reporte_id, chofer_id)
);

CREATE TABLE registro_unidad (
  id_registro INTEGER PRIMARY KEY,
  unidad_id INTEGER NOT NULL REFERENCES unidad(id_unidad),
  reporte_id INTEGER REFERENCES reporte(id_reporte),
  checklist_id INTEGER REFERENCES checklist(id_checklist),
  origen TEXT NOT NULL CHECK (origen IN ('checklist','chofer','taller')),
  componente TEXT CHECK (componente IN                            -- CAMBIA (H12): puede ser NULL hasta que la IA clasifique
    ('frenos','neumaticos','luces','hidraulica','carroceria','motor','equipamiento_seguridad','documentacion')),
  componente_origen TEXT CHECK (componente_origen IN ('manual','ia','fallback')),  -- NUEVO (H12)
  fecha DATE NOT NULL,
  descripcion TEXT,
  foto TEXT,
  estado TEXT NOT NULL DEFAULT 'abierto' CHECK (estado IN ('abierto','cerrado')),
  CHECK ((componente IS NULL) = (componente_origen IS NULL)),
  CHECK (origen <> 'checklist' OR checklist_id IS NOT NULL),
  CHECK (origen <> 'chofer' OR reporte_id IS NOT NULL)
);

-- NUEVO (PRE-12, H14): cola del modo sin señal
CREATE TABLE cola_local (
  id_cola INTEGER PRIMARY KEY,
  operacion TEXT NOT NULL CHECK (operacion IN ('reporte','confirmacion','checklist')),
  payload TEXT NOT NULL CHECK (json_valid(payload)),
  creado_en TIMESTAMP NOT NULL,
  enviado_en TIMESTAMP,
  error TEXT,
  uuid TEXT UNIQUE,                                 -- UNIFICADO: identidad de la carga para no duplicar al reintentar
  usuario_id INTEGER REFERENCES usuario(id_usuario) -- UNIFICADO: cada usuario tiene su propia cola
);

-- ============================================================
-- UNIFICADO: USUARIOS, SESIONES, RECIBOS DE SINCRONIZACIÓN Y AUDITORÍA
-- ============================================================

-- Cada usuario es una persona de la tabla chofer. La contraseña nunca se guarda:
-- solo su derivación PBKDF2-HMAC-SHA256 con sal propia.
CREATE TABLE usuario (
  id_usuario INTEGER PRIMARY KEY,
  usuario TEXT NOT NULL UNIQUE COLLATE NOCASE,
  rol TEXT NOT NULL CHECK (rol IN ('chofer','logistica')),
  chofer_id INTEGER NOT NULL UNIQUE REFERENCES chofer(id_chofer),
  clave_hash TEXT NOT NULL,
  clave_sal TEXT NOT NULL,
  iteraciones INTEGER NOT NULL CHECK (iteraciones >= 100000),
  debe_cambiar_clave INTEGER NOT NULL DEFAULT 1 CHECK (debe_cambiar_clave IN (0,1)),
  activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0,1)),
  intentos_fallidos INTEGER NOT NULL DEFAULT 0,
  bloqueado_hasta TEXT,
  modo_noche INTEGER NOT NULL DEFAULT 0 CHECK (modo_noche IN (0,1)),
  creado_en TEXT NOT NULL,
  creado_por INTEGER REFERENCES usuario(id_usuario)
);

-- Sesiones: se guarda el hash del token, no el token.
CREATE TABLE sesion (
  token_hash TEXT PRIMARY KEY,
  usuario_id INTEGER NOT NULL REFERENCES usuario(id_usuario),
  creada_en TEXT NOT NULL,
  vence_en TEXT NOT NULL
);

-- Recibo de cada carga llegada desde un dispositivo. Se escribe en la MISMA transacción
-- que el reporte o checklist: si el recibo existe, la carga ya se aplicó y no se repite.
CREATE TABLE operacion_sync (
  uuid TEXT PRIMARY KEY,
  operacion TEXT NOT NULL,
  usuario_id INTEGER REFERENCES usuario(id_usuario),
  resultado TEXT NOT NULL CHECK (json_valid(resultado)),
  recibido_en TEXT NOT NULL
);

-- Quién hizo qué en la administración (altas, bajas, contraseñas).
CREATE TABLE auditoria (
  id_auditoria INTEGER PRIMARY KEY,
  usuario_id INTEGER REFERENCES usuario(id_usuario),
  accion TEXT NOT NULL,
  detalle TEXT,
  fecha TEXT NOT NULL
);

-- ============================================================
-- TRIGGERS
-- ============================================================

-- De la ficha original
CREATE TRIGGER confirmacion_otro_chofer
BEFORE INSERT ON confirmacion
WHEN NEW.chofer_id = (SELECT chofer_id FROM reporte WHERE id_reporte = NEW.reporte_id)
BEGIN
  SELECT RAISE(ABORT, 'El chofer que reporto no puede confirmar su propio reporte');
END;

-- NUEVO: solo se confirman eventos activos (no "sin novedad", ni cerrados, ni vencidos)
CREATE TRIGGER confirmacion_solo_activos
BEFORE INSERT ON confirmacion
WHEN NOT EXISTS (
  SELECT 1 FROM reporte
  WHERE id_reporte = NEW.reporte_id
    AND estado IN ('pendiente','confirmado','posiblemente_liberado')
    AND datetime(vence_en) > datetime(NEW.fecha))
BEGIN
  SELECT RAISE(ABORT, 'Solo se puede confirmar un evento activo');
END;

-- NUEVO (H3, H5): los tipos que no crean evento quedan como informativos
CREATE TRIGGER reporte_informativo
AFTER INSERT ON reporte
WHEN NEW.tipo IN ('sin_novedad','liberado','dano_unidad')
BEGIN
  UPDATE reporte SET estado = 'informativo' WHERE id_reporte = NEW.id_reporte;
END;

-- NUEVO (H8): vencimiento según el tipo
CREATE TRIGGER reporte_vence_en
AFTER INSERT ON reporte
WHEN NEW.vence_en IS NULL AND NEW.tipo NOT IN ('sin_novedad','liberado','dano_unidad')
BEGIN
  UPDATE reporte
  SET vence_en = datetime(NEW.creado_en,
      '+' || (SELECT valor FROM parametro WHERE clave = 'vig_pend_h_' || NEW.tipo) || ' hours')
  WHERE id_reporte = NEW.id_reporte;
END;

-- NUEVO (H4, H8): una confirmación pasa a rojo y extiende la vigencia; vacía liberaciones previas
CREATE TRIGGER confirmacion_actualiza_reporte
AFTER INSERT ON confirmacion
BEGIN
  DELETE FROM liberacion WHERE reporte_id = NEW.reporte_id;
  UPDATE reporte
  SET estado = 'confirmado',
      vence_en = max(datetime(vence_en), datetime(NEW.fecha,
        '+' || (SELECT valor FROM parametro WHERE clave = 'vig_conf_h_' || reporte.tipo) || ' hours'))
  WHERE id_reporte = NEW.reporte_id;
END;

-- NUEVO (H5): "sin novedad" o "liberado" genera una liberación sobre cada evento activo anterior del tramo
CREATE TRIGGER reporte_libera_eventos
AFTER INSERT ON reporte
WHEN NEW.tipo IN ('sin_novedad','liberado')
BEGIN
  INSERT OR IGNORE INTO liberacion (reporte_id, chofer_id, reporte_origen_id, fecha)
  SELECT r.id_reporte, NEW.chofer_id, NEW.id_reporte, NEW.creado_en
  FROM reporte r
  WHERE r.tramo_id = NEW.tramo_id
    AND r.id_reporte <> NEW.id_reporte
    AND r.estado IN ('pendiente','confirmado','posiblemente_liberado')
    AND datetime(r.vence_en) > datetime(NEW.creado_en)
    AND datetime(r.creado_en) < datetime(NEW.creado_en);

  -- Una noticia estructural vigente se cierra si 2 choferes distintos liberan el tramo después de la nota
  UPDATE evento_fuente
  SET estado = 'cerrado', motivo_cierre = 'reparacion'
  WHERE tramo_id = NEW.tramo_id AND estado = 'vigente' AND clase = 'estructural'
    AND (SELECT COUNT(DISTINCT chofer_id) FROM reporte
         WHERE tramo_id = NEW.tramo_id AND tipo IN ('sin_novedad','liberado')
           AND datetime(creado_en) > datetime(evento_fuente.fecha_fuente))
        >= CAST((SELECT valor FROM parametro WHERE clave = 'liberaciones_min') AS INTEGER);
END;

-- NUEVO (H5): 1 liberación sobre un rojo => posiblemente_liberado; 2 distintas => cerrado
CREATE TRIGGER liberacion_actualiza_reporte
AFTER INSERT ON liberacion
BEGIN
  UPDATE reporte
  SET estado = CASE
        WHEN (SELECT COUNT(*) FROM liberacion WHERE reporte_id = NEW.reporte_id)
             >= CAST((SELECT valor FROM parametro WHERE clave = 'liberaciones_min') AS INTEGER)
          THEN 'cerrado'
        WHEN estado = 'confirmado' THEN 'posiblemente_liberado'
        ELSE estado END,
      motivo_cierre = CASE
        WHEN (SELECT COUNT(*) FROM liberacion WHERE reporte_id = NEW.reporte_id)
             >= CAST((SELECT valor FROM parametro WHERE clave = 'liberaciones_min') AS INTEGER)
          THEN 'liberado_por_choferes'
        ELSE motivo_cierre END
  WHERE id_reporte = NEW.reporte_id;
END;

-- ============================================================
-- ÍNDICES
-- ============================================================

CREATE INDEX idx_reporte_tramo ON reporte(tramo_id, estado, vence_en);
CREATE INDEX idx_registro_unidad_componente ON registro_unidad(unidad_id, componente, fecha);
CREATE INDEX idx_evento_tramo ON evento_fuente(tramo_id, validado);
CREATE INDEX idx_ruta_tramo_tramo ON ruta_tramo(tramo_id);       -- NUEVO
CREATE INDEX idx_cola_pendiente ON cola_local(enviado_en);       -- NUEVO

-- ============================================================
-- VISTAS (el color y el puntaje se calculan, no se guardan)
-- ============================================================

-- NUEVO (H18): hora de la demo. Si ahora_demo está vacío, usa la hora real.
CREATE VIEW v_ahora AS
SELECT datetime(COALESCE(NULLIF((SELECT valor FROM parametro WHERE clave = 'ahora_demo'), ''),
                         datetime('now','localtime'))) AS ahora;

-- NUEVO: eventos que hoy aportan color (reportes activos + noticias validadas vigentes)
CREATE VIEW v_evento_activo AS
SELECT r.tramo_id, r.tipo,
       CASE r.estado WHEN 'confirmado' THEN 'rojo' ELSE 'amarillo' END AS nivel,
       'reporte' AS origen,
       'rep-' || r.id_reporte AS ref
FROM reporte r, v_ahora a
WHERE r.estado IN ('pendiente','confirmado','posiblemente_liberado')
  AND datetime(r.vence_en) > a.ahora
UNION ALL
SELECT e.tramo_id, e.tipo, 'rojo', 'noticia', e.id_evento
FROM evento_fuente e, v_ahora a
WHERE e.validado = 1 AND e.estado = 'vigente'
  AND datetime(e.fecha_fuente, '+' || CASE
        WHEN e.clase = 'estructural'
          THEN CAST((SELECT valor FROM parametro WHERE clave = 'vig_fuente_estructural_dias') AS INTEGER) * 24
        ELSE (SELECT valor FROM parametro WHERE clave = 'vig_conf_h_' || e.tipo) END || ' hours') > a.ahora;

-- NUEVO (H2): noticias validadas que ya no pintan, para la sección "Antecedentes"
CREATE VIEW v_antecedente AS
SELECT e.tramo_id, e.id_evento, e.tipo, e.fecha_fuente, e.url_fuente, e.cita_textual
FROM evento_fuente e
WHERE e.validado = 1
  AND e.id_evento NOT IN (SELECT ref FROM v_evento_activo WHERE origen = 'noticia');

-- NUEVO (H3, H9): color del tramo. Prioridad rojo > amarillo > gris > verde
CREATE VIEW v_tramo_estado AS
WITH ult AS (
  SELECT tramo_id, MAX(f) AS ultima FROM (
    SELECT tramo_id, datetime(creado_en) AS f FROM reporte WHERE tipo <> 'dano_unidad'
    UNION ALL
    SELECT r.tramo_id, datetime(c.fecha) FROM confirmacion c JOIN reporte r ON r.id_reporte = c.reporte_id
  ) GROUP BY tramo_id
)
SELECT t.id_tramo, t.nombre, u.ultima AS ultima_verificacion,
       CASE WHEN u.ultima IS NULL THEN NULL
            ELSE CAST(ROUND((julianday(a.ahora) - julianday(u.ultima)) * 24, 1) AS REAL) END AS horas_desde_ultima,
       CASE
         WHEN EXISTS (SELECT 1 FROM v_evento_activo e WHERE e.tramo_id = t.id_tramo AND e.nivel = 'rojo') THEN 'rojo'
         WHEN EXISTS (SELECT 1 FROM v_evento_activo e WHERE e.tramo_id = t.id_tramo) THEN 'amarillo'
         WHEN u.ultima IS NULL
           OR (julianday(a.ahora) - julianday(u.ultima)) * 24
              > CAST((SELECT valor FROM parametro WHERE clave = 'umbral_gris_horas') AS REAL) THEN 'gris'
         ELSE 'verde'
       END AS color
FROM tramo t CROSS JOIN v_ahora a
LEFT JOIN ult u ON u.tramo_id = t.id_tramo;

-- NUEVO (H1, H8): tiempo penalizado de cada ruta
CREATE VIEW v_ruta_tiempo AS
WITH pen AS (
  SELECT tramo_id,
         MAX(CASE WHEN nivel = 'rojo' AND tipo IN ('corte','protesta') THEN 1 ELSE 0 END) AS bloqueado,
         MAX(CASE
               WHEN nivel = 'rojo' AND tipo NOT IN ('corte','protesta')
                 THEN CAST((SELECT valor FROM parametro WHERE clave = 'pen_min_' || tipo) AS INTEGER)
               WHEN nivel = 'amarillo'
                 THEN CAST((SELECT valor FROM parametro WHERE clave = 'pen_min_amarillo') AS INTEGER)
               ELSE 0 END) AS penalizacion
  FROM v_evento_activo GROUP BY tramo_id
)
SELECT r.id_ruta, r.locacion_id, r.nombre, r.tiempo_base_min,
       COALESCE(SUM(p.penalizacion), 0) AS penalizacion_min,
       MAX(COALESCE(p.bloqueado, 0)) AS bloqueada,
       r.tiempo_base_min + COALESCE(SUM(p.penalizacion), 0) AS tiempo_total_min
FROM ruta r
JOIN ruta_tramo rt ON rt.ruta_id = r.id_ruta
LEFT JOIN pen p ON p.tramo_id = rt.tramo_id
GROUP BY r.id_ruta;

-- NUEVO (H1): ruta recomendada por locación y aviso de tiempo extra
CREATE VIEW v_ruta_recomendada AS
SELECT v.locacion_id, v.id_ruta, v.nombre, v.tiempo_total_min,
       v.tiempo_total_min - (SELECT MIN(tiempo_base_min) FROM ruta r2 WHERE r2.locacion_id = v.locacion_id) AS extra_min,
       CASE WHEN v.tiempo_total_min - (SELECT MIN(tiempo_base_min) FROM ruta r2 WHERE r2.locacion_id = v.locacion_id)
                 > CAST((SELECT valor FROM parametro WHERE clave = 'tiempo_extra_aceptable_min') AS INTEGER)
            THEN 1 ELSE 0 END AS supera_extra_aceptable
FROM v_ruta_tiempo v
WHERE v.bloqueada = 0
  AND v.tiempo_total_min = (SELECT MIN(w.tiempo_total_min) FROM v_ruta_tiempo w
                            WHERE w.locacion_id = v.locacion_id AND w.bloqueada = 0)
GROUP BY v.locacion_id;

-- NUEVO (H10, H11): cada motivo que suma puntos, con su texto para mostrar
CREATE VIEW v_unidad_motivo AS
WITH a AS (SELECT ahora, date(ahora) AS hoy FROM v_ahora),
p AS (SELECT clave, CAST(valor AS INTEGER) AS v FROM parametro),
ult_chk AS (
  SELECT c.* FROM checklist c
  WHERE c.fecha = (SELECT MAX(c2.fecha) FROM checklist c2 WHERE c2.unidad_id = c.unidad_id)
),
faltante AS (   -- critico: 0 = faltante común, 1 = crítico, 2 = bloquea la salida
  SELECT unidad_id, 'Falta gato' AS item, 0 AS critico FROM ult_chk WHERE tiene_gato = 0
  UNION ALL SELECT unidad_id, 'Falta rueda de auxilio', 0 FROM ult_chk WHERE tiene_rueda_aux = 0
  UNION ALL SELECT unidad_id, 'Falta botiquín', 1 FROM ult_chk WHERE tiene_botiquin = 0
  UNION ALL SELECT unidad_id, 'Falta matafuego', 1 FROM ult_chk WHERE tiene_matafuego = 0
  UNION ALL SELECT unidad_id, 'Falta documentación', 0 FROM ult_chk WHERE docs_ok = 0
  UNION ALL SELECT unidad_id, 'Frenos con falla', 2 FROM ult_chk WHERE frenos_ok = 0
  UNION ALL SELECT unidad_id, 'Luces con falla', 2 FROM ult_chk WHERE luces_ok = 0
  UNION ALL SELECT unidad_id, 'Neumáticos en mal estado', 2 FROM ult_chk WHERE neumaticos_ok = 0
  UNION ALL SELECT unidad_id, 'Cinturones con falla', 1 FROM ult_chk WHERE cinturones_ok = 0
  UNION ALL SELECT unidad_id, 'Niveles de fluidos bajos', 0 FROM ult_chk WHERE fluidos_ok = 0
)
-- 1. Falla repetida
SELECT ru.unidad_id,
       min((SELECT v FROM p WHERE clave = 'pts_falla_base')
           + (SELECT v FROM p WHERE clave = 'pts_falla_extra') * (COUNT(*) - (SELECT v FROM p WHERE clave = 'falla_repetida_min')),
           (SELECT v FROM p WHERE clave = 'pts_falla_tope')) AS puntos,
       0 AS bloquea,
       'Falla repetida en ' || ru.componente || ': ' || COUNT(*) || ' registros en '
         || (SELECT v FROM p WHERE clave = 'falla_repetida_dias') || ' días (' || group_concat(DISTINCT ru.origen) || ')' AS motivo
FROM registro_unidad ru, a
WHERE ru.componente IS NOT NULL
  AND ru.fecha >= date(a.hoy, '-' || (SELECT v FROM p WHERE clave = 'falla_repetida_dias') || ' days')
GROUP BY ru.unidad_id, ru.componente
HAVING COUNT(*) >= (SELECT v FROM p WHERE clave = 'falla_repetida_min')
-- 2. Daño abierto (de chofer o taller; los del checklist se cuentan como faltante)
UNION ALL
SELECT unidad_id, (SELECT v FROM p WHERE clave = 'pts_dano_abierto'), 0,
       'Daño abierto: ' || COALESCE(componente, 'sin clasificar')
FROM registro_unidad
WHERE estado = 'abierto' AND origen IN ('chofer','taller')
GROUP BY unidad_id, COALESCE(componente, 'sin clasificar')
-- 3. Faltante en el último checklist
UNION ALL
SELECT unidad_id,
       CASE WHEN critico = 2 THEN (SELECT v FROM p WHERE clave = 'pts_item_bloqueante')
            WHEN critico = 1 THEN (SELECT v FROM p WHERE clave = 'pts_faltante_critico')
            ELSE (SELECT v FROM p WHERE clave = 'pts_faltante') END,
       CASE WHEN critico = 2 THEN 1 ELSE 0 END,
       item || ' en el último checklist'
FROM faltante
-- 4. Documentos vencidos o por vencer
UNION ALL
SELECT d.unidad_id,
       CASE WHEN d.vence < a.hoy THEN (SELECT v FROM p WHERE clave = 'pts_doc_vencido')
            ELSE (SELECT v FROM p WHERE clave = 'pts_doc_por_vencer') END,
       CASE WHEN d.vence < a.hoy THEN 1 ELSE 0 END,
       CASE WHEN d.vence < a.hoy THEN 'Documento vencido: ' || d.tipo || ' (' || d.vence || ')'
            ELSE 'Documento por vencer: ' || d.tipo || ' (' || d.vence || ')' END
FROM documento d, a
WHERE d.vence <= date(a.hoy, '+' || (SELECT v FROM p WHERE clave = 'doc_ventana_dias') || ' days')
-- 5. Km desde el último servicio
UNION ALL
SELECT id_unidad,
       CASE WHEN km_actual - km_ultimo_servicio > (SELECT v FROM p WHERE clave = 'km_servicio_2')
            THEN (SELECT v FROM p WHERE clave = 'pts_km_2') ELSE (SELECT v FROM p WHERE clave = 'pts_km_1') END, 0,
       'Km desde el último servicio: ' || (km_actual - km_ultimo_servicio)
FROM unidad
WHERE km_actual - km_ultimo_servicio > (SELECT v FROM p WHERE clave = 'km_servicio_1');

-- NUEVO (H10): puntaje total y banda de acción
CREATE VIEW v_unidad_puntaje AS
SELECT u.id_unidad, u.patente,
       COALESCE(SUM(m.puntos), 0) AS puntaje,
       COALESCE(MAX(m.bloquea), 0) AS no_puede_salir,
       CASE
         WHEN COALESCE(MAX(m.bloquea), 0) = 1 THEN 'No puede salir'
         WHEN COALESCE(SUM(m.puntos), 0) >= CAST((SELECT valor FROM parametro WHERE clave = 'banda_revisar_ya') AS INTEGER)
           THEN 'Revisar antes del próximo viaje'
         WHEN COALESCE(SUM(m.puntos), 0) >= CAST((SELECT valor FROM parametro WHERE clave = 'banda_proximo_servicio') AS INTEGER)
           THEN 'Revisar en el próximo servicio'
         ELSE 'Sin acción'
       END AS banda,
       group_concat(m.motivo, ' · ') AS motivos
FROM unidad u
LEFT JOIN v_unidad_motivo m ON m.unidad_id = u.id_unidad
GROUP BY u.id_unidad;

-- NUEVO (H12): registros que la IA todavía no clasificó
CREATE VIEW v_registro_sin_clasificar AS
SELECT * FROM registro_unidad WHERE componente IS NULL;

-- ============================================================
-- VALORES DE LOS PARÁMETROS (todos son supuestos a confirmar con los mentores)
-- ============================================================

INSERT INTO parametro (clave, valor, descripcion) VALUES
  ('ahora_demo', '', 'H18: hora simulada de la demo. Vacío = hora real'),
  ('umbral_gris_horas', '12', 'H8: horas sin verificación hasta pasar a gris'),
  ('vig_pend_h_corte', '24', 'H8: vigencia de un reporte pendiente de corte'),
  ('vig_pend_h_protesta', '24', 'H8'),
  ('vig_pend_h_viento', '12', 'H8'),
  ('vig_pend_h_lluvia', '12', 'H8'),
  ('vig_pend_h_nieve', '12', 'H8'),
  ('vig_pend_h_mal_estado', '24', 'H8'),
  ('vig_conf_h_corte', '24', 'H8: vigencia desde la última confirmación'),
  ('vig_conf_h_protesta', '24', 'H8'),
  ('vig_conf_h_viento', '12', 'H8'),
  ('vig_conf_h_lluvia', '12', 'H8'),
  ('vig_conf_h_nieve', '12', 'H8'),
  ('vig_conf_h_mal_estado', '720', 'H8: 30 días o hasta reparación'),
  ('vig_fuente_estructural_dias', '30', 'H2: días que una noticia de mal estado pinta el tramo'),
  ('coincidencia_km', '2', 'H4: distancia máxima para que dos reportes sean el mismo evento'),
  ('liberaciones_min', '2', 'H5: choferes distintos para cerrar un evento'),
  ('pen_min_viento', '30', 'H8: minutos extra en la ruta'),
  ('pen_min_lluvia', '30', 'H8'),
  ('pen_min_nieve', '30', 'H8'),
  ('pen_min_mal_estado', '20', 'H8'),
  ('pen_min_amarillo', '10', 'H8: incertidumbre de un tramo amarillo'),
  ('tiempo_extra_aceptable_min', '45', 'H1: aviso si la alternativa supera este extra'),
  ('falla_repetida_min', '2', 'H10: registros del mismo componente'),
  ('falla_repetida_dias', '180', 'H10: ventana (6 meses)'),
  ('pts_falla_base', '40', 'H10'),
  ('pts_falla_extra', '10', 'H10: por cada registro sobre el mínimo'),
  ('pts_falla_tope', '60', 'H10'),
  ('pts_dano_abierto', '30', 'H10: por componente'),
  ('pts_faltante', '20', 'H10'),
  ('pts_faltante_critico', '25', 'H10: matafuego o botiquín'),
  ('pts_item_bloqueante', '40', 'UNIFICADO: frenos, luces o neumáticos con falla; además bloquea la salida'),
  ('doc_ventana_dias', '30', 'H11: reemplaza "antes del próximo servicio"'),
  ('pts_doc_por_vencer', '15', 'H10'),
  ('pts_doc_vencido', '40', 'H10: además bloquea la salida'),
  ('km_servicio_1', '15000', 'H10'),
  ('pts_km_1', '10', 'H10'),
  ('km_servicio_2', '20000', 'H10'),
  ('pts_km_2', '20', 'H10'),
  ('banda_revisar_ya', '60', 'H10: desde acá, revisar antes del próximo viaje'),
  ('banda_proximo_servicio', '30', 'H10: desde acá, revisar en el próximo servicio');
