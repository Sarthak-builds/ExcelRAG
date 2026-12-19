import uuid

from excelrag.core.security import Identity

# Every guest reads the shared sample workbooks through this group (ADR-0012). The server picks it:
# a caller never chooses a tenant, a user id or a group.
GUEST_GROUPS = ["finance"]
GUEST_PREFIX = "guest-"


def is_guest(identity: Identity) -> bool:
    # Safe: only `POST /v1/dev/guest` signs a `guest-` tenant (the demo login ignores the body).
    return identity.tenant_id.startswith(GUEST_PREFIX)


def new_guest_identity() -> Identity:
    guest = f"{GUEST_PREFIX}{uuid.uuid4().hex}"
    return Identity(user_id=guest, tenant_id=guest, groups=list(GUEST_GROUPS))
