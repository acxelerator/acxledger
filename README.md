# acxledger

複式簿記の会計台帳ライブラリ。コアはフレームワーク / DB 非依存で、永続化（SQLAlchemy）や
Web（FastAPI）は必要なときだけ optional dependencies（extras）として追加します。

## インストール

| コマンド | 入るもの | 用途 |
| --- | --- | --- |
| `pip install acxledger` | コア（pydantic のみ） | ドメイン / ユースケース。リポジトリ `Protocol` に自前実装を挿す |
| `pip install "acxledger[sqlalchemy]"` | + SQLAlchemy リポジトリ実装 + `Base.metadata` | SQLite などに永続化する |
| `pip install "acxledger[sqlalchemy,alembic]"` | + Alembic | 自前でマイグレーションを運用する |
| `pip install "acxledger[fastapi]"` | + FastAPI | HTTP ルータを使う（`acxledger.api` は今後追加） |

> マイグレーション（`migrations/`）と `alembic.ini` は配布物（wheel）に含まれません。
> ライブラリは ORM の `Base.metadata` を公開するだけで、マイグレーション履歴の所有・適用は
> 利用側アプリの責務です。利用側の Alembic `env.py` で取り込んでください:
>
> ```python
> from acxledger.infrastructure.db import Base as AcxBase
> target_metadata = [AppBase.metadata, AcxBase.metadata]
> ```

## 開発

[uv](https://docs.astral.sh/uv/) を使います。開発環境は extras 込みで同期されます。

```bash
uv sync                 # 依存をインストール（dev グループが extras を取り込む）
uv run pytest           # テスト + doctest
uv run ruff check .     # lint
uv run mypy src tests   # 型チェック
uv run alembic upgrade head   # マイグレーション適用（dev / スタンドアロン用）
```
