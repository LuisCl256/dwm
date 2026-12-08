# Flor y Vida — Unidad 3 | Informe de integración y validación

**Versión de aplicación evaluada:** U3-RC1 (código funcional U3-I5). **Instrumento:** campaña original y revalidación P07 rev. 1.5. **Estado:** candidata consolidada; revisión documental realizada, controles complementarios y comprobación manual responsiva pendientes. Fecha de campaña: 7 de diciembre de 2026, America/Santiago (UTC−03:00).

**Integrante ejecutor registrado:** Luis. Completar nombre completo, sección y aportes de otros integrantes si corresponde antes de presentar. No se atribuyen tareas no respaldadas. Los resultados de U2 y de versiones anteriores se conservan como historia, no como resultados de esta versión.

## 1. Caso, objetivo y alcance

Flor y Vida es una tienda de arreglos florales. Se integró el frontend HTML/CSS/JS con servicios reales de catálogo, pedidos, clientes y pagos simulados. El objetivo es verificar el comportamiento extremo a extremo, persistencia, acceso por identidad y rol, agregación GraphQL, analítica por eventos y seguridad del despliegue local. Se evalúan 14 requisitos, 14 criterios y 32 casos; no se realizan cobros, pruebas de carga, pruebas de dispositivos físicos ni una auditoría de seguridad de producción.

Los servicios son propios y reales; **Payments simula la operación económica**, no una transacción con un proveedor externo. Se conserva RabbitMQ/STOMP para desacoplar la analítica. No se incorpora gRPC: las llamadas internas de este caso son simples, REST cubre el contrato y no existe requisito demostrado de streaming/latencia que justifique la complejidad adicional. Decisión condicional documentada desde U2; no es una afirmación de superioridad de REST en todos los casos.

## 2. Línea base e integración incremental

U3-B0 consolidó Entrega 2, el parche del módulo clientes y la corrección de formularios, sin alterar reglas de negocio. La situación inicial incluía catálogo local, formulario que trasladaba datos por URL, confirmación ficticia, sesión de página y falta de administrador de secretos dedicado. U3-B1 formalizó el [alcance](docs/unidad3/inventario_flujos.csv), riesgos y [protocolo previo](docs/unidad3/protocolos.md). El [manifiesto de origen](docs/unidad3/linea_base.json) y el [README previo](docs/unidad3/README_previo_RC1.md) preservan contexto y afirmaciones históricas, que no son resultados finales.

| Incremento | Resultado incorporado | Evidencia histórica |
|---|---|---|
| B0/B1 | Consolidación y planificación; diagnóstico de puertos y frontend | `evidencias/diagnostico_b1/` |
| I1 | Catálogo REST, filtros, error/reintento | RUN001–006 |
| I2 | Registro, login, sesión por pestaña y perfil | RUN007–022 |
| I3 | Pedido real, reserva idempotente, pago pendiente, GraphQL, historial/cancelación | RUN023–084 (incluye fallos y regresión) |
| I4 | Panel personal/admin y Analytics | RUN085–101 |
| I4.1 | Corrección de rutas Analytics y sincronización de sesión | RUN102–107 |
| I5 | Secret Manager, ACL, cuenta activa y TTL configurable | RUN108–119 |
| RC1 | Campaña integral con huellas; ampliación de validación P07 | RUN120–183 |
| RC1 rev. 1.5 | Corrección del instrumento P07, aplicación sin cambios | RUN184–185 |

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

Los contratos precisos, permisos y ejemplos se detallan en los anexos por incremento: [catálogo](docs/unidad3/catalogo_I1.md), [cuenta](docs/unidad3/cuenta_I2.md), [compra](docs/unidad3/compra_I3.md), [administración](docs/unidad3/administracion_I4.md) y [seguridad I5](docs/unidad3/seguridad_I5.md). Los documentos generales de `docs/` provenientes de U2 son históricos; en caso de discrepancia, usar Compose y contratos I3–I5. **Roles:** visitante consulta catálogo; cliente gestiona su perfil y recursos propios; employee gestiona pedidos; admin gestiona productos, pedidos, clientes, pagos y analítica. RC1 verifica admin y cliente; employee queda como control complementario pendiente, no como aprobación demostrada.

## 4. Entorno y reproducción

Entorno evaluado: Docker local `flor-vida-u3-test` en Windows, Chromium 159.0.8154.6, zona America/Santiago, escritorio 1440×900 y móvil emulado 390×844. Versiones de host reportadas en B1: Python 3.14.7, Docker 29.9.3, Compose v5.7.0; no se reconfirmaron en registro RC1. Imágenes observadas: Python 3.12-slim, MongoDB 7.0, RabbitMQ 4.1, Nginx 1.27-alpine. Los IDs reales se conservan en `evidencias/campana_RC1/inicio.json`. En la línea base: 15 servicios activos, aprovisionamiento Mongo terminado con código 0, 9 productos activos con stock 20, Aurora $18.990, TTL JWT 1800 s. Los IDs de imágenes/huellas no garantizan por sí solos que un tercero reproduzca idéntico binario desde etiquetas mutables.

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

Elegir rol, nombre y correo ficticios (`admin.u3@example.org` por ejemplo), contraseña local ≥12 caracteres. No imprimirla ni guardarla en evidencias. Abrir http://127.0.0.1:8080/; catálogo `catalogo.html`, `mi-cuenta.html`, `administracion.html`. Registrar nuevos clientes desde UI. Véase [procedimiento de entorno](docs/unidad3/entorno_y_reproduccion.md) (contexto B1 y restauración histórica); usar las instrucciones RC1 de este informe para la versión actual.

### Repetir las suites

El paquete incluye las evidencias originales. Para una campaña nueva, **hacer una copia de trabajo y archivar su carpeta `evidencias/` fuera de la copia** antes de iniciar; no ejecutar `control_rc1.py iniciar` encima de una campaña ya registrada. El proyecto Compose tiene nombre fijo en los scripts; asegurar que los contenedores/volúmenes utilizados sean solo de prueba y que se conserve una copia del proyecto original. No usar `down -v` en una instalación que se desea preservar. Si se necesita restablecer datos, verificar primero que la instalación separada contenga exclusivamente fixtures descartables y conservar evidencias fuera de los volúmenes. Una repetición con las imágenes reconstruidas tendrá huellas propias; no mezclarla con RC1 original.

```powershell
python scripts/control_rc1.py iniciar
python scripts/validar_catalogo_i1.py
python scripts/validar_cuenta_i2.py
python scripts/validar_compra_i3.py
python scripts/validar_admin_i4.py
python scripts/validar_admin_i4.py --viewport movil
python scripts/validar_seguridad_i5.py
python scripts/control_rc1.py resumen
```

El script de compra distribuido ya es rev. 1.5. Las seis suites realizan 64 ejecuciones previstas; introducir identificador del integrante y credenciales admin cuando se soliciten. `control_rc1_p07.py` se conserva para reproducibilidad de la **revalidación histórica** de RC1 rev. 1.4, no debe ejecutarse contra una campaña nueva sin ese fallo. P18 recrea Gateway para TTL 20 s y restaura 1800 s; si se interrumpe, usar la restauración de [seguridad I5](docs/unidad3/seguridad_I5.md). P03/P11/P27/P28 detienen servicios intencionalmente; no comprar durante la campaña. Revisar stock 20 y `docker compose -p flor-vida-u3-test ps -a` al concluir. Las cuentas, pedidos cancelados, pagos y eventos ficticios quedan registrados; no se elimina la base entre cada RUN. Las métricas de Analytics se validan por delta de estado inicial medido. La comprobación responsiva manual se especifica [aquí](docs/unidad3/protocolo_responsivo_manual.md) y no debe marcarse ejecutada sin realizarla.

## 5. Criterios, escenarios y estrategia de validación

Se definieron los requisitos, criterios y riesgos antes de la integración; [inventario de flujos](docs/unidad3/inventario_flujos.csv) y [protocolo v1.0](docs/unidad3/protocolos.md). Los 32 casos enlazan interfaz, HTTP, persistencia independiente y/o trazas según el escenario. Las pruebas críticas se repitieron desde precondiciones controladas (fixtures distintos, stock restaurado, sesión nueva) en dos viewports; no representan dispositivos físicos ni réplicas estadísticas de producción. Los controles negativos directos a la API complementan acciones de UI; no se presentan como sustitución de un flujo completo. P07 se amplió a teléfono, fecha y cantidad; P24 incluye JWT de cuenta desactivada; P29 incorpora cuarta red interna. Los cambios de instrumento y alcance se documentan; no se redujeron criterios.

| Flujo/riesgo | Escenarios del protocolo | Caso |
|---|---|---|
| Catálogo: información incorrecta | éxito, búsqueda vacía, Inventory caído/recuperación | P01–P03 |
| Compra: duplicidad/stock | pedido, stock insuficiente, idempotencia, inválidos | P04–P07 |
| Pago: duplicación/importe | pendiente y duplicado | P08–P09 |
| GraphQL: resumen incorrecto | agregación, dependencia caída y límite | P10–P12 |
| Identidad: acceso indebido | registro, login inválido, perfil, validación, logout, expiración, propietario y rol | P13–P20 |
| Historial/cancelación | cancelación y restauración única | P21 |
| Gestión administrativa | CRUD, estados, clientes, resolución de pagos | P22–P26 |
| Eventos y Analytics | recuperación consumidor y servicio | P27–P28 |
| Seguridad y navegación | aislamiento, secretos, correlación y sesión entre pantallas | P29–P32 |

## 6. Resultados e indicadores

La campaña original del 07-12-2026 registró 64/64 pares caso/viewport, sin incidencias de registro, 62 aprobaciones preliminares y 2 fallos P07 (RUN139/150). Se preservó el resumen original. La revalidación de P07 rev. 1.5 tuvo dos aprobaciones (RUN184/185), sin cambio de aplicación. Se contrastaron las 64 ejecuciones favorables seleccionadas con respuestas HTTP, datos persistidos y controles específicos, además de revisión global de capturas. Se verificaron 66 huellas de los archivos fuente/instrumento de la revalidación y las 64 huellas de registros originales. No se ejecutaron de nuevo servicios durante la revisión documental.

| Suite | Aprobaciones RC1 original | Revalidación | Pares favorables seleccionados |
|---|---:|---:|---:|
| Catálogo | 6/6 | — | 6/6 |
| Cuentas | 10/10 | — | 10/10 |
| Compra/pagos/GraphQL | 20/22 | P07 2/2 | 22/22 |
| Administración/analítica | 16/16 | — | 16/16 |
| Seguridad | 10/10 | — | 10/10 |
| **Total** | **62/64** | **2/2** | **64/64** |

La rúbrica (p. 9) define aprobación por casos distintos, no por número de ejecuciones. Se aplica la regla de consolidación original para RC1 sin sobrescribir P07 fallida; luego se informa la selección documentada de la revalidación, que cambió solo el instrumento. Resultados automáticos favorables y suficiencia documental de requisitos son magnitudes distintas.

| Indicador | Cálculo y resultado |
|---|---|
| Cobertura del diseño | 14/14 = 100% |
| Ejecución del plan | 32/32 = 100%; 0 bloqueadas, 0 no ejecutadas |
| Aprobación observada original | 31/32 = 96,88% por caso; 1 caso fallido |
| Aprobación observada tras revalidar el instrumento | 32/32 = 100% de casos con resultado automático favorable en ambos viewports; no recalifica RC1 original |
| Logro demostrado (evaluación documental conservadora) | 10/14 = 71,43% de requisitos plenamente acreditados **en su alcance funcional declarado**; 4 parciales. No es una nota ni conformidad visual total. |

La proporción adicional por ejecución es 64/66 = 96,97% (dos fallos conservados), no el indicador de aprobación por caso de la guía. El histórico completo tiene 185 RUN (158 aprobados preliminares, 27 fallidos) de diferentes versiones y no se suma al indicador final. Véanse [indicadores](docs/unidad3/indicadores.md), [revisión documental](docs/unidad3/revision_evidencias.md) y [resultados por RUN](docs/unidad3/registro_ejecuciones.csv).

### Ejemplos verificables de cadenas de evidencia

- [RUN136](evidencias/RUN136/registro.json): `pedido_post.json` 201, pedido FV-2026-9C13D0402EA4, dos Aurora por $37.980; `pedido_independiente.json` mismo número/importe, `reserva_independiente.json` una reserva, `stock_reservado.json` 18, `limpieza_stock.json` 20; `pedido.png` y `trazas.txt`.
- [RUN142](evidencias/RUN142/registro.json): `graphql_ui.json` agrega pedido y pago; `pedido_independiente.json` y `pago_independiente.json` corroboran IDs, importes y estados. [RUN143](evidencias/RUN143/registro.json): GraphQL HTTP 200 con `errors_count=1` y `orderOverview=null`, la interfaz no presenta un resumen válido; recuperación visible. Un HTTP 200 no basta para aprobar GraphQL.
- [RUN163](evidencias/RUN163/registro.json): pedidos 77→78, importe 2.443.720→2.481.700, aprobados 5→6, ingresos simulados 78.960→116.940, unidades Aurora 128→130. Los archivos `metricas_antes.json`, `metricas_despues.json`, `ranking_antes.json`, `ranking_despues.json`, `eventos_detenido.json` y `eventos_0.json` corroboran el delta; no se guardaron logs de productor/consumidor en este RUN.
- [RUN176](evidencias/RUN176/registro.json): X-Request-ID `9da07b3c1690` compartido por Gateway, Auth, Orders e Inventory; `traza_pedido.txt` y `control_trazabilidad.json` conectan operación y datos persistentes.
- [RUN178](evidencias/RUN178/registro.json): TTL 20 s, `expiracion.json` posterior a `exp`, HTTP 401, sesión local eliminada y nuevo login con TTL 1800 s.
- [RUN184](evidencias/RUN184/registro.json) y [RUN185](evidencias/RUN185/registro.json): tres escenarios inválidos por viewport; 422, listas vacías y stock 20. Los fallos originales RUN139/150 permanecen.

## 7. Incidencias, correcciones y aprendizaje

| ID | Problema y causa | Corrección / evidencia posterior |
|---|---|---|
| INC-001 | Puertos de proyecto anterior ocupados | detener instalación previa; diagnóstico B1 |
| INC-002 | Frontend sin puerto publicado, causa interna no determinada | recrear frontend; HTTP 200 reportado |
| INC-003 | Captura HTTP durante redirección; carrera probable, pedido existía | capturar antes de navegar; RUN045–068, posteriores RC1 |
| INC-004 | Timeout intermitente P07; causa exacta no confirmada | RUN068 y revalidación P07 favorables; antecedente conservado |
| INC-005 | Contrato Analytics omitía segundo segmento | rutas corregidas, RUN102/103/105/106 y RC1 |
| INC-006 | Carrera de sesión en P20 (hipótesis) | esperar perfil y cierre; RUN104/107 y RC1 |
| INC-007 | `UnboundLocalError`: importación local redundante de `re` | rev. 1.5, RUN184/185, sin cambio aplicativo |
| INC-008 | Desborde horizontal móvil (capturas 435–606 px frente a 390) | abierta; observar protocolo manual y corregir en versión nueva si procede |

Los resultados iniciales no se eliminan. Las correcciones del instrumento no equivalen automáticamente a corregir la aplicación. INC-008 se detectó durante revisión visual: RUN147 muestra correo largo que sobrepasa el contenedor y menú fuera del ancho de viewport. No se afirma conformidad visual completa. La [bitácora](docs/unidad3/bitacora.csv) y el [registro de incidencias](docs/unidad3/incidencias.csv) vinculan síntomas, versiones, correcciones y RUN.

## 8. Conclusiones por requisito

La clasificación usa el criterio funcional declarado y los artefactos disponibles, no exclusivamente el estado automático. La comprobación de interfaz responsiva manual es independiente y sigue pendiente; los desbordes visibles limitan la experiencia móvil aun cuando la transacción se ejecuta correctamente. Se declaran 10 requisitos demostrados en alcance funcional y 4 parciales por evidencia/cobertura faltante, sin extrapolar a producción.

| Requisito | Conclusión en el entorno evaluado | Estado documental |
|---|---|---|
| R01 | Catálogo real de nueve productos, Aurora $18.990/20, filtros y recuperación 502→200. | Demostrado (alcance funcional) |
| R02 | Registro 201, login 200 con rol client, perfil coincidente; credenciales incorrectas 401. | Demostrado (alcance funcional) |
| R03 | PATCH válido persistente en nueva sesión; entrada inválida 422 con perfil intacto. | Demostrado (alcance funcional) |
| R04 | Pedido 201 por $37.980, una reserva de dos unidades, idempotencia y rechazos 409/422 sin mutación. | Demostrado (alcance funcional) |
| R05 | Pago simulado único pendiente por $37.980 CLP, duplicado 409; aprobación/rechazo administrativos corroborados también por P25/P26. | Demostrado (alcance funcional) |
| R06 | GraphQL agrega pedido/pago coherentes con REST; ausencia de pago distinguida de error; fallo controlado y límite de consulta rechazado. | Demostrado (alcance funcional) |
| R07 | Historial propio, cancelación persistente y reserva liberada una vez; repetición 409 y stock 20. | Demostrado (alcance funcional) |
| R08 | Admin crea, modifica y desactiva; consulta pública 404 y catálogo sin producto; cliente denegado (P20). | Parcial: No hay consulta interna posterior a la baja para acreditar conservación del documento histórico; sí 404 público y exclusión del catálogo. |
| R09 | Admin consulta pedido y lo cambia recibido→preparando→despachado→entregado; salto inválido 409 y estado conservado. | Parcial: Transiciones acreditadas con admin; no se probó independientemente el rol employee. |
| R10 | Admin lista, consulta y desactiva cliente; sin hash exportado; login y JWT previo 401. | Demostrado (alcance funcional) |
| R11 | Admin resuelve pago una vez; repetición 409, un evento de aprobación o ninguno al rechazar; cliente 403 (P20). | Parcial: Aprobación/rechazo y denegación de cliente acreditados; falta denegación explícita de employee. |
| R12 | Métricas/ranking recuperados tras detener consumidor; incrementos exactos y Analytics 502→200. | Parcial: Eventos y deltas corroborados; no aparecen trazas de productor/consumidor en RUN163/171; falta la cadena de transporte completa. |
| R13 | Sesión por pestaña, logout local, expiración real y relogin; rechazo de propietario/rol incorrectos. | Demostrado (alcance funcional) |
| R14 | Cuatro redes privadas, solo 8000/8080 localhost, ACL de secretos y trazas de cuatro servicios con mismo ID. | Demostrado (alcance funcional) |

**Conclusión global:** la integración real de los cuatro servicios, GraphQL, identidad, gestión y recuperación está respaldada para los escenarios evaluados; hay evidencia de 32 casos con aprobación automatizada en ambos viewports, con limitaciones de evidencia para cuatro requisitos y una limitación visual móvil abierta. La falta de cobertura del rol empleado no se confunde con una denegación incorrecta demostrada. No se sostiene cumplimiento integral de seguridad, rendimiento o responsividad, ni se afirma una nota.

## 9. Amenazas a la validez y acciones pendientes

- Entorno único local, datos sintéticos, navegador Chromium y emulación móvil; no dispositivos físicos ni navegador alternativo, carga, concurrencia, disponibilidad de producción ni evaluación de accesibilidad exhaustiva. La persona que ejecutó también participó en la integración; revisión documental asistida, no prueba independiente de un evaluador externo.
- La revisión de capturas fue global, con ampliaciones seleccionadas; algunos listados son muy largos. El desborde horizontal móvil afecta menú y correo largo en confirmación; véase INC-008 y [protocolo manual](docs/unidad3/protocolo_responsivo_manual.md). Algunas imágenes de catálogo aparecen como placeholders cuando el dato de imagen no existe; el criterio de datos se evalúa por precio/stock/producto, no por fotografía.
- R08: conservar documento desactivado internamente requiere consulta de solo lectura posterior (404 público ya comprobado). R09/R11: validar rol employee con cuenta ficticia y probar permiso de pedidos/denegación de aprobación. R12: adjuntar logs acotados de productor/consumidor si existen o repetir escenario documentado. No inventar evidencia posterior ni modificar las capturas.
- Payments no cobra, ni reembolsa al cancelar; Analytics conserva histórico, incluyendo cancelados. Su recuperación medida no es un SLA. No se garantiza exactamente una entrega de mensajes ante todos los modos de fallo; se observaron deltas y deduplicación en escenarios específicos.
- Secret Manager académico: archivos locales, HTTP privado, sin rotación automática ni cifrado propio en reposo; no sustituye Vault/KMS, TLS o una prueba de penetración. Logout local no revoca globalmente JWT de cuenta activa; se comprobó rechazo de cuenta desactivada en Gateway. La búsqueda de patrones de credenciales no es certificación exhaustiva.
- La identidad completa y aportes del equipo deben confirmarse, y el equipo debe verificar las conclusiones del informe antes de entregarlo. No se inventan commits, firmas ni tareas de integrantes.

## 10. Anexos y guía de defensa

| Anexo | Contenido |
|---|---|
| [Inventario de flujos](docs/unidad3/inventario_flujos.csv) | Alcance, riesgos y criterios originales |
| [Protocolos](docs/unidad3/protocolos.md) | 32 fichas previas y revisiones declaradas |
| [Matriz de trazabilidad](docs/unidad3/matriz_trazabilidad.csv) | 32 filas, casos → RUN → archivos → conclusión |
| [Registro de ejecuciones](docs/unidad3/registro_ejecuciones.csv) | 185 RUN; estados originales, metadatos y referencias |
| [Índice de evidencias](docs/unidad3/indice_evidencias.csv) | Artefactos de RUN con ID y ruta |
| [Revisión documental](docs/unidad3/revision_evidencias.md) y [detalle por RUN](docs/unidad3/revision_documental_RC1.csv) | Hallazgos y datos comprobados de 64 ejecuciones favorables |
| [Indicadores](docs/unidad3/indicadores.md) | Fórmulas, conteos y consolidación |
| [Conclusiones](docs/unidad3/conclusiones.csv) | 14 requisitos y límites |
| [Incidencias](docs/unidad3/incidencias.csv) y [bitácora](docs/unidad3/bitacora.csv) | Evolución y correcciones |
| [Protocolo manual de interfaz](docs/unidad3/protocolo_responsivo_manual.md) | Comprobaciones pendientes y condición de revalidación |
| [Contribuciones](docs/unidad3/contribuciones.csv) | Aportes acreditados por ejecuciones; completar datos reales |
| [Inicio RC1](evidencias/campana_RC1/inicio.json), [resumen RC1](evidencias/campana_RC1/resumen_preliminar.json) y [resumen P07](evidencias/campana_RC1_P07_rev15/resumen_preliminar.json) | Huellas, campañas y registros originales |

Para la defensa: mostrar versión/entorno y roles; reproducir una compra con dos Aurora y verificar stock, identificador, pago y GraphQL; intentar un acceso no autorizado; mostrar una incidencia y su revalidación (P07) sin borrar el fallo; explicar recuperación de Analytics y ACL de secretos; localizar la cadena de RUN136 o RUN176; explicar por qué no se usa gRPC y por qué el pago es simulado; declarar INC-008, controles pendientes, límites de la evidencia y aportes reales. Usar solo datos ficticios y no mostrar secretos, JWT completos ni contraseñas.
