"""仕訳の集約（Journal）。

Transaction（ヘッダ）とその Entry 群（明細）を1つにまとめ、生成時に複式簿記の
不変条件を保証する集約ルート。フラットな Transaction / Entry を「正しい1仕訳」と
して扱いたいときに使う。

不変条件:

- 明細は2本以上（単式記帳を禁止）
- すべての Entry.transaction_id が transaction.id と一致
- 借方合計 == 貸方合計（is_balanced）

給与のような複合仕訳（借方4本 + 貸方1本）も、貸借が一致していれば通る。
"""

from __future__ import annotations

from pydantic import Field, model_validator

from acxledger.domain.entity.models import (
    Entry,
    LedgerModel,
    Transaction,
    is_balanced,
)


class Journal(LedgerModel):
    """1取引 = ヘッダ + 明細をまとめた集約。生成時に貸借一致を保証する。

    Examples
    --------
    >>> from datetime import date
    >>> from decimal import Decimal
    >>> from acxledger.domain.entity.enums import (
    ...     EntrySide, TransactionKind, TransactionSource,
    ... )
    >>> from uuid import uuid4
    >>> tx = Transaction(date=date(2026, 6, 25), description="6月給与",
    ...                  kind=TransactionKind.INCOME, source=TransactionSource.MANUAL)
    >>> bank, salary = uuid4(), uuid4()
    >>> journal = Journal(
    ...     transaction=tx,
    ...     entries=[
    ...         Entry(transaction_id=tx.id, account_id=bank, side=EntrySide.DEBIT, amount=Decimal("240000")),
    ...         Entry(transaction_id=tx.id, account_id=salary, side=EntrySide.CREDIT, amount=Decimal("240000")),
    ...     ],
    ... )
    >>> len(journal.entries)
    2
    >>> Journal(  # 貸借不一致は弾く
    ...     transaction=tx,
    ...     entries=[
    ...         Entry(transaction_id=tx.id, account_id=bank, side=EntrySide.DEBIT, amount=Decimal("240000")),
    ...         Entry(transaction_id=tx.id, account_id=salary, side=EntrySide.CREDIT, amount=Decimal("1")),
    ...     ],
    ... )  # doctest: +IGNORE_EXCEPTION_DETAIL
    Traceback (most recent call last):
        ...
    pydantic_core._pydantic_core.ValidationError: ...
    """

    transaction: Transaction
    entries: list[Entry] = Field(min_length=2)  # 単式記帳を禁止

    @model_validator(mode="after")
    def _validate_double_entry(self) -> Journal:
        tx_id = self.transaction.id
        mismatched = [e.id for e in self.entries if e.transaction_id != tx_id]
        if mismatched:
            raise ValueError(
                f"all entries must reference transaction {tx_id}; "
                f"mismatched entry ids: {mismatched}"
            )
        if not is_balanced(self.entries):
            raise ValueError("journal is not balanced (debit total != credit total)")
        return self
