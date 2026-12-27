import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import requests
import database as db
import ai_service
import utils


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "test.sqlite3"
        db.initialize(self.path)
        self.ident = db.add_error(title="Example", description="A description",
            technology="Python", category="Runtime", severity=2, path=self.path)
        self.record = db.get_error(self.ident, self.path)

    def tearDown(self):
        self.temp.cleanup()

    def test_export(self):
        self.assertIn("A description", utils.report(self.record))
        self.assertIn("Error history", utils.export_history([self.record]))

    @patch.dict("os.environ", {}, clear=True)
    def test_missing_configuration(self):
        with self.assertRaises(ai_service.AnalysisError):
            ai_service.analyze(self.record)

    @patch("ai_service.requests.post")
    def test_invalid_response_and_failure(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {"summary": "Incomplete"}
        with self.assertRaises(ai_service.AnalysisError):
            ai_service.analyze(self.record, "https://example.invalid")
        post.side_effect = requests.ConnectionError()
        with self.assertRaises(ai_service.AnalysisError):
            ai_service.analyze(self.record, "https://example.invalid")
        self.assertIsNotNone(db.get_error(self.ident, self.path))

    @patch("ai_service.requests.post")
    def test_retry(self, post):
        post.side_effect = requests.Timeout()
        with self.assertRaises(ai_service.AnalysisError):
            ai_service.analyze(self.record, "https://example.invalid")
        db.save_analysis(self.ident, status="Failed", path=self.path)
        post.side_effect = None
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {
            "summary": "Example", "root_cause": "Unclear", "solution_steps": ["Inspect input"],
            "prevention_tips": ["Test inputs"], "learning": "Check assumptions"}
        result = ai_service.analyze(self.record, "https://example.invalid")
        db.save_analysis(self.ident, result, "Success", self.path)
        self.assertEqual(db.get_error(self.ident, self.path)["ai_analysis_status"], "Success")
