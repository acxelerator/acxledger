"""残高照合結果の値オブジェクト（Reconciliation）。

帳簿残高と実測残高（Snapshot）の照合結果を表す不変の値オブジェクト。
照合ロジック本体は service.reconcile を参照。
"""

from __future__ import annotations

from acxledger.domain.entity.models import AccountId, Amount, LedgerModel


class Reconciliation(LedgerModel):
    """1口座の帳簿残高と実測残高の照合結果。"""

    account_id: AccountId
    book_balance: Amount  # 帳簿（account_balance の算出値）
    measured_balance: Amount  # Snapshot の実測値
    difference: Amount  # measured_balance - book_balance
    is_matched: bool  # |difference| <= tolerance
