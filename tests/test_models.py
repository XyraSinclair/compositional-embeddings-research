from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from compositional_embeddings_research.models import SuiteSpec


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


if __name__ == "__main__":
    unittest.main()
