"""CLI contracts for reports consumed by CI."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from notebook_check import main


class JsonReportTests(unittest.TestCase):
    def run_json(self, *args):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            status = main(["--json", "--skip-imports", *map(str, args)])
        self.assertEqual(err.getvalue(), "")
        return status, json.loads(out.getvalue())

    def test_clean(self):
        status, report = self.run_json("examples/clean.ipynb")
        self.assertEqual(status, 0)
        self.assertEqual(report["summary"], {"checked": 1, "findings": 0, "errors": 0})
        self.assertEqual(report["files"][0]["findings"], [])
        self.assertIsNone(report["files"][0]["error"])

    def test_findings_without_ansi(self):
        status, report = self.run_json("examples/review.ipynb", "--color", "always")
        self.assertEqual(status, 1)
        self.assertIn("cell 3: empty cell", report["files"][0]["findings"])
        self.assertNotIn("\x1b", str(report["files"][0]["findings"][0]))

    def test_error_takes_precedence(self):
        status, report = self.run_json("examples", "missing.ipynb")
        self.assertEqual(status, 2)
        self.assertEqual(report["summary"], {"checked": 2, "findings": 2, "errors": 1})
        self.assertTrue(any(item["error"] for item in report["files"]))

    def test_empty_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            status, report = self.run_json(folder)
        self.assertEqual(status, 2)
        self.assertEqual(report["files"][0]["error"], "no notebooks found")

    def test_overlapping_paths(self):
        _, report = self.run_json("examples/clean.ipynb", "examples")
        self.assertEqual(report["summary"]["checked"], 2)

    def test_html_and_json(self):
        with tempfile.TemporaryDirectory() as folder:
            html = Path(folder) / "review.html"
            status, report = self.run_json("examples", "--html", html)
            self.assertEqual(status, 1)
            self.assertIn("review.ipynb", html.read_text(encoding="utf-8"))
            self.assertEqual(len(report["files"]), 2)

    def test_unicode_and_invalid_json(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "café.ipynb"
            path.write_text("{", encoding="utf-8")
            status, report = self.run_json(path)
            self.assertEqual(status, 2)
            self.assertEqual(report["files"][0]["path"], str(path))
            self.assertTrue(report["files"][0]["error"])

    def test_checkpoints_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / ".ipynb_checkpoints"
            path.mkdir()
            (path / "draft.ipynb").write_text("invalid", encoding="utf-8")
            (path.parent / "ok.ipynb").write_text('{"cells":[]}', encoding="utf-8")
            status, report = self.run_json(folder)
            self.assertEqual(status, 0)
            self.assertEqual(report["summary"]["checked"], 1)

    def test_no_cell_content_in_report(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "example.ipynb"
            cell = {"cell_type": "code", "source": "raise Exception('private text')"}
            path.write_text(json.dumps({"cells": [cell]}), encoding="utf-8")
            status, report = self.run_json(path, "--warn-unexecuted")
            self.assertEqual(status, 1)
            self.assertNotIn("private text", str(report))

    def test_skip_imports_avoids_discovery(self):
        with patch("notebook_check.installed") as discover:
            self.run_json("examples")
            discover.assert_not_called()
