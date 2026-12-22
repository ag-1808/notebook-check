# Notebook Check

[![Tests](https://github.com/ag-1808/notebook-check/actions/workflows/tests.yml/badge.svg)](https://github.com/ag-1808/notebook-check/actions/workflows/tests.yml) · Python 3.10+ · [MIT license](LICENSE)

Review saved Jupyter notebooks before sharing them. The checker reads JSON and Python syntax without executing cells, importing the modules named by the notebook, or changing the input notebooks.

Both checkers expect **nbformat 4**. For older notebooks, save a separate copy in that format before checking it. Notebook Check does not convert files or validate the full Jupyter schema.

## Try it

**[Open the browser checker](https://ag-1808.github.io/notebook-check/)** and load the example, or drop in a saved notebook up to 10 MiB. The page reads the file locally and checks for blank cells, changes in execution order and oversized outputs. It does not upload notebooks or run their code. For offline use, save [index.html](https://raw.githubusercontent.com/ag-1808/notebook-check/main/index.html) and open it locally.

For folder scans, optional import checks and CI reports, install the [released Python wheel](https://github.com/ag-1808/notebook-check/releases/tag/v0.3.0) in a virtual environment.

~~~sh
python -m pip install https://github.com/ag-1808/notebook-check/releases/download/v0.3.0/ag1808_notebook_check-0.3.0-py3-none-any.whl
python -m notebook_check --version
python -m notebook_check --skip-imports --warn-unexecuted path/to/notebook.ipynb
~~~

Replace `path/to/notebook.ipynb` with your file. The checker returns 1 when it finds something to review.

### From a source checkout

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

## JSON reports for CI

Run a structural check without looking up packages in the CI environment.

~~~sh
python -m notebook_check --skip-imports --warn-unexecuted --json notebooks/ > review.json
~~~

Replace `notebooks/` with your directory. The command writes one JSON document to stdout. Its exit code stays **0** for clean, **1** for findings or **2** for errors. Errors take precedence. Use `--html report.html` in the same command to generate a human-readable report alongside it.

~~~json
{
  "files": [
    {"path": "demo.ipynb", "findings": ["cell 3: empty cell"], "error": null}
  ],
  "summary": {"checked": 1, "findings": 1, "errors": 0}
}
~~~

`checked` counts readable notebooks that were analysed successfully, including those with findings. The report contains paths and diagnostic text. Review both before publishing it.

## A review of five coursework notebooks

I ran this check on my own [Coding Café coursework](https://github.com/ag-1808/coding-cafe/tree/d703801) at commit `d703801`. To reproduce it, run these commands from the Notebook Check repository.

~~~sh
git clone https://github.com/ag-1808/coding-cafe.git ../coding-cafe
git -C ../coding-cafe checkout --detach d703801
python -m notebook_check --skip-imports --warn-unexecuted --json ../coding-cafe
~~~

The run returned exit code 1 with five findings and no read errors.

| Notebook | Saved state | What to review |
| --- | --- | --- |
| Lab 5 | Cell 6 has no count and cell 32 is empty | Check whether output was cleared and remove the blank cell if unnecessary. |
| Lab 6 | Cell 42 goes from count 17 to 3 | Check for a kernel restart or cells run out of order. |
| Lab 7 | Cell 25 has no count | Check whether the code was run before sharing. |
| Lab 8 | Cell 36 is empty | Remove the cell if unnecessary. |
| Lab 9 | No findings | Import lookup was disabled for this run. |

## Development

Run `python -m unittest -v` from this directory. To test the browser checker with Node.js 20 or newer, run `node test_browser.cjs`. The CLI test deliberately checks a missing file. Exit codes are 0 for clean, 1 for findings and 2 for invalid input or read errors. The GitHub Actions workflow runs the suite on Python 3.10, 3.12 and 3.13 on Ubuntu and Python 3.12 on Windows.

See [Contributing](CONTRIBUTING.md) for guidance on reporting a bug or testing a change.

## Install and generate reports

From a local clone with Python 3.10 or newer, run these commands inside a virtual environment.

~~~sh
python -m pip install .
notebook-check --version
notebook-check examples --warn-unused --warn-unexecuted --html report.html
~~~

### Windows PowerShell

If Application Control blocks the generated `notebook-check.exe`, use the Python module with the same interpreter you used to install it. From the repository root, you can create a virtual environment without activating it.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m notebook_check --version
.\.venv\Scripts\python.exe -m notebook_check examples\clean.ipynb
~~~

The last command should print `OK`. Use `-m notebook_check` with any of the same options as `notebook-check`.

### Reading the report

Open report.html locally in a browser. The report includes file paths and diagnostics. Review it before sharing. Reusing an HTML output path replaces that report. The examples intentionally return exit code 1.

- **--warn-unused** flags top-level Python imports whose names are never read anywhere in the notebook. Aliases and later cells count. Dynamic use, shadowing and side effects require manual review. If any Python cell fails to parse, this check skips the entire notebook.
- **--warn-unexecuted** flags nonblank code cells without a saved execution count. Python cells containing only comments and whitespace are ignored. Notebook magics still count as code. Clearing outputs may also clear counts.
- **--color auto** uses terminal colours unless NO_COLOR is set. Choose always or never to override.
- **--skip-imports** skips environment lookup. Pair it with --warn-unused for syntax-only analysis.

The package has no runtime dependencies. The installation command builds from this repository.
