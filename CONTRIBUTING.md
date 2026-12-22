# Contributing

Reproduce the problem with a small synthetic notebook. Remove private data and unrelated saved output. Include your Python version, command, expected result and observed result.

Run the full suite from the repository root with `python -m unittest -v`. The invalid-path and missing-file tests deliberately print diagnostics.

For CLI changes, test the installed package from outside the checkout. Run both `python -m notebook_check --version` and `notebook-check --version` where local policy permits. Include a regression test and keep notebook checks read-only.
