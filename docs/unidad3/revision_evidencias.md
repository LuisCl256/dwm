# Revisión documental final — U3-RC2

Fecha de campaña: 08-12-2026, America/Santiago. Ejecuta Luis; revisión documental asistida, no una nueva ejecución del sistema.

## Integridad y alcance
- ZIP recibido: 3488 archivos no directorio; 249 registros RUN válidos, 2.730 JSON parseables y 498 PNG legibles. 2.360 archivos del paquete histórico RC1 comparados byte a byte, todos idénticos. Los 103 archivos complementarios coinciden con el ZIP previo.
- 68/68 huellas SHA-256 de código e instrumentos de RC2 coinciden con la reconstrucción. Las imágenes no frontend de RC2 coinciden con RC1 según los registros de inicio. Se verifica la huella propia del instrumento visual rev 2.0 en ambos registros.
- Búsqueda de patrones JWT completos, PEM privados y bcrypt en archivos textuales de evidencia: sin coincidencias. No implica una auditoría de seguridad exhaustiva.
- La aplicación no se reejecutó en Docker durante esta revisión. No se pueden verificar por sí solos los binarios ejecutados a partir de huellas de fuente e identificadores de imagen.

## Protocolo funcional
64 registros RUN186–249, 32 casos en escritorio y móvil emulado, todos favorables automáticamente. Se contrastaron controles concretos de los 64 RUN (HTTP, reservas, montos, persistencia, listas sin mutación, expiración, deltas, autorizaciones, correlación y sesión, según caso) con los JSON y trazas exportadas; sin discrepancias en los controles seleccionados. Los registros de UI se contrastan con capturas seleccionadas; no se afirma revisión manual de cada píxel o todos los posibles caminos. Ver `revision_documental_RC2.csv`.

## Complementos RC1
C08 conserva dos productos desactivados; C09_11 (dos viewports) confirma employee limitado a pedidos, cambio a preparando 200 y PATCH pago 403 sin mutación; C12 (dos viewports) registra eventos de outbox confirmados con consumidor detenido, recuperación con mismos event_id, deltas exactos y logs agregados de transporte (sin identificadores individuales en logs). Se conservan como evidencia RC1 de backend sin cambios. La corrección RC2 solo afecta `frontend/css/style.css` y `frontend/mi-cuenta.html`; la imagen de frontend es la única distinta respecto a RC1. No se atribuyen nuevas ejecuciones RC2 a los complementos.

## Responsividad
Los dos RUN visuales iniciales fallaron en catálogo antes de completar el protocolo; sus registros muestran los primeros cuatro controles de ancho favorables. Defecto de selector ambiguo reproducido aisladamente; la excepción exacta de los originales no se guarda. La rev 2.0 (sin cambio de aplicación) contiene 33 mediciones por viewport: 66/66 sin desborde, controles dentro de ancho y restauración stock 20. Se inspeccionaron visualmente capturas móviles seleccionadas (menús, catálogo/filtros, cuenta, confirmación con correo largo, historial, pedido con error, panel administrativo). El correo se ajusta al ancho y menú de cuenta es accesible. Las 116 capturas de los RUN de RC2 tienen ancho no superior al viewport registrado. No se prueba un teléfono físico ni todas las combinaciones de datos y tamaños. Las pruebas aisladas con fuentes de reserva a otros tamaños no se cuentan como pruebas reales.

## Juicio
14/14 requisitos funcionales acreditados en el alcance declarado, utilizando RC2 y complementos RC1 expresamente vinculados al backend idéntico. No equivale a una nota ni certificación de producción. Preservar originales y limitaciones de `conclusiones.csv`. No se requirieron cambios de aplicación adicionales.
