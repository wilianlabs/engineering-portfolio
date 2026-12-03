"""Immutable journal; integers in minor units keep storage exact on every backend."""

from datetime import date as CivilDate, datetime, timezone
from uuid import uuid4
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    Index,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def uid():
    return str(uuid4())


def now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Institution(Base):
    __tablename__ = "institutions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(120), unique=True)


class Account(Base):
    __tablename__ = "accounts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    institution_id: Mapped[str | None] = mapped_column(ForeignKey("institutions.id"))
    kind: Mapped[str] = mapped_column(String(24))
    currency: Mapped[str] = mapped_column(String(3), default="BRL")
    credit_limit: Mapped[int] = mapped_column(BigInteger, default=0)
    __table_args__ = (
        CheckConstraint("credit_limit >= 0"),
        CheckConstraint(
            "kind IN ('checking','investment','card','liability','income','expense','equity')"
        ),
    )


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    kind: Mapped[str] = mapped_column(String(10))
    __table_args__ = (CheckConstraint("kind IN ('income','expense')"),)


class Journal(Base):
    __tablename__ = "journals"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    key: Mapped[str] = mapped_column(String(128), unique=True)
    date: Mapped[CivilDate] = mapped_column(Date)
    description: Mapped[str] = mapped_column(String(500))
    kind: Mapped[str] = mapped_column(String(16))
    category_id: Mapped[str | None] = mapped_column(ForeignKey("categories.id"))
    reversal_of: Mapped[str | None] = mapped_column(
        ForeignKey("journals.id"), unique=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    sealed: Mapped[bool] = mapped_column(Boolean, default=False)


class Posting(Base):
    __tablename__ = "postings"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    journal_id: Mapped[str] = mapped_column(ForeignKey("journals.id"))
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"))
    amount: Mapped[int] = mapped_column(BigInteger)
    __table_args__ = (
        CheckConstraint("amount <> 0"),
        Index("uq_journal_account", "journal_id", "account_id", unique=True),
        Index("ix_posting_account", "account_id", "journal_id"),
    )


class ImportBatch(Base):
    __tablename__ = "import_batches"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"))
    digest: Mapped[str] = mapped_column(String(64))
    filename: Mapped[str] = mapped_column(String(255))
    raw: Mapped[bytes] = mapped_column(LargeBinary)
    profile: Mapped[str] = mapped_column(String(30))
    mapping: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (UniqueConstraint("account_id", "digest"),)


class StatementRow(Base):
    __tablename__ = "statement_rows"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    batch_id: Mapped[str] = mapped_column(ForeignKey("import_batches.id"))
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"))
    fingerprint: Mapped[str] = mapped_column(String(64))
    date: Mapped[CivilDate] = mapped_column(Date)
    description: Mapped[str] = mapped_column(String(500))
    amount: Mapped[int] = mapped_column(BigInteger)
    source: Mapped[str] = mapped_column(Text)
    duplicate_candidate: Mapped[bool] = mapped_column(Boolean, default=False)
    journal_id: Mapped[str | None] = mapped_column(ForeignKey("journals.id"))
    __table_args__ = (UniqueConstraint("account_id", "fingerprint"),)


class Audit(Base):
    __tablename__ = "audit"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    actor: Mapped[str] = mapped_column(String(50), default="local-owner")
    action: Mapped[str] = mapped_column(String(50))
    entity_id: Mapped[str] = mapped_column(String(36))
    detail: Mapped[str] = mapped_column(Text)


class TreasuryPlan(Base):
    """Planning metadata only: never a posting or a second source of book balances."""

    __tablename__ = "treasury_plans"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    key: Mapped[str] = mapped_column(String(128), unique=True)
    kind: Mapped[str] = mapped_column(String(10))
    name: Mapped[str] = mapped_column(String(120))
    date: Mapped[CivilDate] = mapped_column(Date)
    amount: Mapped[int] = mapped_column(BigInteger)
    months: Mapped[int] = mapped_column(default=1)
    rate_bps: Mapped[int] = mapped_column(default=0)
    saved: Mapped[int] = mapped_column(BigInteger, default=0)
    account_id: Mapped[str | None] = mapped_column(ForeignKey("accounts.id"))
    category_id: Mapped[str | None] = mapped_column(ForeignKey("categories.id"))
    version: Mapped[int] = mapped_column(default=1)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    __table_args__ = (
        CheckConstraint("kind IN ('budget','debt','goal','flow')"),
        CheckConstraint(
            "amount <> 0 AND amount BETWEEN -99999999999999 AND 99999999999999"
        ),
        CheckConstraint("kind = 'flow' OR amount > 0"),
        CheckConstraint("months BETWEEN 1 AND 120"),
        CheckConstraint("rate_bps BETWEEN 0 AND 10000"),
        CheckConstraint("saved >= 0 AND saved <= 99999999999999"),
        Index(
            "uq_active_budget_month",
            "category_id",
            "date",
            unique=True,
            sqlite_where=text("kind='budget' AND active"),
            postgresql_where=text("kind='budget' AND active"),
        ),
    )


class PlanSettlement(Base):
    __tablename__ = "plan_settlements"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    plan_id: Mapped[str] = mapped_column(ForeignKey("treasury_plans.id"))
    due: Mapped[CivilDate] = mapped_column(Date)
    journal_id: Mapped[str] = mapped_column(ForeignKey("journals.id"), unique=True)
    __table_args__ = (UniqueConstraint("plan_id", "due"),)


class PlanVersion(Base):
    __tablename__ = "plan_versions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    plan_id: Mapped[str] = mapped_column(ForeignKey("treasury_plans.id"))
    version: Mapped[int] = mapped_column()
    action: Mapped[str] = mapped_column(String(40))
    snapshot: Mapped[str] = mapped_column(Text)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (UniqueConstraint("plan_id", "version"),)


class OperationReceipt(Base):
    __tablename__ = "operation_receipts"
    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    request: Mapped[str] = mapped_column(Text)
    response: Mapped[str] = mapped_column(Text)


class PaymentAllocation(Base):
    __tablename__ = "payment_allocations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    plan_id: Mapped[str] = mapped_column(ForeignKey("treasury_plans.id"))
    due: Mapped[CivilDate] = mapped_column(Date)
    journal_id: Mapped[str] = mapped_column(ForeignKey("journals.id"), unique=True)
    amount: Mapped[int] = mapped_column(BigInteger)
    __table_args__ = (CheckConstraint("amount > 0"),)


class CardPolicy(Base):
    __tablename__ = "card_policies"
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), primary_key=True)
    close_day: Mapped[int] = mapped_column()
    due_day: Mapped[int] = mapped_column()
    version: Mapped[int] = mapped_column(default=1)
    __table_args__ = (
        CheckConstraint("close_day BETWEEN 1 AND 31"),
        CheckConstraint("due_day BETWEEN 1 AND 31"),
    )


class CardPurchase(Base):
    __tablename__ = "card_purchases"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    account_id: Mapped[str] = mapped_column(ForeignKey("card_policies.account_id"))
    journal_id: Mapped[str] = mapped_column(ForeignKey("journals.id"), unique=True)
    installments: Mapped[int] = mapped_column()
    kind: Mapped[str] = mapped_column(String(10))
    __table_args__ = (
        CheckConstraint("installments BETWEEN 1 AND 120"),
        CheckConstraint("kind IN ('purchase','charge')"),
    )


class CardCharge(Base):
    __tablename__ = "card_charges"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    purchase_id: Mapped[str] = mapped_column(ForeignKey("card_purchases.id"))
    close: Mapped[CivilDate] = mapped_column(Date)
    amount: Mapped[int] = mapped_column(BigInteger)
    __table_args__ = (
        UniqueConstraint("purchase_id", "close"),
        CheckConstraint("amount > 0"),
    )


class CardInvoice(Base):
    __tablename__ = "card_invoices"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    account_id: Mapped[str] = mapped_column(ForeignKey("card_policies.account_id"))
    close: Mapped[CivilDate] = mapped_column(Date)
    due: Mapped[CivilDate] = mapped_column(Date)
    total: Mapped[int] = mapped_column(BigInteger)
    lines: Mapped[str] = mapped_column(Text)
    version: Mapped[int] = mapped_column(default=1)
    __table_args__ = (
        UniqueConstraint("account_id", "close"),
        CheckConstraint("total >= 0"),
    )


class CardPayment(Base):
    __tablename__ = "card_payments"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    invoice_id: Mapped[str] = mapped_column(ForeignKey("card_invoices.id"))
    journal_id: Mapped[str] = mapped_column(ForeignKey("journals.id"), unique=True)
    amount: Mapped[int] = mapped_column(BigInteger)
    __table_args__ = (CheckConstraint("amount > 0"),)
