# Entorno y restauración - U3-B1
> Este documento conserva la configuración y los procedimientos
> históricos de U3-B1. Para la instalación y reproducción de la
> versión definitiva U3-RC2, consultar la sección 4 del README
> principal y reproduccion_independiente_RC2.md.

## Ficha de entorno

| Campo | Configuración prevista / valor observado |
|---|---|
| Versión fuente | U3-B1 |
| Host | Windows + Docker Desktop |
| Docker / Compose / Python host | Docker 29.9.3; Compose v5.7.0; Python 3.14.7 |
| Backend | Python 3.12-slim; dependencias fijadas en backend/requirements.txt |
| Persistencia | MongoDB 7.0; índices y datos iniciales creados al arrancar; no hay migrador independiente |
| Frontend | Nginx 1.27-alpine; HTML/CSS/JS |
| Mensajería | RabbitMQ (ver Dockerfile), STOMP; registrar imagen real |
| Imágenes | `docker compose -p flor-vida-u3-test images`; registrar IDs efectivos, pues etiquetas pueden cambiar |
| Navegador | Chromium 159.0.8154.6 |
| Viewports | 1440×900 y 390×844 emulado |
| Zona | America/Santiago; guardar hora ISO 8601 con offset |
| Datos | Catálogo semilla, cuentas ficticias por rol; no datos de producción |
| Dependencias | Servicios propios reales, Payments simula pagos internamente; no proveedor externo; secretos por archivos en B1, administrador dedicado pendiente; gRPC no aplica según decisión histórica |

## Inicio aislado (PowerShell)

Extraer el ZIP a una carpeta nueva. No ejecutar simultáneamente otra versión en 8000/8080. Si U2 está funcionando, detenerla desde su carpeta con `docker compose stop` (no borrar sus volúmenes).

```powershell
python --version
docker --version
docker compose version
python -m pip install -r scripts/requirements.txt
python scripts/init_secrets.py
docker compose -p flor-vida-u3-test config --quiet
docker compose -p flor-vida-u3-test up -d --build
docker compose -p flor-vida-u3-test ps -a
Invoke-RestMethod http://127.0.0.1:8000/health
(Invoke-RestMethod http://127.0.0.1:8000/api/inventory/products).Count
```

Abrir http://127.0.0.1:8080/ y Mi cuenta. El catálogo B1 todavía utiliza datos locales: no clasificar este arranque como prueba E2E del catálogo integrado. El servicio de provisión puede finalizar correctamente con código 0; revisar estado de los demás servicios. Si hay errores, registrar logs pertinentes sin valores sensibles. Registrar las cuentas del equipo y responsables de cada prueba sin almacenar claves.

## Cuentas de personal (solo entorno de prueba)

```powershell
docker compose -p flor-vida-u3-test exec clients python -m app.admin_cli
```

Crear admin y employee por separado con los correos del protocolo; usar contraseñas ficticias de mínimo 12 caracteres. Crear clientes A/B mediante la pantalla Mi cuenta. No guardar contraseñas en README, CSV ni logs. Los valores reales de credenciales no son evidencia.

## Restauración controlada

**Destructivo solo para la instalación ficticia `flor-vida-u3-test`**: verificar primero nombre de proyecto, carpeta y que no haya datos que conservar. No ejecutar contra U2 ni contra otra versión con datos útiles. Antes de restaurar, exportar evidencias saneadas a una carpeta del host fuera de volúmenes.

```powershell
docker compose -p flor-vida-u3-test ps -a
# Solo si se confirmó que este proyecto contiene exclusivamente datos ficticios:
docker compose -p flor-vida-u3-test down -v
docker compose -p flor-vida-u3-test up -d --build
docker compose -p flor-vida-u3-test ps -a
```

No borrar ni regenerar secretos de forma parcial. Recrear las cuentas ficticias y preparar los fixtures de cada prueba. Confirmar nueve productos activos y stock inicial de 20, sin pedidos ni pagos previos para pruebas independientes. Las pruebas encadenadas preservan el estado solo durante esa cadena. Registrar cualquier diferencia y no mezclar ejecuciones de diferentes versiones.

## Evidencias y revisión

Usar `RUN001`, `RUN002`, etc. y `E001`, `E002`, etc., únicos incluso tras repetir una prueba. Guardar bajo `evidencias/RUNnnn/` y registrar rutas relativas en el índice. Una ejecución puede aportar múltiples archivos. No usar archivos de ejemplo como evidencias. Excluir tokens JWT, cookies, encabezados Authorization, contraseñas, claves privadas y datos reales. Registrar cualquier enmascaramiento. Conservar fallos y limitaciones. Para detener/reiniciar una dependencia en P03/P11/P27/P28, usar el mismo nombre de proyecto y `stop SERVICIO` / `start SERVICIO`; comprobar recuperación y volver al estado inicial.
