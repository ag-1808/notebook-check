# Contributing

Reproduce the problem with a small synthetic notebook. Remove private data and unrelated saved output. Include your Python version, command, expected result and observed result.

Run the full suite from the repository root with `python -m unittest -v`. The invalid-path and missing-file tests deliberately print diagnostics.

A useful next change would be to distinguish comment-only Python cells from executable statements in the optional unexecuted check. Cover comments, blank lines, notebook magics and normal code. Keep the default behaviour unchanged. Explain the example in your pull request and keep all checks read-only.
