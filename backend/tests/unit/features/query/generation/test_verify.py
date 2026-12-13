from hypothesis import given
from hypothesis import strategies as st

from excelrag.features.query.generation.answer import Answer, Claim
from excelrag.features.query.generation.prompt import PromptSource
from excelrag.features.query.generation.verify import verify


def _source(label: str, text: str) -> PromptSource:
    return PromptSource(label=label, workbook_name="a.xlsx", sheet="S", row_start=2, row_end=2,
                        version=1, text=text)  # fmt: skip


SOURCES = [
    _source(
        "S1", "Row 12: Invoice No: INV/24-25/0412 | Total: 1,41,600.00 | GSTIN: 07TOTLP3914Y2Z8"
    ),
    _source("S2", "Row 30: Item: Bolt | Stock: 2837"),
]


def _answer(*claims: Claim) -> Answer:
    return Answer(answer="text", claims=list(claims))


def test_verify_passes_when_value_is_in_the_cited_source() -> None:
    result = verify(_answer(Claim(text="t", sources=["S1"], values=["₹1,41,600.00"])), SOURCES)
    assert result.ok


def test_verify_fails_when_cited_source_does_not_exist() -> None:
    result = verify(_answer(Claim(text="t", sources=["S9"], values=[])), SOURCES)
    assert not result.ok
    assert "S9" in result.failures[0]


def test_verify_fails_when_claim_cites_nothing() -> None:
    assert not verify(_answer(Claim(text="t", sources=[], values=["2837"])), SOURCES).ok


def test_verify_fails_when_value_is_only_in_an_uncited_source() -> None:
    result = verify(_answer(Claim(text="t", sources=["S1"], values=["2837"])), SOURCES)
    assert not result.ok
    assert "2837" in result.failures[0]


def test_verify_matches_lakh_text_with_plain_number_in_source() -> None:
    result = verify(_answer(Claim(text="t", sources=["S1"], values=["₹1.416 lakh"])), SOURCES)
    assert result.ok


def test_verify_fails_when_number_is_invented() -> None:
    assert not verify(_answer(Claim(text="t", sources=["S1"], values=["141601"])), SOURCES).ok


def test_verify_matches_code_values_as_text_without_case() -> None:
    claim = Claim(text="t", sources=["S1"], values=["inv/24-25/0412", "07totlp3914y2z8"])
    assert verify(_answer(claim), SOURCES).ok


def test_verify_passes_when_answer_is_a_decline() -> None:
    declined = Answer(answer="", claims=[], declined=True, decline_reason="no data")
    assert verify(declined, SOURCES).ok


@given(st.text(max_size=40))
def test_verify_never_raises_for_any_value_text(value: str) -> None:
    verify(_answer(Claim(text="t", sources=["S1"], values=[value])), SOURCES)


def test_verify_passes_when_source_states_the_amount_in_lakh() -> None:
    sources = [_source("S1", "Row 3: Sales: ₹1.416 lakh")]
    assert verify(_answer(Claim(text="t", sources=["S1"], values=["141600"])), sources).ok


def test_verify_fails_when_answer_has_no_claims_and_is_not_a_decline() -> None:
    assert not verify(Answer(answer="Total is 141600", claims=[]), SOURCES).ok


def test_verify_fails_when_answer_text_has_a_number_that_no_cited_source_has() -> None:
    answer = Answer(
        answer="Total is 99999 [S1]", claims=[Claim(text="t", sources=["S1"], values=[])]
    )
    result = verify(answer, SOURCES)
    assert not result.ok
    assert "99999" in result.failures[0]


def test_verify_ignores_citation_markers_when_it_reads_numbers_of_the_answer() -> None:
    answer = Answer(
        answer="Total is 141600 [S1]", claims=[Claim(text="t", sources=["S1"], values=[])]
    )
    assert verify(answer, SOURCES).ok


def test_verify_ignores_numbers_of_the_sql_text_and_row_ranges_when_it_checks_a_sql_source() -> (
    None
):
    sql = PromptSource(
        label="SQL", kind="sql", workbook_name="SQL result", sheet="shop__sales",
        text="SQL: SELECT SUM(amount) FROM shop__sales WHERE rate = 18 LIMIT 1000\n"
             "shop__sales: rows 2-9 (8 rows)\nRESULT\ntotal\n350",
    )  # fmt: skip
    ok = Answer(answer="Total 350 [SQL]", claims=[Claim(text="t", sources=["SQL"], values=["350"])])
    fake = Answer(answer="Rate 18 [SQL]", claims=[Claim(text="t", sources=["SQL"], values=["18"])])
    assert verify(ok, [sql]).ok
    assert not verify(fake, [sql]).ok  # 18 is only in the query text, not in the result
