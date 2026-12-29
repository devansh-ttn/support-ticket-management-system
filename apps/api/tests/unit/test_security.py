import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.security import (
    InvalidTokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    password_policy_violation,
    verify_password,
)
from app.models.user import Role

SECRET = "unit-test-secret-key-0123456789abcdef"  # noqa: S105
OTHER_SECRET = "a-different-secret-key-0123456789abcd"  # noqa: S105
USER_ID = uuid.uuid4()


def _token(*, role: Role = Role.AGENT, secret: str = SECRET, now: datetime | None = None) -> str:
    return create_access_token(
        user_id=USER_ID, role=role, secret=secret, ttl=timedelta(minutes=15), now=now
    )


def test_password_hash_is_argon2id_and_verifies() -> None:
    hashed = hash_password("Sup3rSecret")
    assert hashed.startswith("$argon2id$")
    assert "Sup3rSecret" not in hashed
    assert verify_password("Sup3rSecret", hashed)
    assert not verify_password("sup3rsecret", hashed)


def test_verify_password_without_hash_is_false() -> None:
    assert not verify_password("anything1", None)


def test_verify_password_rejects_garbage_hash() -> None:
    assert not verify_password("anything1", "not-a-hash")


@pytest.mark.parametrize(
    ("password", "ok"),
    [
        ("abcdefg1", True),
        ("a" * 127 + "1", True),
        ("a" * 128, False),  # 128 chars but no digit
        ("a" * 127 + "1" + "x", False),  # 129 chars
        ("abcdef1", False),  # 7 chars
        ("abcdefgh", False),  # no digit
        ("12345678", False),  # no letter
        ("", False),
    ],
)
def test_password_policy(password: str, ok: bool) -> None:
    assert (password_policy_violation(password) is None) is ok


def test_access_token_round_trip() -> None:
    claims = decode_access_token(_token(), secret=SECRET)
    assert claims.user_id == USER_ID
    assert claims.role is Role.AGENT
    assert claims.jti
    assert claims.expires_at > datetime.now(UTC)


def test_access_token_has_expected_claims() -> None:
    payload = jwt.decode(_token(), SECRET, algorithms=["HS256"])
    assert set(payload) == {"sub", "role", "jti", "type", "iat", "exp"}
    assert payload["type"] == "access"
    assert payload["exp"] - payload["iat"] == 15 * 60


def test_access_tokens_have_unique_jti() -> None:
    first = decode_access_token(_token(), secret=SECRET)
    second = decode_access_token(_token(), secret=SECRET)
    assert first.jti != second.jti


def test_expired_token_is_rejected() -> None:
    past = datetime.now(UTC) - timedelta(hours=1)
    with pytest.raises(InvalidTokenError):
        decode_access_token(_token(now=past), secret=SECRET)


def test_token_signed_with_other_secret_is_rejected() -> None:
    with pytest.raises(InvalidTokenError):
        decode_access_token(_token(secret=OTHER_SECRET), secret=SECRET)


def test_tampered_payload_is_rejected() -> None:
    head, _, sig = _token(role=Role.USER).split(".")
    forged = jwt.encode({"sub": str(USER_ID), "role": "admin"}, "x" * 32, algorithm="HS256")
    forged_payload = forged.split(".")[1]
    with pytest.raises(InvalidTokenError):
        decode_access_token(f"{head}.{forged_payload}.{sig}", secret=SECRET)


def test_alg_none_token_is_rejected() -> None:
    payload = {
        "sub": str(USER_ID),
        "role": "admin",
        "jti": "x",
        "type": "access",
        "iat": datetime.now(UTC),
        "exp": datetime.now(UTC) + timedelta(minutes=5),
    }
    unsigned = jwt.encode(payload, None, algorithm="none")
    with pytest.raises(InvalidTokenError):
        decode_access_token(unsigned, secret=SECRET)


@pytest.mark.parametrize("missing", ["sub", "role", "jti", "type", "iat", "exp"])
def test_token_missing_a_claim_is_rejected(missing: str) -> None:
    payload = jwt.decode(_token(), SECRET, algorithms=["HS256"])
    del payload[missing]
    with pytest.raises(InvalidTokenError):
        decode_access_token(jwt.encode(payload, SECRET, algorithm="HS256"), secret=SECRET)


def test_token_of_wrong_type_is_rejected() -> None:
    payload = jwt.decode(_token(), SECRET, algorithms=["HS256"])
    payload["type"] = "refresh"
    with pytest.raises(InvalidTokenError):
        decode_access_token(jwt.encode(payload, SECRET, algorithm="HS256"), secret=SECRET)


@pytest.mark.parametrize("garbage", ["", "abc", "a.b.c", "Bearer x"])
def test_garbage_token_is_rejected(garbage: str) -> None:
    with pytest.raises(InvalidTokenError):
        decode_access_token(garbage, secret=SECRET)


def test_refresh_tokens_are_random_and_hash_is_sha256_hex() -> None:
    first, second = new_refresh_token(), new_refresh_token()
    assert first != second
    assert len(first) >= 43  # 256 bits, url-safe base64
    digest = hash_refresh_token(first)
    assert len(digest) == 64
    assert digest != first
    assert digest == hash_refresh_token(first)
