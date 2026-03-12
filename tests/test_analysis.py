from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from compositional_embeddings_research.analysis import compare_runs
from compositional_embeddings_research.storage import ResearchStore


class AnalysisTest(unittest.TestCase):
    def test_compare_runs(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = pathlib.Path(tmpdir)
            store = ResearchStore(root / "state.sqlite")

            result_a = root / "a.json"
            result_b = root / "b.json"
            result_a.write_text(
                json.dumps(
                    {
                        "columns": [{"name": "uri"}, {"name": "title"}],
                        "rows": [
                            ["https://example.com/1", "One"],
                            ["https://example.com/2", "Two"],
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result_b.write_text(
                json.dumps(
                    {
                        "columns": [{"name": "uri"}, {"name": "title"}],
                        "rows": [
                            ["https://example.com/2", "Two"],
                            ["https://example.com/3", "Three"],
                        ],
                    }
                ),
                encoding="utf-8",
            )

            store.start_suite_run(
                run_id="run_a",
                suite_id="suite",
                title="Suite",
                spec_path="suite.json",
                started_at="2026-03-12T00:00:00+00:00",
                status="ok",
                api_base="https://api.exopriors.com",
                api_key_source="test",
                case_count=1,
            )
            store.start_suite_run(
                run_id="run_b",
                suite_id="suite",
                title="Suite",
                spec_path="suite.json",
                started_at="2026-03-12T00:01:00+00:00",
                status="ok",
                api_base="https://api.exopriors.com",
                api_key_source="test",
                case_count=1,
            )
            store.record_case_run(
                run_id="run_a",
                case_id="case_1",
                description="First case",
                status="ok",
                started_at="2026-03-12T00:00:00+00:00",
                completed_at="2026-03-12T00:00:10+00:00",
                row_count=2,
                sql_path="a.sql",
                result_path=str(result_a),
                handles_path="a-handles.json",
                error_text=None,
            )
            store.record_case_run(
                run_id="run_b",
                case_id="case_1",
                description="First case",
                status="ok",
                started_at="2026-03-12T00:01:00+00:00",
                completed_at="2026-03-12T00:01:10+00:00",
                row_count=2,
                sql_path="b.sql",
                result_path=str(result_b),
                handles_path="b-handles.json",
                error_text=None,
            )

            comparisons = compare_runs(store, "run_a", "run_b", top_k=2)
            self.assertEqual(len(comparisons), 1)
            self.assertEqual(comparisons[0]["case_id"], "case_1")
            self.assertEqual(comparisons[0]["overlap_count"], 1)
            self.assertEqual(comparisons[0]["shared_uris"], ["https://example.com/2"])
            self.assertEqual(comparisons[0]["only_a_uris"], ["https://example.com/1"])
            self.assertEqual(comparisons[0]["only_b_uris"], ["https://example.com/3"])


if __name__ == "__main__":
    unittest.main()
