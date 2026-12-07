"""Tenant-scoped API key hashing, issuance, and verification."""

from __future__ import annotations

import hashlib
import os
import secrets
import uuid
from datetime import UTC, datetime

from fastapi import Header, HTTPException
from pydantic import BaseModel, Field

from app.core.state_store import load_state, save_state_section


def hash_api_key(raw_key: str) -> str:
    """Return SHA-256 hex digest of a raw API key."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


class ApiKeyRecord(BaseModel):
    id: str
    tenant_id: str
    name: str
    masked: str
    key_hash: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    revoked: bool = False


class ApiKeyStore:
    """In-memory tenant-isolated API key store."""

    def __init__(self, *, persist: bool = True) -> None:
        self._persist = persist
        self._keys: dict[str, ApiKeyRecord] = {}
        if self._persist:
            for item in load_state().get("api_keys", []):
                rec = ApiKeyRecord.model_validate(item)
                self._keys[rec.id] = rec

    def _save(self) -> None:
        if self._persist:
            save_state_section(
                "api_keys",
                [k.model_dump(mode="json") for k in self._keys.values()],
            )

    def create_key(self, *, tenant_id: str, name: str) -> tuple[ApiKeyRecord, str]:
        raw_key = f"rx_live_{secrets.token_urlsafe(24)}"
        masked = f"{raw_key[:12]}************"
        record = ApiKeyRecord(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name=name.strip(),
            masked=masked,
            key_hash=hash_api_key(raw_key),
        )
        self._keys[record.id] = record
        self._save()
        return record, raw_key

    def list_keys(self, *, tenant_id: str) -> list[ApiKeyRecord]:
        return [
            k
            for k in self._keys.values()
            if k.tenant_id == tenant_id
        ]

    def revoke_key(self, *, key_id: str, tenant_id: str) -> ApiKeyRecord | None:
        rec = self._keys.get(key_id)
        if rec is None or rec.tenant_id != tenant_id:
            return None
        rec.revoked = True
        self._save()
        return rec

    def verify_key(self, raw_key: str) -> ApiKeyRecord | None:
        digest = hash_api_key(raw_key)
        for rec in self._keys.values():
            if not rec.revoked and secrets.compare_digest(rec.key_hash, digest):
                return rec
        return None


_API_KEY_STORE = ApiKeyStore()


def get_api_key_store() -> ApiKeyStore:
    return _API_KEY_STORE


def require_authenticated_tenant(
    authorization: str | None = Header(default=None),
) -> str:
    """Verify Bearer token and return the authenticated tenant_id."""
    store = get_api_key_store()
    admin_key = os.environ.get("ROUTEX_ADMIN_KEY")

    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        if admin_key and secrets.compare_digest(token, admin_key):
            return "default"
        rec = store.verify_key(token)
        if rec is None:
            raise HTTPException(status_code=401, detail="Invalid or revoked API key")
        return rec.tenant_id

    # Allow initial bootstrap only when no API keys have been issued yet
    if not store._keys and os.environ.get("ROUTEX_REQUIRE_AUTH", "").lower() != "true":
        return "default"

    raise HTTPException(status_code=401, detail="Missing Bearer authorization token")
