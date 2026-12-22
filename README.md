# Notebook Check

Review saved Jupyter notebooks before sharing them. The checker reads JSON and Python syntax without executing cells, importing the modules named by the notebook, or modifying files.

## Try it

Use Python 3.10 or newer. No extra packages are required. In this directory run

~~~sh
python notebook_check.py examples/clean.ipynb
python notebook_check.py --max-output-bytes 40 examples/review.ipynb
~~~

The first example should print OK. The second demonstrates four warnings with a deliberately low size limit and a fictional import. Exit code 1 is expected for the second command.

## Check a project

~~~sh
python notebook_check.py ../coding-cafe
python notebook_check.py --skip-imports --max-output-bytes 250000 .
~~~

Pass one or more files or directories. Directory scans include subfolders and skip Jupyter checkpoint folders. Cell numbers start at 1 and include Markdown.

| Finding | How to interpret it |
| --- | --- |
| Empty cell | Remove unused space or add the missing content. |
| Execution count repeats or falls | Review saved order. Counts can reset after a kernel restart. Gaps and unexecuted cells are ignored. |
| Large output | The compact UTF-8 JSON for one cell's outputs exceeds 100,000 bytes by default. Consider trimming long results. |
| Module not found | Check which Python environment the kernel uses. The module name may differ from the distribution name. |

Import checks compare top-level names against the current interpreter. Optional imports and local modules may trigger false alarms. Dynamic imports are missed. Python is assumed if no language is declared. Non-Python kernels skip import checks. Notebook magics or invalid Python can prevent parsing and generate an unchecked warning. Use `--skip-imports` for structural checks alone.

This is a static review. A clean report cannot guarantee reproducibility or safe execution.

## Development

Run `python -m unittest -v` from this directory. The CLI test deliberately checks a missing file. Exit codes are 0 for clean, 1 for findings and 2 for invalid input or read errors. The GitHub Actions workflow runs the suite on Python 3.10, 3.12 and 3.13.

See [Contributing](CONTRIBUTING.md) for a first task.

## Install and generate reports

From a local clone with Python 3.10 or newer, run these commands inside a virtual environment.

~~~sh
python -m pip install .
notebook-check --version
notebook-check examples --warn-unused --warn-unexecuted --html report.html
~~~

Open report.html locally in a browser. The report includes file paths and diagnostics. Review it before sharing. Reusing an HTML output path replaces that report. The examples intentionally return exit code 1.

- **--warn-unused** flags top-level Python imports whose names are never read anywhere in the notebook. Aliases and later cells count. Dynamic use, shadowing and side effects require manual review. If any Python cell fails to parse, this check skips the entire notebook.
- **--warn-unexecuted** flags nonblank code cells without a saved execution count. Clearing outputs may also clear counts.
- **--color auto** uses terminal colours unless NO_COLOR is set. Choose always or never to override.
- **--skip-imports** skips environment lookup. Pair it with --warn-unused for syntax-only analysis.

The package has no runtime dependencies. The installation command builds from this repository.
