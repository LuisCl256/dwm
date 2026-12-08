# Flor y Vida - Entrega 3 | Informe de integración y validación | Desarrollo Web y Móvil (UNAB)

**Versión de aplicación evaluada y entregada:** U3-RC2 (backend U3-I5, frontend corregido en RC2). **Estado:** U3-FINAL, cierre documental de la versión probada. Campaña definitiva: 8 de diciembre de 2026.

Integrante: Luis Fernando Romero Maldonado.
Modalidad de trabajo: Individual.
Identificador utilizado en los registros de ejecución: Luis.
Los resultados de U2 y de versiones anteriores se conservan como historia, no como resultados de esta versión.

## 1. Caso, objetivo y alcance

Flor y Vida es una tienda de arreglos florales. Se integró el frontend HTML/CSS/JS con servicios reales de catálogo, pedidos, clientes y pagos simulados. El objetivo es verificar el comportamiento extremo a extremo, persistencia, acceso por identidad y rol, agregación GraphQL, analítica por eventos y seguridad del despliegue local. Se evalúan 14 requisitos, 14 criterios y 32 casos; no se realizan cobros, pruebas de carga, pruebas de dispositivos físicos ni una auditoría de seguridad de producción.

Los servicios son propios y reales; **Payments simula la operación económica**, no una transacción con un proveedor externo. Se conserva RabbitMQ/STOMP para desacoplar la analítica. No se incorpora gRPC: las llamadas internas de este caso son simples, REST cubre el contrato y no existe requisito demostrado de streaming/latencia que justifique la complejidad adicional. Decisión condicional documentada desde U2; no es una afirmación de superioridad de REST en todos los casos.

## 2. Línea base e integración incremental

U3-B0 consolidó Entrega 2, el parche del módulo clientes y la corrección de formularios, sin alterar reglas de negocio. La situación inicial incluía catálogo local, formulario que trasladaba datos por URL, confirmación ficticia, sesión de página y falta de administrador de secretos dedicado. U3-B1 formalizó el [alcance](docs/unidad3/inventario_flujos.csv), riesgos y [protocolo previo](docs/unidad3/protocolos.md). El [manifiesto de origen](docs/unidad3/linea_base.json) y el [README previo](docs/unidad3/README_previo_RC1.md) preservan contexto y afirmaciones históricas, que no son resultados finales.

| Incremento | Resultado incorporado | Evidencia histórica |
|---|---|---|
| B0/B1 | Consolidación y planificación; diagnóstico de puertos y frontend | `evidencias/diagnostico_b1/` |
| I1 | Catálogo REST, filtros, error/reintento | RUN001-006 |
| I2 | Registro, login, sesión por pestaña y perfil | RUN007-022 |
| I3 | Pedido real, reserva idempotente, pago pendiente, GraphQL, historial/cancelación | RUN023-084 (incluye fallos y regresión) |
| I4 | Panel personal/admin y Analytics | RUN085-101 |
| I4.1 | Corrección de rutas Analytics y sincronización de sesión | RUN102-107 |
| I5 | Secret Manager, ACL, cuenta activa y TTL configurable | RUN108-119 |
| RC1 | Campaña integral con huellas; ampliación de validación P07 | RUN120-183 |
| RC1 rev. 1.5 | Corrección del instrumento P07, aplicación sin cambios | RUN184-185 |
| Complementos RC1 | Persistencia de baja, rol empleado y transporte de eventos | `evidencias/complementos_RC1/` |
| RC2 | Corrección responsiva, revalidación visual rev 2.0 y regresión integral | RUN186-249 y `evidencias/responsivo_RC2/` |

La bitácora y las incidencias están en anexos. No se eliminaron registros fallidos ni se cambiaron criterios para obtener aprobaciones. Los IDs de productos/pedidos y respuestas proceden de ejecuciones locales ficticias.

## 3. Arquitectura y contratos

```mermaid
flowchart LR
 U[Browser] --> F[Frontend Nginx 8080]
 U --> G[API Gateway 8000]
 G --> A[Auth privado]
 A --> C[Clients]
 G --> C
 G --> I[Inventory]
 G --> O[Orders]
 G --> P[Payments]
 G --> Q[GraphQL]
 G --> N[Analytics]
 Q --> O
 Q --> P
 Q --> I
 O --> I
 P --> O
 C --> M[(MongoDB)]
 I --> M
 O --> M
 P --> M
 N --> M
 OP[Productor pedidos] --> M
 PP[Productor pagos] --> M
 OP --> B[RabbitMQ STOMP]
 PP --> B
 B --> AC[Consumidor Analytics]
 AC --> M
 G -. ACL .-> S[Secret Manager privado]
 A -. ACL .-> S
 I -. ACL .-> S
 O -. ACL .-> S
 C -. ACL .-> S
 P -. ACL .-> S
 Q -. ACL .-> S
 N -. ACL .-> S
 OP -. ACL .-> S
 PP -. ACL .-> S
 AC -. ACL .-> S
```

Solo `127.0.0.1:8000` y `127.0.0.1:8080` están publicados. `edge` es la red de borde; `private_api`, `private_data`, `private_messaging` y `private_secrets` son internas. MongoDB utiliza bases y usuarios separados para Inventory, Orders, Clients, Payments y Analytics. La recuperación de secretos se autoriza por identidad de servicio y ACL; cada uno de los 11 procesos Python recibe su token de arranque. La auditoría registra identidad, nombre y resultado, no valores. MongoDB, RabbitMQ y provisión conservan montajes de arranque. La clave privada JWT solo se entrega al Gateway. Auth verifica que la cuenta y rol continúen activos; logout es local al navegador.

| Integración | Contrato relevante | Acceso |
|---|---|---|
| Inventory | GET `/api/inventory/products` y `/{id}`; POST/PATCH/DELETE de productos | lectura pública; mutación admin |
| Identidad | POST `/auth/register`, `/auth/login`; GET/PATCH `/api/clients/clients/me` | registro/login público; perfil propio |
| Orders | `/api/orders/orders` y detalle/estado | cliente propio; gestión personal según rol |
| Payments | `/api/payments/payments` y consulta por pedido | cliente propio; resolución admin |
| GraphQL | `/graphql`, `orderOverview` | autenticado y con autorización sobre recurso |
| Analytics | `/api/analytics/analytics/summary` y `/api/analytics/analytics/products/top` | admin |
| Secret Manager | servicio privado, sin ruta pública | identidad autorizada por ACL |

Los contratos precisos, permisos y ejemplos se detallan en los anexos por incremento: [catálogo](docs/unidad3/catalogo_I1.md), [cuenta](docs/unidad3/cuenta_I2.md), [compra](docs/unidad3/compra_I3.md), [administración](docs/unidad3/administracion_I4.md) y [seguridad I5](docs/unidad3/seguridad_I5.md). Los documentos generales de `docs/` provenientes de U2 son históricos; en caso de discrepancia, usar Compose y contratos I3-I5. **Roles:** visitante consulta catálogo; cliente gestiona su perfil y recursos propios; employee gestiona pedidos; admin gestiona productos, pedidos, clientes, pagos y analítica. Los complementos RC1 verifican el rol employee (transición permitida y aprobación de pago denegada). RC2 conserva backend e imágenes no frontend y verifica nuevamente el panel employee.

## 4. Entorno y reproducción

Entorno evaluado: Docker local `flor-vida-u3-test` en Windows, Chromium 159.0.8154.6, zona America/Santiago, escritorio 1440×900 y móvil emulado 390×844. Versiones de host reportadas en B1: Python 3.14.7, Docker 29.9.3, Compose v5.7.0; no se reconfirmaron en registro RC2. Imágenes observadas: Python 3.12-slim, MongoDB 7.0, RabbitMQ 4.1, Nginx 1.27-alpine. Los IDs reales se conservan en `evidencias/campana_RC2/inicio.json`. En la línea base: 15 servicios activos, aprovisionamiento Mongo terminado con código 0, 9 productos activos con stock 20, Aurora $18.990, TTL JWT 1800 s. Los IDs de imágenes/huellas no garantizan por sí solos que un tercero reproduzca idéntico binario desde etiquetas mutables.

### Arranque en una instalación ficticia nueva

Desde la raíz que contiene `compose.yaml` en PowerShell. Si otra instalación utiliza los puertos 8000/8080, detenerla sin borrar sus datos. No ejecutar en paralelo dos copias. Instalar Python, Docker Desktop y dependencias de host:

```powershell
python --version
docker --version
docker compose version
python -m pip install -r scripts/requirements.txt
python -m pip install playwright
python -m playwright install chromium
python scripts/init_secrets.py
docker compose -p flor-vida-u3-test config --quiet
docker compose -p flor-vida-u3-test up -d --build
docker compose -p flor-vida-u3-test ps -a
Invoke-RestMethod http://127.0.0.1:8000/health
(Invoke-RestMethod http://127.0.0.1:8000/api/inventory/products).Count
```

Esperado: Gateway ok y nueve productos si la base es nueva/limpia. No copiar credenciales del ejecutor. El script genera secretos faltantes y conserva existentes. `secrets/` no forma parte de la entrega. Crear cuenta ficticia admin y, para comprobaciones adicionales, employee mediante CLI privada:

```powershell
docker compose -p flor-vida-u3-test exec clients python -m app.admin_cli
```

Elegir rol, nombre y correo ficticios (`admin@example.org` por ejemplo), contraseña local ≥12 caracteres. No imprimirla ni guardarla en evidencias. Abrir http://127.0.0.1:8080/; catálogo `catalogo.html`, `mi-cuenta.html`, `administracion.html`. Registrar nuevos clientes desde UI. Véase [procedimiento de entorno](docs/unidad3/entorno_y_reproduccion.md) (contexto B1 y restauración histórica); usar las instrucciones RC2 de este informe para la versión actual.

### Detención y reinicio de la aplicación

Se recomienda detener y volver a iniciar la aplicación mediante los siguientes comandos, utilizando el mismo nombre de proyecto Docker empleado durante la instalación:

```powershell
docker compose -p flor-vida-u3-test stop
docker compose -p flor-vida-u3-test up -d --no-build
```

Durante la comprobación de reproducibilidad se observó que `docker compose restart` puede provocar que el servicio `mongo_provision` intente conectarse a MongoDB antes de que este se encuentre disponible.

La incidencia se recuperó ejecutando nuevamente el aprovisionamiento una vez que MongoDB alcanzó el estado saludable. El proceso finalizó con código 0 y se verificó la persistencia de los datos.

### Repetición independiente de las suites

Las evidencias incluidas son originales y no deben sobrescribirse. En una copia de trabajo, archivar `evidencias/` fuera de la copia antes de generar resultados nuevos. El nombre Compose de los scripts es fijo: `flor-vida-u3-test`; utilizar exclusivamente un entorno ficticio, sin otra instancia compitiendo por puertos. No borrar volúmenes de una instalación que se desea conservar. Una nueva instalación genera credenciales e imágenes propias; las etiquetas de imágenes son mutables y no se promete reconstrucción binaria idéntica.

`control_rc2.py` es el controlador **histórico de la transición RC1→RC2**: exige las imágenes no frontend de RC1 y comprueba los bytes servidos del CSS y HTML modificados. En otra instalación, sus IDs históricos pueden no coincidir. No ejecutar `iniciar` sobre las campañas originales. Las cinco suites se pueden ejecutar sin ese controlador, en un entorno separado, y sus RUN etiquetados RC2 tendrán evidencias propias:

```powershell
python scripts/validar_catalogo_i1.py
python scripts/validar_cuenta_i2.py
python scripts/validar_compra_i3.py
python scripts/validar_admin_i4.py
python scripts/validar_admin_i4.py --viewport movil
python scripts/validar_seguridad_i5.py
```

Para una campaña nueva con huellas propias y repetición visual, consultar [reproducción independiente](docs/unidad3/reproduccion_independiente_RC2.md). Los instrumentos de transición y complementos RC1 se conservan para explicar la historia, no deben ejecutarse contra RC2 como si fuera RC1. La revisión visual utiliza `docs/unidad3/validar_responsivo_rc2_rev2.py` (rev 2.0; el original se conserva por trazabilidad). P18 recrea Gateway temporalmente con TTL 20 s y restaura 1800 s; P03/P11/P27/P28 detienen dependencias intencionalmente. No operar la tienda durante las pruebas. Verificar stock 20 y `docker compose -p flor-vida-u3-test ps -a` al finalizar. Las cuentas, pedidos cancelados, pagos y eventos ficticios se conservan; no se vacía la base entre RUN. Analytics se comprueba por deltas de estado inicial medido.

### Validación de instalación independiente

El 8 de diciembre de 2026 se realizó una instalación independiente de U3-RC2 a partir del archivo ZIP destinado a la entrega.

Para esta comprobación se utilizó un proyecto Docker independiente (`flor-vida-u3-entrega-check`), con nuevos secretos, contenedores, redes y volúmenes, sin reutilizar los datos de la instalación original.

Se verificaron satisfactoriamente los siguientes aspectos:

- Generación de credenciales y construcción de imágenes Docker.
- Inicialización de la infraestructura y del catálogo de nueve productos.
- Registro y autenticación de usuarios.
- Creación de cuentas administrativas.
- Creación de pedidos y registro de pagos simulados.
- Reserva de inventario, verificando una disminución de 20 a 18 unidades del producto Ramo Aurora.
- Acceso al panel administrativo y visualización de indicadores de analítica.
- Persistencia de los datos tras reiniciar los contenedores.

#### Observación durante el primer arranque (INC-010)

Durante el primer arranque, RabbitMQ no alcanzó oportunamente el estado saludable, provocando la interrupción de Docker Compose y dejando algunos servicios pendientes de iniciar.

RabbitMQ se recuperó automáticamente después de un reinicio. Una vez confirmado su estado saludable, se completó el arranque mediante una nueva ejecución de Docker Compose con el parámetro `--no-build`.

No fue necesario modificar el código fuente, regenerar credenciales ni eliminar volúmenes. La causa raíz de la incidencia no fue determinada de manera concluyente.

Si este comportamiento se presenta durante una instalación nueva, se recomienda consultar el estado de los contenedores y los registros de RabbitMQ antes de reanudar Docker Compose.

#### Conclusión de reproducibilidad

La aplicación pudo instalarse y utilizarse de manera independiente a partir del paquete de entrega, incluyendo sus principales flujos comerciales y administrativos.

La comprobación se realizó en el mismo equipo utilizado durante el desarrollo, permitiendo la reutilización de capas de construcción de Docker. Por lo tanto, no representa una validación en un equipo físico diferente.

Esta comprobación complementaria no modifica los resultados históricos ni los indicadores de la campaña definitiva U3-RC2.

## 5. Criterios, escenarios y estrategia de validación

Se definieron los requisitos, criterios y riesgos antes de la integración; [inventario de flujos](docs/unidad3/inventario_flujos.csv) y [protocolo v1.0](docs/unidad3/protocolos.md). Los 32 casos enlazan interfaz, HTTP, persistencia independiente y/o trazas según el escenario. Las pruebas críticas se repitieron desde precondiciones controladas (fixtures distintos, stock restaurado, sesión nueva) en dos viewports; no representan dispositivos físicos ni réplicas estadísticas de producción. Los controles negativos directos a la API complementan acciones de UI; no se presentan como sustitución de un flujo completo. P07 se amplió a teléfono, fecha y cantidad; P24 incluye JWT de cuenta desactivada; P29 incorpora cuarta red interna. Los cambios de instrumento y alcance se documentan; no se redujeron criterios.

| Flujo/riesgo | Escenarios del protocolo | Caso |
|---|---|---|
| Catálogo: información incorrecta | éxito, búsqueda vacía, Inventory caído/recuperación | P01-P03 |
| Compra: duplicidad/stock | pedido, stock insuficiente, idempotencia, inválidos | P04-P07 |
| Pago: duplicación/importe | pendiente y duplicado | P08-P09 |
| GraphQL: resumen incorrecto | agregación, dependencia caída y límite | P10-P12 |
| Identidad: acceso indebido | registro, login inválido, perfil, validación, logout, expiración, propietario y rol | P13-P20 |
| Historial/cancelación | cancelación y restauración única | P21 |
| Gestión administrativa | CRUD, estados, clientes, resolución de pagos | P22-P26 |
| Eventos y Analytics | recuperación consumidor y servicio | P27-P28 |
| Seguridad y navegación | aislamiento, secretos, correlación y sesión entre pantallas | P29-P32 |

## 6. Resultados e indicadores

La campaña final del 08-12-2026 produjo 64/64 pares caso/viewport (RUN186-249), sin fallos ni bloqueos. El controlador confirmó coincidencia de línea base y ausencia de incidencias de registro. La revisión documental contrastó controles de datos específicos de las 64 ejecuciones con los artefactos y revisó capturas seleccionadas; no reejecutó los servicios. Se verificaron 68 huellas de fuente e instrumentos y 2.360 archivos históricos idénticos. La imagen del frontend es la única que cambió respecto a RC1; backend, configuración e imágenes no frontend coinciden. Por ello, los complementos RC1 aportan evidencia del backend idéntico, identificada separadamente y no reetiquetada.

| Suite | Aprobaciones RC2 | Fallidas |
|---|---:|---:|
| Catálogo | 6/6 | 0 |
| Cuentas | 10/10 | 0 |
| Compra/pagos/GraphQL | 22/22 | 0 |
| Administración/analítica | 16/16 | 0 |
| Seguridad | 10/10 | 0 |
| **Total** | **64/64** | **0** |

| Indicador exigido | Cálculo y resultado |
|---|---|
| Cobertura del diseño | 14/14 requisitos con criterio y prueba = 100% |
| Ejecución del plan | 32/32 pruebas distintas ejecutadas = 100% |
| Aprobación observada | 32/32 pruebas distintas aprobadas = 100% |
| Logro demostrado | 14/14 requisitos acreditados = 100% del alcance funcional evaluado (RC2 + complementos RC1 de backend idéntico) |

Los estados automáticos originales siguen identificados como preliminares; el logro es un juicio documental de suficiencia en el alcance evaluado, no una nota ni certificación integral. La guía de evaluación (p. 9) exige calcular aprobación por caso distinto. No se incorporan ejecuciones de versiones anteriores al denominador RC2. Las pruebas críticas se realizaron con fixtures independientes y restauración lógica, no reinicialización total de la base; no demuestran ausencia de carreras concurrentes.

### Historial conservado

| Versión | Favorables | Fallidas | Total |
|---|---:|---:|---:|
| I1 | 6 | 0 | 6 |
| I2 | 16 | 0 | 16 |
| I3 | 43 | 19 | 62 |
| I4 | 11 | 6 | 17 |
| I4.1 | 6 | 0 | 6 |
| I5 | 12 | 0 | 12 |
| RC1 + revalidación | 64 | 2 | 66 |
| RC2 | 64 | 0 | 64 |
| **Total** | **222** | **27** | **249** |

RC1 original: 62/64 ejecuciones, 31/32 casos; P07 rev. 1.5 agrega dos ejecuciones favorables, sin recalificar los fallos originales. Complementos RC1: 5 favorables fuera del protocolo. Responsividad RC2: 2 fallos del instrumento inicial y 2 ejecuciones favorables rev 2.0, también fuera del denominador. Las 66 mediciones finales (33 por viewport) muestran ancho documento = viewport y controles dentro del ancho. No se observó desborde en las 116 capturas de los RUN de RC2. Se inspeccionaron capturas móviles seleccionadas; el correo largo se ajusta y el menú de cuenta está disponible.

### Cadenas de evidencia verificables

- [RUN202](evidencias/RUN202/registro.json): `pedido_post.json` HTTP 201, número FV-2026-67D297FBC824, dos Aurora por $37.980; consulta independiente con mismo número, una reserva, stock 20→18→20. [RUN204](evidencias/RUN204/registro.json) verifica repetición de clave/cuerpo con mismo ID y una reserva.
- [RUN205](evidencias/RUN205/registro.json) y [RUN216](evidencias/RUN216/registro.json): teléfono, fecha y cantidad inválidos; 422 en los tres casos, listas vacías y stock 20. Evidencia de UI y API complementarias.
- [RUN208](evidencias/RUN208/registro.json): GraphQL agrega pedido y pago con ID e importe coherentes con REST. [RUN209](evidencias/RUN209/registro.json): HTTP 200 con `errors_count=1` y `orderOverview=null`; recuperación posterior. HTTP 200 por sí solo no demuestra éxito GraphQL.
- [RUN229](evidencias/RUN229/registro.json): pedidos 117→118, importe 3.593.120→3.631.100, pagos aprobados 11→12, ingresos simulados 232.880→270.860, unidades Aurora 188→190. C12 en RC1 vincula outbox confirmado y evento recuperado por `event_id`, además de logs agregados de transporte.
- [RUN242](evidencias/RUN242/registro.json): `control_trazabilidad.json` y `traza_pedido.txt`, identificador `d2a0c7e7699b` entre servicios y pedido persistente. [RUN241](evidencias/RUN241/registro.json): Secret Manager 200/403/401 y ausencia de valor en controles denegados.
- [RUN244](evidencias/RUN244/registro.json): TTL 20 s, expiración genuina, HTTP 401, sesión local eliminada, relogin normal con TTL 1800 s.
- [Mediciones móviles RC2](evidencias/responsivo_RC2/390x844_20261208_111640_539536/registro.json): 33 controles, incluida confirmación con correo largo y navegación.
- [Complemento C08](evidencias/complementos_RC1/C08_20261208_104710_930139/productos_persistentes.json): persistencia de dos productos desactivados; [C09_11 escritorio](evidencias/complementos_RC1/C09_11_1440_20261208_104820_202754/registro.json) y [móvil](evidencias/complementos_RC1/C09_11_390_20261208_104830_383982/registro.json): empleado autorizado a preparar pedido, 403 para pago sin mutación.

## 7. Incidencias, correcciones y aprendizaje

| ID | Problema | Corrección y evidencia posterior |
|---|---|---|
| INC-001 | Puertos ocupados por proyecto anterior | Detener instalación previa; diagnóstico B1 |
| INC-002 | Frontend sin puerto publicado, causa interna no determinada | Recrear frontend; HTTP 200 reportado |
| INC-003 | Captura HTTP durante redirección, carrera probable | Capturar antes de navegar; RUN045-068 y RC2 |
| INC-004 | Timeout intermitente P07, causa exacta no confirmada | RUN068 y posteriores P07 favorables, incluido RC2 |
| INC-005 | Contrato Analytics omitía segundo segmento | Rutas corregidas; RUN102/103/105/106 y RC2 |
| INC-006 | Carrera de sesión probable P20 | Esperar perfil y cierre; RUN104/107 y RC2 |
| INC-007 | Importación local redundante `re`, UnboundLocalError | Rev. 1.5, RUN184/185; RC2 favorable |
| INC-008 | Desborde móvil y navegación | CSS y menú de cuenta; 66 mediciones y 116 capturas RC2 sin exceso de ancho |
| INC-009 | Error en catálogo del instrumento visual; selector ambiguo reproducido aisladamente | Selector acotado; rev 2.0, dos ejecuciones favorables |

Durante la comprobación complementaria de instalación independiente se observaron dificultades de inicialización de RabbitMQ (INC-010) y de aprovisionamiento de MongoDB tras un reinicio simultáneo. Ambas situaciones fueron recuperadas sin modificar el código fuente ni eliminar datos. Los procedimientos de recuperación se describen en la sección 4 y se contabilizan separadamente de las nueve incidencias históricas de desarrollo.

Los fallos originales se conservan; los defectos de prueba no se confunden con defectos del producto. La causa exacta de INC-004 sigue sin confirmarse; no se afirma que nunca pueda repetirse. INC-009 se respalda por reproducción aislada del selector y revalidación, no por una excepción detallada del RUN original. Véanse [incidencias](docs/unidad3/incidencias.csv) y [bitácora](docs/unidad3/bitacora.csv).

## 8. Conclusiones por requisito

El criterio de suficiencia combina casos del protocolo RC2, respuestas y datos corroborados y los complementos RC1 del backend idéntico para R08/R09/R11/R12. No se reetiquetan los complementos ni se afirma que todos los posibles escenarios hayan sido ejecutados.

| Requisito | Conclusión en el entorno evaluado | Estado |
|---|---|---|
| R01 | Catálogo real de nueve productos, Aurora $18.990/20, filtros y recuperación 502→200. | Demostrado en alcance funcional |
| R02 | Registro 201, login 200 con rol client, perfil coincidente; credenciales incorrectas 401. | Demostrado en alcance funcional |
| R03 | PATCH válido persistente en nueva sesión; entrada inválida 422 con perfil intacto. | Demostrado en alcance funcional |
| R04 | Pedido 201 por $37.980, una reserva de dos unidades, idempotencia y rechazos 409/422 sin mutación. | Demostrado en alcance funcional |
| R05 | Pago simulado único pendiente por $37.980 CLP, duplicado 409; aprobación/rechazo administrativos corroborados también por P25/P26. | Demostrado en alcance funcional |
| R06 | GraphQL agrega pedido/pago coherentes con REST; ausencia de pago distinguida de error; fallo controlado y límite de consulta rechazado. | Demostrado en alcance funcional |
| R07 | Historial propio, cancelación persistente y reserva liberada una vez; repetición 409 y stock 20. | Demostrado en alcance funcional |
| R08 | Admin crea, modifica y desactiva; consulta pública 404 y catálogo sin producto; cliente denegado (P20). Complemento C08 confirma persistencia interna de dos productos desactivados. | Demostrado en alcance funcional |
| R09 | Admin consulta pedido y lo cambia recibido→preparando→despachado→entregado; salto inválido 409 y estado conservado. Employee limitado a Pedidos, transición a preparando 200 en ambos viewports (C09_11). | Demostrado en alcance funcional |
| R10 | Admin lista, consulta y desactiva cliente; sin hash exportado; login y JWT previo 401. | Demostrado en alcance funcional |
| R11 | Admin resuelve pago una vez; repetición 409, un evento de aprobación o ninguno al rechazar; cliente 403 (P20). Employee recibe 403 sin mutar pago (C09_11). | Demostrado en alcance funcional |
| R12 | Métricas/ranking recuperados tras detener consumidor; incrementos exactos y Analytics 502→200. C12 vincula outbox y eventos por event_id y logs agregados del transporte. | Demostrado en alcance funcional |
| R13 | Sesión por pestaña, logout local, expiración real y relogin; rechazo de propietario/rol incorrectos. | Demostrado en alcance funcional |
| R14 | Cuatro redes privadas, solo 8000/8080 localhost, ACL de secretos y trazas de cuatro servicios con mismo ID. | Demostrado en alcance funcional |

**Conclusión global:** la integración de servicios, seguridad y recuperación está acreditada en el alcance local definido. RC2 cumple las 32 pruebas en dos viewports y corrige el desborde visual observado en RC1. El alcance no incluye seguridad, rendimiento ni disponibilidad de producción.

## 9. Amenazas a la validez y límites

- Un entorno local, Chromium y móvil emulado; no dispositivos físicos, múltiples navegadores, accesibilidad exhaustiva, carga, concurrencia ni cobertura de todos los posibles datos.
- Los complementos R08/R09/R11/R12 son de RC1; se transfieren sus conclusiones de backend al comprobar igualdad de código/configuración e imágenes no frontend. Los logs agregados de transporte no contienen IDs individuales; la correspondencia se establece mediante outbox y eventos almacenados. No se garantiza entrega exactamente una vez en todo modo de fallo.
- Payments es ficticio; no realiza cobros o devoluciones reales; Analytics incluye histórico de pedidos cancelados. No se infiere un SLA.
- Secret Manager académico usa archivos locales y HTTP privado; sin cifrado propio en reposo, rotación automática ni auditoría de producción. Logout local no revoca globalmente tokens activos; se probó rechazo tras desactivación. La búsqueda de patrones de secretos no es exhaustiva.
- La instalación independiente desde el paquete de entrega fue validada satisfactoriamente en el mismo equipo de desarrollo, con nuevos secretos, contenedores y volúmenes, pero reutilizando capas de construcción de Docker. No se verificó la instalación en un segundo equipo físico.

## 10. Anexos

| Anexo | Contenido |
|---|---|
| [Inventario](docs/unidad3/inventario_flujos.csv) y [protocolos](docs/unidad3/protocolos.md) | Alcance y 32 fichas |
| [Matriz de trazabilidad](docs/unidad3/matriz_trazabilidad.csv) | 32 casos vinculados con RUN y complementos |
| [Registro de ejecuciones](docs/unidad3/registro_ejecuciones.csv) | 249 RUN originales |
| [Comprobaciones adicionales](docs/unidad3/registro_complementarios.csv) | Cinco complementos RC1 y cuatro ejecuciones visuales RC2 |
| [Índice de evidencias](docs/unidad3/indice_evidencias.csv) | 3.488 archivos indexados |
| [Auditoría final](docs/unidad3/revision_evidencias.md) y [detalle RC2](docs/unidad3/revision_documental_RC2.csv) | Controles documentales |
| [Indicadores](docs/unidad3/indicadores.md) y [conclusiones](docs/unidad3/conclusiones.csv) | Cálculos y límites |
| [Incidencias](docs/unidad3/incidencias.csv) y [bitácora](docs/unidad3/bitacora.csv) | Nueve incidencias y evolución |
| [Contribuciones](docs/unidad3/contribuciones.csv) | Aportes acreditados |
| [Inicio RC2](evidencias/campana_RC2/inicio.json) y [resumen](evidencias/campana_RC2/resumen_preliminar.json) | Evidencia original de campaña |
| [Manifiesto final](docs/unidad3/manifiesto_entrega_RC2.json) | Huellas de código y archivos de evidencia |
| [Reproducción independiente](docs/unidad3/reproduccion_independiente_RC2.md) | Control histórico vs instalación nueva |
