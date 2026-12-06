"""Field-level scoring of an extracted invoice against ground truth.

Lines are aligned by batch number because extractors may reorder lines.
"""

from app.schemas import Invoice

FIELDS = ["product_name", "expiry", "qty", "free_qty", "rate", "mrp", "gst_rate"]


def _same(a, b) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        return abs(float(a) - float(b)) < 0.01
    if isinstance(a, str) and isinstance(b, str):
        return " ".join(a.split()).lower() == " ".join(b.split()).lower()
    return a == b


def score_invoice(predicted: Invoice, expected: Invoice) -> dict[str, float]:
    """Return accuracy per field plus line recall (share of true lines found)."""
    pred_by_batch = {l.batch.strip().upper(): l for l in predicted.lines}
    hits = {f: 0 for f in FIELDS}
    found = 0
    for exp in expected.lines:
        pred = pred_by_batch.get(exp.batch.strip().upper())
        if pred is None:
            continue
        found += 1
        for f in FIELDS:
            hits[f] += _same(getattr(pred, f), getattr(exp, f))
    total = len(expected.lines)
    return {"line_recall": found / total} | {f: hits[f] / total for f in FIELDS}
