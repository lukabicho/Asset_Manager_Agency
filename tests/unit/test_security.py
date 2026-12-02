"""Unit tests for password hashing and JWT token creation/decoding."""
from datetime import timedelta
import uuid
import jwt
import pytest

from app.core.security import (
    create_access_token,
    create_refresh_token,
    create_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hashing_and_verification():
    hashed = hash_password("supersecret123")
    assert hashed != "supersecret123"
    assert verify_password("supersecret123", hashed) is True
    assert verify_password("wrongpassword", hashed) is False


def test_access_token_roundtrip():
    user_id = str(uuid.uuid4())
    token = create_access_token(user_id)
    payload = decode_token(token)

    assert payload["sub"] == user_id
    assert payload["type"] == "access"
    assert "jti" in payload
    assert "exp" in payload


def test_refresh_token_roundtrip():
    user_id = str(uuid.uuid4())
    token = create_refresh_token(user_id)
    payload = decode_token(token)

    assert payload["sub"] == user_id
    assert payload["type"] == "refresh"
    assert "jti" in payload


def test_expired_token_raises_jwt_error():
    token = create_token(
        subject=str(uuid.uuid4()),
        token_type="access",
        expires_delta=timedelta(seconds=-10),
    )
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_token(token)
