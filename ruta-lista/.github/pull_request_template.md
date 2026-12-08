## Qué hace este PR

Cierra #

## Checklist
- [ ] Corre local (`streamlit run dispositivo/app.py` o el test del módulo)
- [ ] No cambia el contrato de datos sin aviso (si lo cambia: avisé a Pablo y lo anoté en `docs/cambios.md`)
- [ ] Tests pasan (`pytest`)
- [ ] La lógica usa `reloj.ahora()` y no `datetime.now()`
- [ ] No sube claves (`.env` sigue fuera del repo)
- [ ] Solo toca la carpeta de mi módulo (o lo coordiné con su dueño)
