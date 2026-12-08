"""Private, scoped file-backed secret service for the local Compose environment."""
import logging
import secrets
from pathlib import Path
from typing import Annotated
from fastapi import FastAPI, Header, HTTPException, Response
from app.secret_policy import POLICY

ROOT = Path('/run/secrets')
log = logging.getLogger('uvicorn.error')
app = FastAPI(title='Flor Vida | Secret manager', docs_url=None, redoc_url=None, openapi_url=None)

def read(name):
    value = (ROOT / name).read_text(encoding='utf-8').strip()
    if not value:
        raise ValueError('Empty secret')
    return value

@app.get('/health')
def health():
    try:
        for identity in POLICY:
            read('sm-' + identity)
        for name in set().union(*POLICY.values()):
            read(name)
    except (OSError, ValueError):
        raise HTTPException(503, 'Administrador no preparado') from None
    return {'status': 'ok', 'service': 'secret_manager'}

@app.get('/v1/secrets/{name}')
def retrieve(name: str, response: Response,
             x_service_identity: Annotated[str | None, Header()] = None,
             authorization: Annotated[str | None, Header()] = None):
    identity = x_service_identity if x_service_identity in POLICY else 'unknown'
    safe_name = name if name in set().union(*POLICY.values()) else 'unknown'
    if identity == 'unknown' or not authorization or not authorization.startswith('Bearer '):
        log.info('secret_audit identity=%s name=%s result=401', identity, safe_name)
        raise HTTPException(401, 'Identidad requerida')
    try:
        valid = secrets.compare_digest(authorization[7:].encode(), read('sm-' + identity).encode())
    except (OSError, ValueError):
        raise HTTPException(503, 'Administrador no preparado') from None
    if not valid:
        log.info('secret_audit identity=%s name=%s result=401', identity, safe_name)
        raise HTTPException(401, 'Identidad inválida')
    if name not in POLICY[identity]:
        log.info('secret_audit identity=%s name=%s result=403', identity, safe_name)
        raise HTTPException(403, 'Secreto no autorizado')
    try:
        value = read(name)
    except (OSError, ValueError):
        log.info('secret_audit identity=%s name=%s result=503', identity, safe_name)
        raise HTTPException(503, 'Secreto no disponible') from None
    log.info('secret_audit identity=%s name=%s result=200', identity, safe_name)
    response.headers['Cache-Control'] = 'no-store'
    return {'value': value}
