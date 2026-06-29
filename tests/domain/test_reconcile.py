"""残高照合のテスト。"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from acxledger import (
    Account,
    AccountType,
    Entry,
    EntrySide,
    Snapshot,
    Transaction,
    TransactionKind,
    TransactionSource,
    reconcile,
)


def _bank_with_entries() -> tuple[Account, list[Entry]]:
    tx = Transaction(
        date=date(2026, 6, 25),
        kind=TransactionKind.INCOME,
        source=TransactionSource.MANUAL,
    )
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
    return bank, entries


def test_matched_when_measured_equals_book() -> None:
    bank, entries = _bank_with_entries()
    snap = Snapshot(
        account_id=bank.id,
        measured_balance=Decimal("15000"),
        measured_at=datetime(2026, 6, 25, 12, 0),
    )
    r = reconcile(bank, entries, snap)
    assert r.is_matched is True
    assert r.difference == Decimal("0")


def test_difference_detected() -> None:
    bank, entries = _bank_with_entries()
    snap = Snapshot(
        account_id=bank.id,
        measured_balance=Decimal("14000"),
        measured_at=datetime(2026, 6, 25, 12, 0),
    )
    r = reconcile(bank, entries, snap)
    assert r.is_matched is False
    assert r.book_balance == Decimal("15000")
    assert r.difference == Decimal("-1000")


def test_tolerance_allows_small_difference() -> None:
    bank, entries = _bank_with_entries()
    snap = Snapshot(
        account_id=bank.id,
        measured_balance=Decimal("15001"),
        measured_at=datetime(2026, 6, 25, 12, 0),
    )
    r = reconcile(bank, entries, snap, tolerance=Decimal("1"))
    assert r.is_matched is True


def test_snapshot_account_mismatch_rejected() -> None:
    bank, entries = _bank_with_entries()
    snap = Snapshot(
        account_id=uuid4(),
        measured_balance=Decimal("15000"),
        measured_at=datetime(2026, 6, 25, 12, 0),
    )
    with pytest.raises(ValueError, match="does not match"):
        reconcile(bank, entries, snap)
