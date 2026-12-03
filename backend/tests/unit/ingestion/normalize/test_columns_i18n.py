import pytest

from excelrag.ingestion.normalize.columns_i18n import load_lexicon, map_column


@pytest.mark.parametrize(
    "raw",
    ["Invoice No", "चालान संख्या", "Bill No", "challan sankhya", "  INVOICE   NO. ", "Invoice_No"],
)
def test_map_column_gives_one_canonical_for_english_devanagari_and_hinglish(raw: str) -> None:
    assert map_column(raw).canonical == "invoice_no"


@pytest.mark.parametrize(
    ("english", "hindi", "hinglish"),
    [
        ("Date", "दिनांक", "tareekh"),
        ("Taxable Value", "कर योग्य मूल्य", "kar yogya mulya"),
        ("Total", "कुल राशि", "kul rashi"),
        ("Party", "पार्टी", "party ka naam"),
    ],
)
def test_map_column_matches_the_same_canonical_in_all_three_languages(
    english: str, hindi: str, hinglish: str
) -> None:
    canonical = {map_column(name).canonical for name in (english, hindi, hinglish)}
    assert len(canonical) == 1
    assert None not in canonical


def test_map_column_keeps_the_raw_name_when_unmapped() -> None:
    mapping = map_column("Remarks (internal)")

    assert mapping.canonical is None
    assert mapping.raw_name == "Remarks (internal)"


@pytest.mark.parametrize(
    ("raw", "lang"),
    [("Invoice No", "en"), ("चालान संख्या", "hi"), ("खरीदार GSTIN", "mixed"), ("kul rashi", "mixed")],
)
def test_map_column_reports_the_language_of_the_name(raw: str, lang: str) -> None:
    assert map_column(raw).lang == lang


def test_lexicon_file_validates() -> None:
    lexicon = load_lexicon()

    assert lexicon.canonicals
    seen: dict[str, str] = {}
    for name, entry in lexicon.canonicals.items():
        assert name.islower(), name
        assert name.replace("_", "").isalnum(), name
        assert entry.english, name
        for synonym in (*entry.english, *entry.devanagari, *entry.hinglish):
            assert seen.setdefault(synonym, name) == name, f"{synonym!r} is listed twice"


@pytest.mark.parametrize(
    ("joined", "canonical"),
    [("Tax › CGST", "cgst"), ("कर › सीजीएसटी", "cgst"), ("Tax › Remarks (internal)", None)],
)
def test_map_column_maps_a_joined_header_by_its_last_part(
    joined: str, canonical: str | None
) -> None:
    mapping = map_column(joined)

    assert mapping.canonical == canonical
    assert mapping.raw_name == joined
