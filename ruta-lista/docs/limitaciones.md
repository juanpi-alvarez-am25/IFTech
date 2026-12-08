# Limitaciones

> Responsable: Juan Alvarez. Decirlas antes de que las pregunte el jurado suma credibilidad.

## Del alcance

- **Sin login.** La identidad se elige con un selector (H19).
- **Sin señal simulado.** En la demo lo hace el servidor; en producción lo haría el celular con almacenamiento local (H14).
- **5 o 6 tramos y 2 destinos.** No es una red vial completa (TODO Julieta: confirmar cantidad final).
- **Mapa sin tiles** por defecto para no depender de internet (H7).

## De los datos

- Las noticias son reales y con fecha real; se usan como antecedentes, no como estado de hoy (H2).
- Los reportes de choferes de la demo son simulados.
- Los registros de unidades son ficticios, armados en formato disperso a propósito (TODO Santino).

## De la IA

- Puede equivocarse: por eso hay validación humana (H13), listas cerradas y plan B sin IA.
- TODO (Bryan): anotar acá el acierto medido en el set de referencia.

## Supuestos a validar

- Umbrales y vigencias (H8), pesos de L05 (H10), ventana de 30 días para documentos (H11), 45 min de tiempo extra aceptable.
