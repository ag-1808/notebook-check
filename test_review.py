import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from notebook_check import check, main
from notebook_report import render
from test_notebook_check import code


class ReviewTests(unittest.TestCase):
    def test_cross_cell_alias(self):
        cells = [code("import math as m"), code("print(m.pi)")]
        self.assertFalse(check(dict(cells=cells), None, warn_unused=True))

    def test_unused_binding(self):
        cells = [code("from math import sqrt as root, pi"), code("print(pi)")]
        self.assertEqual(check(dict(cells=cells), None, warn_unused=True),
                         ["cell 1: possibly unused import: root"])

    def test_conservative(self):
        cells = [code("from __future__ import annotations\nfrom math import *")]
        self.assertFalse(check(dict(cells=cells), None, warn_unused=True))

    def test_unparsed(self):
        cells = [code("import pandas"), code("%time pass")]
        issues = check(dict(cells=cells), None, warn_unused=True)
        self.assertEqual(len(issues), 1)
        self.assertIn("unchecked", issues[0])

    def test_count(self):
        cells = [code(""), code("pass"), code("pass", 0), dict(cell_type="markdown", source="abc")]
        self.assertEqual(check(dict(cells=cells), None, warn_unexecuted=True),
                         ["cell 1: empty cell", "cell 2: unexecuted code cell (no saved count)"])

    def test_escaping(self):
        html = render([("<script>", [], "a & b"), ("test", ["cell 1: <img>"], "")])
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("a &amp; b", html)
        self.assertNotIn("<img>", html)

    def test_report_and_color(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(io.StringIO()) as out:
            report = Path(directory) / "test.html"
            self.assertEqual(main(["examples", "--skip-imports", "--html", str(report),
                                   "--color", "always"]), 1)
            self.assertIn("\033[33m", out.getvalue())
            self.assertIn("review.ipynb", report.read_text(encoding="utf-8"))

    def test_protect_notebook(self):
        with self.assertRaises(SystemExit):
            main(["examples/clean.ipynb", "--skip-imports", "--html", "examples/clean.ipynb"])
