"""Tenant-scoped API key hashing, issuance, and verification."""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import UTC, datetime

from pydantic import BaseModel, Field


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

    def __init__(self) -> None:
        self._keys: dict[str, ApiKeyRecord] = {}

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
