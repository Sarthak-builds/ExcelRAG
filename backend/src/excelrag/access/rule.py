import uuid
from typing import Any

from pydantic import BaseModel
from sqlalchemy import ColumnElement, and_, or_

# The security boundary (CLAUDE.md §10). This module is the only place that writes the access
# rule, in the three forms the stores need: the raw SQL clause (BM25, vector, DuckDB catalog),
# `workbook_visible` (ORM queries) and `allows` (the in-memory fakes). Never filter after the
# search, and never write the rule again elsewhere.
# `is_public` rows (the shared sample workbooks, ADR-0012) pass the tenant check only. The group and
# `is_current` checks still apply to them, so a public row with a private group stays hidden.
FILTER_CLAUSE = (
    "(tenant_id = :tenant_id OR is_public) AND is_current AND access_groups && :groups"
    " AND (CAST(:workbook_ids AS uuid[]) IS NULL"
    " OR workbook_id = ANY(CAST(:workbook_ids AS uuid[])))"
)


class SearchFilter(BaseModel):
    tenant_id: str
    groups: list[str]  # from the verified token only
    workbook_ids: list[uuid.UUID] | None = None


def filter_params(search_filter: SearchFilter) -> dict[str, object]:
    return {
        "tenant_id": search_filter.tenant_id,
        "groups": search_filter.groups,
        "workbook_ids": search_filter.workbook_ids,
    }


def workbook_visible(
    model: Any, user: SearchFilter, *, current_only: bool = False
) -> ColumnElement[bool]:
    """ORM form of the rule for a model with `tenant_id`, `is_public`, `access_groups` (Workbook).
    It leaves out `workbook_ids`: that list narrows a search, it does not decide who may see."""
    rule = and_(
        or_(model.tenant_id == user.tenant_id, model.is_public),
        model.access_groups.overlap(user.groups),
    )
    return and_(rule, model.is_current) if current_only else rule


def allows(
    user: SearchFilter,
    *,
    tenant_id: str,
    access_groups: list[str],
    is_current: bool,
    workbook_id: str | None,
    is_public: bool = False,
) -> bool:
    """Python form of the rule, for in-memory fakes. It must agree with FILTER_CLAUSE."""
    return (
        (tenant_id == user.tenant_id or is_public)
        and is_current
        and bool(set(access_groups) & set(user.groups))
        and (user.workbook_ids is None or workbook_id in {str(i) for i in user.workbook_ids})
    )
