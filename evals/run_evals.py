"""Run the extractor over every generated invoice and print average field accuracy.

Usage: uv run python -m evals.run_evals
"""

import json
from statistics import mean

from app.extractor import extract_invoice
from app.schemas import Invoice
from data.generate import OUT
from evals.scoring import FIELDS, score_invoice


def main() -> None:
    cases = json.loads((OUT / "cases.json").read_text())
    scores = []
    for case in cases:
        predicted = extract_invoice(OUT / case["pdf"])
        scores.append(score_invoice(predicted, Invoice.model_validate(case["invoice"])))
    for key in ["line_recall", *FIELDS]:
        print(f"{key:>14}: {mean(s[key] for s in scores):.1%}")


if __name__ == "__main__":
    main()
