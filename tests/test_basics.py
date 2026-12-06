import random

from fastapi.testclient import TestClient

from app.main import app
from app.schemas import Invoice
from data.generate import build_catalog, build_invoice
from evals.scoring import score_invoice


def test_health():
    assert TestClient(app).get("/health").json() == {"status": "ok"}


def test_generator_truth_lines_up_with_invoice():
    random.seed(1)
    catalog = build_catalog()
    inv, po, truth = build_invoice(0, catalog)
    assert len(inv.lines) == len(po) == len(truth)
    assert [l.batch for l in inv.lines] == [t["batch"] for t in truth]
    ids = {p.id for p in catalog}
    assert all(t["product_id"] in ids for t in truth)
    assert all(l.expiry.day == 1 for l in inv.lines)  # matches the MM/YY on the PDF


def _invoice() -> Invoice:
    random.seed(2)
    inv, _, _ = build_invoice(0, build_catalog())
    return inv


def test_perfect_prediction_scores_100():
    inv = _invoice()
    assert all(v == 1.0 for v in score_invoice(inv, inv).values())


def test_reordered_lines_and_spacing_still_match():
    inv = _invoice()
    pred = inv.model_copy(deep=True)
    pred.lines.reverse()
    pred.lines[0].product_name = "  " + pred.lines[0].product_name.lower() + " "
    assert all(v == 1.0 for v in score_invoice(pred, inv).values())


def test_wrong_qty_and_missing_line_are_penalised():
    inv = _invoice()
    pred = inv.model_copy(deep=True)
    pred.lines[0].qty += 1
    pred.lines.pop()
    s = score_invoice(pred, inv)
    n = len(inv.lines)
    assert s["line_recall"] == (n - 1) / n
    assert s["qty"] == (n - 2) / n
