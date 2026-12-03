from datetime import UTC, datetime, timedelta

import jwt
import pytest
from pydantic import SecretStr

from excelrag.core.errors import InvalidTokenError
from excelrag.core.security import Identity, issue_token, verify_token

SECRET = SecretStr("unit-test-secret-0123456789-abcdef")
ALICE = Identity(user_id="u1", tenant_id="acme", groups=["finance"])


def test_token_round_trip_keeps_identity() -> None:
    assert verify_token(SECRET, issue_token(SECRET, ALICE)) == ALICE


def test_verify_rejects_token_signed_with_other_secret() -> None:
    token = issue_token(SecretStr("another-secret-0123456789-abcdef-xx"), ALICE)
    with pytest.raises(InvalidTokenError):
        verify_token(SECRET, token)


def test_verify_rejects_expired_token() -> None:
    token = issue_token(SECRET, ALICE, minutes=-1)
    with pytest.raises(InvalidTokenError):
        verify_token(SECRET, token)


def test_verify_rejects_token_without_groups_claim() -> None:
    claims = {"sub": "u1", "tenant": "acme", "exp": datetime.now(UTC) + timedelta(minutes=5)}
    token = jwt.encode(claims, SECRET.get_secret_value(), algorithm="HS256")
    with pytest.raises(InvalidTokenError):
        verify_token(SECRET, token)
