import pytest

from excelrag.features.evaluate.eval.metrics.routing import confusion, routing_accuracy


def test_routing_accuracy_is_the_share_of_right_routes() -> None:
    pairs = [
        ("LOOKUP", "LOOKUP"),
        ("AGGREGATE", "AGGREGATE"),
        ("AGGREGATE", "HYBRID"),
        ("HYBRID", "HYBRID"),
    ]
    assert routing_accuracy(pairs) == pytest.approx(0.75)


def test_routing_accuracy_is_none_when_nothing_was_routed() -> None:
    assert routing_accuracy([]) is None


def test_confusion_counts_expected_against_actual_routes() -> None:
    pairs = [("AGGREGATE", "AGGREGATE"), ("AGGREGATE", "HYBRID"), ("AGGREGATE", "HYBRID")]
    assert confusion(pairs) == {("AGGREGATE", "AGGREGATE"): 1, ("AGGREGATE", "HYBRID"): 2}
