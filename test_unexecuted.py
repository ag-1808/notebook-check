import unittest
from notebook_check import check
from test_notebook_check import code


class UnexecutedTests(unittest.TestCase):
    def review(self, source, language="python"):
        doc = dict(cells=[code(source)], metadata={"kernelspec": {"language": language}})
        return check(doc, None, warn_unexecuted=True)

    def test_comments_and_whitespace(self):
        self.assertEqual(self.review(["  # note\n", "\n", "\t# more"]), [])

    def test_blank_still_reported(self):
        self.assertEqual(self.review(" \n"), ["cell 1: empty cell"])

    def test_code_after_comment(self):
        self.assertEqual(self.review("# note\nprint('#')"),
                         ["cell 1: unexecuted code cell (no saved count)"])

    def test_magic_still_reported(self):
        self.assertEqual(self.review("%%time\n# note"),
                         ["cell 1: unexecuted code cell (no saved count)"])

    def test_other_kernel_keeps_previous_behavior(self):
        self.assertEqual(self.review("#include <iostream>", "C++"),
                         ["cell 1: unexecuted code cell (no saved count)"])
