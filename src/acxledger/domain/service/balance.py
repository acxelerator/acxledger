"""口座残高の算出。

実用ハイブリッドの方針どおり、口座残高は
``initial_balance + その口座に属する Entry の積み上げ`` で算出する。

残高は **その口座の normal balance 方向で正** となるように返す（資産はプラス＝
保有、負債はプラス＝負っている）。initial_balance も同じ normal 方向で解釈する。
どの AccountType がどちらの side で増えるかは EntrySide の docstring を参照。
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal

from acxledger.domain.entity.enums import EntrySide
from acxledger.domain.entity.models import Account, Amount, Entry


def account_balance(account: Account, entries: Iterable[Entry]) -> Amount:
    """口座残高を normal balance 方向（正が自然）で算出する。

    ``initial_balance + Σ(その口座の Entry を normal 方向に積み上げた額)``。

    Examples
    --------
    >>> from datetime import date
    >>> from decimal import Decimal
    >>> from uuid import uuid4
    >>> from acxledger.domain.entity.models import Transaction
    >>> from acxledger.domain.entity.enums import (
    ...     AccountType, TransactionKind, TransactionSource,
    ... )
    >>> bank = Account(name="銀行", type=AccountType.ASSET, initial_balance=Decimal("10000"))
    >>> tx = Transaction(date=date(2026, 6, 25), kind=TransactionKind.INCOME, source=TransactionSource.MANUAL)
    >>> entries = [
    ...     Entry(transaction_id=tx.id, account_id=bank.id, side=EntrySide.DEBIT, amount=Decimal("5000")),
    ...     Entry(transaction_id=tx.id, account_id=uuid4(), side=EntrySide.CREDIT, amount=Decimal("5000")),
    ... ]
    >>> account_balance(bank, entries)  # 10000 + 5000（入金は資産の借方）
    Decimal('15000')
    """
    # signed_amount は借方=正/貸方=負。normal が貸方の口座は向きを反転して積み上げる。
    factor = 1 if account.type.normal_side() is EntrySide.DEBIT else -1
    moved = sum(
        (e.signed_amount for e in entries if e.account_id == account.id),
        Decimal("0"),
    )
    return account.initial_balance + factor * moved
