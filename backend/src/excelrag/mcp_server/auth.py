from collections.abc import Callable

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from pydantic import SecretStr

from excelrag.core.errors import InvalidTokenError
from excelrag.core.security import verify_token
from excelrag.retrieval.filters import SearchFilter

# Who is calling, asked again on every tool call. Never cached: an expired token must stop working
# in the middle of a long session.
UserProvider = Callable[[], SearchFilter]


class JwtTokenVerifier:
    """Checks the same JWT as the REST API (`core/security.py`). Used for MCP over HTTP: the MCP SDK
    calls it on every request, so the signature and the expiry are checked each time."""

    def __init__(self, secret: SecretStr) -> None:
        self._secret = secret

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            identity = verify_token(self._secret, token)
        except InvalidTokenError:
            return None
        return AccessToken(
            token=token,
            client_id=identity.user_id,
            scopes=[],
            claims={
                "tenant": identity.tenant_id,
                "groups": identity.groups,
                "sub": identity.user_id,
            },
        )


def request_user() -> SearchFilter:
    """The caller of this HTTP request. Tenant and groups come only from the verified token."""
    access = get_access_token()
    if access is None or access.claims is None:
        raise InvalidTokenError("no verified token on this request")
    return SearchFilter(tenant_id=access.claims["tenant"], groups=access.claims["groups"])


def stdio_user(secret: SecretStr, token: str) -> UserProvider:
    """For stdio there is one token for the whole session. It is checked again on each call, so
    the session ends when the token expires."""

    def current() -> SearchFilter:
        identity = verify_token(secret, token)
        return SearchFilter(tenant_id=identity.tenant_id, groups=identity.groups)

    return current
