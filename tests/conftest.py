import time

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from aftermath.buyer import Buyer
from aftermath.security import sign_receipt
from aftermath.store import Store


@pytest.fixture
def prepared(tmp_path):
    key = Ed25519PrivateKey.generate()
    private = key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    store = Store(tmp_path / "buyer.sqlite")
    buyer = Buyer(store, public)
    buyer.create("PO-1", "OP-1")
    iid = buyer.detect("PO-1")
    owner = "worker-test"
    fence = buyer.claim(iid, owner)["fence"]
    buyer.hold(iid, owner, fence)
    now = time.time()
    claims = {"tenant": "atlas", "order_id": "PO-1", "operation_id": "OP-1", "sku": "SKU-17", "quantity": 500,
              "event_id": "event-1", "accepted_at": now - 10, "issued_at": now, "expires_at": now + 90,
              "version": 1}
    signed = sign_receipt(claims, private)
    portal = {key: signed["claims"][key] for key in ("order_id", "operation_id", "sku", "quantity", "event_id")}
    return {"buyer": buyer, "store": store, "iid": iid, "owner": owner, "fence": fence,
            "signed": signed, "portal": portal, "private": private, "public": public}


@pytest.fixture
def permitted(prepared):
    p = prepared
    evidence = p["buyer"].ingest(p["iid"], p["owner"], p["fence"], p["signed"], p["portal"])
    p["permit"] = p["buyer"].issue(p["iid"], p["owner"], p["fence"], evidence["evidence_id"])["permit_ref"]
    return p
