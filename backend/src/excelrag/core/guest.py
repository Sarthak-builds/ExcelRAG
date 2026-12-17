import uuid

from excelrag.core.security import Identity

# Every guest reads the shared sample workbooks through this group (ADR-0012). The server picks it:
# a caller never chooses a tenant, a user id or a group.
GUEST_GROUPS = ["finance"]


def new_guest_identity() -> Identity:
    guest = f"guest-{uuid.uuid4().hex}"
    return Identity(user_id=guest, tenant_id=guest, groups=list(GUEST_GROUPS))
