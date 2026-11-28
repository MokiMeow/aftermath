"""Generate disposable service identities locally, never print their values."""

import json
import secrets
from pathlib import Path
from urllib.parse import urlsplit

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def save(path: Path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="")


def initialize(root: Path, base_port=8410):
    if not 1024 <= base_port <= 65525:
        raise ValueError("Invalid base port")
    root = root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    if any((root / name).exists() for name in ("console.json", "buyer.json", "supplier.json", "supplier.key")):
        raise ValueError("Runtime already initialized; use another directory to preserve data")
    service_tokens = {name: secrets.token_urlsafe(32) for name in (
        "tools", "control", "fixture", "supplier_read", "warehouse_read", "worker", "workflow", "operator", "lab", "lab_control")}
    private = Ed25519PrivateKey.generate()
    (root / "supplier.key").write_bytes(private.private_bytes(
        serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption()))
    public_hex = private.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
    urls = {name: f"http://127.0.0.1:{base_port + i}" for i, name in enumerate(
        ("console", "buyer", "supplier", "warehouse", "gateway"))}
    common = {"root": str(root), "urls": urls}
    save(root / "buyer.json", common | {"supplier_public_key": public_hex, "tokens": {
        k: service_tokens[k] for k in ("tools", "control", "fixture")}})
    save(root / "supplier.json", common | {"tokens": {
        "read": service_tokens["supplier_read"], "fixture": service_tokens["fixture"]}})
    save(root / "warehouse.json", common | {"tokens": {
        "read": service_tokens["warehouse_read"], "fixture": service_tokens["fixture"]}})
    save(root / "gateway.json", common | {"tokens": {
        k: service_tokens[k] for k in ("tools", "supplier_read", "warehouse_read", "worker", "workflow", "lab", "lab_control")}})
    save(root / "worker.json", {"url": urls["gateway"], "token": service_tokens["worker"]})
    save(root / "console.json", common | {"tokens": {
        k: service_tokens[k] for k in ("control", "fixture", "operator", "lab", "lab_control")},
        "worker_config": str(root / "worker.json")})
    (root / "operator-token").write_text(service_tokens["operator"], encoding="utf-8", newline="")
    return urls


def restrict_runtime_worker(root: Path):
    """Narrow the protected client to a fixed workflow surface, preserving data.

    Call before starting services. The full executor credential stays inside the
    gateway; it is never installed in the external AgntID runtime by this path.
    """
    gateway_path, worker_path = root / "gateway.json", root / "worker.json"
    gateway, worker = load(gateway_path), load(worker_path)
    scoped = gateway["tokens"].get("workflow")
    if scoped is None:
        scoped = secrets.token_urlsafe(32)
        gateway["tokens"]["workflow"] = scoped
    worker["token"] = scoped
    worker["credential_scope"] = "WORKFLOW_ONLY"
    for path, value in ((gateway_path, gateway), (worker_path, worker)):
        temporary = path.with_suffix(".pending")
        save(temporary, value)
        temporary.replace(path)


def load(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    tokens = list(value.get("tokens", {}).values())
    if "token" in value:
        tokens.append(value["token"])
    alphabet = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")
    if any(not isinstance(token, str) or not 32 <= len(token) <= 128 or not set(token) <= alphabet for token in tokens):
        raise ValueError("Invalid sandbox credential configuration; refusing startup")
    urls = list(value.get("urls", {}).values()) + ([value["url"]] if "url" in value else [])
    for url in urls:
        parsed = urlsplit(url)
        if (parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or parsed.username or parsed.password
                or parsed.path or parsed.query or parsed.fragment or parsed.port is None or not 1024 <= parsed.port <= 65535):
            raise ValueError("Local sandbox service configuration must use fixed loopback origins")
    return value
