from datetime import UTC, datetime, timedelta

import jwt
import pytest
from mcp.server.auth.middleware.auth_context import auth_context_var
from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
from pydantic import SecretStr

from excelrag.core.errors import InvalidTokenError
from excelrag.core.security import Identity, issue_token
from excelrag.mcp_server.auth import JwtTokenVerifier, request_user

SECRET = SecretStr("s" * 32)
ALICE = Identity(user_id="alice", tenant_id="acme", groups=["finance"])


async def test_verifier_returns_access_token_with_tenant_and_groups_when_token_is_valid() -> None:
    access = await JwtTokenVerifier(SECRET).verify_token(issue_token(SECRET, ALICE))
    assert access is not None
    assert access.claims == {"tenant": "acme", "groups": ["finance"], "sub": "alice"}


async def test_verifier_returns_none_when_token_is_expired() -> None:
    expired = jwt.encode(
        {"sub": "a", "tenant": "t", "groups": [], "exp": datetime.now(UTC) - timedelta(minutes=1)},
        SECRET.get_secret_value(),
        algorithm="HS256",
    )
    assert await JwtTokenVerifier(SECRET).verify_token(expired) is None


async def test_verifier_returns_none_when_signature_is_wrong() -> None:
    forged = issue_token(SecretStr("x" * 32), ALICE)
    assert await JwtTokenVerifier(SECRET).verify_token(forged) is None


async def test_request_user_reads_groups_from_the_verified_token() -> None:
    access = await JwtTokenVerifier(SECRET).verify_token(issue_token(SECRET, ALICE))
    assert access is not None
    reset = auth_context_var.set(AuthenticatedUser(access))
    try:
        user = request_user()
    finally:
        auth_context_var.reset(reset)
    assert (user.tenant_id, user.groups) == ("acme", ["finance"])


def test_request_user_fails_when_no_token_was_verified() -> None:
    with pytest.raises(InvalidTokenError):
        request_user()
