from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field


class Product(BaseModel):
    id: str
    name: str
    pack: str
    hsn: str
    gst_rate: int = Field(description="GST percent: 5, 12 or 18")
    mrp: float


class InvoiceLine(BaseModel):
    """One line as printed on a supplier invoice. The extractor must fill this."""

    product_name: str = Field(description="Product name exactly as printed")
    batch: str
    expiry: date = Field(description="Printed as MM/YY; use the 1st day of that month")
    qty: int
    free_qty: int = 0
    rate: float = Field(description="Purchase rate per unit, before GST")
    mrp: float
    gst_rate: int


class Invoice(BaseModel):
    supplier: str
    invoice_no: str
    invoice_date: date
    lines: list[InvoiceLine]


class Discrepancy(StrEnum):
    QTY_MISMATCH = "qty_mismatch"
    RATE_MISMATCH = "rate_mismatch"
    NEAR_EXPIRY = "near_expiry"
    WRONG_GST = "wrong_gst"


class PurchaseOrderLine(BaseModel):
    product_id: str
    qty: int
    rate: float
