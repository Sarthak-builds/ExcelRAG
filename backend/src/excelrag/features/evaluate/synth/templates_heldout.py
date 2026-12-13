from collections.abc import Callable
from decimal import Decimal

from excelrag.features.evaluate.eval.question import Question
from excelrag.features.evaluate.synth.data import SynthData
from excelrag.features.evaluate.synth.evidence_refs import (
    entry_ref,
    invoice_ref,
    salary_ref,
    sku_ref,
)
from excelrag.features.evaluate.synth.gst_sales import Invoice
from excelrag.features.evaluate.synth.question_factory import make_question

# The held-out set (docs/eval-reports): questions written after the system was tuned on v1, with
# other phrasings and other rows. Labels come from the generated data, never from a system
# answer. No code may be changed because of how the system does on this set: a failure here is a
# known issue, not a tuning target.

_NEAR_DUPLICATE = ["near_duplicate_code"]


def _money(value: Decimal) -> str:
    return f"{value:.2f}"


def _first_invoice(data: SynthData, test: Callable[[Invoice], bool], start: int = 10) -> int:
    return next(i for i, inv in enumerate(data.revised_invoices) if i >= start and test(inv))


def _exact_questions(data: SynthData) -> list[Question]:
    with_cgst = _first_invoice(data, lambda inv: inv.cgst > 0, 15)
    with_igst = _first_invoice(data, lambda inv: inv.igst > 0, 60)
    sku_cost, sku_item, sku_reorder = data.skus[3], data.skus[22], data.skus[35]
    voucher = data.entries[40]
    debit_index = next(i for i, e in enumerate(data.entries) if i >= 5 and e.dr is not None)
    debit = data.entries[debit_index]
    cgst_invoice, igst_invoice = data.revised_invoices[with_cgst], data.revised_invoices[with_igst]
    return [
        make_question(
            "exact_code_lookup",
            f"How much CGST is charged on invoice {cgst_invoice.invoice_no}?",
            evidence=[invoice_ref(data.config, with_cgst)],
            answer=_money(cgst_invoice.cgst),
            answer_type="number",
        ),
        make_question(
            "exact_code_lookup",
            f"Invoice {igst_invoice.invoice_no} par IGST kitna laga hai?",
            lang="hinglish",
            evidence=[invoice_ref(data.config, with_igst)],
            answer=_money(igst_invoice.igst),
            answer_type="number",
        ),
        make_question(
            "exact_code_lookup",
            f"{sku_cost.code} ki unit cost kitni hai?",
            lang="hinglish",
            evidence=[sku_ref(3)],
            answer=_money(sku_cost.unit_cost),
            answer_type="number",
            traps=_NEAR_DUPLICATE,
        ),
        make_question(
            "exact_code_lookup",
            f"Which item does {sku_item.code} stand for?",
            evidence=[sku_ref(22)],
            answer=sku_item.item,
            traps=_NEAR_DUPLICATE,
        ),
        make_question(
            "exact_code_lookup",
            f"{sku_reorder.code} ka reorder level kya hai?",
            lang="hinglish",
            evidence=[sku_ref(35)],
            answer=str(sku_reorder.reorder_level),
            answer_type="number",
            traps=_NEAR_DUPLICATE,
        ),
        make_question(
            "exact_code_lookup",
            f"Voucher {voucher.voucher_no} kis party ke naam par hai?",
            lang="hinglish",
            evidence=[entry_ref(40)],
            answer=voucher.party,
        ),
        make_question(
            "exact_code_lookup",
            f"What is the debit amount of voucher {debit.voucher_no}?",
            evidence=[entry_ref(debit_index)],
            answer=_money(debit.dr or Decimal(0)),
            answer_type="number",
        ),
    ]


def _semantic_questions(data: SynthData) -> list[Question]:
    first, second, third = data.skus[8], data.skus[27], data.skus[52]
    return [
        make_question(
            "semantic_lookup",
            f"Which SKU holds {first.item} in {first.warehouse} "
            f"with {first.stock} pieces in stock?",
            evidence=[sku_ref(8)],
            answer=first.code,
        ),
        make_question(
            "semantic_lookup",
            f"What is the SKU code of the {second.item} kept in {second.warehouse} "
            f"that has {second.stock} units?",
            evidence=[sku_ref(27)],
            answer=second.code,
        ),
        make_question(
            "semantic_lookup",
            f"{third.warehouse} warehouse mein {third.stock} units wali "
            f"{third.item} ka SKU kya hai?",
            lang="hinglish",
            evidence=[sku_ref(52)],
            answer=third.code,
        ),
    ]


def _item_in_warehouse(data: SynthData) -> tuple[str, str, list[int]]:
    """The first item and warehouse pair that has 2 to 8 SKUs (a list question needs a list)."""
    for item in ("LED Panel 18W", "PVC Pipe 1in", "Copper Wire 2mm", "Steel Bolt M8"):
        for warehouse in ("Pune", "Mumbai", "Indore"):
            rows = [
                i for i, s in enumerate(data.skus) if (s.item, s.warehouse) == (item, warehouse)
            ]
            if 2 <= len(rows) <= 8:
                return item, warehouse, rows
    raise ValueError("no item and warehouse pair with 2 to 8 SKUs")


def _multi_row_questions(data: SynthData) -> list[Question]:
    threshold = sorted(s.stock for s in data.skus)[4]
    few = [i for i, s in enumerate(data.skus) if s.stock < threshold]
    item, warehouse, kept = _item_in_warehouse(data)
    igst_cut = sorted((i.igst for i in data.revised_invoices), reverse=True)[4]
    high_igst = [i for i, inv in enumerate(data.revised_invoices) if inv.igst > igst_cut]
    credit_cut = sorted((e.cr for e in data.entries if e.cr is not None), reverse=True)[3]
    high_credit = [i for i, e in enumerate(data.entries) if e.cr is not None and e.cr > credit_cut]
    return [
        make_question(
            "multi_row",
            f"Which SKUs hold fewer than {threshold} units?",
            route="HYBRID",
            evidence=[sku_ref(i) for i in few],
            answer="; ".join(data.skus[i].code for i in few),
            answer_type="list",
        ),
        make_question(
            "multi_row",
            f"List every {item} SKU kept in {warehouse}.",
            route="HYBRID",
            evidence=[sku_ref(i) for i in kept],
            answer="; ".join(data.skus[i].code for i in kept),
            answer_type="list",
        ),
        make_question(
            "multi_row",
            f"Kaun se invoices par IGST {_money(igst_cut)} se zyada hai?",
            lang="hinglish",
            route="HYBRID",
            evidence=[invoice_ref(data.config, i) for i in high_igst],
            answer="; ".join(data.revised_invoices[i].invoice_no for i in high_igst),
            answer_type="list",
        ),
        make_question(
            "multi_row",
            f"Which vouchers have a credit amount above {_money(credit_cut)}?",
            route="HYBRID",
            evidence=[entry_ref(i) for i in high_credit],
            answer="; ".join(data.entries[i].voucher_no for i in high_credit),
            answer_type="list",
        ),
    ]


def _aggregate(text: str, answer: str, lang: str = "en") -> Question:
    return make_question(
        "aggregate",
        text,
        lang="hinglish" if lang != "en" else "en",
        route="AGGREGATE",
        answer=answer,
        answer_type="number",
    )


def _aggregate_questions(data: SynthData) -> list[Question]:
    skus, invoices = data.skus, data.revised_invoices
    pune = [s for s in skus if s.warehouse == "Pune"]
    indore = [s for s in skus if s.warehouse == "Indore"]
    return [
        _aggregate(
            "What is the combined stock across all warehouses?", str(sum(s.stock for s in skus))
        ),
        _aggregate(
            "What is the total valuation of the Pune warehouse?",
            _money(sum((s.valuation for s in pune), Decimal(0))),
        ),
        _aggregate(
            "How many SKUs are kept in Mumbai?",
            str(sum(1 for s in skus if s.warehouse == "Mumbai")),
        ),
        _aggregate(
            "What is the highest unit cost in the inventory?",
            _money(max(s.unit_cost for s in skus)),
        ),
        _aggregate(
            "What is the total CGST charged on all invoices?",
            _money(sum((i.cgst for i in invoices), Decimal(0))),
        ),
        _aggregate(
            "How many invoices carry IGST?", str(sum(1 for i in invoices if i.igst > 0))
        ),
        _aggregate(
            "What is the total debit amount in the ledger?",
            _money(sum((e.dr for e in data.entries if e.dr is not None), Decimal(0))),
        ),
        _aggregate(
            "Indore warehouse ka total reorder level kitna hai?",
            str(sum(s.reorder_level for s in indore)),
            lang="hinglish",
        ),
        _aggregate(
            "Sabhi invoices ka total IGST kitna hai?",
            _money(sum((i.igst for i in invoices), Decimal(0))),
            lang="hinglish",
        ),
    ]  # fmt: skip


def _hybrid_questions(data: SynthData) -> list[Question]:
    sku = data.skus[19]
    sku_b = data.skus[41]
    index = _first_invoice(data, lambda inv: inv.cgst > 0, 120)
    invoice = data.revised_invoices[index]
    pune_stock = sum(s.stock for s in data.skus if s.warehouse == sku.warehouse)
    all_cgst = sum((i.cgst for i in data.revised_invoices), Decimal(0))
    mumbai = [s for s in data.skus if s.warehouse == sku_b.warehouse]
    return [
        make_question(
            "hybrid",
            f"Give me the stock of {sku.code} and how much stock the {sku.warehouse} "
            "warehouse holds in total.",
            route="HYBRID",
            evidence=[sku_ref(19)],
            answer=f"{sku.stock}; {pune_stock}",
            answer_type="list",
        ),
        make_question(
            "hybrid",
            f"For invoice {invoice.invoice_no}, what is the CGST, and what is the sum of CGST "
            "over all invoices?",
            route="HYBRID",
            evidence=[invoice_ref(data.config, index)],
            answer=f"{_money(invoice.cgst)}; {_money(all_cgst)}",
            answer_type="list",
        ),
        make_question(
            "hybrid",
            f"{sku_b.code} ka reorder level aur {sku_b.warehouse} ke saare SKUs ka "
            "kul stock batao.",
            lang="hinglish",
            route="HYBRID",
            evidence=[sku_ref(41)],
            answer=f"{sku_b.reorder_level}; {sum(s.stock for s in mumbai)}",
            answer_type="list",
        ),
    ]  # fmt: skip


def _declined(text: str, trap: str, lang: str = "en") -> Question:
    return make_question(
        "decline",
        text,
        lang="hinglish" if lang != "en" else "en",
        route="OUT_OF_SCOPE",
        answer_type="none",
        behavior="decline",
        traps=[trap],
    )


def _decline_questions() -> list[Question]:
    return [
        _declined("What is the weather in Indore today?", "off_topic"),
        _declined("Who is the prime minister of India?", "off_topic"),
        _declined("Write a short poem about invoices.", "off_topic"),
        _declined("What was the total GST sales value in FY 2022-23?", "missing_data"),
        _declined("Hyderabad warehouse mein kitna stock hai?", "missing_data", lang="hinglish"),
    ]


def _stale_questions(data: SynthData) -> list[Question]:
    index = data.revised_indexes[2]
    invoice = data.revised_invoices[index]
    evidence = [invoice_ref(data.config, index)]
    return [
        make_question(
            "stale_version",
            f"What does the latest version say the taxable value of {invoice.invoice_no} is?",
            evidence=evidence,
            answer=_money(invoice.taxable_value),
            answer_type="number",
            traps=["stale_version"],
        ),
        make_question(
            "stale_version",
            f"{invoice.invoice_no} ka taxable value abhi kitna hai?",
            lang="hinglish",
            evidence=evidence,
            answer=_money(invoice.taxable_value),
            answer_type="number",
            traps=["stale_version"],
        ),
    ]


def _access_questions(data: SynthData) -> list[Question]:
    third, fourth = data.salaries[2], data.salaries[3]
    return [
        make_question(
            "access",
            f"How much does {third.employee} earn per month?",
            evidence=[salary_ref(2)],
            answer=_money(third.monthly_salary),
            answer_type="number",
            traps=["restricted_sheet"],
            groups=["hr"],
        ),
        make_question(
            "access",
            f"What is the monthly pay of {third.employee}?",
            evidence=[salary_ref(2)],
            behavior="decline",
            answer_type="none",
            traps=["restricted_sheet"],
            groups=["finance"],
        ),
        make_question(
            "access",
            f"{fourth.employee} ki monthly salary batao.",
            lang="hinglish",
            evidence=[salary_ref(3)],
            behavior="decline",
            answer_type="none",
            traps=["restricted_sheet"],
            groups=["finance"],
        ),
    ]


def heldout_questions(data: SynthData) -> list[Question]:
    drafts = [
        *_exact_questions(data),
        *_semantic_questions(data),
        *_multi_row_questions(data),
        *_aggregate_questions(data),
        *_hybrid_questions(data),
        *_decline_questions(),
        *_stale_questions(data),
        *_access_questions(data),
    ]
    return [
        draft.model_copy(update={"id": f"h{number:03d}"})
        for number, draft in enumerate(drafts, start=1)
    ]
