# U3-I5 — Seguridad, secretos y reproducción

## Arquitectura y decisión
Administrador propio para el entorno académico local, no Vault ni un KMS comercial. Los archivos persistentes siguen en `secrets/` del host; `secret_manager` monta los valores de aplicación y los tokens de identidad como solo lectura. MongoDB y RabbitMQ conservan montajes de arranque y el aprovisionador usa los archivos necesarios para crear usuarios. La contraseña raíz MongoDB no se monta en el administrador. Los clientes Python reciben solo `sm-token` individual, no los valores de aplicación. `common.secret` usa HTTP privado con autenticación Bearer e identidad; falla sin volver a archivos cuando está configurado el administrador. `private_secrets` es red interna sin puertos publicados; frontend no participa.

| Identidad | Secretos autorizados |
|---|---|
| gateway | jwt_private.pem, jwt_public.pem, service_token |
| auth | jwt_public.pem, service_token |
| inventory | jwt_public.pem, mongo-inventory-password, service_token |
| clients | jwt_public.pem, mongo-clients-password, service_token |
| orders | jwt_public.pem, mongo-orders-password, service_token |
| payments | jwt_public.pem, mongo-payments-password, service_token |
| graphql | jwt_public.pem |
| analytics | jwt_public.pem, mongo-analytics-password |
| order_producer | mongo-orders-password, rabbitmq-password |
| payment_producer | mongo-payments-password, rabbitmq-password |
| analytics_consumer | mongo-analytics-password, rabbitmq-password |

La auditoría registra nombre permitido (o unknown), identidad conocida (o unknown) y estado, nunca token ni valor. Tokens propios se generan una sola vez; los valores existentes se conservan. No se registra cuerpo de respuesta ni encabezados. La lectura de claves JWT y la conexión a MongoDB se mantienen en memoria por proceso; la recuperación no equivale a rotación dinámica. El token interno compartido preexistente sigue existiendo para llamadas internas. Auth Service ahora verifica identidad activa y rol actual en Clients antes de autorizar una solicitud protegida del Gateway. Logout de navegador continúa siendo local: no revoca globalmente todos los JWT de una cuenta activa. Servicios privados siguen verificando JWT; no se afirma revocación universal ante un compromiso de red interna.

## Instalación
Desde la raíz en PowerShell, sin eliminar datos:
```powershell
python scripts/init_secrets.py
docker compose -p flor-vida-u3-test config --quiet
docker compose -p flor-vida-u3-test up -d --build
docker compose -p flor-vida-u3-test ps -a
Invoke-RestMethod http://127.0.0.1:8000/health
(Invoke-RestMethod http://127.0.0.1:8000/api/inventory/products).Count
```
No regenerar ni borrar credenciales; el script solo crea faltantes. No entregar secrets/. P29 primero, luego P30, P31, P32 y P18. `python scripts/validar_seguridad_i5.py --caso P29 --viewport escritorio` permite pruebas individuales; el script completo cubre ambos tamaños. P18 recrea el Gateway con TTL de 20 s, espera la expiración real, verifica 401 y restaura 1800 s con un login nuevo. Si se interrumpe, restaurar manualmente:
```powershell
$env:FLOR_JWT_TTL_SECONDS = '1800'
docker compose -p flor-vida-u3-test up -d --no-deps --force-recreate gateway
Remove-Item Env:FLOR_JWT_TTL_SECONDS
```
P30–32 crean un pedido ficticio de dos Aurora y cancelan para restaurar stock 20; no iniciar si hay compras simultáneas. La revisión humana de evidencias sigue pendiente. P24 añade revocación para cuenta desactivada. Ejecutar suites anteriores con etiquetas I5 tras verificar esta versión.

## Comprobación estática y aislada
Se compilaron archivos Python; YAML parseado y se comprobaron montajes, redes, puertos y dependencias. TestClient con credenciales sintéticas: 99 combinaciones identidad/nombre, 3 negativos adicionales y health. No es prueba de interoperabilidad Docker. Los controles reales no se han ejecutado en el entorno asistido. No se modifica ningún RUN anterior.

## Límites de validez
Entorno local, HTTP sin TLS en red privada, credenciales en archivos del host, identidades con tokens estáticos, sin cifrado en reposo propio ni rotación automática, sin garantías frente a operador Docker malicioso o contenedor comprometido. En producción se requiere TLS, un gestor endurecido con rotación, identidad de workload, monitorización, control de acceso al host y revisión de seguridad. Los logs del gestor se vinculan por identidad, nombre y ventana temporal, no por correlación de cada llamada. La prueba de no exposición es acotada a artefactos saneados, no auditoría exhaustiva.
