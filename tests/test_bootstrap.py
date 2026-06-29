"""コンポジションルート（bootstrap）のテスト。"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from acxledger import Account, AccountType
from acxledger.bootstrap import build_in_memory_service, build_sqlite_service


def test_build_in_memory_service_works_end_to_end() -> None:
    with build_in_memory_service() as svc:
        bank = Account(
            name="銀行", type=AccountType.ASSET, initial_balance=Decimal("5000")
        )
        svc.open_account(bank)
        assert svc.get_account_balance(bank.id) == Decimal("5000")


def test_build_sqlite_service_works_end_to_end(tmp_path: Path) -> None:
    db = tmp_path / "acxledger.db"
    with build_sqlite_service(f"sqlite:///{db}", create_tables=True) as svc:
        bank = Account(
            name="銀行", type=AccountType.ASSET, initial_balance=Decimal("5000")
        )
        svc.open_account(bank)
        assert svc.get_account_balance(bank.id) == Decimal("5000")
    assert db.exists()  # with を抜けても永続化されている


def test_sqlite_service_persists_across_sessions(tmp_path: Path) -> None:
    """Session/Engine を解放した後、別の接続で同じデータを読める。"""
    db = tmp_path / "acxledger.db"
    url = f"sqlite:///{db}"
    with build_sqlite_service(url, create_tables=True) as svc:
        bank = Account(
            name="銀行", type=AccountType.ASSET, initial_balance=Decimal("5000")
        )
        svc.open_account(bank)
        account_id = bank.id

    # 新しい build = 新しい Engine/Session。前回のコミットが見える。
    with build_sqlite_service(url) as svc2:
        assert svc2.get_account_balance(account_id) == Decimal("5000")
