"""コンポジションルート（最外層の結線点）。

具体的なリポジトリ実装（SQLite / in-memory）を生成し、LedgerService に注入する。
この層**だけ**が具体実装を知る。domain / application / infrastructure はここに依存
しない（依存方向: bootstrap → {application, infrastructure} → domain）。

いずれの build 関数も context manager で、`with` を抜けるときに Session / Engine を
解放する::

    with build_service() as svc:
        svc.open_account(...)
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager

from acxledger.application import LedgerService
from acxledger.infrastructure import (
    InMemoryAccountRepository,
    InMemoryJournalRepository,
    InMemorySnapshotRepository,
)
from acxledger.infrastructure.db import (
    DEFAULT_DATABASE_URL,
    SqlAlchemyAccountRepository,
    SqlAlchemyJournalRepository,
    SqlAlchemySnapshotRepository,
    create_all,
    create_db_engine,
    create_session_factory,
)


@contextmanager
def build_in_memory_service() -> Iterator[LedgerService]:
    """in-memory リポジトリで LedgerService を組み立てる（dev / テスト用）。

    解放すべきリソースは無いが、SQLite 版と同じ context manager API に揃える。
    """
    yield LedgerService(
        InMemoryAccountRepository(),
        InMemoryJournalRepository(),
        InMemorySnapshotRepository(),
    )


@contextmanager
def build_sqlite_service(
    url: str | None = None,
    *,
    create_tables: bool = False,
    echo: bool = False,
) -> Iterator[LedgerService]:
    """SQLite バックエンドで LedgerService を組み立てる。

    接続先は引数 url > 環境変数 ACXLEDGER_DATABASE_URL > 既定値 の順で決まる。
    3リポジトリは同一 Session を共有する。create_tables は dev 用の簡易作成で、
    本番のスキーマ管理は Alembic を使う。`with` を抜けると Session を閉じ Engine を
    破棄する。
    """
    resolved_url = url or os.getenv("ACXLEDGER_DATABASE_URL") or DEFAULT_DATABASE_URL
    engine = create_db_engine(resolved_url, echo=echo)
    if create_tables:
        create_all(engine)
    session = create_session_factory(engine)()
    try:
        yield LedgerService(
            SqlAlchemyAccountRepository(session),
            SqlAlchemyJournalRepository(session),
            SqlAlchemySnapshotRepository(session),
        )
    finally:
        session.close()
        engine.dispose()


@contextmanager
def build_service() -> Iterator[LedgerService]:
    """既定のコンポジションルート（SQLite バックエンド）。"""
    with build_sqlite_service() as service:
        yield service
