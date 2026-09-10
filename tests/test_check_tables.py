import tempfile
import unittest
from pathlib import Path
from shutil import copytree

from tools.check_tables import TableCheckError, check_directory, check_directory_report
from tools.compile_schemas import compile_models, write_schemas


ROOT = Path(__file__).parents[1]
EXAMPLE = ROOT / "examples" / "rose-garden"


class CheckTablesTests(unittest.TestCase):
    def test_rose_example_is_valid(self):
        check_directory(EXAMPLE)

    def test_rejects_unresolved_reference(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "rose-garden"
            copytree(EXAMPLE, directory)
            disease = directory / "disease_data.tsv"
            disease.write_text(disease.read_text().replace("AMD-001|AMD-004", "AMD-999"), encoding="utf-8")
            with self.assertRaisesRegex(TableCheckError, "unresolved reference"):
                check_directory(directory)

    def test_rejects_missing_conditional_date(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "rose-garden"
            copytree(EXAMPLE, directory)
            disease = directory / "disease_data.tsv"
            disease.write_text(disease.read_text().replace("2026-06-22\tresolved", "\tresolved"), encoding="utf-8")
            with self.assertRaisesRegex(TableCheckError, "resolved_date is required"):
                check_directory(directory)

    def test_returns_structured_success_report(self):
        report = check_directory_report(EXAMPLE)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["errors"], [])

    def test_returns_structured_error_report(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "rose-garden"
            copytree(EXAMPLE, directory)
            disease = directory / "disease_data.tsv"
            disease.write_text(disease.read_text().replace("AMD-001|AMD-004", "AMD-999"), encoding="utf-8")
            report = check_directory_report(directory)
            self.assertEqual(report["status"], "error")
            self.assertIn("unresolved reference", report["errors"][0]["message"])

    def test_compiles_models_to_json_schema(self):
        schemas = compile_models(EXAMPLE)
        self.assertEqual(set(schemas), {"rose", "amendment", "disease"})
        disease = schemas["disease"]
        self.assertEqual(disease["properties"]["observation_date"]["format"], "date")
        amendment_ids = disease["properties"]["amendment_identifiers"]
        self.assertEqual(amendment_ids["type"], "array")
        self.assertTrue(amendment_ids["uniqueItems"])
        self.assertEqual(amendment_ids["items"]["x-reference"], "amendment.identifier")
        self.assertEqual(disease["properties"]["state"]["enum"], ["suspected", "active", "resolved", "not_observed", "unknown"])
        self.assertEqual(disease["allOf"][0]["if"]["properties"]["state"]["const"], "resolved")
        self.assertEqual(disease["allOf"][0]["then"]["required"], ["resolved_date"])

    def test_writes_schema_files(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "schemas"
            schemas = compile_models(EXAMPLE)
            write_schemas(schemas, output)
            import json

            self.assertEqual(json.loads((output / "rose.schema.json").read_text()), schemas["rose"])


if __name__ == "__main__":
    unittest.main()
