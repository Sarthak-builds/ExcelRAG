import uuid

from excelrag.retrieval.filters import FILTER_CLAUSE, SearchFilter, filter_params


def test_filter_clause_has_tenant_current_and_group_parts() -> None:
    assert "tenant_id = :tenant_id" in FILTER_CLAUSE
    assert "is_current" in FILTER_CLAUSE
    assert "access_groups && :groups" in FILTER_CLAUSE


def test_filter_params_carry_tenant_and_groups_when_filter_is_built() -> None:
    params = filter_params(SearchFilter(tenant_id="acme", groups=["finance"]))
    assert params == {"tenant_id": "acme", "groups": ["finance"], "workbook_ids": None}


def test_filter_params_carry_workbook_ids_when_given() -> None:
    wanted = uuid.uuid4()
    params = filter_params(SearchFilter(tenant_id="a", groups=[], workbook_ids=[wanted]))
    assert params["workbook_ids"] == [wanted]
