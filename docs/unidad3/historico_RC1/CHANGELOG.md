# CHANGELOG

## U3-RC1

- Congelación del código de aplicación I5; etiquetas RC1 en las cinco suites.
- Control de campaña y huellas de código e imágenes; consolidación preliminar sin sobrescribir evidencias.
- P07 comprueba teléfono, fecha y cantidad por separado; fechas de entrega de compra/admin ajustadas a mañana. P24 explicita control JWT previo, ya implementado en I5.
- Resultados históricos I5 comunicados 10/10; campaña RC1 no ejecutada todavía.

## U3-I5 - 2026-12-07

- Administrador privado de secretos con ACL por identidad, auditoría sin valores y cuarta red interna.
- Verificación de cuenta activa en Auth y TTL configurable de prueba; 1800 s por defecto.
- P18/P29-P32 implementadas, P24 añade comprobación de JWT previo. Etiquetas de suites actualizadas.
- P20/P27/P28 aprobadas preliminarmente en I4.1 (RUN102-107); conservar los fallos I4. Validación real I5 pendiente.

## U3-I3 - 2026-12-06

- Pedido autenticado con precio calculado por Orders, reserva de stock, clave de operación, pago pendiente y resumen GraphQL. Sin datos personales en URL. Historial y cancelación.
- P04-P12, P19, P21: script de validación real preparado, sin ejecución Docker en entorno asistido.
- Registro de resultados I2 reportados e INC-002; regresiones pendientes.

## U3-I2 - 2026-12-05

- Sesión por pestaña, perfil editable, navegación y cierre local. Validación teléfono y respuestas 422 sin entradas sensibles.
- Suite P13-P17, pendiente de ejecutar contra Docker. P18 y controles completos P19/P20 pendientes.
- Se registran resultados I1 comunicados (6 aprobaciones preliminares) sin alterar los RUN originales.

## U3-I1 - 2026-12-04

- Catálogo consume REST Inventory, elimina productos locales, muestra stock y estados, permite reintentar. DOM seguro para campos dinámicos.
- Correlación de lecturas de catálogo y error de conexión al servicio.
- INC-001: conflicto de puertos resuelto en el entorno B1 según registro del integrante.
- Control DOM con fetch simulado aprobado en dos viewports; prueba HTTP local bloqueada en entorno asistido. Pruebas reales P01-P03 pendientes.

## U3-B1 - 2026-11-29

- Planificación v1.0: 14 requisitos y 32 pruebas, inventario y anexos editables, protocolo de restauración e indicadores.
- Sin cambios en código funcional. No hay ejecuciones funcionales nuevas. Revisión por integrantes pendiente.

## U3-B0

- Consolidación Entrega 2 y dos parches del módulo Clientes.


## Entrega final

- Consolidación del backend sobre la base de la etapa 2.
- README actualizado como documento principal de entrega.
- Agregada checklist de cumplimiento de rúbrica.
- Agregado documento de decisiones arquitectónicas.
- Agregado guion breve de demostración/defensa.
- Frontend preservado para integración posterior.

## Etapa 2

- GraphQL Gateway.
- RabbitMQ STOMP.
- Productor/consumidor adaptados.
- Servicio de analítica.

## Etapa 1

- Servicios Inventory, Orders, Clients y Payments.
- API Gateway REST.
- Seguridad básica con JWT.
- Docker Compose con redes pública y privada.

## U3-I4
- Panel administrativo por rol, productos/pedidos/clientes/pagos, indicadores y ranking de Analytics.
- Script de validación y aclaraciones de fixtures; sin ejecución Docker por el asistente.
- Regresión histórica comunicada: RUN069-073 y RUN075-084 favorables; RUN074 pendiente de comprobar.


## U3-RC1 - consolidación documental posterior a la campaña

- Se conserva la aplicación e instrumento P07 rev. 1.5 que coinciden con las huellas registradas.
- Se incorporan 185 RUN originales, matrices, índice y conclusiones; 64/66 ejecuciones favorables de RC1 + revalidación.
- INC-007 corregida; INC-008 (desborde móvil) abierta. Cuatro requisitos parcialmente demostrados; manual responsivo y aportes pendientes. No hay cambios de código ni nueva ejecución Docker.
