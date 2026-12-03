from datetime import UTC, datetime, timedelta

import jwt
from pydantic import BaseModel, SecretStr

from excelrag.core.errors import InvalidTokenError

_ALGORITHM = "HS256"


class Identity(BaseModel):
    """Who is calling. The groups here are the only source of access rights (CLAUDE.md §10)."""

    user_id: str
    tenant_id: str
    groups: list[str]


def issue_token(secret: SecretStr, identity: Identity, minutes: int = 60) -> str:
    claims = {
        "sub": identity.user_id,
        "tenant": identity.tenant_id,
        "groups": identity.groups,
        "exp": datetime.now(UTC) + timedelta(minutes=minutes),
    }
    return jwt.encode(claims, secret.get_secret_value(), algorithm=_ALGORITHM)


def verify_token(secret: SecretStr, token: str) -> Identity:
    try:
        claims = jwt.decode(
            token,
            secret.get_secret_value(),
            algorithms=[_ALGORITHM],
            options={"require": ["exp", "sub", "tenant", "groups"]},
        )
    except jwt.PyJWTError as error:
        raise InvalidTokenError(str(error)) from error
    return Identity(user_id=claims["sub"], tenant_id=claims["tenant"], groups=claims["groups"])
