# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`acxledger` is a **double-entry bookkeeping** ledger library (複式簿記の会計台帳). It is
packaged as an embeddable library: the core is framework/DB-agnostic, and persistence
(SQLAlchemy) and web (FastAPI) are opt-in extras.

## Commands

Uses [uv](https://docs.astral.sh/uv/) (Python 3.13). The dev group self-references the
extras (`acxledger[sqlalchemy,alembic,fastapi]`), so a plain sync gives a full dev env.

```bash
uv sync                                  # install deps (incl. extras for dev)
uv run pytest                            # all tests + doctests
uv run pytest tests/domain/test_journal.py::test_unbalanced_journal_rejected  # single test
uv run ruff check src tests              # lint
uv run mypy src tests                    # type-check
uv run alembic upgrade head              # apply migrations (dev / standalone only)
uv build                                 # build sdist + wheel
```

The quality gate is **ruff + mypy + pytest, all clean**. `pytest` runs with
`--doctest-modules` (see `pyproject.toml`), so **docstring `>>>` examples are executed as
tests** — keep them correct and deterministic.

## Architecture

Clean/hexagonal layering. Dependencies point **inward only**:

```
bootstrap → {application, infrastructure} → domain
```

- **`domain/`** — pure, no external deps (only pydantic). Split into:
  - `entity/` — entities/value objects/aggregates + intrinsic rules: `models.py`
    (`Account`, `Transaction`, `Entry`, `Snapshot`, `LedgerModel`, `is_balanced`),
    `enums.py` (incl. `AccountType.normal_side()`), `journal.py` (`Journal` aggregate),
    `reconciliation.py` (`Reconciliation` value object).
  - `service/` — domain services that span objects: `balance.py` (`account_balance`),
    `reconcile.py` (`reconcile`).
- **`application/`** — `repository.py` defines repository **Protocols** (the ports);
  `usecase.py` is `LedgerService`; `errors.py` holds `LedgerError` subclasses. Depends
  only on domain.
- **`infrastructure/`** — concrete adapters. `memory.py` (in-memory repos, no sqlalchemy)
  and `db/` (SQLAlchemy ORM + repos, behind the `sqlalchemy` extra).
- **`bootstrap.py`** — the composition root; the **only** place that wires concrete repos
  into `LedgerService`. `build_*` are context managers that close the Session / dispose the
  Engine on exit.

### Domain model invariants (the important, non-obvious rules)

- **Signed convention lives in `EntrySide`, not the amount.** `Entry.amount` is always
  positive (`> 0`); debit/credit is `Entry.side`. `Entry.signed_amount` returns debit=+ /
  credit=−. `is_balanced` checks debit total == credit total.
- **Normal balance:** `AccountType.normal_side()` — ASSET/EXPENSE increase on DEBIT;
  LIABILITY/EQUITY/REVENUE on CREDIT. `account_balance` returns the balance in the
  account's normal direction (positive = natural).
- **`Journal` aggregate** enforces on construction: ≥2 entries, all `transaction_id` match,
  and `is_balanced`. Compound entries (e.g. salary: 4 debits + 1 credit) are valid.
- **Pure double-entry choice:** expense/income categories (食費, 給与) are themselves
  `Account`s (type EXPENSE/REVENUE) — there is no separate Category. Two **intentional
  hybrids** (documented in the code, not bugs): `Transaction.kind` is derivable from entries
  but kept as a display hint (not enforced); `Account.initial_balance` is a field rather
  than an opening journal entry.

### Persistence notes

- Domain pydantic models and SQLAlchemy ORM models are **separate**; convert via
  `infrastructure/db/mappers.py`. Never make domain entities ORM tables.
- Money uses the `DecimalText` column type (stores `Decimal` as TEXT) to avoid SQLite
  float precision loss.
- SQLAlchemy repos share one `Session` and **commit inside write methods** (current
  use is 1-write-per-use-case; introduce a Unit of Work if multi-write operations appear).

## Packaging rules (do not break)

- **Core must stay importable without extras.** `import acxledger`,
  `acxledger.application`, and `acxledger.infrastructure` (in-memory) must not pull in
  sqlalchemy/fastapi. Only `acxledger.infrastructure.db` and `acxledger.bootstrap` require
  the `sqlalchemy` extra.
- **`migrations/` and `alembic.ini` live at the repo root and are excluded from the wheel.**
  The library publishes only `Base.metadata` (via `acxledger.infrastructure.db`); the
  consuming app owns its Alembic history. Do not move migrations back under `src/`.
- Migrations are linted/collected out: `migrations` is in ruff `extend-exclude` and lives
  outside the pytest `testpaths`.
