"""acxledger のドメインモデル（pydantic）。

貼り付けられたスキーマを正本とし、**純粋な複式簿記**として設計する:

    Account     口座 / 勘定科目（資産・負債・純資産・収益・費用のすべて）
    Transaction 取引（仕訳のヘッダ）
    Entry       仕訳明細（借方・貸方の1行。signed amount）
    Snapshot    実測残高のスナップショット（残高照合用）

金額はすべて Decimal で扱い、浮動小数点による誤差を避ける。
Entry.amount は常に正の金額で持ち、借方/貸方は Entry.side（EntrySide）で表す。
複式簿記として 1取引内の借方合計 == 貸方合計（is_balanced）になることを期待する。

「食費」「給与」なども独立した Account（type=EXPENSE / REVENUE）として表現し、
費目は仕訳の Entry が指す account で表す（カテゴリの二重管理はしない）。

なお厳密な複式簿記に対し、実装の手軽さを優先した「実用ハイブリッド」の割り切りを
2点持つ（いずれも厳密さより実用を取った意図的な簡略化）:

- Account.initial_balance: 開始残高を仕訳化せずフィールドで保持する。
- Transaction.kind: Entry から導出可能だが集計ヒントとして保持し、整合は強制しない。

Examples
--------
「昼食1000円を現金で払った」を仕訳で表す::

    from datetime import date
    from decimal import Decimal

    cash = Account(name="現金", type=AccountType.ASSET)
    food = Account(name="食費", type=AccountType.EXPENSE)
    tx = Transaction(
        date=date(2026, 6, 27),
        description="昼食",
        kind=TransactionKind.EXPENSE,
        source=TransactionSource.MANUAL,
    )
    entries = [
        Entry(transaction_id=tx.id, account_id=food.id, side=EntrySide.DEBIT, amount=Decimal("1000")),   # 借方: 費用の増加
        Entry(transaction_id=tx.id, account_id=cash.id, side=EntrySide.CREDIT, amount=Decimal("1000")),  # 貸方: 資産の減少
    ]
    assert is_balanced(entries)  # 借方合計 == 貸方合計
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from acxledger.domain.entity.enums import (
    AccountType,
    EntrySide,
    TransactionKind,
    TransactionSource,
)

# --- 型エイリアス --------------------------------------------------------------
# 用途が読み取りやすいよう ID と金額にエイリアスを与える（実体は UUID / Decimal）。
AccountId = UUID
TransactionId = UUID
EntryId = UUID
Amount = Decimal


class LedgerModel(BaseModel):
    """全ドメインモデル共通の基底。"""

    model_config = ConfigDict(
        extra="forbid",  # 未知のフィールドは弾く
        validate_assignment=True,  # 代入時も再検証する
        str_strip_whitespace=True,
        frozen=False,
    )


class Account(LedgerModel):
    """口座 / 勘定科目。資産・負債・純資産・収益・費用のすべてを表す。

    銀行口座や現金（ASSET）だけでなく、食費（EXPENSE）や給与（REVENUE）といった
    費目も Account として持つ。type による分類は AccountType を参照。

    Note
    ----
    純粋な複式簿記では開始残高も元入金（EQUITY）への仕訳として記帳するが、
    本モデルは実用ハイブリッドとして initial_balance をフィールドで持つ。
    口座残高は ``initial_balance + Σ(その口座の Entry.amount)`` で算出する想定。

    Examples
    --------
    >>> cash = Account(name="現金", type=AccountType.ASSET)
    >>> cash.initial_balance
    Decimal('0')
    >>> food = Account(name="食費", type=AccountType.EXPENSE)
    >>> food.type
    <AccountType.EXPENSE: 'expense'>
    >>> card = Account(name="クレジットカード", type=AccountType.LIABILITY)
    """

    id: AccountId = Field(default_factory=uuid4)
    name: str = Field(min_length=1)
    type: AccountType
    # 実用ハイブリッド: 開始残高を仕訳化せずフィールドで保持する（厳密な複式簿記の簡略化）。
    initial_balance: Amount = Decimal("0")


class Transaction(LedgerModel):
    """取引（仕訳ヘッダ）。明細は Entry 側に transaction_id で紐づく。

    費目（食費など）は category ではなく Entry が指す Account で表現するため、
    Transaction 自体は日付・摘要・種別・取得元のみを持つ。

    Note
    ----
    kind は本来 Entry が触れる Account の type から導出できる（貸方が REVENUE なら
    income 等）。実用ハイブリッドとして「表示・集計用のヒント」として保持しており、
    Entry との整合は不変条件として強制しない（食い違いは許容しうる）。

    Examples
    --------
    >>> from datetime import date
    >>> tx = Transaction(
    ...     date=date(2026, 6, 27),
    ...     description="昼食",
    ...     kind=TransactionKind.EXPENSE,
    ...     source=TransactionSource.MANUAL,
    ... )
    >>> tx.kind
    <TransactionKind.EXPENSE: 'expense'>
    """

    id: TransactionId = Field(default_factory=uuid4)
    date: date
    description: str = Field(default="", max_length=1000)
    # 実用ハイブリッド: Entry から導出可能だが集計ヒントとして保持（不変条件にはしない）。
    kind: TransactionKind
    source: TransactionSource


class Entry(LedgerModel):
    """仕訳明細。1行が借方（DEBIT）または貸方（CREDIT）の1記入に対応する。

    amount は常に正の金額（> 0）で持ち、増減の向きは side で表す。
    どの AccountType がどちらの side で増えるかは EntrySide の docstring を参照。

    Examples
    --------
    >>> from datetime import date
    >>> from decimal import Decimal
    >>> tx = Transaction(date=date(2026, 6, 27), kind=TransactionKind.EXPENSE, source=TransactionSource.MANUAL)
    >>> food = Account(name="食費", type=AccountType.EXPENSE)
    >>> debit = Entry(transaction_id=tx.id, account_id=food.id, side=EntrySide.DEBIT, amount=Decimal("1000"))
    >>> debit.side
    <EntrySide.DEBIT: 'debit'>
    >>> debit.signed_amount  # 借方=正 / 貸方=負 に変換
    Decimal('1000')
    >>> Entry(  # 0 や負の金額は不可
    ...     transaction_id=tx.id, account_id=food.id, side=EntrySide.DEBIT, amount=Decimal("0")
    ... )  # doctest: +IGNORE_EXCEPTION_DETAIL
    Traceback (most recent call last):
        ...
    pydantic_core._pydantic_core.ValidationError: ...
    """

    id: EntryId = Field(default_factory=uuid4)
    transaction_id: TransactionId
    account_id: AccountId
    side: EntrySide
    # amount は常に正。借方/貸方の区別は符号ではなく side で持つ（gt=0 で 0・負を弾く）。
    amount: Amount = Field(gt=0)

    @property
    def signed_amount(self) -> Amount:
        """借方=正 / 貸方=負 に変換した符号付き金額。残高計算や貸借一致判定に使う。"""
        return self.amount if self.side is EntrySide.DEBIT else -self.amount


class Snapshot(LedgerModel):
    """実測残高のスナップショット（口座残高の照合に利用）。

    帳簿上の残高（initial_balance + Σ entries）と measured_balance を突き合わせ、
    差異を検出するために使う。

    Examples
    --------
    >>> from datetime import datetime
    >>> from decimal import Decimal
    >>> cash = Account(name="現金", type=AccountType.ASSET)
    >>> snap = Snapshot(
    ...     account_id=cash.id,
    ...     measured_balance=Decimal("50000"),
    ...     measured_at=datetime(2026, 6, 27, 12, 0),
    ...     note="財布の実査",
    ... )
    >>> snap.measured_balance
    Decimal('50000')
    """

    account_id: AccountId
    measured_balance: Amount
    measured_at: datetime
    note: str | None = None


def is_balanced(entries: list[Entry], *, tolerance: Amount = Decimal("0")) -> bool:
    """複式簿記の貸借一致（借方合計 == 貸方合計）を判定する。

    Examples
    --------
    >>> from datetime import date
    >>> from decimal import Decimal
    >>> tx = Transaction(date=date(2026, 6, 27), kind=TransactionKind.EXPENSE, source=TransactionSource.MANUAL)
    >>> a = uuid4()
    >>> b = uuid4()
    >>> entries = [
    ...     Entry(transaction_id=tx.id, account_id=a, side=EntrySide.DEBIT, amount=Decimal("1000")),
    ...     Entry(transaction_id=tx.id, account_id=b, side=EntrySide.CREDIT, amount=Decimal("1000")),
    ... ]
    >>> is_balanced(entries)
    True
    >>> is_balanced(entries[:1])
    False
    """
    # signed_amount（借方=正/貸方=負）の総和が 0 なら借方合計==貸方合計。
    return abs(sum((e.signed_amount for e in entries), Decimal("0"))) <= tolerance
