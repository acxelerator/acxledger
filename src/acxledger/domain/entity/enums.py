"""acxledger で利用する列挙型（区分値）の定義。"""

from __future__ import annotations

from enum import StrEnum


class AccountType(StrEnum):
    """勘定科目の分類（複式簿記の5要素）。

    Account.type に利用する。貸借対照表・損益計算書のどちら側に属するかを表す。
    銀行口座も食費も等しく Account であり、その性質をこの type で区別する。

    Examples
    --------
    ====================  ============  =========================
    例                    AccountType   区分
    ====================  ============  =========================
    現金 / 銀行口座       ASSET         資産（持っているお金）
    クレジットカード      LIABILITY     負債（あとで払うお金）
    元入金 / 繰越残高     EQUITY        純資産（元手）
    給与 / 売上           REVENUE       収益（入ってくる）
    食費 / 家賃 / 光熱費  EXPENSE       費用（出ていく）
    ====================  ============  =========================
    """

    ASSET = "asset"  # 資産: 現金・銀行口座・売掛金など
    LIABILITY = "liability"  # 負債: クレジットカード・借入金など
    EQUITY = "equity"  # 純資産: 元入金・繰越残高など
    REVENUE = "revenue"  # 収益: 給与・売上など
    EXPENSE = "expense"  # 費用: 食費・家賃・光熱費など

    def normal_side(self) -> EntrySide:
        """この勘定科目の normal balance（増加する側）を返すドメインルール。

        資産・費用は借方、負債・純資産・収益は貸方で増える（EntrySide の docstring 参照）。

        Examples
        --------
        >>> AccountType.ASSET.normal_side()
        <EntrySide.DEBIT: 'debit'>
        >>> AccountType.LIABILITY.normal_side()
        <EntrySide.CREDIT: 'credit'>
        """
        debit_normal = (AccountType.ASSET, AccountType.EXPENSE)
        return EntrySide.DEBIT if self in debit_normal else EntrySide.CREDIT


class EntrySide(StrEnum):
    """仕訳明細の記入側。Entry.side に利用する。

    複式簿記の借方・貸方。amount は常に正の金額で持ち、増減の向きは side で表す。

    どちらの side で「増える」かは AccountType ごとに決まっている（複式簿記の規約。
    暗黙知になりやすいのでここで明示する）::

        AccountType   増加する側 (DEBIT/CREDIT)   減少する側
        -----------   ------------------------   ----------
        ASSET         DEBIT （借方）              CREDIT
        EXPENSE       DEBIT （借方）              CREDIT
        LIABILITY     CREDIT（貸方）              DEBIT
        EQUITY        CREDIT（貸方）              DEBIT
        REVENUE       CREDIT（貸方）              DEBIT

    覚え方: 「資産・費用は借方で増える / 負債・純資産・収益は貸方で増える」。
    例) 給与30万を銀行で受領 → 銀行(ASSET)を DEBIT で増やし、給与(REVENUE)を
    CREDIT で増やす。両者とも amount=300000 で借方合計=貸方合計となる。
    """

    DEBIT = "debit"  # 借方（左側）。資産・費用が増える側
    CREDIT = "credit"  # 貸方（右側）。負債・純資産・収益が増える側


class TransactionKind(StrEnum):
    """取引の種類。Transaction.kind に利用する。"""

    EXPENSE = "expense"  # 支出
    INCOME = "income"  # 収入
    TRANSFER = "transfer"  # 振替（口座間移動）
    ADJUSTMENT = "adjustment"  # 調整（残高合わせ等）


class TransactionSource(StrEnum):
    """取引データの取得元。Transaction.source に利用する。"""

    MANUAL = "manual"  # 手入力
    OCR = "ocr"  # レシート等のOCR
    CSV = "csv"  # CSVインポート
    API = "api"  # 外部API連携
    ADJUSTMENT = "adjustment"  # システムによる調整
