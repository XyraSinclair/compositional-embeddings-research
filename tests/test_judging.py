from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from compositional_embeddings_research.judging import extract_rows_for_judgment


class JudgingTest(unittest.TestCase):
    def test_extract_rows_for_judgment(self) -> None:
        payload = {
            "columns": [
                {"name": "uri"},
                {"name": "title"},
                {"name": "source"},
                {"name": "distance"}
            ],
            "rows": [
                ["https://example.com/1", "First", "lesswrong", 0.12],
                ["https://example.com/2", "Second", "eaforum", 0.19]
            ]
        }
        rows = extract_rows_for_judgment(payload, top_k=1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["rank"], 1)
        self.assertEqual(rows[0]["title"], "First")
        self.assertIsNone(rows[0]["labels"]["relevant"])


if __name__ == "__main__":
    unittest.main()
