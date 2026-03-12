from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from compositional_embeddings_research.models import SuiteSpec, load_suite


class ModelsTest(unittest.TestCase):
    def test_suite_expansion(self) -> None:
        suite = SuiteSpec.from_dict(
            {
                "suite_id": "demo",
                "title": "Demo Suite",
                "description": "Demo",
                "question": "Does expansion work?",
                "variables": {
                    "variant": [
                        {"id": "a", "text": "one"},
                        {"id": "b", "text": "two"}
                    ]
                },
                "templates": [
                    {
                        "case_id_template": "case__{variant.id}",
                        "description_template": "Variant {variant.id}",
                        "handles": [
                            {"alias": "concept", "text_template": "{variant.text}"}
                        ],
                        "sql_template": "SELECT @concept"
                    }
                ]
            }
        )
        cases = suite.expand_cases()
        self.assertEqual(len(cases), 2)
        self.assertEqual(cases[0].handles[0].text, "one")
        self.assertEqual(cases[1].case_id, "case__b")

    def test_load_suite_with_file_backed_variables(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = pathlib.Path(tmpdir)
            catalog_path = root / "catalog.json"
            suite_path = root / "suite.json"
            catalog_path.write_text('[{"id":"x","text":"alpha"}]\n', encoding="utf-8")
            suite_path.write_text(
                """
                {
                  "suite_id": "file_backed",
                  "title": "File-backed variables",
                  "description": "Demo",
                  "question": "Does file-backed loading work?",
                  "variables": {
                    "item": {"from_json": "catalog.json"}
                  },
                  "templates": [
                    {
                      "case_id_template": "case__{item.id}",
                      "description_template": "Item {item.id}",
                      "handles": [
                        {"alias": "concept", "text_template": "{item.text}"}
                      ],
                      "sql_template": "SELECT @concept"
                    }
                  ]
                }
                """.strip(),
                encoding="utf-8",
            )
            suite = load_suite(suite_path)
            cases = suite.expand_cases()
            self.assertEqual(len(cases), 1)
            self.assertEqual(cases[0].handles[0].text, "alpha")

    def test_load_suite_with_sliced_file_backed_variables(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = pathlib.Path(tmpdir)
            catalog_path = root / "catalog.json"
            suite_path = root / "suite.json"
            catalog_path.write_text(
                '[{"id":"x","text":"alpha"},{"id":"y","text":"beta"},{"id":"z","text":"gamma"}]\n',
                encoding="utf-8",
            )
            suite_path.write_text(
                """
                {
                  "suite_id": "file_backed_slice",
                  "title": "File-backed slicing",
                  "description": "Demo",
                  "question": "Does file-backed slicing work?",
                  "variables": {
                    "item": {
                      "from_json": "catalog.json",
                      "ids": ["y", "z"],
                      "offset": 0,
                      "limit": 1
                    }
                  },
                  "templates": [
                    {
                      "case_id_template": "case__{item.id}",
                      "description_template": "Item {item.id}",
                      "handles": [
                        {"alias": "concept", "text_template": "{item.text}"}
                      ],
                      "sql_template": "SELECT @concept"
                    }
                  ]
                }
                """.strip(),
                encoding="utf-8",
            )
            suite = load_suite(suite_path)
            cases = suite.expand_cases()
            self.assertEqual(len(cases), 1)
            self.assertEqual(cases[0].case_id, "case__y")
            self.assertEqual(cases[0].handles[0].text, "beta")


if __name__ == "__main__":
    unittest.main()
