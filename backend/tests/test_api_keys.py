from app.core.auth import ApiKeyStore, hash_api_key


def test_api_key_hashing_and_tenant_isolation() -> None:
    store = ApiKeyStore()
    rec_a, raw_a = store.create_key(tenant_id="tenant-a", name="Prod A")
    rec_b, _ = store.create_key(tenant_id="tenant-b", name="Prod B")

    assert raw_a.startswith("rx_live_")
    assert rec_a.key_hash == hash_api_key(raw_a)
    assert rec_a.key_hash != raw_a

    assert [k.id for k in store.list_keys(tenant_id="tenant-a")] == [rec_a.id]
    assert [k.id for k in store.list_keys(tenant_id="tenant-b")] == [rec_b.id]

    verified = store.verify_key(raw_a)
    assert verified is not None and verified.id == rec_a.id

    # Tenant B cannot revoke Tenant A's key
    assert store.revoke_key(key_id=rec_a.id, tenant_id="tenant-b") is None
    assert store.verify_key(raw_a) is not None

    # Tenant A revokes its own key
    revoked = store.revoke_key(key_id=rec_a.id, tenant_id="tenant-a")
    assert revoked is not None and revoked.revoked is True
    assert store.verify_key(raw_a) is None
