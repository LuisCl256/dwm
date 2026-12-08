# U3-I3 — Compra real, pago simulado e historial

## Contratos

- `GET /api/inventory/products`: lista de opciones, precio y stock real. El formulario selecciona un ID y una cantidad (1–50); un producto por pedido en esta interfaz; el backend conserva el contrato multilínea.
- `POST /api/orders/orders`: JWT; nombre, email, teléfono, `items:[{product_id,quantity}]`, fecha ISO, dirección, mensaje y `idempotency_key` (UUID). El importe es exclusivamente calculado por Orders. HTTP 201 tanto para creación como para repetición de una solicitud ya persistida con la misma clave/cuerpo/cliente. Cambio de cuerpo con clave usada: 409. Rechazo de stock: 409 sin pedido.
- `POST /api/payments/payments`: JWT, `numero_pedido`; 201 pendiente, monto CLP del pedido; duplicado 409. El cliente no aprueba ni rechaza el pago. No hay cobro ni proveedor externo.
- `POST /graphql`: JWT, `orderOverview(orderNumber:...)` agrega Orders y Payments. Ausencia legítima de pago es null; errores de dependencia u autorización ocultan el resumen. Una consulta REST del pedido complementa los datos de entrega. El número en URL no es autorización.
- `GET /api/orders/orders`, `PATCH /api/orders/orders/{numero}`: historial y cancelación propia según reglas vigentes. Cancelar libera stock una vez si Inventory funciona; no realiza reembolso.

## Decisiones y límites

La clave de reintento es opcional para compatibilidad con consumidores previos; el frontend la genera y conserva en memoria durante los reintentos de la misma página. Orders reclama la clave en Mongo mediante `_id` único por cliente, verifica huella del cuerpo y recupera el pedido original si ya existe. Una respuesta incierta sin pedido visible deja la operación bloqueada para conciliación; no se fuerza otra reserva. Si se recarga o se cierra la página antes de confirmar, la clave en memoria se pierde: consultar historial antes de repetir. No se demuestra idempotencia entre claves distintas, recuperación automática de fallos de proceso ni transacciones distribuidas. Los pedidos antiguos sin clave no tienen esta garantía. Las reservas parciales y los fallos de compensación siguen sujetos a reconciliación. Cancelar pedidos con pagos pendientes no modifica el estado de Payments: ambos estados se muestran separados; gestión administrativa pendiente. Las trazas registran referencias de pedido y no contenido del formulario. La comprobación de seguridad definitiva queda pendiente.

## Instalación incremental (PowerShell)

Extraer parche sobre U3-I2 preservando secretos y evidencias. Ejecutar `docker compose -p flor-vida-u3-test config --quiet` y `docker compose -p flor-vida-u3-test up -d --build --no-deps frontend gateway orders inventory payments graphql`. Abrir catálogo, iniciar sesión y seleccionar Aurora; verificar formulario y resumen. No regenerar secretos ni borrar volúmenes.

## Protocolo v1.1 — aclaración de ejecución

Se conservan los criterios de protocolos v1.0. La suite `python scripts/validar_compra_i3.py` ejecuta P04–P12, P19 y P21 en escritorio y móvil emulados. Para evitar restauración destructiva repetida, cada caso usa una cuenta única y verifica Aurora stock 20; al terminar cancela los pedidos propios del caso, comprueba stock restaurado y conserva los registros ficticios. P06 repite exactamente el cuerpo capturado desde el POST de la interfaz, con la misma clave, como control HTTP complementario (no simula pérdida de respuesta). P07 combina bloqueo del teléfono inválido en UI y control HTTP. P09 repite POST mediante control HTTP; P12 consulta exceso de alias mediante control HTTP. P19 usa una segunda cuenta. P11 detiene y reinicia Payments. Esta restauración lógica no equivale a limpiar toda la base: los pedidos cancelados y pagos ficticios permanecen. Para ejecuciones finales independientes, seguir el procedimiento completo de restauración acordado y conservar evidencias. Si stock no es 20 o la limpieza falla, diagnosticar antes de repetir. No modificar registros previos ni datos útiles.

Los archivos generados incluyen respuestas saneadas (campos seleccionados), capturas, consulta independiente de reserva por ID mediante lectura local desde Inventory y trazas correlacionadas. Revisar calidad y corroboración antes de dar resultados por definitivos. P18/P20 y P22–P32 no cubiertos completamente por esta suite. P13–P17 y P01–P03 pueden repetirse con scripts existentes, identificados como U3-I3.

## Estado de verificación

Se verificó compilación Python, sintaxis JavaScript y estructura del parche; no se ejecutó Docker en el entorno asistido (no disponible). No se afirma aprobación funcional de U3-I3. Revisar protocolo con el equipo y registrar cambios antes de ejecutar.
