# Diagnóstico de arranque U3-B1 (comandos reportados por el integrante)

Transcripción parcial de los resultados compartidos en conversación; no es una ejecución independiente por el asistente. Fecha de recepción: 2026-12-04 (Chile); hora exacta y ejecutor nominal de ejecución no informados. No contiene credenciales. No corresponde a P01–P32.

- Python 3.14.7; Docker 29.9.3 (build 5457199); Docker Compose v5.7.0.
- Generación de 10 archivos de secretos reportada; `docker compose ... config --quiet` sin error; construcción de 13 imágenes finalizada.
- Arranque inicial bloqueado: `Bind for 127.0.0.1:8080 failed: port is already allocated`.
- Diagnóstico: `flor-vida-frontend-1` publica `127.0.0.1:8080->80/tcp`; `flor-vida-gateway-1` publica `127.0.0.1:8000->8000/tcp`; `docker compose ls` mostraba `flor-vida running(13)` y `flor-vida-u3-test running(1)`.
- Corrección: `docker ps --filter "label=com.docker.compose.project=flor-vida" -q | ForEach-Object { docker stop $_ }` devolvió 13 IDs; `docker compose -p flor-vida-u3-test up -d` reportó 14 servicios iniciados o activos y tarea `mongo_provision` Exited; Mongo y broker healthy. `ps -a` muestra 14 servicios Up; no confirma código de salida de provisión, ni publicación de frontend (columna Ports reportada incompleta).
- `Invoke-RestMethod http://127.0.0.1:8000/health` → `status ok`, `service gateway`.
- `(Invoke-RestMethod http://127.0.0.1:8000/api/inventory/products).Count` → `9`.

Conclusión acotada: resuelto el bloqueo por conflicto de puertos; Gateway e Inventory respondieron desde host. Falta corroborar acceso visual, publicación frontend y pruebas integradas. Conservar el registro original de PowerShell por separado y no reemplazarlo con esta síntesis.
