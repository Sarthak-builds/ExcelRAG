from excelrag.core.fencing import attribute, escape_tag


def test_escape_tag_removes_the_angle_bracket_of_any_spelling_of_the_tag() -> None:
    text = "a <SOURCE\tx> b < /Source > c </source>"
    assert "<" not in escape_tag(text, "source")


def test_escape_tag_leaves_other_text_alone() -> None:
    assert escape_tag("1 < 2 and <b>bold</b>", "source") == "1 < 2 and <b>bold</b>"


def test_attribute_replaces_quotes_angle_brackets_and_new_lines() -> None:
    assert attribute('a"b<c>\nd') == "a b c d"
