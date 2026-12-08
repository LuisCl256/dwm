# U3-I2 — Cuenta, sesión y perfil

## Contrato y decisión de arquitectura
- Registro `POST /auth/register` (201), login `POST /auth/login` (200, JWT RS256 30 min), perfil `GET /api/clients/clients/me` y `PATCH /api/clients/clients/me` (200). El gateway consulta Auth y Clients verifica autorización y persiste en MongoDB. El frontend nunca muestra el JWT ni los hashes.
- Sesión compartida mediante `frontend/js/session.js`, `sessionStorage` por origen y pestaña. Conserva sesión al navegar/recargar; logout descarta la credencial local; un 401 de una llamada protegida normal limpia sesión. Los controles deliberados de token alterado no borran una sesión válida. La etiqueta de navegación es orientativa, no una decisión de autorización. El servidor verifica firma, vencimiento, emisor, audiencia y rol. El perfil se vuelve a consultar al regresar a Mi cuenta.
- Compromiso local: sessionStorage es accesible a JS y vulnerable a XSS; no usar cuentas reales. No se ofrece revocación centralizada ni refresh token. Logout local no invalida un token previamente copiado. Una implementación de producción exigiría HTTPS, cookie HttpOnly/Secure o BFF y controles CSRF/XSS. No se afirma seguridad integral. El token vencido puede quedar guardado hasta la siguiente solicitud protegida, que debe recibir 401; P18 genuino pendiente.
- Edición del perfil: nombre y teléfono (o null); correo de solo lectura. Validación de formato de teléfono chileno en Clients; errores 422 genéricos para evitar exponer entradas sensibles. No se implementa aún edición de direcciones. Los controles de acceso admin y JWT alterado conservan valor didáctico y son complementarios.
- Pedido y confirmación siguen sin integración en esta versión; no introducir información personal real. Los parámetros antiguos de URL se eliminarán en I3. Analítica, administrador de secretos y controles restantes pendientes.

## Aplicación incremental
1. Copiar el parche I2 en la raíz I1, conservar `secrets/`, `evidencias/` y volúmenes. Respaldar archivos modificados localmente antes de reemplazar.
2. `docker compose -p flor-vida-u3-test config --quiet`
3. `docker compose -p flor-vida-u3-test up -d --build --no-deps frontend gateway clients`
4. Abrir `http://127.0.0.1:8080/mi-cuenta.html`, Ctrl+F5. Registrar cuenta ficticia, iniciar sesión, navegar a catálogo y volver, editar nombre/teléfono, recargar y cerrar sesión.
5. `python scripts/validar_cuenta_i2.py` (Playwright y Chromium instalados). Ejecuta P13–P17 en escritorio 1440x900 y móvil emulado 390x844. Cada ejecución parte de contexto nuevo y cuenta única ficticia. Las cuentas se conservan para trazabilidad; para limpiar, restaurar instalación de prueba según procedimiento del equipo, no datos U2. No exporta contraseñas, JWT ni encabezados Authorization; captura cuerpos permitidos, omite mensajes de error del backend y enmascara contraseñas en capturas. Revisar archivos antes de compartir.
6. Regresión: `python scripts/validar_catalogo_i1.py` solo después de confirmar catálogo inicial sin cambios, y registrar esos nuevos RUN como versión I2 según nota de versión del script (actualizado en I2). No repetir borrando RUN existentes.

## Alcance de validación
P13–P17 planificados, no ejecutados aún contra Docker. Controles 403 de listado de clientes y 401 por firma modificada son adicionales y no completan P19/P20, que exigen pedidos y pagos. P18 requiere token genuino expirado y entorno controlado; no se sustituye por JWT manipulado. La prueba de persistencia de perfil usa nueva sesión y lectura independiente. Revisar trazas correlacionadas, capturas y resultados antes de concluir.
