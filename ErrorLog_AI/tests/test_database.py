import tempfile
import unittest
from pathlib import Path
import database as db


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "test.sqlite3"
        db.initialize(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def add(self, **kwargs):
        return db.add_error(title="Example", description="Example description",
                            technology="Python", category="Runtime", severity=3,
                            path=self.path, **kwargs)

    def test_persistence_and_filter(self):
        ident = self.add()
        db.initialize(self.path)
        self.assertEqual(db.get_error(ident, self.path)["title"], "Example")
        self.assertEqual(len(db.list_errors(search="description", severity=3,
                                             path=self.path)), 1)
        self.assertEqual(db.list_errors(status="Resolved", path=self.path), [])

    def test_resolution_and_reopen(self):
        ident = self.add()
        db.update_resolution(ident, status="Resolved", attempted_solution="Tried",
                             final_solution="Fixed", path=self.path)
        self.assertIsNotNone(db.get_error(ident, self.path)["resolved_at"])
        db.update_resolution(ident, status="Open", attempted_solution="Tried",
                             final_solution="", path=self.path)
        self.assertIsNone(db.get_error(ident, self.path)["resolved_at"])

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.add(status="Resolved")
        ident = self.add()
        with self.assertRaises(ValueError):
            db.save_analysis(ident, {}, "Success", self.path)
        db.save_analysis(ident, status="Failed", path=self.path)
        self.assertEqual(db.get_error(ident, self.path)["ai_analysis_status"], "Failed")


if __name__ == "__main__":
    unittest.main()
