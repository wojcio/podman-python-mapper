"""Warstwa abstrakcji danych wejściowych DuckDB (in-process / OLAP) dla podman-python-mapper.

Zgodnie ze standardem hybrydowym Devel:
- SQLite WAL pozostaje bazą operacyjną OLTP (jeśli używana jako cel/stan).
- DuckDB (`:memory:`) podpina heterogeniczne źródła (CSV, JSON, Parquet, lokalne bazy SQLite
  w trybie `READ_ONLY` przez `ATTACH`) i wystawia ustandaryzowane widoki (`CREATE VIEW`)
  do złączeń i wzbogacania danych (COMPONENT DB / multi-source enrichment).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import duckdb

_SAFE_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _validate_ident(name: str, label: str = "identyfikator") -> str:
    clean = (name or "").strip()
    if not _SAFE_IDENT_RE.match(clean):
        raise ValueError(f"Nieprawidłowy {label}: {name!r}")
    return clean


def _sql_quote(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


class DuckDBMapperLayer:
    """In-process warstwa DuckDB do rejestrowania źródeł jako widoków (`CREATE VIEW`) i zapytań SQL."""

    def __init__(self, database: str = ":memory:") -> None:
        self._conn = duckdb.connect(database)

    @property
    def conn(self) -> duckdb.DuckDBPyConnection:
        return self._conn

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None  # type: ignore[assignment]

    def __enter__(self) -> "DuckDBMapperLayer":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def attach_sqlite(self, db_path: Path | str, alias: str = "src_sqlite", read_only: bool = True) -> str:
        safe_alias = _validate_ident(alias, "alias bazy")
        opts = "TYPE SQLITE, READ_ONLY" if read_only else "TYPE SQLITE"
        self._conn.execute(f"ATTACH {_sql_quote(str(db_path))} AS {safe_alias} ({opts})")
        return safe_alias

    def create_view(self, view_name: str, select_sql: str) -> str:
        safe_view = _validate_ident(view_name, "nazwa widoku")
        sql = (select_sql or "").strip().rstrip(";")
        self._conn.execute(f"CREATE OR REPLACE VIEW {safe_view} AS {sql}")
        return safe_view

    def register_source_view(
        self,
        view_name: str,
        file_path: Path | str,
        file_format: str = "auto",
    ) -> str:
        safe_view = _validate_ident(view_name, "nazwa widoku")
        p = Path(file_path)
        fmt = (file_format or "auto").strip().lower()
        if fmt == "auto":
            ext = p.suffix.lower()
            if ext in (".parquet", ".pq"):
                fmt = "parquet"
            elif ext in (".json", ".jsonl", ".ndjson"):
                fmt = "json"
            else:
                fmt = "csv"

        quoted = _sql_quote(str(p))
        if fmt == "parquet":
            return self.create_view(safe_view, f"SELECT * FROM read_parquet({quoted})")
        if fmt == "json":
            return self.create_view(safe_view, f"SELECT * FROM read_json_auto({quoted})")
        if fmt == "csv":
            return self.create_view(safe_view, f"SELECT * FROM read_csv_auto({quoted}, header=true)")
        raise ValueError(f"Nieobsługiwany format pliku: {fmt}")

    def query_dicts(self, sql: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        clean_sql = (sql or "").strip().rstrip(";")
        if limit is not None and limit > 0 and "limit " not in clean_sql.lower():
            clean_sql = f"SELECT * FROM ({clean_sql}) AS _q LIMIT {int(limit)}"
        cur = self._conn.execute(clean_sql)
        if not cur.description:
            return []
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]


def enrich_sources(sources: Dict[str, Path | str], join_sql: str) -> List[Dict[str, Any]]:
    """Rejestruje wiele plików źródłowych (CSV/JSON/Parquet) jako widoki DuckDB i wykonuje zapytanie złączające."""
    with DuckDBMapperLayer() as layer:
        for alias, path in sources.items():
            layer.register_source_view(alias, path)
        return layer.query_dicts(join_sql)
