import pytest

from app.security.api_keys import APIKeyManager, APIKeyNotFoundError
from app.security.passwords import hash_password, verify_password
from app.security.rate_limit import RateLimiter, RateLimitExceededError


def test_password_hashing_and_verification() -> None:
    hashed = hash_password("super-secret-pass", iterations=10_000)
    assert hashed.startswith("pbkdf2_sha256$")
    assert verify_password("super-secret-pass", hashed) is True
    assert verify_password("wrong-pass", hashed) is False


def test_api_key_lifecycle_and_tenant_isolation() -> None:
    mgr = APIKeyManager()
    meta, raw_key = mgr.create_key(user_id="user-a", name="prod-key")
    assert raw_key.startswith("rx_")
    assert meta.key_hash != raw_key

    verified = mgr.verify_key(raw_key)
    assert verified is not None
    assert verified.user_id == "user-a"

    # Cross-tenant revocation must fail
    with pytest.raises(APIKeyNotFoundError):
        mgr.revoke_key(key_id=meta.key_id, user_id="user-b")

    # Owner revocation succeeds
    mgr.revoke_key(key_id=meta.key_id, user_id="user-a")
    assert mgr.verify_key(raw_key) is None


def test_rate_limiter_enforces_sliding_window() -> None:
    now = 0.0
    limiter = RateLimiter(max_requests=2, window_seconds=10.0, clock=lambda: now)
    limiter.check("key-1")
    limiter.check("key-1")
    with pytest.raises(RateLimitExceededError):
        limiter.check("key-1")

    now = 11.0
    limiter.check("key-1")
