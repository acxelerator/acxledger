"""残高照合サービス。

帳簿残高（account_balance による算出値）と、実測残高（Snapshot）を突き合わせ、
差異を Reconciliation 値オブジェクトとして返す。差異が出た場合は調整仕訳
（kind=ADJUSTMENT / source=ADJUSTMENT）を起こす導線に繋げる想定。
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal

from acxledger.domain.entity.models import Account, Amount, Entry, Snapshot
from acxledger.domain.entity.reconciliation import Reconciliation
from acxledger.domain.service.balance import account_balance


def reconcile(
    account: Account,
    entries: Iterable[Entry],
    snapshot: Snapshot,
    *,
    tolerance: Amount = Decimal("0"),
) -> Reconciliation:
    """口座の帳簿残高と Snapshot を照合し、差異を返す。

    Examples
    --------
    >>> from datetime import date, datetime
    >>> from decimal import Decimal
    >>> from uuid import uuid4
    >>> from acxledger.domain.entity.enums import (
    ...     AccountType, EntrySide, TransactionKind, TransactionSource,
    ... )
    >>> from acxledger.domain.entity.models import Transaction
    >>> bank = Account(name="銀行", type=AccountType.ASSET, initial_balance=Decimal("10000"))
    >>> tx = Transaction(date=date(2026, 6, 25), kind=TransactionKind.INCOME, source=TransactionSource.MANUAL)
    >>> entries = [
    ...     Entry(transaction_id=tx.id, account_id=bank.id, side=EntrySide.DEBIT, amount=Decimal("5000")),
    ...     Entry(transaction_id=tx.id, account_id=uuid4(), side=EntrySide.CREDIT, amount=Decimal("5000")),
    ... ]
    >>> snap = Snapshot(account_id=bank.id, measured_balance=Decimal("14000"),
    ...                 measured_at=datetime(2026, 6, 25, 12, 0))
    >>> r = reconcile(bank, entries, snap)
    >>> (r.book_balance, r.difference, r.is_matched)  # 帳簿15000 vs 実測14000
    (Decimal('15000'), Decimal('-1000'), False)
    """
    if snapshot.account_id != account.id:
        raise ValueError(
            f"snapshot.account_id ({snapshot.account_id}) does not match "
            f"account.id ({account.id})"
        )
    book = account_balance(account, entries)
    difference = snapshot.measured_balance - book
    return Reconciliation(
        account_id=account.id,
        book_balance=book,
        measured_balance=snapshot.measured_balance,
        difference=difference,
        is_matched=abs(difference) <= tolerance,
    )
