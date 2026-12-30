import hashlib
import uuid
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import create_access_token
from app.models.session import UserSession
from app.models.user import Role, User
from tests.factories import TEST_PASSWORD, TEST_SECRET_KEY, make_user

API = "/api/v1/auth"
CSRF = {"X-Requested-With": "XMLHttpRequest"}
PASSWORD = TEST_PASSWORD
SECRET = TEST_SECRET_KEY


@pytest.fixture
def app_settings(database_url: str) -> Settings:
    return Settings(database_url=database_url, auth_rate_limit_per_minute=1000)


def _cookie_header(refresh_token: str) -> dict[str, str]:
    # Sent by hand: the cookie is `Secure`, so httpx's jar would not return it over http.
    return {"Cookie": f"refresh_token={refresh_token}", **CSRF}


def _refresh_token(response: httpx.Response) -> str:
    token = response.cookies.get("refresh_token")
    assert token, "response set no refresh cookie"
    return token


async def _register(
    client: httpx.AsyncClient, email: str = "new.user@example.com", **overrides: object
) -> httpx.Response:
    body = {"name": "New User", "email": email, "password": PASSWORD, **overrides}
    return await client.post(f"{API}/register", json=body)


async def _login(
    client: httpx.AsyncClient, email: str = "new.user@example.com", password: str = PASSWORD
) -> httpx.Response:
    return await client.post(f"{API}/login", json={"email": email, "password": password})


async def _user(db_session: AsyncSession, **kwargs: object) -> User:
    user = make_user(password=PASSWORD, **kwargs)  # type: ignore[arg-type]  # test helper
    db_session.add(user)
    await db_session.commit()
    return user


# --- register -------------------------------------------------------------------------------


async def test_register_creates_user_role_account(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    response = await _register(client, "  Mixed.Case@Example.com ")
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["role"] == "user"
    assert data["email"] == "mixed.case@example.com"
    assert data["name"] == "New User"
    assert "password" not in response.text
    assert "password_hash" not in response.text
    stored = await db_session.scalar(select(User).where(User.id == uuid.UUID(data["id"])))
    assert stored is not None
    assert stored.password_hash.startswith("$argon2id$")
    assert PASSWORD not in stored.password_hash


@pytest.mark.parametrize("role", ["admin", "agent"])
async def test_register_cannot_choose_a_role(
    client: httpx.AsyncClient, db_session: AsyncSession, role: str
) -> None:
    response = await _register(client, f"{role}@example.com", role=role, is_active=True)
    assert response.status_code == 201
    assert response.json()["data"]["role"] == "user"
    stored = await db_session.scalar(select(User).where(User.email == f"{role}@example.com"))
    assert stored is not None
    assert stored.role is Role.USER


async def test_register_duplicate_email_is_409_case_insensitive(client: httpx.AsyncClient) -> None:
    assert (await _register(client, "dup@example.com")).status_code == 201
    response = await _register(client, "DUP@Example.com")
    assert response.status_code == 409
    error = response.json()["error"]
    assert response.json()["success"] is False
    assert error["code"] == "EMAIL_ALREADY_REGISTERED"


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"name": "A"}, "name"),
        ({"name": " A "}, "name"),
        ({"name": "x" * 101}, "name"),
        ({"name": ""}, "name"),
        ({"email": "not-an-email"}, "email"),
        ({"email": "a@b"}, "email"),
        ({"email": ""}, "email"),
        ({"password": "short1"}, "password"),
        ({"password": "nodigitshere"}, "password"),
        ({"password": "123456789"}, "password"),
        ({"password": "a1" * 65}, "password"),  # 130 chars
    ],
)
async def test_register_validation_returns_422(
    client: httpx.AsyncClient, overrides: dict[str, object], field: str
) -> None:
    response = await _register(client, **{"email": "valid@example.com", **overrides})  # type: ignore[arg-type]  # test helper
    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert any(item["field"] == field for item in body["error"]["details"]), body
    for secret in ("short1", "nodigitshere", "123456789"):
        assert secret not in response.text  # input values are never echoed


@pytest.mark.parametrize("length", [2, 100])
async def test_register_name_boundaries_are_accepted(
    client: httpx.AsyncClient, length: int
) -> None:
    assert (await _register(client, f"n{length}@example.com", name="n" * length)).status_code == 201


@pytest.mark.parametrize("length", [8, 128])
async def test_register_password_boundaries_are_accepted(
    client: httpx.AsyncClient, length: int
) -> None:
    password = "a" * (length - 1) + "1"
    assert (await _register(client, f"p{length}@example.com", password=password)).status_code == 201


async def test_register_missing_body_fields_is_422(client: httpx.AsyncClient) -> None:
    response = await client.post(f"{API}/register", json={})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


# --- login ----------------------------------------------------------------------------------


async def test_login_returns_access_token_and_refresh_cookie(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    await _register(client)
    response = await _login(client)
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["token_type"].lower() == "bearer"  # noqa: S105
    assert data["expires_in"] == 15 * 60
    assert data["user"]["email"] == "new.user@example.com"

    set_cookie = response.headers["set-cookie"].lower()
    assert set_cookie.startswith("refresh_token=")
    for attribute in ("httponly", "secure", "samesite=strict", "path=/api/v1/auth"):
        assert attribute in set_cookie
    assert "max-age=604800" in set_cookie
    assert response.headers["cache-control"] == "no-store"
    assert _refresh_token(response) not in response.text  # never in the body


@pytest.mark.parametrize("secure", [False])
async def test_cookie_secure_flag_is_configurable(
    session_factory,
    database_url: str,
    secure: bool,  # noqa: ANN001
) -> None:
    from app.main import create_app

    settings = Settings(database_url=database_url, cookie_secure=secure)
    transport = httpx.ASGITransport(app=create_app(settings, session_factory=session_factory))
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as http:
        await _register(http)
        response = await _login(http)
    assert "secure" not in response.headers["set-cookie"].lower()


async def test_login_failures_are_indistinguishable(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    await _register(client, "exists@example.com")
    inactive = await _user(db_session, is_active=False)

    wrong_password = await _login(client, "exists@example.com", "WrongPass1")
    unknown_email = await _login(client, "ghost@example.com", PASSWORD)
    deactivated = await _login(client, inactive.email, PASSWORD)

    for response in (wrong_password, unknown_email, deactivated):
        assert response.status_code == 401
        assert "set-cookie" not in response.headers
    # The request id legitimately differs per response; everything else must be identical.
    bodies = [
        r.json()["error"] | {"requestId": None}
        for r in (wrong_password, unknown_email, deactivated)
    ]
    assert bodies[0] == bodies[1] == bodies[2]
    assert wrong_password.json()["error"]["code"] == "INVALID_CREDENTIALS"


async def test_login_is_case_insensitive_on_email(client: httpx.AsyncClient) -> None:
    await _register(client, "case@example.com")
    assert (await _login(client, "CASE@EXAMPLE.COM")).status_code == 200


async def test_login_missing_fields_is_422(client: httpx.AsyncClient) -> None:
    response = await client.post(f"{API}/login", json={"email": "a@example.com"})
    assert response.status_code == 422


async def test_login_stores_only_the_token_hash(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    await _register(client)
    response = await _login(client)
    token = _refresh_token(response)
    rows = (await db_session.scalars(select(UserSession))).all()
    assert len(rows) == 1
    assert rows[0].refresh_token_hash == hashlib.sha256(token.encode()).hexdigest()
    assert token not in {str(v) for v in vars(rows[0]).values()}
    assert rows[0].revoked_at is None
    assert rows[0].rotated_at is None
    assert rows[0].expires_at > datetime.now(UTC) + timedelta(days=6)


async def test_login_records_client_metadata(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    await _register(client)
    await client.post(
        f"{API}/login",
        json={"email": "new.user@example.com", "password": PASSWORD},
        headers={"User-Agent": "pytest-agent/1.0"},
    )
    row = (await db_session.scalars(select(UserSession))).one()
    assert row.user_agent == "pytest-agent/1.0"
    assert row.ip


# --- me / access token ----------------------------------------------------------------------


async def _access_token(client: httpx.AsyncClient) -> str:
    await _register(client)
    return str((await _login(client)).json()["data"]["access_token"])


async def test_me_returns_profile(client: httpx.AsyncClient) -> None:
    token = await _access_token(client)
    response = await client.get(f"{API}/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["data"]["email"] == "new.user@example.com"
    assert response.json()["data"]["role"] == "user"


@pytest.mark.parametrize(
    "header",
    [None, "", "Bearer", "Bearer ", "Bearer garbage", "Basic abc", "Token abc", "bearer a.b.c"],
)
async def test_me_rejects_missing_or_malformed_credentials(
    client: httpx.AsyncClient, header: str | None
) -> None:
    headers = {"Authorization": header} if header is not None else {}
    response = await client.get(f"{API}/me", headers=headers)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


async def test_me_rejects_expired_token(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    user = await _user(db_session)
    token = create_access_token(
        user_id=user.id,
        role=user.role,
        secret=SECRET,
        ttl=timedelta(minutes=15),
        now=datetime.now(UTC) - timedelta(hours=1),
    )
    response = await client.get(f"{API}/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


async def test_me_rejects_tampered_token(client: httpx.AsyncClient) -> None:
    token = await _access_token(client)
    head, payload, signature = token.split(".")
    flipped = signature[:-2] + ("AA" if not signature.endswith("AA") else "BB")
    for bad in (f"{head}.{payload}.{flipped}", f"{head}.{payload}"):
        response = await client.get(f"{API}/me", headers={"Authorization": f"Bearer {bad}"})
        assert response.status_code == 401


async def test_me_rejects_token_signed_with_another_secret(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    user = await _user(db_session)
    token = create_access_token(
        user_id=user.id,
        role=Role.ADMIN,
        secret="x" * 40,
        ttl=timedelta(minutes=15),
    )
    response = await client.get(f"{API}/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


async def test_role_comes_from_the_database_not_the_token(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    user = await _user(db_session, role=Role.USER)
    # A correctly signed token that claims admin for a plain user must not elevate them.
    token = create_access_token(
        user_id=user.id, role=Role.ADMIN, secret=SECRET, ttl=timedelta(minutes=15)
    )
    response = await client.get(f"{API}/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["data"]["role"] == "user"


async def test_me_rejects_token_for_deleted_user(client: httpx.AsyncClient) -> None:
    token = create_access_token(
        user_id=uuid.uuid4(), role=Role.USER, secret=SECRET, ttl=timedelta(minutes=15)
    )
    response = await client.get(f"{API}/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


async def test_deactivated_user_loses_access_immediately(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    user = await _user(db_session)
    token = str((await _login(client, user.email)).json()["data"]["access_token"])
    headers = {"Authorization": f"Bearer {token}"}
    assert (await client.get(f"{API}/me", headers=headers)).status_code == 200

    await db_session.execute(update(User).where(User.id == user.id).values(is_active=False))
    await db_session.commit()
    assert (await client.get(f"{API}/me", headers=headers)).status_code == 401


# --- refresh --------------------------------------------------------------------------------


async def _logged_in(client: httpx.AsyncClient) -> tuple[str, str]:
    await _register(client)
    response = await _login(client)
    return str(response.json()["data"]["access_token"]), _refresh_token(response)


async def test_refresh_rotates_the_token(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    _, first = await _logged_in(client)
    response = await client.post(f"{API}/refresh", headers=_cookie_header(first))
    assert response.status_code == 200
    second = _refresh_token(response)
    assert second != first
    assert response.json()["data"]["access_token"]
    assert "secure" in response.headers["set-cookie"].lower()

    rows = list(await db_session.scalars(select(UserSession).order_by(UserSession.created_at)))
    assert len(rows) == 2
    assert len({row.family_id for row in rows}) == 1
    old = next(
        r for r in rows if r.refresh_token_hash == hashlib.sha256(first.encode()).hexdigest()
    )
    assert old.rotated_at is not None

    # The new access token works.
    token = response.json()["data"]["access_token"]
    me = await client.get(f"{API}/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200


async def test_rotated_token_stops_working_and_reuse_revokes_the_family(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    _, first = await _logged_in(client)
    second = _refresh_token(await client.post(f"{API}/refresh", headers=_cookie_header(first)))
    third = _refresh_token(await client.post(f"{API}/refresh", headers=_cookie_header(second)))

    reuse = await client.post(f"{API}/refresh", headers=_cookie_header(first))
    assert reuse.status_code == 401
    assert reuse.json()["error"]["code"] == "UNAUTHENTICATED"

    # The legitimate, newest token is dead too: the whole family was revoked.
    after = await client.post(f"{API}/refresh", headers=_cookie_header(third))
    assert after.status_code == 401
    rows = (await db_session.scalars(select(UserSession))).all()
    assert len(rows) == 3
    assert all(row.revoked_at is not None for row in rows)


async def test_reuse_revokes_only_its_own_family(client: httpx.AsyncClient) -> None:
    await _register(client)
    first_device = _refresh_token(await _login(client))
    second_device = _refresh_token(await _login(client))
    await client.post(f"{API}/refresh", headers=_cookie_header(first_device))

    assert (
        await client.post(f"{API}/refresh", headers=_cookie_header(first_device))
    ).status_code == 401
    assert (
        await client.post(f"{API}/refresh", headers=_cookie_header(second_device))
    ).status_code == 200


@pytest.mark.parametrize("cookie", [None, "", "not-a-real-token", "a" * 43])
async def test_refresh_with_missing_or_unknown_token_is_401(
    client: httpx.AsyncClient, cookie: str | None
) -> None:
    headers = _cookie_header(cookie) if cookie is not None else dict(CSRF)
    response = await client.post(f"{API}/refresh", headers=headers)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


async def test_refresh_with_expired_session_is_401(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    _, token = await _logged_in(client)
    await db_session.execute(
        update(UserSession).values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
    )
    await db_session.commit()
    response = await client.post(f"{API}/refresh", headers=_cookie_header(token))
    assert response.status_code == 401


async def test_refresh_for_deactivated_user_is_401_and_revokes(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    await _register(client)
    token = _refresh_token(await _login(client))
    await db_session.execute(update(User).values(is_active=False))
    await db_session.commit()

    response = await client.post(f"{API}/refresh", headers=_cookie_header(token))
    assert response.status_code == 401
    row = (await db_session.scalars(select(UserSession))).one()
    assert row.revoked_at is not None


@pytest.mark.parametrize("path", ["refresh", "logout"])
async def test_cookie_routes_require_the_csrf_header(client: httpx.AsyncClient, path: str) -> None:
    _, token = await _logged_in(client)
    response = await client.post(f"{API}/{path}", headers={"Cookie": f"refresh_token={token}"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    # Nothing happened: the token still works.
    ok = await client.post(f"{API}/refresh", headers=_cookie_header(token))
    assert ok.status_code == 200


# --- logout ---------------------------------------------------------------------------------


async def test_logout_invalidates_the_session_and_clears_the_cookie(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    _, token = await _logged_in(client)
    response = await client.post(f"{API}/logout", headers=_cookie_header(token))
    assert response.status_code == 200
    assert response.json()["success"] is True
    cleared = response.headers["set-cookie"].lower()
    assert cleared.startswith("refresh_token=")
    assert "max-age=0" in cleared
    assert "path=/api/v1/auth" in cleared

    after = await client.post(f"{API}/refresh", headers=_cookie_header(token))
    assert after.status_code == 401
    row = (await db_session.scalars(select(UserSession))).one()
    assert row.revoked_at is not None


async def test_logout_revokes_tokens_rotated_earlier_in_the_family(
    client: httpx.AsyncClient,
) -> None:
    _, first = await _logged_in(client)
    second = _refresh_token(await client.post(f"{API}/refresh", headers=_cookie_header(first)))
    await client.post(f"{API}/logout", headers=_cookie_header(second))
    assert (await client.post(f"{API}/refresh", headers=_cookie_header(second))).status_code == 401


@pytest.mark.parametrize("cookie", [None, "garbage"])
async def test_logout_is_idempotent(client: httpx.AsyncClient, cookie: str | None) -> None:
    headers = _cookie_header(cookie) if cookie is not None else dict(CSRF)
    assert (await client.post(f"{API}/logout", headers=headers)).status_code == 200


# --- rate limiting --------------------------------------------------------------------------


@pytest.fixture
def limited_settings(database_url: str) -> Settings:
    return Settings(database_url=database_url, auth_rate_limit_per_minute=3)


async def test_login_is_rate_limited(
    session_factory,
    limited_settings: Settings,  # noqa: ANN001
) -> None:
    from app.main import create_app

    transport = httpx.ASGITransport(
        app=create_app(limited_settings, session_factory=session_factory)
    )
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as http:
        statuses = [
            (await _login(http, "nobody@example.com", "Whatever1")).status_code for _ in range(5)
        ]
        throttled = await _login(http, "nobody@example.com", "Whatever1")
        # Other routes are not throttled.
        refresh = await http.post(f"{API}/refresh", headers=CSRF)
    assert statuses[:3] == [401, 401, 401]
    assert statuses[3:] == [429, 429]
    assert throttled.json()["error"]["code"] == "RATE_LIMITED"
    assert refresh.status_code == 401
