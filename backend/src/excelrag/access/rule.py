import uuid

from pydantic import BaseModel

# The security boundary (CLAUDE.md §10): this clause goes INSIDE the SQL of every search.
# It is the only place that writes it. Never filter after the search.
FILTER_CLAUSE = (
    "tenant_id = :tenant_id AND is_current AND access_groups && :groups"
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
