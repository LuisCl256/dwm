# U3-I4 – Administración y analítica (implementación, no validación real)

## Contratos y decisiones

La página `administracion.html` usa `FlorSession.request`, consulta `GET /api/clients/clients/me` y muestra las vistas según el rol devuelto por el servidor. El empleado accede a pedidos; el administrador a todos los módulos. La interfaz no constituye un control de seguridad por sí misma: las rutas privadas mantienen sus permisos existentes. No se modificaron los servicios Python. El acceso se inicia desde Mi cuenta.

| Módulo | Rutas por Gateway | Operaciones |
|---|---|---|
| Productos | `/api/inventory/products[/id]` | GET, POST, PATCH, DELETE (desactivación) |
| Pedidos | `/api/orders/orders[/numero]` | GET, PATCH estado permitido |
| Clientes | `/api/clients/clients[/id]` | GET y DELETE (desactiva cuentas client desde UI) |
| Pagos | `/api/payments/payments[/id]` | GET y PATCH aprobado/rechazado |
| Analítica | `/api/analytics/analytics/summary`, `/api/analytics/analytics/products/top?limit=20` | GET; indicadores y ranking |

Se usan elementos DOM y textContent, no interpolación HTML. Se conserva la estética y se añade diseño adaptable. Los listados del backend tienen límites (pedidos y clientes 100, pagos 100); el buscador de identificador exacto permite acceder a registros fuera de esos límites. Inventory solo lista productos activos. El administrador puede modificar precio, stock, categoría, nombre y descripción. No se gestionan cuentas de personal desde UI; se provisionan por CLI. No se muestran contraseñas, hashes ni JWT. Los estados de pedidos se limitan en UI, pero se comprueban independientemente en servidor. El pago es ficticio; no equivale a dinero real y no hay reembolso al cancelar; el contrato actual permite resolver pagos pendientes de pedidos ya cancelados, limitación de reglas de negocio. Analítica cuenta eventos históricos incluso de pedidos cancelados; no es contabilidad de ingresos reales. No se demuestra revocación inmediata de JWT de una cuenta desactivada.

## Preparar y ejecutar

Crear un admin ficticio (solo si no existe): `docker compose -p flor-vida-u3-test exec clients python -m app.admin_cli`. Seleccionar admin, nombre ficticio, correo ficticio (p.ej. admin.u3@example.org), contraseña local de al menos 12 caracteres. No incluir credenciales en evidencias. Acceder a Mi cuenta, iniciar sesión, abrir Administración. Crear opcionalmente empleado mediante el mismo CLI, rol employee. Verificar que solo dispone de Pedidos; comprobar que el backend rechaza PATCH de pago como empleado (control manual complementario).

Reconstruir solo frontend: `docker compose -p flor-vida-u3-test up -d --build --no-deps frontend`. Verificar versión con recarga sin caché. Ejecutar `python scripts/validar_admin_i4.py --caso P22` para primer control; luego `python scripts/validar_admin_i4.py`. Usar `--viewport movil` si se quiere ejecutar la suite móvil. El script pide credenciales mediante getpass, no las persiste. No hay restauración total automática: guarda registros ficticios e historial de eventos. Usar exclusivamente entorno local de prueba. Conservar todas las carpetas RUN. No paralelizar ejecuciones ni compras. Si la restauración falla, detener y diagnosticar. Revisar evidencias humanas, no compartir secretos. Las pruebas de regresión existentes etiquetan la versión I4, por lo que deben ejecutarse solo tras desplegar esta versión.

## Aclaraciones previas de protocolo (v1.2 de preparación I4)

Los criterios de aceptación no cambian. P22 usa un ID único `ramo-prueba-u3-<sufijo>` para evitar conflictos con productos desactivados de ejecuciones anteriores. P23 prepara pedido con un producto exclusivo de prueba y lo entrega; no consume Aurora. P20, P25 y P26 usan productos exclusivos de prueba y cancelan pedidos propios de preparación cuando el estado permite. P24 registra una cuenta ficticia única y comprueba que no se puede iniciar nueva sesión tras desactivación. P27 usa Aurora de 20 unidades y dos unidades por 37980; la analítica es acumulativa, requiere que no haya otros eventos pendientes ni acciones concurrentes. La ventana de 60 segundos no es un SLA. Si se observan eventos ajenos o divergencia, conservar fallo y revisar antes de repetir. P28 detiene Analytics y comprueba mensaje y recuperación. P27 detiene analytics_consumer, no Mongo/RabbitMQ; se intenta restaurar en finally. P26 verifica ausencia de evento al momento de consulta, no una garantía de ausencia futura. Preparación de pedidos/pagos por API es un fixture declarado y no cuenta como evidencia de UI de cliente; las mutaciones evaluadas de administrador son desde UI. Controles de transiciones inválidas, segundo pago y rol insuficiente se hacen por HTTP como complemento. El control independiente usa API, eventos de Analytics por pedido y evidencias numeradas. P22 además requiere verificar desactivación persistente (consulta privada documentada abajo). El control de UI móvil no equivale a dispositivo físico. P20 se prueba con cliente, el control complementario con empleado queda manual.

Para P22 consultar con identidad privada sin imprimir secretos, reemplazar ID ficticio por el que aparezca en crear.json:

```powershell
docker compose -p flor-vida-u3-test exec -T inventory python -c "from app.common import mongo_db; import json,sys; d=mongo_db().products.find_one({'id':sys.argv[1]},{'_id':0,'id':1,'activo':1,'precio':1}); print(json.dumps(d))" ID_FICTICIO
```

Guardar salida como evidencia asociada a RUN. Revisar coherencia de UI, respuestas y efectos; en P27 comparar valores visibles con los archivos de métricas y ranking. Si falta evidencia requerida, no consolidar la prueba como demostrada.

## Estado y límites

Pruebas del script no ejecutadas contra Docker por el asistente. Sintaxis Python/JS comprobada localmente. No se afirma éxito de P20 ni P22–P28. P18, P29–P32 y gestor de secretos dedicado siguen pendientes. P07 presenta antecedente intermitente (RUN049; repetición RUN068 favorable), conservar resultados. U3-I4 no modifica lógica de negocio; se mantienen limitaciones de concurrencia y seguridad previamente registradas.

Bitácora propuesta: I4 | 2026-12-07 | U3-I4 | F08–F12 / F13 | sin pantalla administrativa previa | panel y suite | P20/P22–P28 | implementado, pendiente de ejecución | validar y registrar incidencias. Incorporar esta fila a bitacora.csv conservando las filas locales.


**Revisión U3-I4.1:** el Gateway exige `/api/{service}/{path}` con la raíz privada incluida. Rutas corregidas en frontend y suite; consultar [diagnóstico INC-005/006](diagnostico_I4_1.md).
