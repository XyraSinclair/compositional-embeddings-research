from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from compositional_embeddings_research.campaigns import load_campaign


class CampaignsTest(unittest.TestCase):
    def test_load_campaign(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = pathlib.Path(tmpdir)
            experiments = root / "experiments"
            campaigns = root / "campaigns"
            experiments.mkdir()
            campaigns.mkdir()
            suite_path = experiments / "demo.json"
            suite_path.write_text("{}", encoding="utf-8")
            campaign_path = campaigns / "benchmark.json"
            campaign_path.write_text(
                """
                {
                  "campaign_id": "foundation",
                  "title": "Foundation benchmark",
                  "description": "Demo campaign",
                  "question": "Does campaign loading work?",
                  "targets": [
                    {
                      "target_id": "demo_suite",
                      "suite": "../experiments/demo.json",
                      "max_cases": 2,
                      "case_offset": 1,
                      "case_pattern": "demo",
                      "notes": "smoke target"
                    }
                  ]
                }
                """.strip(),
                encoding="utf-8",
            )
            campaign = load_campaign(campaign_path)
            self.assertEqual(campaign.campaign_id, "foundation")
            self.assertEqual(len(campaign.targets), 1)
            self.assertEqual(campaign.targets[0].suite_path, suite_path.resolve())
            self.assertEqual(campaign.targets[0].max_cases, 2)
            self.assertEqual(campaign.targets[0].case_offset, 1)
            self.assertEqual(campaign.targets[0].case_pattern, "demo")


if __name__ == "__main__":
    unittest.main()
