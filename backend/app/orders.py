"""Orders: pedido con detalle 1:N, reserva stock y autorización de propietarios."""
from __future__ import annotations
from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
import os
import hashlib
import json
import logging
import re
from typing import Annotated, Literal
from uuid import uuid4
from zoneinfo import ZoneInfo

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.common import mongo_db, principal, require_internal, secret, strip_mongo
from app.events import order_event

INVENTORY_URL = os.getenv("INVENTORY_URL", "http://inventory:8000")
TRANSITIONS = {
    "recibido": {"preparando", "cancelado"},
    "preparando": {"despachado", "cancelado"},
    "despachado": {"entregado"},
    "entregado": set(),
    "cancelado": set(),
}


def internal_headers(trace=None):
    headers = {"X-Internal-Secret": secret("service_token")}
    if trace: headers["X-Request-ID"] = trace
    return headers


def call_inventory(method: str, url: str, *, data=None, trace=None):
    try:
        with httpx.Client(timeout=8) as client:
            res = client.request(method, INVENTORY_URL + url, headers=internal_headers(trace), json=data)
    except httpx.RequestError:
        raise HTTPException(502, "Inventory no está disponible")
    if res.status_code >= 400:
        raise HTTPException(res.status_code if 400 <= res.status_code < 500 else 502,
                            f"Inventory rechazó la operación: {res.text[:300]}")
    return res.json()


class OrderItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: str = Field(min_length=3, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    quantity: int = Field(ge=1, le=50)


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    idempotency_key: str | None = Field(default=None, pattern=r"^[a-f0-9-]{36}$")
    nombre: str = Field(min_length=3, max_length=120)
    email: EmailStr
    telefono: str = Field(min_length=8, max_length=40)
    items: list[OrderItemIn] = Field(min_length=1, max_length=20)
    fecha: date
    direccion: str = Field(min_length=6, max_length=300)
    mensaje: str | None = Field(default=None, max_length=500)

    @field_validator("telefono")
    @classmethod
    def validate_phone(cls, value):
        if not re.fullmatch(r"(?:\+?56\s?)?9\s?\d{4}\s?\d{4}", value.strip()):
            raise ValueError("Teléfono celular chileno inválido")
        return value

    @field_validator("fecha")
    @classmethod
    def future_delivery(cls, value: date):
        if value < datetime.now(ZoneInfo("America/Santiago")).date():
            raise ValueError("La fecha no puede ser anterior al día actual en Chile")
        return value

    @field_validator("items")
    @classmethod
    def unique_items(cls, value: list[OrderItemIn]):
        ids = [item.product_id for item in value]
        if len(ids) != len(set(ids)):
            raise ValueError("No repetir productos; sumar las cantidades")
        return value


class OrderStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")
    estado: Literal["preparando", "despachado", "entregado", "cancelado"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    mongo_db().orders.create_index("numero_pedido", unique=True)
    mongo_db().orders.create_index("client_id")
    yield


app = FastAPI(title="Flor & Vida | Orders (privado)", lifespan=lifespan)


@app.get("/health")
def health():
    mongo_db().command("ping")
    return {"status": "ok", "service": "orders"}


@app.post("/orders", status_code=201)
def create_order(data: OrderCreate, request: Request, user: Annotated[dict, Depends(principal)]):
    db = mongo_db()
    # Legacy clients may omit the key; the integrated UI always sends one.
    key = data.idempotency_key
    payload = data.model_dump(mode="json", exclude={"idempotency_key"})
    fingerprint = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    claim = hashlib.sha256(f'{user["sub"]}:{key}'.encode()).hexdigest() if key else None
    number = f"FV-{datetime.now(timezone.utc).year}-{uuid4().hex[:12].upper()}"
    if claim:
        try:
            db.order_operations.insert_one({"_id":claim,"fingerprint":fingerprint,"number":number,"state":"processing"})
        except DuplicateKeyError:
            previous = db.order_operations.find_one({"_id":claim})
            if not previous or previous["fingerprint"] != fingerprint:
                raise HTTPException(409, "Clave de operación utilizada con otros datos")
            existing = db.orders.find_one({"numero_pedido":previous["number"],"client_id":user["sub"]})
            if existing:
                logging.getLogger("uvicorn.error").info("trace=%s orders replay pedido=%s", request.headers.get("X-Request-ID"), previous["number"])
                return strip_mongo(existing)
            raise HTTPException(409, "Operación en proceso o pendiente de conciliación; no se repetirá la reserva")
    try:
        lines = []
        for item in data.items:
            product = call_inventory("GET", f"/internal/products/{item.product_id}", trace=request.headers.get("X-Request-ID"))
            lines.append({"product_id": product["id"], "nombre": product["nombre"],
                          "quantity": item.quantity, "precio_unitario": product["precio"],
                          "subtotal": product["precio"] * item.quantity})
        reservation = {"reservation_id": number, "items": [i.model_dump() for i in data.items]}
        call_inventory("POST", "/internal/reserve", data=reservation, trace=request.headers.get("X-Request-ID"))
    except HTTPException as exc:
        # Definite rejection: no successful reservation. Ambiguous transport failure: keep claim.
        if claim and 400 <= exc.status_code < 500:
            db.order_operations.delete_one({"_id":claim})
        raise
    document = {**payload, "items": lines, "client_id": user["sub"], "numero_pedido": number,
                "estado": "recibido", "total": sum(line["subtotal"] for line in lines),
                "creado_en": datetime.now(timezone.utc)}
    document["_outbox"] = {"event": order_event(number, document["total"], lines)}
    try:
        db.orders.insert_one(document)
    except Exception:
        # An ambiguous insert must not blindly release stock; reconcile by order number.
        raise HTTPException(503, "Resultado de almacenamiento incierto; consultar historial o conciliar operación")
    logging.getLogger("uvicorn.error").info("trace=%s orders persisted pedido=%s total=%s", request.headers.get("X-Request-ID"), number, document["total"])
    return strip_mongo(document)


@app.get("/orders")
def list_orders(user: Annotated[dict, Depends(principal)], limit: int = Query(30, ge=1, le=100)):
    filt = {} if user["role"] in {"admin", "employee"} else {"client_id": user["sub"]}
    docs = mongo_db().orders.find(filt).sort("creado_en", -1).limit(limit)
    return [strip_mongo(doc) for doc in docs]


@app.get("/orders/{number}")
def get_order(number: str, user: Annotated[dict, Depends(principal)]):
    doc = mongo_db().orders.find_one({"numero_pedido": number})
    if doc is None:
        raise HTTPException(404, "Pedido no encontrado")
    if user["role"] not in {"admin", "employee"} and doc["client_id"] != user["sub"]:
        raise HTTPException(403, "Este pedido no te pertenece")
    return strip_mongo(doc)


@app.patch("/orders/{number}")
def change_status(number: str, data: OrderStatus, user: Annotated[dict, Depends(principal)]):
    doc = mongo_db().orders.find_one({"numero_pedido": number})
    if doc is None:
        raise HTTPException(404, "Pedido no encontrado")
    owner = doc["client_id"] == user["sub"]
    if user["role"] == "client" and (not owner or data.estado != "cancelado"):
        raise HTTPException(403, "Solo puedes cancelar tus propios pedidos")
    if data.estado not in TRANSITIONS[doc["estado"]]:
        raise HTTPException(409, "Transición de estado inválida")
    # Si hay una modificación concurrente se rechaza, sin sobrescribir otro estado.
    updated = mongo_db().orders.find_one_and_update(
        {"numero_pedido": number, "estado": doc["estado"]},
        {"$set": {"estado": data.estado, "actualizado_en": datetime.now(timezone.utc)}},
        return_document=ReturnDocument.AFTER)
    if updated is None:
        raise HTTPException(409, "El pedido fue modificado simultáneamente")
    if data.estado == "cancelado":
        try:
            call_inventory("POST", f"/internal/release/{number}")
        except HTTPException:
            # La cancelación persiste; se requiere reconciliar la reserva si falla Inventory.
            raise HTTPException(503, "Pedido cancelado; liberación de stock pendiente de reconciliación")
    return strip_mongo(updated)


@app.get("/internal/orders/{number}", dependencies=[Depends(require_internal)])
def internal_order(number: str):
    doc = mongo_db().orders.find_one({"numero_pedido": number})
    if doc is None:
        raise HTTPException(404, "Pedido no encontrado")
    # Contrato interno mínimo, sin nombre, correo ni domicilio.
    return {"numero_pedido": doc["numero_pedido"], "client_id": doc["client_id"],
            "total": doc["total"], "estado": doc["estado"]}
