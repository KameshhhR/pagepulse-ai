from app.core.security import (
    hash_password, verify_password, create_access_token, decode_access_token,
    generate_api_key, hash_api_key,
)
from app.repositories.user_repository import (
    create_user, get_user_by_email, create_api_key_for_user, get_user_by_api_key_hash
)


def test_password_hash_roundtrip():
    hashed = hash_password("correct-horse-battery-staple")
    assert verify_password("correct-horse-battery-staple", hashed)
    assert not verify_password("wrong-password", hashed)


def test_jwt_roundtrip():
    token = create_access_token(subject="user-123")
    assert decode_access_token(token) == "user-123"


def test_invalid_jwt_returns_none():
    assert decode_access_token("not-a-real-token") is None


def test_api_key_is_never_stored_in_plaintext():
    raw_key, key_hash = generate_api_key()
    assert raw_key != key_hash
    assert hash_api_key(raw_key) == key_hash


def test_create_user_and_login_flow(in_memory_db):
    user = create_user(in_memory_db, "test@example.com", "password123", "Test User")
    assert user.id is not None
    fetched = get_user_by_email(in_memory_db, "test@example.com")
    assert fetched.email == "test@example.com"


def test_api_key_resolves_to_owner(in_memory_db):
    user = create_user(in_memory_db, "owner@example.com", "password123", None)
    raw_key = create_api_key_for_user(in_memory_db, user.id)
    resolved = get_user_by_api_key_hash(in_memory_db, hash_api_key(raw_key))
    assert resolved.id == user.id
