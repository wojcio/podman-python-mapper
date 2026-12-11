"""Testy jednostkowe warstwy DuckDB i parsera DML dla podman-python-mapper."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from src.duckdb_layer import DuckDBMapperLayer, enrich_sources
from src.mapper import CodeGenerator, Parser


class TestPodmanPythonMapperDuckDB(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_dml_parser_and_codegen_still_work(self) -> None:
        dml = """
        MAPPING csv_to_xml_test {
            SOURCE CSV { file: "in.csv" }
            TARGET XML { file: "out.xml" }
            RULES {
                map id -> Record/ID
                map name -> Record/Name TRANSFORM upper()
            }
        }
        """
        mapping = Parser(dml).parse()
        name = mapping["name"] if isinstance(mapping, dict) else mapping.name
        self.assertEqual(name, "csv_to_xml_test")
        code = CodeGenerator(mapping).generate()
        self.assertIn("execute_mapping", code)

    def test_enrich_heterogeneous_csv_and_json_sources(self) -> None:
        main_csv = self.tmp_dir / "main.csv"
        main_csv.write_text("id,name,ref_id\n1,Alice,10\n2,Bob,20\n", encoding="utf-8")

        ref_json = self.tmp_dir / "ref.json"
        ref_json.write_text(
            json.dumps([{"id": 10, "status": "ACTIVE"}, {"id": 20, "status": "PENDING"}]),
            encoding="utf-8",
        )

        rows = enrich_sources(
            {"main": main_csv, "ref": ref_json},
            "SELECT main.id, main.name, ref.status FROM main LEFT JOIN ref ON main.ref_id = ref.id ORDER BY main.id",
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["status"], "ACTIVE")
        self.assertEqual(rows[1]["name"], "Bob")

    def test_attach_sqlite_read_only_enforced(self) -> None:
        db_path = self.tmp_dir / "ref.db"
        con = sqlite3.connect(str(db_path))
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("CREATE TABLE codes (code TEXT, label TEXT)")
        con.execute("INSERT INTO codes VALUES ('PL', 'Polska'), ('DE', 'Niemcy')")
        con.commit()
        con.close()

        with DuckDBMapperLayer() as layer:
            layer.attach_sqlite(db_path, alias="refdb", read_only=True)
            layer.create_view("v_codes", "SELECT code, label FROM refdb.codes ORDER BY code")
            rows = layer.query_dicts("SELECT * FROM v_codes")
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["code"], "DE")
            with self.assertRaises(Exception):
                layer.conn.execute("DELETE FROM refdb.codes")


if __name__ == "__main__":
    unittest.main()
