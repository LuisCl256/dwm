# U3-I4.1 — corrección de integración y pruebas

## INC-005 — Analytics
- Origen: RUN099, RUN092 y RUN100 fallidas; RUN091 pendiente de revisar. Ambos servicios siguieron activos durante las suites. No se demuestra aún recuperación.
- Causa estática confirmada: gateway.py exige que el primer segmento de `path` sea `analytics`, y reenvía `/{path}` al servicio. Analytics expone `/analytics/summary` y `/analytics/products/top`. Las rutas antiguas `/api/analytics/summary` y `/api/analytics/products/top` incumplen el contrato y reciben 404. Se corrigen a `/api/analytics/analytics/summary` y `/api/analytics/analytics/products/top?limit=20` en la interfaz, suite y documentación. No se amplían permisos ni se modifica el backend.
- Revalidación: P27 y P28 en escritorio y móvil. Conservar registros anteriores; cerrar incidencia solo después de corroborar evidencias nuevas.

## INC-006 — P20
- Origen: RUN093 y RUN101, TimeoutError. Causa de ejecución aún no confirmada. En código se detectó que login() consulta is_enabled() inmediatamente tras navegar, mientras el perfil puede estar cargando y el botón de logout deshabilitado. Eso permite omitir logout y esperar un formulario oculto.
- Corrección: esperar formulario visible o logout habilitado, cerrar sesión explícitamente, esperar formulario visible y luego autenticar cliente. No se cambian roles ni expectativas 403/ausencia de efectos.
- Revalidación: P20 escritorio y móvil; conservar fallos originales.

## Versión y limitaciones
Aplicación U3-I4.1, suite administrativa revisión 1.2. Se añaden registros de estado de vista y etapas de diagnóstico. Los otros scripts conservan temporalmente sus etiquetas anteriores; antes de las pruebas finales se sincronizarán. No mezclar resultados de versiones. Comprobación sintáctica y contrato estático, sin ejecución Docker real. Los resultados anteriores siguen siendo preliminares. No se alteran criterios de aceptación ni se eliminan evidencias.
