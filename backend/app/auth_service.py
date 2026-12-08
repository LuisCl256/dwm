"""Valida JWT de forma centralizada para el API Gateway (demostración académica)."""
from typing import Annotated
import logging
from fastapi import FastAPI, Depends, Header, HTTPException
import httpx
from app.common import decode_token, require_internal, secret

log = logging.getLogger("uvicorn.error")
app = FastAPI(title="Flor & Vida | Auth Service (privado)")

@app.get("/health")
def health():
    return {"status": "ok", "service": "auth"}

@app.post("/internal/validate", dependencies=[Depends(require_internal)])
def validate_jwt(
    authorization: Annotated[str | None, Header()] = None,
    x_request_id: Annotated[str | None, Header()] = None,
):
    trace = x_request_id or "sin-id"
    if not authorization or not authorization.lower().startswith("bearer "):
        log.warning("[VIDEO AuthService] trace=%s JWT rechazado: Bearer ausente", trace)
        raise HTTPException(401, "Bearer requerido")
    try:
        user = decode_token(authorization.split(" ", 1)[1])
    except HTTPException:
        log.warning("[VIDEO AuthService] trace=%s JWT rechazado: firma/expiración/rol inválido", trace)
        raise
    try:
        with httpx.Client(timeout=5, trust_env=False) as client:
            result = client.post("http://clients:8000/internal/active", json={"sub": user["sub"], "role": user["role"]},
                                 headers={"X-Internal-Secret": secret("service_token"), "X-Request-ID": trace})
    except httpx.RequestError:
        raise HTTPException(503, "Identidad no disponible") from None
    if result.status_code != 200:
        log.info("trace=%s active_identity denied HTTP=%s", trace, result.status_code)
        raise HTTPException(401 if result.status_code == 401 else 503, "Identidad no autorizada")
    log.info("[VIDEO AuthService] trace=%s JWT validado con clave pública RSA; rol=%s", trace, user["role"])
    return {"valid": True, "role": user["role"], "sub": user["sub"]}
