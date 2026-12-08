# RC2 — revisión 2.0 del instrumento responsivo

## Antecedentes
El 8 de diciembre de 2026, las ejecuciones `390x844_20261208_110525_196388` y `1440x900_20261208_110528_603360` terminaron con `fallida catálogo: Error`. Ambas informaron restauración de stock a 20. Se conservan íntegramente como fallos observados. No se ha inspeccionado todavía su registro detallado o captura.

## Defecto reproducible del instrumento (INC-009 propuesta)
El selector original `[data-categoria="ramos"]` coincide con el botón de filtro y con cada tarjeta de dicha categoría. Playwright exige un elemento único para `click()`. En Chromium, con HTML, CSS y JavaScript del catálogo RC2 y tres productos sintéticos (dos ramos y una caja), se reprodujo `strict mode violation` en 390x844 y 1440x900. El selector corregido `[data-filter-bar] button[data-categoria="ramos"]` encontró un botón único, el filtro dejó solo tarjetas de ramos y el ancho medido del documento fue 390 y 1440 respectivamente. Fuentes externas no cargadas; no es una ejecución contra Docker ni demuestra por sí sola la causa exacta de los dos registros locales.

## Revalidación
Se incorpora `docs/unidad3/validar_responsivo_rc2_rev2.py` como instrumento complementario, fuera de los directorios de código sujetos a la huella de RC2. No sobrescribir el script original ni `evidencias/campana_RC2/inicio.json`; no reconstruir Docker. El instrumento comprueba la misma línea base antes y después, registra su propia revisión y SHA-256, conserva los objetivos de la prueba y detalla pasos del catálogo. No relaja la medición de ancho ni utiliza ocultamiento de desbordamiento.

Desde la raíz del proyecto:

```powershell
python docs/unidad3/validar_responsivo_rc2_rev2.py
```

Las nuevas carpetas con timestamp de `evidencias/responsivo_RC2/` no sustituyen las anteriores. Si hay un fallo, revisar `registro.json`, `error.png`, las mediciones disponibles y el stock. No almacenar contraseñas, JWT o excepciones completas. La revisión de evidencias y la ejecución de las suites integrales de RC2 siguen pendientes.
