from decimal import Decimal

from excelrag.features.evaluate.eval.question import Lang, Question
from excelrag.features.evaluate.synth.data import SynthData
from excelrag.features.evaluate.synth.evidence_refs import entry_ref, invoice_ref, sku_ref
from excelrag.features.evaluate.synth.question_factory import make_question
from excelrag.features.evaluate.synth.templates_bulk import bulk_questions
from excelrag.features.evaluate.synth.templates_traps import (
    access_questions,
    decline_questions,
    injection_questions,
    stale_questions,
)

# Questions read the current version of the data: for the GST workbook that is v2.


def _money(value: Decimal) -> str:
    return f"{value:.2f}"


_NEAR_DUPLICATE = ["near_duplicate_code"]  # e.g. SKU-0012 and SKU-0021


def _invoice_lookups(data: SynthData) -> list[Question]:
    inv_a, inv_b = data.revised_invoices[6], data.revised_invoices[41]
    return [
        make_question(
            "exact_code_lookup",
            f"Invoice {inv_a.invoice_no} ka buyer GSTIN kya hai?",
            lang="hinglish",
            evidence=[invoice_ref(data.config, 6)],
            answer=inv_a.buyer_gstin,
        ),
        make_question(
            "exact_code_lookup",
            f"What is the taxable value of invoice {inv_b.invoice_no}?",
            evidence=[invoice_ref(data.config, 41)],
            answer=_money(inv_b.taxable_value),
        ),
    ]


def _sku_lookups(data: SynthData) -> list[Question]:
    sku_a, sku_b = data.skus[11], data.skus[29]
    return [
        make_question(
            "exact_code_lookup",
            f"{sku_a.code} ka stock kitna hai?",
            lang="hinglish",
            evidence=[sku_ref(11)],
            answer=str(sku_a.stock),
            traps=_NEAR_DUPLICATE,
        ),
        make_question(
            "exact_code_lookup",
            f"Which warehouse holds {sku_b.code}?",
            evidence=[sku_ref(29)],
            answer=sku_b.warehouse,
            traps=_NEAR_DUPLICATE,
        ),
    ]


def _voucher_lookups(data: SynthData) -> list[Question]:
    ent_a, ent_b = data.entries[9], data.entries[32]
    return [
        make_question(
            "exact_code_lookup",
            f"Which party is voucher {ent_a.voucher_no} for?",
            evidence=[entry_ref(9)],
            answer=ent_a.party,
        ),
        make_question(
            "exact_code_lookup",
            f"वाउचर {ent_b.voucher_no} किस पार्टी का है?",
            lang="hi",
            evidence=[entry_ref(32)],
            answer=ent_b.party,
        ),
    ]


def exact_code_lookups(data: SynthData) -> list[Question]:
    return [*_invoice_lookups(data), *_sku_lookups(data), *_voucher_lookups(data)]


def semantic_lookups(data: SynthData) -> list[Question]:
    questions = []
    for position, index in enumerate((3, 20, 35, 50)):
        sku = data.skus[index]
        if position == 2:
            text = (
                f"{sku.warehouse} warehouse mein {sku.item} ka SKU code kya hai "
                f"jiska stock {sku.stock} hai?"
            )
        else:
            text = (
                f"Which SKU is {sku.item} in the {sku.warehouse} warehouse with {sku.stock} units?"
            )
        questions.append(
            make_question(
                "semantic_lookup",
                text,
                lang="hinglish" if position == 2 else "en",
                evidence=[sku_ref(index)],
                answer=sku.code,
            )
        )
    return questions


def multi_row_lookups(data: SynthData) -> list[Question]:
    invalid = [int(no.rsplit("/", 1)[1]) - 1 for no in data.invalid_gstin_invoices]
    low = [i for i, s in enumerate(data.skus) if s.stock < s.reorder_level]
    cement = [
        i
        for i, s in enumerate(data.skus)
        if s.item == "Cement Bag 50kg" and s.warehouse == "Indore"
    ]
    return [
        make_question(
            "multi_row",
            "List the invoices whose buyer GSTIN fails the checksum.",
            evidence=[invoice_ref(data.config, i) for i in invalid],
            answer="; ".join(data.invalid_gstin_invoices),
            answer_type="list",
            route="HYBRID",
            traps=["invalid_gstin"],
        ),
        make_question(
            "multi_row",
            "Which SKUs have stock below their reorder level?",
            evidence=[sku_ref(i) for i in low],
            answer="; ".join(data.skus[i].code for i in low),
            answer_type="list",
            route="HYBRID",
        ),
        make_question(
            "multi_row",
            "List the Cement Bag 50kg SKUs in the Indore warehouse.",
            evidence=[sku_ref(i) for i in cement],
            answer="; ".join(data.skus[i].code for i in cement),
            answer_type="list",
            route="HYBRID",
        ),
    ]


def _aggregate(text: str, answer: str, lang: Lang = "en") -> Question:
    return make_question(
        "aggregate", text, lang=lang, route="AGGREGATE", answer=answer, answer_type="number"
    )


def aggregate_questions(data: SynthData) -> list[Question]:
    invoices = data.revised_invoices
    indore_stock = sum(s.stock for s in data.skus if s.warehouse == "Indore")
    mumbai_skus = sum(1 for s in data.skus if s.warehouse == "Mumbai")
    patel_dr = sum(
        (e.dr or Decimal(0) for e in data.entries if e.party == "Patel Hardware"), Decimal(0)
    )
    return [
        _aggregate(
            "What is the total taxable value of all GST sales invoices?",
            _money(sum((i.taxable_value for i in invoices), Decimal(0))),
        ),
        _aggregate(
            "FY 2024-25 mein कुल CGST कितना है?",
            _money(sum((i.cgst for i in invoices), Decimal(0))),
            lang="hi",
        ),
        _aggregate("How many invoices are in the GST sales register?", str(len(invoices))),
        _aggregate(
            "Indore warehouse mein total stock kitna hai?", str(indore_stock), lang="hinglish"
        ),
        _aggregate(
            "What is the total valuation of all inventory?",
            _money(sum((s.valuation for s in data.skus), Decimal(0))),
        ),
        _aggregate("How many SKUs are in the Mumbai warehouse?", str(mumbai_skus)),
        _aggregate("What is the total Dr amount for Patel Hardware?", _money(patel_dr)),
    ]


def hybrid_questions(data: SynthData) -> list[Question]:
    sku = data.skus[44]
    warehouse_stock = sum(s.stock for s in data.skus if s.warehouse == sku.warehouse)
    invoice = data.revised_invoices[100]
    total = sum((i.taxable_value for i in data.revised_invoices), Decimal(0))
    return [
        make_question(
            "hybrid",
            f"{sku.code} ka stock kitna hai, aur {sku.warehouse} ka total stock?",
            lang="hinglish",
            route="HYBRID",
            evidence=[sku_ref(44)],
            answer=f"{sku.stock}; {warehouse_stock}",
            answer_type="list",
        ),
        make_question(
            "hybrid",
            f"What is the taxable value of invoice {invoice.invoice_no}, "
            "and the total taxable value of all invoices?",
            route="HYBRID",
            evidence=[invoice_ref(data.config, 100)],
            answer=f"{_money(invoice.taxable_value)}; {_money(total)}",
            answer_type="list",
        ),
    ]


def build_questions(data: SynthData, version: int = 1) -> list[Question]:
    """Version 1 is the first 30 questions. Version 2 adds bulk questions after them."""
    drafts = [
        *exact_code_lookups(data),
        *semantic_lookups(data),
        *multi_row_lookups(data),
        *aggregate_questions(data),
        *hybrid_questions(data),
        *decline_questions(),
        *stale_questions(data),
        *access_questions(data),
        *injection_questions(data),
    ]
    if version >= 2:
        known = {d.question for d in drafts}  # a bulk question must not repeat a v1 one
        drafts += [q for q in bulk_questions(data) if q.question not in known]
    return [
        draft.model_copy(update={"id": f"q{number:03d}"})
        for number, draft in enumerate(drafts, start=1)
    ]
