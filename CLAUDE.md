# Claude Code Instructions: podman-python-mapper

Przeczytaj `AGENTS.md` oraz `GEMINI.md`.
- **Hybrydowa warstwa danych (SQLite WAL + DuckDB):** używaj `src/duckdb_layer.py` (`ATTACH ... READ_ONLY` + `CREATE VIEW`) dla warstwy abstrakcji źródeł i złączeń multi-source.
- **Testy:** `./.venv/bin/python3 -m unittest discover -s tests -v` oraz `./.venv/bin/python3 tests/test_mapper.py`.
