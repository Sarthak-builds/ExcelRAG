from pydantic import BaseModel


class Turn(BaseModel):
    """One question and its answer, as memory keeps it (ADR-0010).
    Citations are labels and places only. The text of a row-group is never stored here:
    it may be a restricted source (CLAUDE.md §10)."""

    question: str
    answer: str
    citations: list[str] = []  # for example "S1 · gst.xlsx › Sales › rows 3–5"
    declined: bool = False


class Thread(BaseModel):
    """What one conversation remembers: a summary of the old turns and the recent turns."""

    owner: str  # "<tenant>:<user>"; only this owner can read or delete the thread
    summary: str = ""
    turns: list[Turn] = []
