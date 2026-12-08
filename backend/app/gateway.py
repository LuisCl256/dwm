"""ÚNICO puerto HTTP publicado: autenticación JWT y proxy de rutas permitidas."""
from __future__ import annotations
import os
import logging
from uuid import uuid4
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field, ConfigDict

from app.common import issue_token, secret

app = FastAPI(title="Flor & Vida | API Gateway", version="1.0.0")
log = logging.getLogger("uvicorn.error")
# Los navegadores acceden al frontend en 8080 y al Gateway en 8000.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8080", "http://localhost:8080"],
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["X-Request-ID"],
)


def new_trace() -> str:
    return uuid4().hex[:12]


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, exc: RequestValidationError):
    trace = new_trace()
    log.info("trace=%s entrada inválida HTTP=422", trace)
    return JSONResponse(status_code=422, content={"detail": "Datos inválidos"}, headers={"X-Request-ID":trace})


async def validate_by_auth(authorization: str, trace: str) -> None:
    """Pide autorización al contenedor Auth antes de enrutar a un backend."""
    log.info("[VIDEO Gateway] trace=%s solicitando validación de JWT a AuthService", trace)
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            result = await client.post(
                "http://auth:8000/internal/validate",
                headers={"Authorization": authorization,
                         "X-Internal-Secret": secret("service_token"),
                         "X-Request-ID": trace},
            )
    except httpx.RequestError:
        log.error("[VIDEO Gateway] trace=%s AuthService inaccesible", trace)
        raise HTTPException(502, "Servicio de autorización no disponible", headers={"X-Request-ID": trace})
    if result.status_code != 200:
        log.warning("[VIDEO Gateway] trace=%s AuthService denegó solicitud HTTP=%s; no se enruta", trace, result.status_code)
        raise HTTPException(result.status_code if result.status_code in (401,403) else 502,
                            "Token inválido o acceso denegado", headers={"X-Request-ID": trace})
    log.info("[VIDEO Gateway] trace=%s AuthService aprobó JWT", trace)


SERVICES = {
    "inventory": ("http://inventory:8000", "products"),
    "orders": ("http://orders:8000", "orders"),
    "clients": ("http://clients:8000", "clients"),
    "payments": ("http://payments:8000", "payments"),
    "analytics": ("http://analytics:8000", "analytics"),
}


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nombre: str = Field(min_length=3, max_length=120)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    telefono: str | None = Field(default=None, max_length=40)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: str


async def call_clients(path: str, data: dict, trace: str):
    log.info("[VIDEO Gateway] trace=%s enrutando POST %s al backend Clients", trace, path)
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            result = await client.post("http://clients:8000" + path, json=data,
                                       headers={"X-Internal-Secret": secret("service_token"), "X-Request-ID": trace})
    except httpx.RequestError:
        raise HTTPException(502, "Servicio de clientes no disponible", headers={"X-Request-ID":trace})
    # Respuestas propias de Clients sin encabezados internos.
    if result.status_code >= 400:
        try:
            detail = result.json().get("detail", "Solicitud inválida")
        except Exception:
            detail = "Solicitud inválida"
        raise HTTPException(result.status_code if result.status_code < 500 else 502, detail if isinstance(detail,str) and result.status_code < 500 else "Solicitud inválida", headers={"X-Request-ID":trace})
    log.info("[VIDEO Gateway] trace=%s respuesta backend Clients HTTP=%s", trace, result.status_code)
    return result.json()


@app.get("/health")
def health():
    return {"status": "ok", "service": "gateway"}


@app.post("/auth/register", status_code=201)
async def register(body: RegisterRequest, response: Response):
    trace = new_trace()
    response.headers["X-Request-ID"] = trace
    return await call_clients("/internal/register", body.model_dump(mode="json"), trace)


@app.post("/auth/login")
async def login(body: LoginRequest, response: Response):
    trace = new_trace()
    response.headers["X-Request-ID"] = trace
    person = await call_clients("/internal/login", body.model_dump(mode="json"), trace)
    log.info("[VIDEO Gateway] trace=%s credenciales confirmadas por Clients; JWT emitido rol=%s", trace, person["role"])
    ttl = int(os.getenv("JWT_TTL_SECONDS", "1800"))
    if not 5 <= ttl <= 1800:
        raise HTTPException(503, "Configuración de sesión inválida")
    token = issue_token(person["id"], person["role"], expiry_seconds=ttl)
    return {"access_token": token, "token_type": "bearer", "expires_in": ttl,
            "role": person["role"]}


@app.api_route("/api/{service}/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
async def route(service: str, path: str, request: Request):
    trace = new_trace()
    log.info("[VIDEO Gateway] trace=%s recibió %s /api/%s/%s", trace, request.method, service, path)
    if service not in SERVICES:
        raise HTTPException(404, "Servicio desconocido")
    base, allowed_root = SERVICES[service]
    segments = path.split("/")
    # No exponer operaciones de servicio /internal, /docs, /health, etc.
    if not path or segments[0] != allowed_root or any(
            s.lower() in {".", "..", "internal"} or not s for s in segments):
        raise HTTPException(404, "Ruta no expuesta por el Gateway")

    public_read = service == "inventory" and request.method == "GET" and allowed_root == segments[0]
    authorization = request.headers.get("authorization", "")
    if authorization:
        pieces = authorization.split(" ", 1)
        if len(pieces) != 2 or pieces[0].lower() != "bearer":
            raise HTTPException(401, "Se requiere Bearer válido")
        await validate_by_auth(authorization, trace)
    elif not public_read:
        raise HTTPException(401, "Bearer token requerido", headers={"X-Request-ID":trace})

    target = f"{base}/{path}"
    log.info("[VIDEO Gateway] trace=%s enrutando %s a backend=%s ruta=/%s", trace, request.method, service, path)
    headers = {"X-Request-ID": trace}
    if authorization:
        headers["Authorization"] = authorization
    if request.headers.get("content-type"):
        headers["Content-Type"] = request.headers["content-type"]
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            result = await client.request(request.method, target, headers=headers,
                                          content=await request.body(),
                                          params=request.query_params)
    except httpx.RequestError:
        log.warning("trace=%s backend=%s no disponible HTTP=502", trace, service)
        raise HTTPException(502, "Servicio interno no disponible", headers={"X-Request-ID": trace})
    if result.status_code == 422:
        return JSONResponse(status_code=422, content={"detail":"Datos inválidos"}, headers={"X-Request-ID":trace})
    returned_headers = {}
    if result.headers.get("content-type"):
        returned_headers["content-type"] = result.headers["content-type"]
    returned_headers["X-Request-ID"] = trace
    log.info("[VIDEO Gateway] trace=%s backend=%s respondió HTTP=%s", trace, service, result.status_code)
    return Response(content=result.content, status_code=result.status_code,
                    headers=returned_headers)


@app.post("/graphql", include_in_schema=True, tags=["GraphQL"])
async def graphql_proxy(request: Request):
    """Endpoint externo único de GraphQL; el servidor GraphQL permanece privado."""
    trace = new_trace()
    body = await request.body()
    if len(body) > 16384:
        raise HTTPException(413, "Consulta GraphQL demasiado grande")
    if "application/json" not in request.headers.get("content-type", ""):
        raise HTTPException(415, "GraphQL requiere application/json")
    authorization = request.headers.get("authorization")
    if authorization:
        parts = authorization.split(" ", 1)
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise HTTPException(401, "Bearer token inválido")
        await validate_by_auth(authorization, trace)
    headers = {"Content-Type": "application/json", "X-Request-ID": trace}
    if authorization:
        headers["Authorization"] = authorization
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            result = await client.post("http://graphql:8000/graphql", content=body, headers=headers)
    except httpx.RequestError:
        raise HTTPException(502, "Gateway GraphQL no disponible")
    log.info("trace=%s graphql respondió HTTP=%s", trace, result.status_code)
    return Response(content=result.content, status_code=result.status_code,
                    media_type="application/json", headers={"X-Request-ID": trace})
