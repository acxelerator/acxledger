"""口座残高算出のテスト。"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

from acxledger import (
    Account,
    AccountType,
    Entry,
    EntrySide,
    Transaction,
    TransactionKind,
    TransactionSource,
    account_balance,
)


def _tx() -> Transaction:
    return Transaction(
        date=date(2026, 6, 25),
        kind=TransactionKind.INCOME,
        source=TransactionSource.MANUAL,
    )


def test_normal_side_mapping() -> None:
    assert AccountType.ASSET.normal_side() is EntrySide.DEBIT
    assert AccountType.EXPENSE.normal_side() is EntrySide.DEBIT
    assert AccountType.LIABILITY.normal_side() is EntrySide.CREDIT
    assert AccountType.EQUITY.normal_side() is EntrySide.CREDIT
    assert AccountType.REVENUE.normal_side() is EntrySide.CREDIT


def test_asset_balance_increases_on_debit() -> None:
    """資産口座は借方記入で残高が増える。"""
    tx = _tx()
    bank = Account(
        name="銀行", type=AccountType.ASSET, initial_balance=Decimal("10000")
    )
    entries = [
        Entry(
            transaction_id=tx.id,
            account_id=bank.id,
            side=EntrySide.DEBIT,
            amount=Decimal("5000"),
        ),
        Entry(
            transaction_id=tx.id,
            account_id=uuid4(),
            side=EntrySide.CREDIT,
            amount=Decimal("5000"),
        ),
    ]
    assert account_balance(bank, entries) == Decimal("15000")


def test_liability_balance_increases_on_credit() -> None:
    """負債口座は貸方記入で残高（負っている額）が増える。"""
    tx = _tx()
    card = Account(
        name="カード", type=AccountType.LIABILITY, initial_balance=Decimal("0")
    )
    entries = [
        Entry(
            transaction_id=tx.id,
            account_id=uuid4(),
            side=EntrySide.DEBIT,
            amount=Decimal("3000"),
        ),
        Entry(
            transaction_id=tx.id,
            account_id=card.id,
            side=EntrySide.CREDIT,
            amount=Decimal("3000"),
        ),
    ]
    assert account_balance(card, entries) == Decimal("3000")


def test_unrelated_entries_ignored() -> None:
    tx = _tx()
    bank = Account(name="銀行", type=AccountType.ASSET, initial_balance=Decimal("100"))
    entries = [
        Entry(
            transaction_id=tx.id,
            account_id=uuid4(),
            side=EntrySide.DEBIT,
            amount=Decimal("999"),
        ),
        Entry(
            transaction_id=tx.id,
            account_id=uuid4(),
            side=EntrySide.CREDIT,
            amount=Decimal("999"),
        ),
    ]
    assert account_balance(bank, entries) == Decimal("100")
