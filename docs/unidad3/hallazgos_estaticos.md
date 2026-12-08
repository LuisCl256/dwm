# Hallazgos estáticos de B0 y decisiones de integración

No son incidencias observadas en ejecución. Prioridades se reflejan en inventario y protocolo.

| Hallazgo | Ubicación | Acción prevista |
|---|---|---|
| Catálogo local | frontend/js/catalogo.js | I1: GET Inventory, filtros, estados de carga/error/vacío |
| Token en memoria de una página | frontend/js/mi-cuenta.js | I2: sesión compartida por pestaña (sessionStorage inicialmente propuesto; riesgo XSS, no confundir con sesión revocada en servidor) y expiración/logout |
| Datos personales en URL y número aleatorio | pedido.js, confirmacion.js | I3: POST real y URL solo con identificador de pedido; verificar dueño |
| Creación de pedidos no idempotente | orders.py | I3: clave estable por cliente/operación, restricción única y tratamiento de fallos de reserva |
| Pago único por pedido ya indexado | payments.py | I3: recuperar pago existente tras 409; conservar separación de estados de pago y pedido; sin dinero real |
| GraphQL no consumido por frontend; correlación no propagada en llamadas internas | graphql_gateway.py | I3/I5: resumen real y trazas |
| Employee puede crear pago ajeno pero no leerlo; GraphQL exige permisos de ambos servicios | payments.py | I4: revisar contrato y principio de menor privilegio; no conceder acceso administrativo por interfaz |
| Cancelación puede persistir con liberación de stock pendiente | orders.py | I3/I5: revisar compensación y comunicar estado real; no afirmar atomicidad distribuida |
| Desactivar cliente no revoca por sí solo JWT ya emitido | clients.py, auth_service.py | I5: revisar control de cuenta activa y documentar política de sesión |
| Secretos generados/montados, no servicio administrador | common.py, compose.yaml, init_secrets.py | I5: administrador local real con identidades y permisos por servicio; revisar bootstrap y no exponer valores |
| Analytics asincrónico sin interfaz | analytics.py y messaging/ | I4: panel y recuperación; P27/P28 |

Conservar gRPC como no aplicable: el caso utiliza REST/GraphQL y eventos STOMP, sin necesidad justificada de streaming RPC; decisión histórica en docs/decisiones_arquitectonicas.md. Confirmar con el equipo. No sustituir ningún subsistema propio por un mock. No cambiar diseño visual salvo componentes necesarios para integración y manejo de errores.
