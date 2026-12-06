"""Generate a synthetic product master, purchase orders and supplier invoices.

Every name, supplier and number here is invented. Ground truth (true product per line
and the discrepancies injected) is written next to the PDFs so evals can score the agent.

Usage: uv run python -m data.generate --count 50 --seed 7
"""

import argparse
import json
import random
from datetime import date, timedelta
from pathlib import Path

from fpdf import FPDF

from app.schemas import Discrepancy, Invoice, InvoiceLine, Product, PurchaseOrderLine

OUT = Path(__file__).parent / "generated"
TODAY = date(2026, 12, 1)  # fixed so runs are reproducible
NEAR_EXPIRY_DAYS = 90

MOLECULES = [
    ("Paracetamol", "650", "TAB", "30049099", 12),
    ("Azithromycin", "500", "TAB", "30042019", 12),
    ("Amoxicillin", "500", "CAP", "30041010", 12),
    ("Pantoprazole", "40", "TAB", "30049099", 12),
    ("Cetirizine", "10", "TAB", "30049099", 12),
    ("Metformin", "500", "TAB", "30049099", 12),
    ("Atorvastatin", "10", "TAB", "30049099", 12),
    ("Amlodipine", "5", "TAB", "30049099", 12),
    ("Montelukast", "10", "TAB", "30049099", 12),
    ("Ondansetron", "4", "TAB", "30049099", 12),
    ("Vitamin D3", "60000", "CAP", "30045090", 18),
    ("ORS Powder", "21", "SACHET", "30049099", 5),
]
BRANDS = ["Zenova", "Medrix", "Kurex", "Avalon"]  # fictional
SUPPLIERS = ["Shree Sai Pharma Distributors", "Navkar Medi Agencies", "Om Healthcare LLP"]


def build_catalog() -> list[Product]:
    catalog = []
    for i, (mol, strength, form, hsn, gst) in enumerate(MOLECULES):
        for j, brand in enumerate(BRANDS[:2]):
            catalog.append(
                Product(
                    id=f"P{i:02d}{j}",
                    name=f"{brand} {mol} {strength} {form.title()}",
                    pack="10 x 10" if form in ("TAB", "CAP") else "1 x 21",
                    hsn=hsn,
                    gst_rate=gst,
                    mrp=round(random.uniform(20, 450), 2),
                )
            )
    return catalog


def printed_name(p: Product) -> str:
    """Suppliers print names inconsistently; the matcher has to cope with this."""
    variants = [
        p.name.upper(),
        p.name.replace("Tab", "Tablet").replace("Cap", "Capsule"),
        p.name.upper().replace(" ", "-", 1) + " 10S",
        p.name.replace(" ", "  "),
    ]
    return random.choice(variants)


def build_invoice(n: int, catalog: list[Product]) -> tuple[Invoice, list[PurchaseOrderLine], list[dict]]:
    picks = random.sample(catalog, k=random.randint(3, 8))
    lines, po, truth = [], [], []
    for p in picks:
        qty = random.choice([10, 20, 50, 100])
        rate = round(p.mrp * random.uniform(0.6, 0.8), 2)
        expiry = TODAY + timedelta(days=random.randint(180, 900))
        gst = p.gst_rate
        po_qty, po_rate = qty, rate
        issues: list[Discrepancy] = []

        roll = random.random()
        if roll < 0.12:
            po_qty = qty + random.choice([-10, 10, 20])
            issues.append(Discrepancy.QTY_MISMATCH)
        elif roll < 0.22:
            po_rate = round(rate * random.uniform(0.85, 0.95), 2)
            issues.append(Discrepancy.RATE_MISMATCH)
        elif roll < 0.30:
            expiry = TODAY + timedelta(days=random.randint(35, NEAR_EXPIRY_DAYS - 1))
            issues.append(Discrepancy.NEAR_EXPIRY)
        elif roll < 0.36:
            gst = random.choice([r for r in (5, 12, 18) if r != p.gst_rate])
            issues.append(Discrepancy.WRONG_GST)

        line = InvoiceLine(
            product_name=printed_name(p),
            batch=f"{random.choice('ABCDEFGH')}{random.randint(10000, 99999)}",
            expiry=expiry.replace(day=1),  # invoices print MM/YY only
            qty=qty,
            free_qty=random.choice([0, 0, 0, qty // 10]),
            rate=rate,
            mrp=p.mrp,
            gst_rate=gst,
        )
        lines.append(line)
        po.append(PurchaseOrderLine(product_id=p.id, qty=po_qty, rate=po_rate))
        truth.append({"batch": line.batch, "product_id": p.id, "discrepancies": issues})

    invoice = Invoice(
        supplier=random.choice(SUPPLIERS),
        invoice_no=f"INV/26-27/{1000 + n}",
        invoice_date=TODAY - timedelta(days=random.randint(0, 5)),
        lines=lines,
    )
    return invoice, po, truth


def render_pdf(inv: Invoice, path: Path) -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 8, inv.supplier, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=9)
    pdf.cell(0, 6, f"Tax Invoice  No: {inv.invoice_no}  Date: {inv.invoice_date:%d-%m-%Y}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    headers = ["Product", "Batch", "Exp", "Qty", "Free", "Rate", "MRP", "GST%"]
    widths = [62, 22, 18, 14, 14, 20, 20, 14]
    pdf.set_font("Helvetica", "B", 8)
    for h, w in zip(headers, widths):
        pdf.cell(w, 7, h, border=1)
    pdf.ln()
    pdf.set_font("Helvetica", size=8)
    for ln in inv.lines:
        row = [ln.product_name, ln.batch, f"{ln.expiry:%m/%y}", ln.qty, ln.free_qty, f"{ln.rate:.2f}", f"{ln.mrp:.2f}", ln.gst_rate]
        for v, w in zip(row, widths):
            pdf.cell(w, 7, str(v), border=1)
        pdf.ln()
    pdf.output(str(path))


def main(count: int, seed: int) -> None:
    random.seed(seed)
    OUT.mkdir(parents=True, exist_ok=True)
    catalog = build_catalog()
    (OUT / "catalog.json").write_text(json.dumps([p.model_dump() for p in catalog], indent=2))
    cases = []
    for n in range(count):
        inv, po, truth = build_invoice(n, catalog)
        pdf_name = f"invoice_{n:03d}.pdf"
        render_pdf(inv, OUT / pdf_name)
        cases.append({
            "pdf": pdf_name,
            "invoice": inv.model_dump(mode="json"),
            "purchase_order": [l.model_dump() for l in po],
            "truth": truth,
        })
    (OUT / "cases.json").write_text(json.dumps(cases, indent=2, default=str))
    print(f"Wrote {count} invoices to {OUT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=50)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    main(args.count, args.seed)
