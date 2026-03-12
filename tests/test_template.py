from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from compositional_embeddings_research.template import render_template, substitute_handle_aliases


class TemplateTest(unittest.TestCase):
    def test_render_template_with_nested_values(self) -> None:
        context = {"concept": {"id": "definition", "text": "mechanistic interpretability"}, "limit": 10}
        rendered = render_template("case__{concept.id}__{limit}", context)
        self.assertEqual(rendered, "case__definition__10")

    def test_substitute_handle_aliases(self) -> None:
        sql = "SELECT cosine_similarity(@axis, @control), @axis AS axis_handle"
        rendered = substitute_handle_aliases(sql, {"axis": "p_deadbeef_axis", "control": "p_deadbeef_control"})
        self.assertIn("@p_deadbeef_axis", rendered)
        self.assertIn("@p_deadbeef_control", rendered)


if __name__ == "__main__":
    unittest.main()
