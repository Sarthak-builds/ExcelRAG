import re

# Spreadsheet text goes into prompts inside fenced blocks, and it is data, never instructions.
# A cell must not be able to open or close a block, so `<tag` and `</tag` lose their `<`.
_UNSAFE_ATTRIBUTE = re.compile(r"[\"<>\r\n]+")


def escape_tag(text: str, tag: str) -> str:
    """Make `<tag`, `</tag` (any case, spaces, tabs, new lines) harmless inside fenced text."""
    return re.sub(rf"<(\s*/?\s*{re.escape(tag)})", r"&lt;\1", text, flags=re.IGNORECASE)


def attribute(value: str) -> str:
    """A value for a tag attribute: no quote, angle bracket or new line."""
    return _UNSAFE_ATTRIBUTE.sub(" ", value)
