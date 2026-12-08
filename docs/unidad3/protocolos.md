# Protocolo de validación — v1.0 (U3-B1)

Diseño previo a la integración. Los criterios son objetivos de la versión integrada, no resultados de U3-B0. Revisar y aprobar entre integrantes antes de ejecutar; registrar cambios en bitácora. No cambiar criterios para ocultar fallos. No se evalúa rendimiento; los 60 s de P27 son una ventana diagnóstica local, no un SLA.

## Preparación común

- Entorno aislado `flor-vida-u3-test` mediante Compose, sin datos reales ni otras instalaciones en los puertos 8000/8080. Registrar versión exacta, navegador, zona horaria America/Santiago, ejecutor y fecha/hora real. Usar la versión que se está validando; el protocolo se conserva como v1.0.
- Restaurar datos de prueba antes de cada caso independiente o grupo que declare una dependencia. P04→P08→P10 puede ejecutarse como cadena; P13→P15→P32 como otra. Para los demás preparar sus precondiciones explícitas mediante UI integrada o fixtures documentados; no atribuir los datos de preparación al resultado de la prueba.
- Cliente A: Cliente Prueba A, `cliente.a@example.com`, teléfono `+56912345678`, dirección `Calle Ficticia 123`; cliente B: Cliente Prueba B, `cliente.b@example.com`. Admin `admin.u3@example.com`, empleado `empleado.u3@example.com`. Usar contraseñas ficticias de mínimo 12 caracteres elegidas localmente; no escribirlas en evidencias. Crear personal con CLI privado; clientes por registro. Fecha de entrega: mañana en Chile al ejecutar.
- Catálogo limpio: 9 productos activos, stock 20 cada uno; Aurora 18990 CLP. Confirmar antes de la prueba. Si no coincide, marcar bloqueada hasta restaurar o justificar un protocolo nuevo. Identificadores de pedido/pago se obtienen de respuestas reales; nunca inventarlos.
- Escritorio 1440×900; móvil emulado 390×844. Ejecutar cada recorrido crítico dos veces desde estado inicial controlado: una ejecución escritorio y otra móvil; repetir sus escenarios en ambas, incluyendo controles negativos y recuperación cuando aplican. Para las pruebas complementarias, al menos una ejecución y regresión de las afectadas; repetir controles de interfaz si cambian diseño.
- Los pasos directos HTTP son controles complementarios (por ejemplo, roles o GraphQL excedido), no sustituyen la acción inicial desde frontend. Si una función aún no existe, registrar no ejecutada o bloqueada según corresponda. No llamar aprobación a una mera respuesta HTTP exitosa.
- Cada ficha hereda esta preparación. Antes de ejecutar, anotar versión, rol, sesión, datos exactos y estado de dependencias. Capturar interfaz (cuando aplica), método/ruta/status y campos mínimos saneados, X-Request-ID o ID del recurso, logs pertinentes y comprobación independiente indicada. No guardar HAR bruto, cookies, Authorization, contraseñas, tokens, valores de secretos o datos personales reales. Si una correlación falta, registrar limitación.
- Estado: Aprobada si se cumplen todos los criterios observables de esa prueba; Fallida si alguno no se cumple; Bloqueada si una precondición impide ejecutarla; No ejecutada si no se intentó. Conservar observaciones originales. Los controles de rechazo esperados cuentan como aprobados solo si la denegación y ausencia de efectos se comprueban.

## Fichas de pruebas

### P01 — Catálogo real

- Identificación: R01 / F01 / CA01; Crítico lectura · éxito.
- Rol: Visitante.
- Precondiciones: Catálogo inicial limpio (9 productos activos, stock 20).
- Procedimiento: Abrir catálogo; localizar Ramo Aurora; recargar.
- Resultado esperado: GET 200; 9 productos; Aurora $18.990 y stock 20; sin datos locales de reemplazo.
- Verificación independiente: GET producto y lista desde Gateway; comparar valores con la pantalla.
- Restauración: Sin mutación.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P02 — Filtro vacío

- Identificación: R01 / F01 / CA01; Crítico lectura · límite.
- Rol: Visitante.
- Precondiciones: Catálogo inicial.
- Procedimiento: Buscar zz-no-existe-987; limpiar búsqueda; seleccionar ramos.
- Resultado esperado: Mensaje vacío sin error; al limpiar aparecen 9; ramos contiene 3 productos.
- Verificación independiente: GET lista y GET con category=ramos si aplica; comparar filtro con datos.
- Restauración: Limpiar filtros.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P03 — Inventory indisponible y recuperación

- Identificación: R01 / F01 / CA01; Crítico lectura · fallo/recuperación.
- Rol: Visitante.
- Precondiciones: Catálogo inicial; operador disponible.
- Procedimiento: Detener inventory; abrir o recargar catálogo; guardar error; iniciar inventory; esperar salud; reintentar.
- Resultado esperado: Respuesta 502 o fallo controlado; mensaje y reintento; no presentar catálogo obsoleto como actual; recuperación 200.
- Verificación independiente: Logs de Gateway/Inventory y GET después de recuperar.
- Restauración: Iniciar inventory; verificar salud.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P04 — Pedido real con dos unidades

- Identificación: R04 / F04 / CA04; Crítico compra · éxito.
- Rol: Cliente A.
- Precondiciones: A autenticado; Aurora stock 20.
- Procedimiento: Abrir catálogo; seleccionar Aurora; cantidad 2; completar datos A y fecha mañana; enviar una vez; abrir confirmación y recargar.
- Resultado esperado: POST 201; total 37980 CLP, recibido, número real; stock 18; pedido persiste y datos personales no aparecen en URL.
- Verificación independiente: GET pedido propio; GET producto; contar pedido y reserva vinculados.
- Restauración: Restaurar entorno antes del siguiente caso independiente.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P05 — Stock insuficiente

- Identificación: R04 / F04 / CA04; Crítico compra · rechazo.
- Rol: Cliente A.
- Precondiciones: Aurora stock 20.
- Procedimiento: Intentar comprar 21 unidades; enviar si UI permite; si UI bloquea, complementar con petición controlada autenticada del mismo contrato.
- Resultado esperado: UI rechaza o informa falta de stock; backend rechaza (409); sin pedido ni reducción de stock.
- Verificación independiente: GET lista propia y producto antes/después; reserva no aplicada.
- Restauración: Restaurar entorno si hubo mutación inesperada.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P06 — Reintento idempotente

- Identificación: R04 / F04 / CA04; Crítico compra · recuperación.
- Rol: Cliente A.
- Precondiciones: Aurora stock 20; clave de operación nueva; mecanismo a implementar.
- Procedimiento: Simular pérdida de respuesta después de enviar 2 unidades o repetir la misma solicitud desde acción de reintento; conservar clave y cuerpo.
- Resultado esperado: Un solo pedido, mismo ID o recuperación explícita; stock 18; ninguna segunda reserva.
- Verificación independiente: Comparar clave/ID, GET listado y stock; comprobar número de reservas.
- Restauración: Restaurar entorno.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P07 — Validación de datos

- Identificación: R04 / F04 / CA04; Complementaria.
- Rol: Cliente A.
- Precondiciones: Stock 20; sesión válida.
- Procedimiento: Ingresar teléfono 123, fecha ayer o cantidad cero; corregir cada dato sin enviar compra válida. Complementar con peticiones directas si UI bloquea.
- Resultado esperado: Validación visible y backend 422 si se envía; no se crean pedidos ni se altera stock.
- Verificación independiente: GET lista y producto antes/después.
- Restauración: Limpiar formulario.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P08 — Pago pendiente persistente

- Identificación: R05 / F05 / CA05; Crítico compra · éxito.
- Rol: Cliente A.
- Precondiciones: Pedido propio creado según P04; sin pago.
- Procedimiento: Abrir confirmación; crear pago simulado; recargar.
- Resultado esperado: POST 201; pago pendiente, monto 37980 CLP, moneda CLP, sin datos de tarjeta.
- Verificación independiente: GET payments/by-order/{numero}; comparar número e importe.
- Restauración: Restaurar entorno.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P09 — Pago duplicado

- Identificación: R05 / F05 / CA05; Crítico compra · límite.
- Rol: Cliente A.
- Precondiciones: Pedido con pago pendiente.
- Procedimiento: Reintentar creación del pago desde pantalla o repetir petición si UI evita duplicado.
- Resultado esperado: Se recupera pago existente o rechazo 409 comprensible; solo un pago por pedido.
- Verificación independiente: GET pago y listado propio; conteo por pedido.
- Restauración: Restaurar entorno.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P10 — Agregación GraphQL

- Identificación: R06 / F06 / CA06; Crítico compra · éxito.
- Rol: Cliente A.
- Precondiciones: Pedido propio y pago creados.
- Procedimiento: Abrir confirmación; consultar resumen y recargar.
- Resultado esperado: POST /graphql 200 sin errors; orderOverview contiene pedido y pago con estados/importe correctos.
- Verificación independiente: GET Orders y Payments por separado; correlacionar mismo número.
- Restauración: Sin mutación.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P11 — Fallo de Payments en GraphQL

- Identificación: R06 / F06 / CA06; Crítico compra · fallo/recuperación.
- Rol: Cliente A.
- Precondiciones: Pedido y pago existentes.
- Procedimiento: Detener payments; recargar resumen; registrar mensaje; reiniciar payments; reintentar.
- Resultado esperado: GraphQL errors o fallo HTTP; UI no confunde fallo con ausencia legítima de pago; recuperación muestra pago.
- Verificación independiente: Logs de GraphQL/Payments y GET pago antes/después.
- Restauración: Reiniciar payments; verificar salud.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P12 — Límite GraphQL

- Identificación: R06 / F06 / CA06; Crítico compra · límite.
- Rol: Cliente A.
- Precondiciones: Sesión válida; resumen abierto.
- Procedimiento: Ejecutar desde UI una consulta normal; en control automatizado del mismo Gateway enviar consulta con 11 alias de products.
- Resultado esperado: Consulta normal aceptada; consulta excedida rechazada con errors o 4xx; no se presenta data como válida.
- Verificación independiente: Guardar respuestas saneadas; confirmar ausencia de resultado válido.
- Restauración: Sin mutación.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P13 — Registro e inicio válido

- Identificación: R02 / F02 / CA02; Crítico identidad · éxito.
- Rol: Visitante/A.
- Precondiciones: Correo ficticio A no existe.
- Procedimiento: Registrar A; iniciar sesión; abrir perfil.
- Resultado esperado: Registro 201 y login 200, role client; perfil coincide; sin hash ni token en evidencias.
- Verificación independiente: GET /clients/me autenticado; verificar cuenta por ID.
- Restauración: Restaurar o usar identidad nueva.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P14 — Credenciales incorrectas

- Identificación: R02 / F02 / CA02; Crítico identidad · rechazo.
- Rol: Visitante.
- Precondiciones: A existe; sesión cerrada.
- Procedimiento: Intentar login de A con contraseña distinta; abrir vista protegida.
- Resultado esperado: 401, mensaje genérico, ninguna sesión autorizada.
- Verificación independiente: GET /clients/me sin sesión devuelve 401.
- Restauración: Cerrar sesión/limpiar estado.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P15 — Editar perfil propio

- Identificación: R03 / F03 / CA03; Crítico identidad · éxito.
- Rol: Cliente A.
- Precondiciones: A autenticado, teléfono inicial conocido.
- Procedimiento: Cambiar nombre a Cliente A Editado y teléfono a +56911112222; guardar; recargar.
- Resultado esperado: PATCH 200; datos nuevos persistentes; sin campos sensibles.
- Verificación independiente: GET /clients/me en nueva sesión.
- Restauración: Restaurar perfil o entorno.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P16 — Perfil inválido

- Identificación: R03 / F03 / CA03; Complementaria.
- Rol: Cliente A.
- Precondiciones: Perfil válido.
- Procedimiento: Intentar nombre de un carácter; complementar con PATCH inválido si UI bloquea.
- Resultado esperado: UI valida; backend 422 ante solicitud inválida; perfil sin cambios.
- Verificación independiente: GET perfil antes/después.
- Restauración: Restaurar formulario.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P17 — Acceso sin sesión y logout

- Identificación: R13 / F13 / CA13; Crítico identidad · rechazo.
- Rol: Visitante/A.
- Precondiciones: A autenticado inicialmente.
- Procedimiento: Cerrar sesión; abrir vista protegida por URL y recargar; intentar GET protegido sin token.
- Resultado esperado: UI solicita login; GET 401; sin perfil residual ni acceso protegido.
- Verificación independiente: Registro de Gateway y control HTTP sin credenciales.
- Restauración: Iniciar sesión si se requiere.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P18 — Sesión expirada

- Identificación: R13 / F13 / CA13; Crítico identidad · recuperación.
- Rol: Cliente A.
- Precondiciones: Gateway recreado temporalmente con TTL 20 s en entorno ficticio; JWT genuino obtenido mediante login.
- Procedimiento: Iniciar sesión en entorno de prueba con TTL reducido; esperar expiración; recargar perfil; iniciar sesión nuevamente.
- Resultado esperado: 401 al expirar; UI elimina estado protegido y solicita login; nueva sesión funciona.
- Verificación independiente: Registro de tiempos y 401, sin token; GET perfil tras relogin.
- Restauración: Restaurar TTL normal; reiniciar gateway.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P19 — Aislamiento entre clientes

- Identificación: R13 / F13 / CA13; Crítico identidad · rechazo.
- Rol: Clientes A/B.
- Precondiciones: A posee pedido/pago; B autenticado, ID de A conocido en fixture.
- Procedimiento: Desde B abrir detalle/URL de pedido de A; controlar GET pedido y pago y GraphQL orderOverview; intentar PATCH cancelar ajeno mediante control HTTP.
- Resultado esperado: 403 o rechazo sin datos ajenos; GraphQL errors sin resumen; pedido y stock sin modificaciones.
- Verificación independiente: GET como A antes/después, comparar estado y stock.
- Restauración: Cerrar sesión B.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P20 — Rol insuficiente

- Identificación: R13 / F13 / CA13; Crítico identidad · rechazo.
- Rol: Cliente A.
- Precondiciones: Producto activo; pago pendiente; sesión client.
- Procedimiento: Abrir administración; intentar POST producto y PATCH pago mediante control HTTP autenticado si UI no ofrece acciones.
- Resultado esperado: UI restringida; backend 403 en ambas; inventario y pago intactos.
- Verificación independiente: GET producto y pago autorizado antes/después.
- Restauración: Cerrar vista.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P21 — Historial y cancelación propia

- Identificación: R07 / F07 / CA07; Complementaria.
- Rol: Cliente A.
- Precondiciones: Pedido recibido, 2 unidades reservadas, sin pago.
- Procedimiento: Abrir historial; cancelar pedido propio; recargar; intentar cancelar otra vez.
- Resultado esperado: Pedido cancelado; stock vuelve de 18 a 20 una vez; segundo intento no vuelve a incrementar.
- Verificación independiente: GET pedido y producto; comprobar estado de reserva.
- Restauración: Restaurar entorno.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P22 — CRUD de producto

- Identificación: R08 / F08 / CA08; Complementaria.
- Rol: Admin.
- Precondiciones: ID ramo-prueba-u3 no existe.
- Procedimiento: Crear producto de prueba, precio 1000, stock 3; listar; editar precio 1500; desactivar; abrir catálogo visitante.
- Resultado esperado: POST 201; PATCH 200; DELETE 200; producto ya no aparece públicamente; sin eliminar historial.
- Verificación independiente: GET producto tras creación/edición y 404 tras desactivación; consulta persistencia controlada.
- Restauración: Restaurar entorno (ID desactivado no reutilizable sin reactivar).
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P23 — Transición de pedido

- Identificación: R09 / F09 / CA09; Complementaria.
- Rol: Employee/admin.
- Precondiciones: Pedido recibido.
- Procedimiento: Abrir gestión; cambiar a preparando; intentar entregado directo; cambiar a despachado y entregado.
- Resultado esperado: Cambios válidos persistentes; salto preparando→entregado 409; sin modificación en rechazo.
- Verificación independiente: GET pedido tras cada acción.
- Restauración: Restaurar entorno.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P24 — Gestión y desactivación de cliente

- Identificación: R10 / F10 / CA10; Complementaria.
- Rol: Admin / B.
- Precondiciones: B activo, no usar A.
- Procedimiento: Listar clientes, consultar B, desactivar B; cerrar sesión e intentar login de B.
- Resultado esperado: Lista/detalle sin password_hash; DELETE 200; login de B 401.
- Verificación independiente: GET B como admin confirma activo=false; verificar rechazo login.
- Restauración: Restaurar entorno.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P25 — Aprobar pago una sola vez

- Identificación: R11 / F11 / CA11; Complementaria.
- Rol: Admin.
- Precondiciones: Pago pendiente de pedido propio A.
- Procedimiento: Listar pagos; aprobar; recargar; intentar resolver nuevamente.
- Resultado esperado: PATCH 200 aprobado; segundo intento no modifica (409 si se envía); importe intacto.
- Verificación independiente: GET pago por ID; contar evento payment.approved asociado.
- Restauración: Restaurar entorno.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P26 — Rechazar pago

- Identificación: R11 / F11 / CA11; Complementaria.
- Rol: Admin.
- Precondiciones: Otro pago pendiente.
- Procedimiento: Listar pagos; rechazar; recargar.
- Resultado esperado: PATCH 200 rechazado; sin evento payment.approved para ese pago.
- Verificación independiente: GET pago y consulta de eventos por número.
- Restauración: Restaurar entorno.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P27 — Analítica y recuperación asincrónica

- Identificación: R12 / F12 / CA12; Complementaria.
- Rol: Admin.
- Precondiciones: Entorno limpio; obtener métricas iniciales.
- Procedimiento: Detener analytics_consumer; crear pedido de 2 Aurora y aprobar pago; observar panel; iniciar consumidor; refrescar periódicamente hasta 60 s (ventana de observación, no SLA).
- Resultado esperado: Panel muestra métricas asincrónicas; tras recuperación +1 pedido, +1 aprobado, +37980 en importes correspondientes y +2 unidades Aurora; sin duplicar eventos. Si no converge, registrar resultado.
- Verificación independiente: GET summary/top y eventos por ID; logs productor/consumidor.
- Restauración: Reiniciar consumidor y restaurar entorno.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P28 — Fallo de Analytics

- Identificación: R12 / F12 / CA12; Complementaria.
- Rol: Admin.
- Precondiciones: Panel con sesión válida.
- Procedimiento: Detener analytics; recargar; iniciar servicio; reintentar.
- Resultado esperado: Mensaje comprensible, sin sustituir fallo por métricas cero; recuperación con datos reales.
- Verificación independiente: GET summary y logs; 502 durante fallo y 200 al recuperar.
- Restauración: Reiniciar analytics.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P29 — Aislamiento y rutas internas

- Identificación: R14 / F14 / CA14; Complementaria.
- Rol: Operador / visitante.
- Precondiciones: Compose iniciado.
- Procedimiento: Abrir catálogo desde frontend; inspeccionar puertos/redes; probar Gateway /api/inventory/internal/reserve y acceso a puerto no publicado.
- Resultado esperado: Solo 8000/8080 ligados a localhost; cuatro redes internas (incluida private_secrets en I5); ruta interna rechazada 404; sin puerto privado publicado.
- Verificación independiente: docker compose ps y docker network inspect (solo campos de red); respuestas HTTP.
- Restauración: Sin mutación.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P30 — Recuperación de secretos autorizada

- Identificación: R14 / F14 / CA14; Complementaria.
- Rol: Operador.
- Precondiciones: Administrador dedicado I5 activo; identidades por proceso configuradas.
- Procedimiento: Ejecutar login y pedido desde UI; verificar acceso autorizado de servicios a sus secretos; probar identidad sin permiso mediante control de prueba; no imprimir valores.
- Resultado esperado: Flujo real usa recuperación autorizada; acceso no autorizado denegado; ningún secreto en respuesta/log/export.
- Verificación independiente: Auditoría por nombre de secreto/identidad/resultado, nunca valor; verificar aislamiento.
- Restauración: Restaurar configuración normal.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P31 — Trazabilidad y ausencia de exposición

- Identificación: R14 / F14 / CA14; Complementaria.
- Rol: Cliente A.
- Precondiciones: Entorno listo; correlación transversal Gateway/Auth/Orders/Inventory habilitada.
- Procedimiento: Crear pedido desde UI; anotar X-Request-ID y número; localizar trazas Gateway, Auth, Orders e Inventory; verificar persistencia; inspeccionar URL y export saneado.
- Resultado esperado: Misma operación enlazada entre fuentes; no PII en URL ni credenciales en evidencias; no éxito ficticio.
- Verificación independiente: GET pedido y stock; logs acotados y saneados.
- Restauración: Restaurar entorno.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### P32 — Sesión entre páginas

- Identificación: R13 / F13 / CA13; Crítico identidad · éxito.
- Rol: Cliente A.
- Precondiciones: A autenticado.
- Procedimiento: Navegar desde Mi cuenta al catálogo, pedido, confirmación y volver; recargar Mi cuenta.
- Resultado esperado: Sesión válida se conserva dentro de la pestaña; UI refleja rol correcto; token no aparece en URL ni registros.
- Verificación independiente: GET /clients/me al volver; verificar almacenamiento previsto sin mostrar valor.
- Restauración: Logout.
- Resultado observado / RUN / evidencias: pendientes de ejecución.

### Revisión de protocolo I5 (antes de ejecución)
P18 usa TTL 20 s configurado solo en Gateway durante el control y restaura 1800 s. P29 incorpora la red interna nueva; no cambia la exigencia de no publicación. P30 usa controles positivos y negativos desde Inventory, no exporta respuestas que contienen valores. P31 comprueba coincidencia del identificador del POST en cuatro servicios y saneamiento de JSON/traza de la ejecución; no es un análisis exhaustivo de todas las posibles fugas. P32 incluye confirmación real y retorno a Mi cuenta. P24 añade un GET protegido con el JWT emitido antes de desactivar (401); conserva los criterios previos.
