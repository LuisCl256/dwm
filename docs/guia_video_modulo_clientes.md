# Video de evidencia: módulo de clientes integrado

Esta extensión es una **etapa nueva de integración**, preparada a partir de la entrega anterior. No es evidencia de que la entrega anterior incluyera un servicio Auth o un contenedor frontend.

## Alcance

- `frontend`: Nginx sirve HTML y JS en `http://127.0.0.1:8080/mi-cuenta.html`.
- `gateway`: FastAPI en `http://127.0.0.1:8000`, con CORS restringido al frontend local.
- `auth`: servicio privado que valida la firma JWT RS256, emisor, audiencia, expiración y rol, y exige secreto interno.
- `clients`: valida credenciales con Argon2id, permisos y consulta/inserta usuarios en `flor_clients.clients`.
- `mongo`: persistencia mediante MongoDB; no publica puertos al host.

## Arranque

En PowerShell, con el proyecto y los secretos ya generados:

```powershell
# Desde la carpeta que contiene compose.yaml
docker compose config --quiet
docker compose up -d --build
docker compose ps -a
```

Si partes desde cero: `python -m pip install -r scripts/requirements.txt` y `python scripts/init_secrets.py` **antes** de Compose. No borres los secretos ni los volúmenes que ya usa tu instalación original.

## Preparar las evidencias

Abre cuatro terminales y mantén los logs a la vista:

```powershell
docker compose logs -f --tail 10 frontend
docker compose logs -f --tail 10 gateway
docker compose logs -f --tail 10 auth
docker compose logs -f --tail 10 clients
```

En el navegador abre `http://127.0.0.1:8080/mi-cuenta.html`, presiona F12, Network, selecciona Fetch/XHR y activa Preserve log.

1. Registrar usuario de prueba **nuevo**: POST `/auth/register` debe devolver 201; `clients` registra INSERT en MongoDB. No enseñes la contraseña en Network > Payload.
2. Iniciar sesión: POST `/auth/login` debe devolver 200; `clients` consulta Mongo y verifica Argon2id. El Gateway firma un JWT. No enseñes la respuesta de login en pestaña Response porque incluye el token.
3. Consultar mi perfil: GET `/api/clients/clients/me` debe devolver 200. Muestra la secuencia en logs: Gateway => Auth => Clients => Mongo. La cabecera X-Request-ID ayuda a correlacionar.
4. Intentar acceso admin: GET `/api/clients/clients` con rol cliente debe devolver 403; Gateway y Auth permiten un JWT válido, pero el backend deniega por permisos.
5. JWT alterado (opcional): GET `/api/clients/clients/me` devuelve 401; Auth deniega y Gateway no enruta al backend.

También puedes mostrar que MongoDB está saludable (`docker compose ps -a`) y que `clients` deja constancia de `find_one`/`insert_one` en sus logs. No se requiere habilitar logs de consultas a nivel de MongoDB ni publicar su puerto.

## Seguridad

- No grabar `secrets/`, claves `.pem`, variables privadas, contraseñas ni JWT completos.
- Usar nombre y correo ficticios. No capturar el panel Payload de Network cuando contenga una contraseña.
- Se usa una cuenta cliente sin privilegios, y el resultado 403 es un rechazo esperado, no un error del sistema.
- Los logs explícitos `[VIDEO ...]` contienen ruta, resultado y ID de traza, nunca contraseñas o tokens.
- Los endpoints de Auth y Clients siguen privados en redes Docker.

## Nota sobre la arquitectura

La emisión de JWT sigue en Gateway y la verificación de contraseñas sigue en Clients. Auth valida criptográficamente los JWT de peticiones privadas **antes de** que Gateway las enrute; Clients también los valida, y controla permisos por rol. Esta extensión no implementa un Secret Manager externo.
