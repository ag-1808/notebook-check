# Contributing

Start with a small synthetic notebook that reproduces the problem. Remove private data and saved outputs unrelated to the issue. Include the Python version, command, expected result and observed result.

## First task idea

Add an optional `--warn-unexecuted` flag. Report a nonempty code cell with a null execution count only when the flag is enabled. Ignore Markdown and avoid duplicate warnings for empty cells.

Add tests for both flag settings, update the CLI examples and run `python -m unittest -v`. Keep checks read-only and avoid running notebook code. In a pull request, explain the example that motivated the change.
