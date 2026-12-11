# Antigravity Project Instructions: podman-python-mapper

## 📌 Cel i Przegląd Projektu
DML Mapper — język i kompilator mapowań danych między formatami (XML, EDI, DB, CSV, JSON, Parquet) generujący wykonywalny kod Pythona.

## 🏗️ Architektura i Decyzje
- `src/mapper.py` / `src/parser.py` / `src/simple_mapper.py` — parser i generator kodu DML.
- **Hybrydowa warstwa danych (SQLite WAL + DuckDB):** `src/duckdb_layer.py` (`DuckDBMapperLayer`, `enrich_sources`) podpina heterogeniczne źródła (CSV, JSON, Parquet, SQLite w trybie `READ_ONLY` przez `ATTACH`) i wystawia ustandaryzowane widoki (`CREATE VIEW`) do złączeń i wzbogacania danych.

## 🔄 Ostatnie Zmiany i Stan Projektu
- **2026-12-11:**
  - Dodano warstwę abstrakcji DuckDB `src/duckdb_layer.py`, `requirements.txt` (`duckdb>=1.1.0`), `.venv`, wytyczne `AGENTS.md`/`GEMINI.md`/`CLAUDE.md` oraz testy jednostkowe `tests/test_duckdb_layer.py`.
