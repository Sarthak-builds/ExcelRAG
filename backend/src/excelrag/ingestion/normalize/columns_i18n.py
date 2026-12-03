import re
import tomllib
import unicodedata
from functools import cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

_LEXICON_FILE = Path(__file__).parent / "lexicon" / "columns.toml"
_DEVANAGARI = re.compile(r"[ऀ-ॿ]")
_LATIN = re.compile(r"[A-Za-z]")
_JOIN_MARK = "›"  # joins the parts of a multi-row header (header_detect.py)
_SEPARATORS = re.compile(r"[\s_\-.]+")


class LexiconEntry(BaseModel):
    english: list[str]
    devanagari: list[str] = []
    hinglish: list[str] = []


class Lexicon(BaseModel):
    canonicals: dict[str, LexiconEntry]


class ColumnMapping(BaseModel):
    raw_name: str
    canonical: str | None  # None = unmapped: the raw name stays the column's name
    lang: Literal["hi", "en", "mixed"]


def normalise_name(raw: str) -> str:
    """Compare names without case, extra spaces, `_`, `-` or `.`."""
    text = unicodedata.normalize("NFC", raw).casefold()
    return _SEPARATORS.sub(" ", text).strip()


def load_lexicon(path: Path = _LEXICON_FILE) -> Lexicon:
    return Lexicon(canonicals=tomllib.loads(path.read_text(encoding="utf-8")))


@cache
def _default_lexicon() -> Lexicon:
    return load_lexicon()


def _script_lang(raw: str, hinglish: bool) -> Literal["hi", "en", "mixed"]:
    has_hindi, has_latin = bool(_DEVANAGARI.search(raw)), bool(_LATIN.search(raw))
    if (has_hindi and has_latin) or hinglish:
        return "mixed"
    return "hi" if has_hindi else "en"


def map_column(raw: str, lexicon: Lexicon | None = None) -> ColumnMapping:
    lexicon = lexicon or _default_lexicon()
    key = normalise_name(raw.split(_JOIN_MARK)[-1])  # "Tax › CGST" maps by "CGST"
    for canonical, entry in lexicon.canonicals.items():
        if key in {normalise_name(n) for n in (*entry.english, *entry.devanagari)}:
            return ColumnMapping(
                raw_name=raw, canonical=canonical, lang=_script_lang(raw, hinglish=False)
            )
        if key in {normalise_name(n) for n in entry.hinglish}:
            return ColumnMapping(raw_name=raw, canonical=canonical, lang="mixed")
    return ColumnMapping(raw_name=raw, canonical=None, lang=_script_lang(raw, hinglish=False))
