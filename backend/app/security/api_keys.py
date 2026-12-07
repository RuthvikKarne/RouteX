from dataclasses import dataclass
import hashlib
import secrets
import uuid


@dataclass
class StoredAPIKey:
    key_id: str
    user_id: str
    name: str
    key_prefix: str
    key_hash: str
    revoked: bool = False


class APIKeyNotFoundError(Exception):
    """Raised when an API key does not exist or belongs to another tenant."""


class APIKeyManager:
    """Manages API key creation, SHA-256 hashing, verification, and tenant-isolated revocation."""

    def __init__(self) -> None:
        self._by_hash: dict[str, StoredAPIKey] = {}
        self._by_id: dict[str, StoredAPIKey] = {}

    @staticmethod
    def _hash_key(raw_key: str) -> str:
        return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

    def create_key(self, *, user_id: str, name: str) -> tuple[StoredAPIKey, str]:
        """Create a new API key; returns (metadata, raw_key). Raw key is only returned once."""
        raw_key = f"rx_{secrets.token_urlsafe(32)}"
        key_hash = self._hash_key(raw_key)
        record = StoredAPIKey(
            key_id=str(uuid.uuid4()),
            user_id=user_id,
            name=name,
            key_prefix=raw_key[:10],
            key_hash=key_hash,
        )
        self._by_hash[key_hash] = record
        self._by_id[record.key_id] = record
        return record, raw_key

    def verify_key(self, raw_key: str) -> StoredAPIKey | None:
        """Return StoredAPIKey if valid and not revoked, else None."""
        record = self._by_hash.get(self._hash_key(raw_key))
        if record is None or record.revoked:
            return None
        return record

    def revoke_key(self, *, key_id: str, user_id: str) -> None:
        """Revoke an API key only if owned by user_id (tenant isolation)."""
        record = self._by_id.get(key_id)
        if record is None or record.user_id != user_id:
            raise APIKeyNotFoundError("API key not found for user")
        record.revoked = True
