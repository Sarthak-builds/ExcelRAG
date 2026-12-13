import json

import pytest

from excelrag.features.query.routing.router import Router
from excelrag.llm.fake import FakeLLM


def _model(route: str, confidence: float) -> str:
    return json.dumps({"route": route, "confidence": confidence, "reason": "r"})


@pytest.mark.parametrize(
    "question",
    [
        "What is the total taxable value of all GST sales invoices?",
        "FY 2024-25 mein कुल CGST कितना है?",
        "How many invoices are in the GST sales register?",
        "Indore warehouse mein total stock kitna hai?",
        "What is the average salary?",
        "Mumbai mein kitne SKU hain?",
    ],
)
async def test_route_is_aggregate_when_question_has_an_aggregation_word(question: str) -> None:
    decision = await Router(None).route(question)
    assert (decision.route, decision.source) == ("AGGREGATE", "rules")


@pytest.mark.parametrize(
    "question",
    ["Invoice INV/24-25/0007 ka buyer GSTIN kya hai?", "SKU-0012 ka stock kitna hai?",
     "Which party is voucher V/24-25/0010 for?"],
)  # fmt: skip
async def test_route_is_lookup_when_question_has_a_code_and_no_aggregation_word(
    question: str,
) -> None:
    assert (await Router(None).route(question)).route == "LOOKUP"


async def test_route_is_hybrid_when_question_has_a_code_and_an_aggregation_word() -> None:
    decision = await Router(None).route("SKU-0045 ka stock kitna hai, aur Pune ka total stock?")
    assert decision.route == "HYBRID"


async def test_route_uses_the_model_when_no_rule_matches() -> None:
    router = Router(FakeLLM([_model("LOOKUP", 0.9)]))
    decision = await router.route("Which warehouse keeps cement?")
    assert (decision.route, decision.source) == ("LOOKUP", "model")


async def test_route_is_hybrid_when_the_model_is_not_sure() -> None:
    router = Router(FakeLLM([_model("LOOKUP", 0.5)]), threshold=0.7)
    assert (await router.route("Which warehouse keeps cement?")).route == "HYBRID"


async def test_route_is_hybrid_when_the_model_says_out_of_scope_without_confidence() -> None:
    router = Router(FakeLLM([_model("OUT_OF_SCOPE", 0.6)]), threshold=0.7)
    assert (await router.route("What is the weather?")).route == "HYBRID"


async def test_route_is_out_of_scope_when_the_model_is_sure() -> None:
    router = Router(FakeLLM([_model("OUT_OF_SCOPE", 0.95)]))
    assert (await router.route("What is the weather?")).route == "OUT_OF_SCOPE"


async def test_route_is_hybrid_when_no_model_is_given_and_no_rule_matches() -> None:
    assert (await Router(None).route("Which warehouse keeps cement?")).route == "HYBRID"


async def test_route_is_hybrid_when_the_model_reply_is_not_valid() -> None:
    assert (
        await Router(FakeLLM(["no idea"])).route("Which warehouse keeps cement?")
    ).route == "HYBRID"


async def test_route_is_left_to_the_model_when_question_names_one_row_with_which() -> None:
    question = "Which SKU is Steel Bolt M8 in the Mumbai warehouse with 431 units?"
    decision = await Router(FakeLLM([_model("LOOKUP", 0.95)])).route(question)
    assert (decision.route, decision.source) == ("LOOKUP", "model")


@pytest.mark.parametrize(
    "question",
    [
        "List the invoices whose buyer GSTIN fails the checksum.",
        "Which SKUs have stock below their reorder level?",
        "List the Cement Bag 50kg SKUs in the Indore warehouse.",
        "Show all invoices above 50000.",
    ],
)
async def test_route_is_hybrid_when_question_asks_for_a_set_of_rows(question: str) -> None:
    model_says_lookup = FakeLLM([_model("LOOKUP", 0.95)])
    decision = await Router(model_says_lookup).route(question)
    assert (decision.route, decision.source) == ("HYBRID", "rules")
