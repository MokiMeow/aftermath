"""Small typed boundary contracts and standard signature primitives."""

import base64
import hashlib
import json
from typing import Annotated, Literal

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from pydantic import BaseModel, ConfigDict, Field

Identifier = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$", strict=True)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Receipt(StrictModel):
    issuer: Literal["meridian-sandbox"] = "meridian-sandbox"
    audience: Literal["aftermath-buyer"] = "aftermath-buyer"
    tenant: Identifier
    order_id: Identifier
    operation_id: Identifier
    sku: Identifier
    quantity: Annotated[int, Field(gt=0, le=1000000)]
    currency: Literal["INR"] = "INR"
    event_id: Identifier
    claim: Literal["HISTORICAL_ACCEPTANCE"] = "HISTORICAL_ACCEPTANCE"
    accepted_at: float
    issued_at: float
    expires_at: float
    version: Annotated[int, Field(gt=0)]


class SignedReceipt(StrictModel):
    claims: Receipt
    signature: Annotated[str, Field(min_length=80, max_length=100)]


def canonical(value: dict) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value: dict) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def sign_receipt(claims: dict, private_bytes: bytes) -> dict:
    normalized = Receipt.model_validate(claims).model_dump()
    signature = Ed25519PrivateKey.from_private_bytes(private_bytes).sign(canonical(normalized))
    return {"claims": normalized, "signature": base64.b64encode(signature).decode("ascii")}


def verify_receipt(value: dict, public_bytes: bytes, now: float) -> dict:
    signed = SignedReceipt.model_validate(value)
    claims = signed.claims.model_dump()
    try:
        signature = base64.b64decode(signed.signature, validate=True)
        Ed25519PublicKey.from_public_bytes(public_bytes).verify(signature, canonical(claims))
    except (InvalidSignature, ValueError) as exc:
        raise ValueError("INVALID_SIGNATURE") from exc
    if not claims["accepted_at"] <= claims["issued_at"] <= now + 2:
        raise ValueError("INVALID_EVIDENCE_TIME")
    if claims["expires_at"] <= now or claims["expires_at"] - claims["issued_at"] > 300:
        raise ValueError("EVIDENCE_EXPIRED")
    return claims
