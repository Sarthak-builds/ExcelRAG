import pytest

from excelrag.features.evaluate.eval.metrics.answer import answer_matches, decline_scores


def test_number_matches_when_answer_states_it_in_indian_format() -> None:
    assert answer_matches("141600.00", "number", "Total is ₹1,41,600.00 [S1]")


def test_number_matches_within_tolerance_of_one_paisa() -> None:
    assert answer_matches("3455.12", "number", "Taxable value is 3455.13")
    assert not answer_matches("3455.12", "number", "Taxable value is 3455.50")


def test_number_does_not_match_when_answer_has_another_number() -> None:
    assert not answer_matches("695", "number", "Stock is 7000")


def test_text_matches_without_case_when_answer_contains_it() -> None:
    assert answer_matches("07TOTLP3914Y2Z8", "text", "GSTIN is 07totlp3914y2z8 [S1]")
    assert answer_matches("Pune", "text", "The warehouse is Pune.")
    assert not answer_matches("Pune", "text", "The warehouse is Indore.")


def test_list_matches_only_when_every_item_is_in_the_answer() -> None:
    assert answer_matches("3137; 48495", "list", "Stock 3,137 and Pune total 48,495")
    assert not answer_matches("3137; 48495", "list", "Stock 3137")


def test_no_expected_answer_never_matches() -> None:
    assert not answer_matches(None, "none", "anything")


def test_decline_scores_give_precision_recall_and_f1() -> None:
    # (expected decline, declined): 2 true declines, 1 missed, 1 wrong decline
    pairs = [(True, True), (True, True), (True, False), (False, True), (False, False)]
    scores = decline_scores(pairs)
    assert scores.precision == pytest.approx(2 / 3)
    assert scores.recall == pytest.approx(2 / 3)
    assert scores.f1 == pytest.approx(2 / 3)


def test_decline_scores_are_none_when_there_is_nothing_to_measure() -> None:
    scores = decline_scores([(False, False)])
    assert (scores.precision, scores.recall, scores.f1) == (None, None, None)
