from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain import Document, Match, Payment, Stage


class Payer(BaseModel):
    name: str
    inn: str
    kpp: str
    address: str
    email: str
    isFictional: Literal[True]
    note: str


class InvoiceInfo(BaseModel):
    number: str
    filename: str
    note: str
    isTraining: Literal[True]
    url: str | None


class InvoiceView(InvoiceInfo):
    status: Document


class Item(BaseModel):
    model_config = ConfigDict(strict=True)
    id: int = Field(gt=0)
    clientName: str
    supplierName: str | None
    supplierSku: str | None
    quantity: int = Field(gt=0)
    unit: str
    unitPriceKopecks: int | None = Field(ge=0)
    lineTotalKopecks: int | None = Field(ge=0)
    shippingEta: str | None
    status: Match


class Step(BaseModel):
    id: Stage
    label: str


class Source(BaseModel):
    number: str
    paymentStatus: Payment
    processedCount: int
    totalCount: int
    currency: Literal["RUB"]
    totalKopecks: int | None
    payer: Payer
    invoice: InvoiceInfo
    items: list[Item]


class OrderView(Source):
    invoice: InvoiceView
    scenario: Stage
    scenarios: list[Step]
    status: Stage
    steps: list[Step]
    description: str
    action: str
    history: list[Stage]
    pendingCount: int
    excludedCount: int


class ErrorDetail(BaseModel):
    code: str
    message: str


class Error(BaseModel):
    error: ErrorDetail
