import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from repo_medic import Explainer, Ranker, Scanner  # noqa: E402
import json


class TestRepoMedic(unittest.TestCase):
    def setUp(self):
        sample = Path(__file__).parent.parent / "data" / "sample_issues.json"
        self.issues = Scanner(sample).scan()

    def test_scanner_reads_sample(self):
        self.assertEqual(len(self.issues), 6)

    def test_scanner_parses_saved_api_response(self):
        fixture = Path(__file__).parent / "fixtures" / "sonar_issues_response.json"
        response = json.loads(fixture.read_text(encoding="utf-8"))
        issues = Scanner.parse_response(response)
        self.assertEqual(issues[0]["rule"], "python:S3649")
        self.assertEqual(issues[0]["component"], "Redrex07_repo-medic:app.py")
        self.assertEqual(issues[0]["line"], 42)

    def test_blocker_ranks_first(self):
        ranked = Ranker().rank(self.issues)
        self.assertEqual(ranked[0]["severity"], "BLOCKER")

    def test_explainer_gives_fix(self):
        why, fix = Explainer().explain(self.issues[0])
        self.assertIn("parameterised", fix)


if __name__ == "__main__":
    unittest.main()
