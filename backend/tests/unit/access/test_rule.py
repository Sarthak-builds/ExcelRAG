import uuid

from excelrag.access.rule import FILTER_CLAUSE, SearchFilter, allows, filter_params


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


def _allows(user: SearchFilter, **row: object) -> bool:
    """One stored row-group with sane defaults; a test changes only the field it is about."""
    fields: dict[str, object] = {
        "tenant_id": "acme",
        "access_groups": ["finance"],
        "is_current": True,
        "workbook_id": None,
    }
    return allows(user, **{**fields, **row})  # type: ignore[arg-type]


def test_allows_when_tenant_matches_and_a_group_is_shared() -> None:
    assert _allows(SearchFilter(tenant_id="acme", groups=["finance", "ops"]))


def test_denies_when_tenant_differs() -> None:
    assert not _allows(SearchFilter(tenant_id="other", groups=["finance"]))


def test_denies_when_no_group_is_shared() -> None:
    assert not _allows(SearchFilter(tenant_id="acme", groups=["ops"]))


def test_denies_when_user_has_no_groups() -> None:
    assert not _allows(SearchFilter(tenant_id="acme", groups=[]))


def test_denies_when_row_is_not_current() -> None:
    assert not _allows(SearchFilter(tenant_id="acme", groups=["finance"]), is_current=False)


def test_denies_when_workbook_is_not_in_the_wanted_list() -> None:
    wanted, other = uuid.uuid4(), uuid.uuid4()
    user = SearchFilter(tenant_id="acme", groups=["finance"], workbook_ids=[wanted])
    assert _allows(user, workbook_id=str(wanted))
    assert not _allows(user, workbook_id=str(other))


def test_filter_clause_lets_public_rows_pass_the_tenant_check() -> None:
    assert "(tenant_id = :tenant_id OR is_public)" in FILTER_CLAUSE


def test_allows_public_row_of_another_tenant_when_a_group_is_shared() -> None:
    guest = SearchFilter(tenant_id="guest-1", groups=["finance"])
    assert _allows(guest, tenant_id="demo", is_public=True)


def test_denies_public_row_when_no_group_is_shared() -> None:
    guest = SearchFilter(tenant_id="guest-1", groups=["ops"])
    assert not _allows(guest, tenant_id="demo", is_public=True)


def test_denies_public_row_when_it_is_not_current() -> None:
    guest = SearchFilter(tenant_id="guest-1", groups=["finance"])
    assert not _allows(guest, tenant_id="demo", is_public=True, is_current=False)


def test_denies_private_row_of_another_tenant_when_is_public_is_false() -> None:
    guest = SearchFilter(tenant_id="guest-1", groups=["finance"])
    assert not _allows(guest, tenant_id="guest-2", is_public=False)
