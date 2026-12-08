# Cierre de campaña (actualización documental 08-12-2026)

La campaña real terminó con 64/64 RUN favorables y las dos ejecuciones visuales rev. 2.0 favorables. El procedimiento original a continuación se conserva como histórico; el instrumento original de responsividad falló por un selector ambiguo probable y se revalidó con `docs/unidad3/validar_responsivo_rc2_rev2.py`. Para una instalación nueva consultar `reproduccion_independiente_RC2.md`. No iniciar ni sobrescribir la campaña histórica.

# U3-RC2 — INC-008 (corrección responsiva, pendiente de validación real)

## Alcance
Cambios funcionales de aplicación limitados a `frontend/css/style.css` y `frontend/mi-cuenta.html`: columnas de rejilla que pueden encogerse, texto largo que se ajusta, navegación móvil con menú accesible en Mi cuenta, búsqueda y formularios que no exceden el ancho. No se oculta overflow horizontal global. No se modifican backend, contratos, permisos, compose, secretos ni base de datos. Los cinco instrumentos conservan las aserciones anteriores y cambian sus etiquetas a U3-RC2. El control de RC2 usa directorio separado. No volver a ejecutar los controladores históricos RC1 contra RC2: conservar sus registros, resúmenes y complementos como resultados RC1.

## Comprobaciones del preparador
Sintaxis Python de nuevos scripts y de cinco instrumentos; prueba de maquetación aislada en Chromium con HTML/CSS locales, fuentes de reserva, sin HTTP real, con datos sintéticos inyectados (no es prueba de integración). En RC1, el ancho del resumen de confirmación con correo largo fue 611 px para viewport 390 px; en RC2 fue 390 px. Las siete páginas (inicio, catálogo, cuenta, pedido, confirmación, historial, administración) se ajustaron a 320, 390, 768, 1024 y 1440 px (35 combinaciones), incluidos menú abierto y panel de búsqueda donde existen. Se comprobó el botón nuevo de navegación mediante el JS existente. No se ha ejecutado contra el Docker del usuario; los resultados reales deben generarse y revisarse.

## Procedimiento
1. Conservar `evidencias/`, `secrets/` y los volúmenes. No regenerar secretos. Guardar previamente el ZIP de `evidencias/complementos_RC1/` para revisión. Aplicar el parche y reconstruir solo frontend:
```powershell
docker compose -p flor-vida-u3-test config --quiet
docker compose -p flor-vida-u3-test up -d --build --no-deps frontend
python scripts/control_rc2.py iniciar
python scripts/validar_responsivo_rc2.py
```
El control verifica huellas del backend/infraestructura y las imágenes no frontend contra RC1, así como los bytes servidos de los dos archivos modificados frente al código local. Registra una nueva línea base. No sobrescribe el inicio de RC2. El instrumento responsivo comprueba el ancho real del documento y el control inspeccionado, abre menú/búsqueda, usa cuenta ficticia nueva, pedido real, pago simulado, cancelación y roles admin/employee. Usa dos viewports, guarda capturas de viewport y mediciones en `evidencias/responsivo_RC2/`. Revisar capturas, comprobar que textos/acciones son legibles, que navegación y mensajes no se solapan y registrar revisión manual; no certifica todos los tamaños ni un dispositivo físico. Detenerse ante cualquier fallo o restauración fallida. No compartir secretos.

2. Cuando UI01–UI05 resulten favorables, ejecutar las seis suites para obtener 64 registros de una misma versión RC2. Esto conserva la cobertura completa de la rúbrica; no se reetiquetan los RUN previos. Ejecutar secuencialmente; detenerse ante fallos.
```powershell
python scripts/validar_catalogo_i1.py
python scripts/validar_cuenta_i2.py
python scripts/validar_compra_i3.py
python scripts/validar_admin_i4.py
python scripts/validar_admin_i4.py --viewport movil
python scripts/validar_seguridad_i5.py
python scripts/control_rc2.py resumen
```
Las pruebas complementarias RC1 son evidencia histórica de backend sin cambios y no deben presentarse como nuevas ejecuciones RC2. Para el informe final revisar si requieren revalidación adicional según criterio de aceptación (roles y persistencia, eventos). C12 logs agregados no contienen IDs individuales; correspondencia por event_id en outbox/almacenamiento y deltas.

## Cierre
Los resultados y el logro demostrado siguen pendientes de revisión. Conservar todos los RUN originales, el informe RC1 y los controles de integridad. No editar registros para corregir fallos. El control compara código, estado e imágenes en los momentos de control; no sustituye revisión de artefactos ni garantiza seguridad de producción.
