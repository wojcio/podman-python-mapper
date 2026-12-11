# Standard Technologiczny i Wytyczne dla Agentów AI: podman-python-mapper

- **Warstwa danych — Hybryda SQLite WAL + DuckDB (OBOWIĄZKOWY PODZIAŁ RÓL):**
  - **SQLite WAL (OLTP):** dla baz operacyjnych (z `PRAGMA journal_mode=WAL`, `PRAGMA foreign_keys=ON`).
  - **DuckDB (*in-process* / OLAP):** `src/duckdb_layer.py` (`DuckDBMapperLayer`, `enrich_sources`) jako uniwersalna warstwa abstrakcji nad heterogenicznymi źródłami (CSV, JSON, Parquet, SQLite `READ_ONLY` przez `ATTACH`) wystawiająca ustandaryzowane widoki `CREATE VIEW`.
- **Testy:** `./.venv/bin/python3 -m unittest discover -s tests -p "test_duckdb*.py" -v` oraz `./.venv/bin/python3 tests/test_mapper.py`.
