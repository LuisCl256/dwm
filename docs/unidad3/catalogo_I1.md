# U3-I1 — Integración incremental del catálogo

## Contrato y cambios

`GET http://127.0.0.1:8000/api/inventory/products` es público y devuelve un arreglo de productos activos: `id`, `nombre`, `categoria`, `precio` (entero CLP), `descripcion`, `imagen` (opcional), `color` (opcional), `stock` (entero no negativo), `activo` (true). Los nombres, precios, descripciones y stock vienen exclusivamente de Inventory; las categorías conocidas conservan las etiquetas de la interfaz. El frontend anterior usaba `desc` en lugar de `descripcion`, no mostraba stock y tenía un arreglo local.

- Sin fallback de productos: carga, catálogo vacío, filtro vacío, error de red/HTTP/contrato y reintento explícito. Cada recarga consulta de nuevo el backend. El tiempo máximo de espera del cliente es 16 segundos (protección de interfaz, no objetivo de rendimiento).
- Las tarjetas usan `textContent`, colores validados y rutas de imagen locales restringidas; el botón de producto agotado queda deshabilitado.
- Gateway devuelve la referencia `X-Request-ID` también cuando no puede conectar al servicio; Inventory registra esa referencia y el número de documentos devueltos, sin datos sensibles.
- Se preserva el formulario de pedido B1 y el contador simulado para el siguiente incremento: selección incluye `product_id` y los parámetros visuales de compatibilidad. Todavía NO crea pedidos reales; no usar el formulario con datos personales reales. I3 eliminará el uso de importes de URL y la confirmación simulada.
- No se modifica Compose ni la lógica de negocio de Inventory. Los filtros se aplican en cliente sobre la respuesta real, sin solicitudes adicionales.

## Aplicación de la actualización (sobre U3-B1)

Conservar carpeta y secretos del proyecto U3-B1 y el nombre `flor-vida-u3-test`. Extraer el parche en esa carpeta, reemplazando solo los archivos incluidos. Desde la raíz:

```powershell
docker compose -p flor-vida-u3-test config --quiet
docker compose -p flor-vida-u3-test up -d --build --no-deps frontend inventory gateway
docker compose -p flor-vida-u3-test ps -a
docker compose -p flor-vida-u3-test port frontend 80
docker compose -p flor-vida-u3-test port gateway 8000
Invoke-RestMethod http://127.0.0.1:8000/health
(Invoke-RestMethod http://127.0.0.1:8000/api/inventory/products).Count
```

No regenerar secretos ni eliminar volúmenes. Los 14 servicios deben estar arriba; `mongo_provision` es una tarea de una sola ejecución. Para inspeccionar su código de salida: `docker compose -p flor-vida-u3-test ps -a mongo_provision`. Si falla la publicación de puertos, comprobar `docker ps` y no detener otros servicios sin identificarlos.

## Control preliminar de interfaz

`tests/frontend/catalogo_dom.py` ejecuta el código real de renderizado con `fetch` sustituido por respuestas de prueba. Se ejecutó en Chromium 144.0.7559.96, en 1440×900 y 390×844; resultados en `evidencias/diagnostico_i1/control_dom.txt`. No prueba HTTP, CORS, Docker, MongoDB, navegación ni persistencia. Dos intentos de abrir una página por HTTP desde el entorno de desarrollo asistido fueron bloqueados por política del navegador (`ERR_BLOCKED_BY_ADMINISTRATOR`); el segundo registro se conserva. `tests/frontend/catalogo_aislado.py` es una prueba opcional más amplia con servidor estático y respuestas HTTP interceptadas; no completada en este entorno. Ninguno cuenta para P01–P03.

## Validación real P01–P03 (antes de pasar a I2)

Revisar protocolo v1.0 con el equipo, confirmar catálogo inicial limpio (9 activos, stock 20) y registrar versión, ejecutor, hora ISO y navegador. Repetir los tres escenarios con viewport escritorio 1440×900 y móvil emulado 390×844. No se requiere borrar la base: las pruebas del catálogo no mutan datos; comprobar precondiciones antes de cada recorrido y limpiar filtros. El script `scripts/validar_catalogo_i1.py` automatiza los escenarios en el navegador contra Docker real, con una caída de Inventory controlada en cada viewport. Usarlo únicamente contra el proyecto ficticio `flor-vida-u3-test` ya iniciado; no sobre U2. Instalar Playwright una sola vez:

```powershell
python -m pip install playwright
python -m playwright install chromium
python scripts/validar_catalogo_i1.py
```

Alternativa manual:

1. P01: abrir `http://127.0.0.1:8080/catalogo.html`, F12 > Red/Network, recargar sin caché, comprobar GET 200, nueve tarjetas, Aurora $18.990, stock 20. Comparar con `Invoke-RestMethod http://127.0.0.1:8000/api/inventory/products/ramo-aurora`. Registrar cabecera `X-Request-ID`, captura, respuesta y logs del mismo ID.
2. P02: escribir `zz-no-existe-987`; capturar mensaje vacío; limpiar, seleccionar Ramos y verificar tres productos. Comparar con `Invoke-RestMethod 'http://127.0.0.1:8000/api/inventory/products?category=ramos'`. La búsqueda y filtro son locales sobre los datos de P01, no generan otro GET. Registrar el ID de la carga de la página de esta ejecución.
3. P03: `docker compose -p flor-vida-u3-test stop inventory`; recargar catálogo, conservar captura, respuesta 502/ID y logs. No debe mostrar productos obsoletos. `docker compose -p flor-vida-u3-test start inventory`; esperar a que GET responda 200; pulsar Reintentar; conservar respuesta, captura y logs. Verificar nueve productos. Asegurar Inventory iniciado incluso si la prueba falla. No hacer esto si otra persona usa el entorno de prueba.
4. Logs: `docker compose -p flor-vida-u3-test logs --no-color --tail 100 gateway inventory` y conservar solo líneas pertinentes al ID. No compartir secretos, tokens ni cabeceras de autenticación. Repetir en móvil emulado, con dimensiones registradas.

Los resultados solo se contabilizan al ejecutar y revisar la evidencia; P01–P03 permanecen no ejecutadas hasta entonces. Repetir en la versión final y conservar resultados I1 separados. El script guarda registros JSON y capturas en `evidencias/RUNnnn`; revisar y trasladar resultados al índice y matriz CSV. No afirmar seguridad general ni rendimiento a partir de estos casos.
