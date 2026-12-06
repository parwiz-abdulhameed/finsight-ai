import jwt
import pytest

from app.core.security import (create_access_token, create_refresh_token, decode_token, hash_password, verify_password)


def test_password_roundtrip():
    h = hash_password("gizli-sifre-123")
    assert verify_password("gizli-sifre-123", h)
    assert not verify_password("yanlis", h)


def test_token_types_are_enforced():
    access, refresh = create_access_token("u1"), create_refresh_token("u1")
    assert decode_token(access, "access") == "u1"
    assert decode_token(refresh, "refresh") == "u1"
    with pytest.raises(jwt.InvalidTokenError):
        decode_token(access, "refresh")
    with pytest.raises(jwt.PyJWTError):
        decode_token("bozuk.token.degeri", "access")
