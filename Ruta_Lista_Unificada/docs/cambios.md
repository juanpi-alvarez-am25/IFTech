# Registro de cambios

> Responsable: Pablo Ruiz Diaz (integrador). Se anota todo cambio al contrato de datos, a los umbrales o al alcance. Después de las 9:15 del miércoles, un cambio al contrato sin entrada acá no se mergea.

| Fecha y hora | Quién | Qué cambió | Por qué | Afecta a |
|---|---|---|---|---|
| 2026-12-07 | Juan | Estructura inicial del repo y docs | Tarjeta de tablero y repositorio | Todos |

## Versión unificada (usuarios y roles)

- Ingreso con usuario y contraseña; menú y permisos según rol (chofer / logística). `nucleo/auth.py`.
- Administración de logística: choferes y usuarios, unidades, locaciones y tramos con trazo. `nucleo/gestion.py`.
- Tablas nuevas: `usuario`, `sesion`, `operacion_sync`, `auditoria`. Columnas nuevas: `chofer.activo`, `unidad.activa`, cinco ítems mecánicos en `checklist`, `cola_local.uuid` y `cola_local.usuario_id`.
- Sin señal: cola y copia local por usuario, recibo de cada carga en la misma transacción (no duplica al reintentar), calculadora pura `nucleo/estado_tramo.py`.
- Checklist de 10 puntos: frenos, luces o neumáticos con falla bloquean la salida (supuesto).
- Fotos de evidencia en los reportes (PNG o JPG, hasta 5 MB). `nucleo/fotos.py`.
- Vencimientos de cualquier documento con `reglas_l05.registrar_documento`.
- Modo noche.
