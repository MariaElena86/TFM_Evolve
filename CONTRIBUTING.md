# Contribuir

1. Crea una rama de trabajo y describe el objetivo del cambio.
2. Instala el proyecto con `python -m pip install -e ".[test]"`.
3. Ejecuta `ruff check src app scripts tests` y `pytest -q`.
4. No añadas datos privados, credenciales ni datos de terceros sin comprobar licencia.
5. Mantén Bronze inmutable; documenta el esquema y la procedencia de datos.
6. Cambios de etiquetas, features o validación deben incluir pruebas y actualizar `docs/entregas/`.
7. Los notebooks sirven para explorar; el código reutilizable debe vivir en `src/acciguard/`.
