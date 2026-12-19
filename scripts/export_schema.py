from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.database import SCHEMA  # noqa: E402


def main() -> int:
    target = ROOT / "sql" / "schema.sql"
    target.parent.mkdir(parents=True, exist_ok=True)
    content = (
        "-- 兔南 TUNAN ETL-Agent SQLite schema\n"
        "-- Runtime source of truth: backend/app/database.py (SCHEMA)\n"
        "-- Run `python scripts/export_schema.py` after changing the schema.\n\n"
        "PRAGMA foreign_keys = ON;\n"
        "PRAGMA journal_mode = WAL;\n"
        + SCHEMA
    )
    target.write_text(content, encoding="utf-8")
    print(f"Schema exported: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
