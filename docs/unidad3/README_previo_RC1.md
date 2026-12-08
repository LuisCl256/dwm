# Flor y Vida — Unidad 3 | Plan de integración y validación

**Versión U3-RC1 — candidata a entrega. Código de aplicación U3-I5 sin cambios; campaña final pendiente de revisión.**

Este README será el informe principal de la Unidad 3. La versión entregada en Unidad 2 se conserva como referencia histórica en [docs/README_Entrega_2.md](docs/README_Entrega_2.md); sus afirmaciones de ejecución pertenecen a esa unidad y no se trasladan como resultados de U3.

## 1. Caso y alcance

Tienda virtual de florería. Integración del frontend responsivo con Inventory, Orders, Clients, Payments, Gateway REST, Auth, GraphQL y Analytics. Integrantes y contribuciones: pendientes de completar por el equipo.

## 2. Línea base e historial

U3-B0 combina el ZIP entregado en U2 con el parche del video de clientes y la corrección de Mi cuenta (en ese orden). Se excluyó bytecode generado. El [manifiesto de origen](docs/unidad3/linea_base.json) registra hashes y archivos modificados. No se cambió la lógica de negocio en esta consolidación.

- U2: frontend estático no integrado; README histórico declara pruebas locales del backend, sin reejecución en U3.
- Parche: añade Auth privado, Nginx frontend, CORS, Mi cuenta y trazas parciales.
- Corrección: acceso a los formularios tras operaciones asíncronas.
- U3-B0: validación estática realizada; ejecución Docker pendiente.

## 3. Entorno e inicio preliminar

Windows con Docker Desktop y Python en host. U3-B1 reportó Python 3.14.7, Docker 29.9.3 y Docker Compose v5.7.0. Backend Python 3.12-slim con dependencias fijadas en `backend/requirements.txt`; MongoDB 7.0; Nginx 1.27-alpine. Las versiones exactas del host y los identificadores de imágenes se registrarán al ejecutar. Puertos localhost 8000 y 8080.

Desde la carpeta que contiene `compose.yaml`, en una instalación de prueba separada:

```powershell
python -m pip install -r scripts/requirements.txt
python scripts/init_secrets.py
docker compose -p flor-vida-u3-test config --quiet
docker compose -p flor-vida-u3-test up -d --build
docker compose -p flor-vida-u3-test ps -a
```

No iniciar en paralelo otra instalación que publique los mismos puertos. El nombre de proyecto distinto separa los volúmenes de U2; no eliminar los volúmenes ni secretos de U2. Los secretos se generan localmente y no se entregan. Para restaurar el entorno de prueba, se definirá un procedimiento explícito en U3 (no ejecutar `down -v` sobre datos que se deseen conservar).

- Frontend: http://127.0.0.1:8080/
- Mi cuenta: http://127.0.0.1:8080/mi-cuenta.html
- API Gateway: http://127.0.0.1:8000/health

## 4. Arquitectura preliminar

```mermaid
flowchart LR
 Browser --> Frontend[Nginx:8080]
 Browser --> Gateway[Gateway:8000]
 Gateway --> Auth[Auth privado]
 Gateway --> Clients
 Gateway --> Inventory
 Gateway --> Orders
 Gateway --> Payments
 Gateway --> GraphQL
 Gateway --> Analytics
 GraphQL --> Orders
 GraphQL --> Payments
 GraphQL --> Inventory
 Orders --> Inventory
 Payments --> Orders
 Clients --> Mongo[(MongoDB)]
 Inventory --> Mongo
 Orders --> Mongo
 Payments --> Mongo
 Analytics --> Mongo
 Orders --> OP[Productor Orders]
 Payments --> PP[Productor Payments]
 OP --> Broker[RabbitMQ STOMP]
 PP --> Broker
 Broker --> Consumer[Consumidor Analytics]
 Consumer --> Mongo
```

Solo frontend y Gateway publican puertos ligados a localhost. Las redes `private_api`, `private_data` y `private_messaging` son internas. Los servicios propios tienen código real; U3-B1 reportó arranque y lecturas Gateway/Inventory. La validación por flujos continúa pendiente. Payments es una simulación interna, no un proveedor de pagos real. Se conserva Analytics y STOMP. gRPC se excluye por no necesitar streaming ni un contrato RPC de baja latencia; véanse las [decisiones históricas](docs/decisiones_arquitectonicas.md). La generación y lectura de archivos de secretos existe, pero no equivale a un administrador de secretos dedicado: requisito pendiente de resolver.

## 5. Inventario preliminar y riesgos

| ID | Flujo | Rol | Servicio | Estado U3-B0 | Riesgo |
|---|---|---|---|---|---|
| F01 | Catálogo y búsqueda | visitante | Inventory | datos locales | alto: información incorrecta |
| F02 | Registro y login | visitante | Clients/Auth/Gateway | integrado en código, sin revalidar | alto: identidad |
| F03 | Perfil y edición | autenticado | Clients | consulta en código; edición pendiente | alto: datos personales |
| F04 | Crear pedido y reservar stock | cliente | Orders/Inventory | formulario local | crítico: inventario y duplicación |
| F05 | Pago ficticio y consulta | cliente/admin | Payments/Orders | sin pantalla integrada | crítico: consistencia |
| F06 | Resumen pedido+pago | cliente/admin | GraphQL/Orders/Payments | sin pantalla integrada | alto: datos ajenos o incompletos |
| F07 | Historial y cancelación | cliente | Orders | sin pantalla integrada | alto: cambios persistentes |
| F08 | Gestión de productos | admin | Inventory | sin pantalla integrada | alto: stock/precios |
| F09 | Gestión de pedidos | empleado/admin | Orders | sin pantalla integrada | alto: estados |
| F10 | Gestión de clientes | admin | Clients | control de rechazo en Mi cuenta; gestión pendiente | alto: privacidad |
| F11 | Gestión de pagos | admin | Payments | sin pantalla integrada | crítico: estado de pago |
| F12 | Analítica | admin | Analytics/STOMP | sin pantalla integrada | medio: métricas incorrectas |
| F13 | Sesión y acceso protegido | autenticado | Auth/Gateway/servicios | token en memoria de una página | alto: pérdida de sesión/acceso indebido |

El inventario anterior conserva la identificación B0 como contexto. El [inventario completo editable](docs/unidad3/inventario_flujos.csv) define R01–R14, F01–F14 y CA01–CA14, riesgos, roles, pantallas y dependencias. F14 incorpora aislamiento, secretos y trazabilidad. Los responsables nominales requieren confirmación del equipo. Los contratos históricos se revisarán con cada incremento.

## 6. Plan de validación (v1.0; revisión del equipo pendiente)

Recorridos críticos: catálogo (lectura), compra/pago/resumen (persistencia), identidad/permisos (acceso protegido). Cada uno tendrá éxito, rechazo y límite/recuperación, dos ejecuciones independientes, escritorio y móvil, con evidencia de interfaz, solicitudes, trazas y persistencia. No se evaluará rendimiento sin protocolo previo.

## 7. Resultados e incidencias

Comprobaciones estáticas de esta consolidación: archivos Python analizados sintácticamente con `ast.parse`; JavaScript mediante `node --check`; YAML de Compose analizado y redes/puertos comprobados en la configuración. No equivalen a validar `docker compose config`, construir imágenes, ejecutar servicios o pruebas funcionales. No hay ejecuciones U3 registradas ni evidencias funcionales en esta versión. No se inventan resultados.

Hallazgos de código: catálogo local; formulario envía datos personales por URL; confirmación genera número aleatorio; sesión solo en memoria; correlación parcial; creación de pedidos sin clave de idempotencia; pagos tienen índice único por pedido; administrador de secretos dedicado pendiente. Son hallazgos estáticos, no incidencias de ejecución.

## 8. Indicadores, conclusiones y defensa

Diseño preliminar: 14/14 requisitos con criterios y pruebas (100% de diseño); 0/32 pruebas ejecutadas (0%); aprobación no calculable; 0/14 requisitos demostrados mediante nuevas ejecuciones U3 (0%). No son resultados finales. Se reportarán cobertura del diseño, ejecución del plan, aprobación observada y logro demostrado por separado. No hay conclusiones funcionales nuevas en U3-B0. Se conservarán fallos, versiones y evidencias originales.

## 9. Documentación histórica y anexos

Los documentos existentes en `docs/` se mantienen como referencia de Unidad 2 y del video; algunas descripciones de arquitectura o puertos pueden estar desactualizadas. Se revisarán durante la integración. El [README original](docs/README_Entrega_2.md) no es el informe de esta nueva versión.

## 10. Anexos de planificación U3-B1

| Anexo | Propósito |
|---|---|
| [Entorno y restauración](docs/unidad3/entorno_y_reproduccion.md) | Ficha, inicio aislado, cuentas y reposición de datos |
| [Inventario de flujos](docs/unidad3/inventario_flujos.csv) | Alcance y criterios editables |
| [Protocolos v1.0](docs/unidad3/protocolos.md) | 32 fichas previas a la ejecución |
| [Matriz de trazabilidad](docs/unidad3/matriz_trazabilidad.csv) | Requisito → criterio → prueba → RUN → evidencia → conclusión |
| [Hallazgos estáticos](docs/unidad3/hallazgos_estaticos.md) | Riesgos detectados por lectura de código, no por ejecución |
| [Bitácora](docs/unidad3/bitacora.csv) | Incrementos y decisiones |
| [Registro de ejecuciones](docs/unidad3/registro_ejecuciones.csv) | Observaciones de pruebas reales |
| [Índice de evidencias](docs/unidad3/indice_evidencias.csv) | Ubicación y referencias de evidencia |
| [Incidencias](docs/unidad3/incidencias.csv) | Fallos, causa, correcciones y regresión |
| [Indicadores](docs/unidad3/indicadores.md) | Fórmulas y regla previa de consolidación |
| [Conclusiones](docs/unidad3/conclusiones.csv) | Matriz de conclusiones por requisito |
| [Contribuciones](docs/unidad3/contribuciones.csv) | Aportes reales del equipo, por completar |

Los CSV son editables en Excel (UTF-8 con BOM, delimitador punto y coma) o editor de texto. No contienen resultados fabricados. Revisar el protocolo con los integrantes, asignar responsables y registrar aprobación antes de ejecutar. Los registros de ejecución formal siguen vacíos; la incidencia de despliegue INC-001 se documentó por separado. B1 no modificó código funcional; I1 integra el catálogo.


## 11. Incremento U3-I1 — Catálogo real

- [Contrato, instalación y protocolo P01–P03](docs/unidad3/catalogo_I1.md).
- [Diagnóstico B1 reportado por el integrante](evidencias/diagnostico_b1/arranque_reportado.md): conflicto de puertos identificado y resuelto; Gateway ok, 9 productos. No es prueba E2E.
- Control aislado del DOM con `fetch` simulado: escritorio y móvil correctos; [salida](evidencias/diagnostico_i1/control_dom.txt). Navegación HTTP bloqueada en el entorno asistido, [registro](evidencias/diagnostico_i1/intento_navegador_bloqueado.txt). No se declara aprobada ninguna prueba formal.
- P01–P03 requieren ejecución real desde el navegador y revisión de evidencias. Indicadores de ejecución funcional siguen sin cambio. El siguiente incremento integrará autenticación, sesión y perfil.

## 12. Incremento U3-I2 — Cuenta y sesión

[Contratos, decisiones y validación P13–P17](docs/unidad3/cuenta_I2.md). Sesión por pestaña; edición real del perfil. Validación funcional pendiente. Las seis ejecuciones I1 comunicadas por el integrante son preliminares; [registro de comunicación](evidencias/diagnostico_i2/resultados_reportados.md). No sustituyen los RUN originales ni acreditan la versión final. No consolidar los indicadores finales hasta revisar evidencias y ejecutar la versión final.

## 13. Incremento U3-I3 — Compra real y resumen

- [Contratos, cambios, instalación y protocolo](docs/unidad3/compra_I3.md).
- [Resultados I2 comunicados por el integrante](evidencias/diagnostico_i3/resultados_i2_reportados.md): RUN007–RUN016, diez aprobaciones preliminares en dos viewports, pendientes de revisar archivos originales.
- U3-I3 conecta pedido, stock, pago pendiente, GraphQL e historial. Las pruebas P04–P12, P19 y P21 están implementadas en el script, no ejecutadas en Docker por el asistente. La suite anterior se puede repetir como regresión.
- No se consolidan resultados de distintas versiones como indicadores finales. Quedan pendientes administración, analítica, expiración real, permisos administrativos, administrador de secretos, validación final y revisión de evidencias.


## 14. Incremento U3-I4 — Administración y analítica

[Contratos, permisos, instalación y protocolos P20/P22–P28](docs/unidad3/administracion_I4.md). Se conecta un panel de administración real, sin cambiar los permisos del backend. Validación local pendiente. El script `scripts/validar_admin_i4.py` requiere admin ficticio creado por CLI.

### Resultados comunicados de incrementos anteriores (no indicadores finales)

- U3-I3: RUN023–044, 4/22 aprobadas preliminarmente; tras corregir instrumentación, RUN046–067, 21/22. RUN045 y RUN068 aprobadas preliminarmente. RUN049 fallida (timeout; teléfono marcado inválido, sin pedido en consulta posterior, stock 20). INC-004 permanece en seguimiento; no se borra el fallo.
- Regresión U3-I3: RUN069–073 aprobadas preliminarmente; RUN074 no aparece en consola y requiere revisar registro. RUN075–084 aprobadas preliminarmente. 14 servicios activos; mongo_provision terminó con código 0; Mongo y RabbitMQ saludables. Estos resultados comunicados no sustituyen los archivos de evidencia reales.
- No sumar ejecuciones de distintas versiones para calcular indicadores finales.


## Incremento U3-I5: administrador de secretos y seguridad

[Diseño, permisos, instalación, pruebas y límites](docs/unidad3/seguridad_I5.md). El administrador privado `secret_manager` recupera archivos de credenciales locales y autoriza cada consulta mediante identidad y token propio. Los 11 procesos Python reciben únicamente su token de arranque. MongoDB, RabbitMQ y aprovisionamiento conservan sus montajes de arranque. La red adicional `private_secrets` es interna y no tiene puerto publicado. El JWT mantiene 1800 s normalmente; Auth consulta Clients para denegar cuentas inactivas. La aplicación conserva sus bases y claves originales.

Resultados históricos comunicados por el ejecutor: I4 RUN086–101: 10 aprobadas preliminares, 6 fallidas; I4.1 RUN102–107: 6 aprobadas preliminares (P20/P27/P28 en dos viewports). No se han revisado todas las evidencias originales y no se presentan como resultados I5. P07 RUN049 sigue en seguimiento. I5 no ejecutado contra Docker en el entorno asistido.

Actualización: ejecutar `python scripts/init_secrets.py` (conserva los archivos existentes) y `docker compose -p flor-vida-u3-test up -d --build`. Validación de seguridad: `python scripts/validar_seguridad_i5.py`; P18 recrea temporalmente Gateway con 20 s y restaura 1800 s. No borrar volúmenes ni reemplazar credenciales.

## U3-RC1 — campaña integral

Resultados históricos comunicados: RUN074 confirma P03 móvil (regresión U3-I3 16/16); RUN110–119, diez aprobaciones preliminares I5, con servicios activos y Aurora stock 20. Los 32 casos tienen antecedentes favorables, no una acreditación final única. Ver [procedimiento RC1](docs/unidad3/campana_RC1.md). No se modifican los RUN previos.
