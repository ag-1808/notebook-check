import unittest
from notebook_check import check, main


def code(source="pass", count=None, outputs=None):
    return dict(cell_type="code", source=source, execution_count=count, outputs=outputs or [])


class NotebookTests(unittest.TestCase):
    def test_source_lines(self):
        self.assertEqual(check(dict(cells=[code(["import os\n", "pass"])]), {"os"}), [])

    def test_empty(self):
        self.assertEqual(check(dict(cells=[dict(cell_type="markdown", source=[" "])]), set()),
                         ["cell 1: empty cell"])

    def test_order(self):
        cells = [code(count=i) for i in (2, None, 1, 1, 4)]
        self.assertEqual(len(check(dict(cells=cells), set())), 2)

    def test_imports(self):
        source = "import a.b, c as d\nfrom a import e\nfrom . import f"
        self.assertEqual(check(dict(cells=[code(source)]), {"c"}),
                         ["cell 1: module not found in this environment: a"])

    def test_size(self):
        doc = dict(cells=[code(outputs=[{"text": "x"}])])
        self.assertFalse(check(doc, None, 14))
        self.assertTrue(check(doc, None, 13))

    def test_magic(self):
        self.assertIn("unchecked", check(dict(cells=[code("%time x")]), set())[0])

    def test_other_kernel(self):
        doc = dict(metadata={"language_info": {"name": "R"}}, cells=[code("x <- 1")])
        self.assertFalse(check(doc, set()))

    def test_no_execution(self):
        self.assertFalse(check(dict(cells=[code("raise RuntimeError()")]), set()))

    def test_bad_document(self):
        for doc in ([], {}, {"cells": [None]}, {"cells": [code(42)]}):
            with self.assertRaises(ValueError):
                check(doc, set())

    def test_unsupported_formats(self):
        for version in (1, 2, 3, 5):
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, "nbformat 4"):
                check({"nbformat": version, "worksheets": []}, None)

    def test_legacy_content_is_not_blank(self):
        for cell in ({"cell_type": "code", "code": "x = 1"},
                     {"cell_type": "text", "text": "Introduction"}):
            with self.assertRaisesRegex(ValueError, "nbformat 4"):
                check({"cells": [cell]}, None)

    def test_cli(self):
        self.assertEqual(main(["--skip-imports", "examples/clean.ipynb"]), 0)
        self.assertEqual(main(["--skip-imports", "examples/review.ipynb"]), 1)
        self.assertEqual(main(["--skip-imports", "missing.ipynb"]), 2)
