"""Check saved Jupyter notebooks without running their code."""
import argparse
import ast
import importlib.metadata
import json
import os
import pkgutil
import sys
from pathlib import Path


def installed():
    return set(sys.stdlib_module_names) | {
        mod.name for mod in pkgutil.iter_modules()
    } | set(importlib.metadata.packages_distributions())


def check(doc, available, limit=100_000, *, warn_unused=False, warn_unexecuted=False):
    format_error = "Unsupported notebook format. Save a copy in nbformat 4 and check that copy."
    if isinstance(doc, dict) and doc.get("nbformat", 4) != 4:
        raise ValueError(format_error)
    if not isinstance(doc, dict) or not isinstance(doc.get("cells"), list):
        raise ValueError("expected a notebook with a cells array")
    meta = doc.get("metadata") or {}
    if not isinstance(meta, dict):
        raise ValueError("invalid metadata")
    info = meta.get("language_info") or {}
    kernel = meta.get("kernelspec") or {}
    if not isinstance(info, dict) or not isinstance(kernel, dict):
        raise ValueError("invalid language metadata")
    language = str(info.get("name") or kernel.get("language") or "python").lower()
    previous = None
    findings = []
    bindings = []
    used = set()
    complete = True
    for i, cell in enumerate(doc["cells"], 1):
        if not isinstance(cell, dict) or "cell_type" not in cell:
            raise ValueError(f"invalid cell {i}")
        # Early notebooks stored content under code or text instead of source.
        if "source" not in cell and ("code" in cell or "text" in cell):
            raise ValueError(format_error)
        source = cell.get("source", "")
        if isinstance(source, list) and all(isinstance(s, str) for s in source):
            source = "".join(source)
        if not isinstance(source, str):
            raise ValueError(f"invalid source in cell {i}")
        prefix = f"cell {i}: "
        if not source.strip():
            findings.append(prefix + "empty cell")
        if cell["cell_type"] != "code":
            continue
        count = cell.get("execution_count")
        if (warn_unexecuted and count is None and source.strip()
                and (not language.startswith("python")
                     or any(line.strip() and not line.lstrip().startswith("#")
                            for line in source.splitlines()))):
            findings.append(prefix + "unexecuted code cell (no saved count)")
        if count is not None:
            if type(count) is not int or count < 0:
                raise ValueError(f"invalid execution count in cell {i}")
            if previous is not None and count <= previous:
                findings.append(prefix + f"execution count {count} follows {previous}")
            previous = count
        outputs = cell.get("outputs", [])
        if not isinstance(outputs, list):
            raise ValueError(f"invalid outputs in cell {i}")
        if outputs:
            size = len(json.dumps(outputs, ensure_ascii=False, separators=(",", ":")).encode())
            if size > limit:
                findings.append(prefix + f"outputs use {size} bytes (limit {limit})")
        if (available is None and not warn_unused) or not language.startswith("python"):
            continue
        try:
            tree = ast.parse(source)
        except (SyntaxError, ValueError):
            complete = False
            findings.append(prefix + "imports unchecked (syntax error or notebook magic)")
            continue
        if warn_unused:
            used.update(n.id for n in ast.walk(tree)
                        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load))
            for stmt in tree.body:
                if isinstance(stmt, ast.ImportFrom) and stmt.module == "__future__":
                    continue
                if isinstance(stmt, (ast.Import, ast.ImportFrom)):
                    for alias in stmt.names:
                        name = alias.asname or alias.name.split(".")[0]
                        if name not in {"*", "_"}:
                            bindings.append((i, name))
        if available is None:
            continue
        imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                imports.add(node.module.split(".")[0])
        for name in sorted(imports - available):
            findings.append(prefix + f"module not found in this environment: {name}")
    if complete:
        for index, name in bindings:
            if name not in used:
                findings.append(f"cell {index}: possibly unused import: {name}")
    return sorted(findings, key=lambda line: int(line.split(":")[0].split()[1]))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="notebook-check", description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--max-output-bytes", type=int, default=100_000)
    parser.add_argument("--skip-imports", action="store_true")
    parser.add_argument("--warn-unused", action="store_true", help="flag unused Python imports")
    parser.add_argument("--warn-unexecuted", action="store_true", help="flag code with no saved count")
    parser.add_argument("--html", type=Path, metavar="REPORT.html", help="write a standalone report")
    parser.add_argument("--json", action="store_true", help="write a JSON summary to stdout")
    parser.add_argument("--color", choices=["auto", "always", "never"], default="auto")
    parser.add_argument("--version", action="version", version="%(prog)s 0.3.0")
    args = parser.parse_args(argv)
    if args.max_output_bytes < 0:
        parser.error("output limit must be nonnegative")
    paths = set()
    results = []
    for path in args.paths:
        if path.is_dir():
            matches = [p for p in path.rglob("*.ipynb") if ".ipynb_checkpoints" not in p.parts]
            if not matches:
                results.append((path, [], "no notebooks found"))
            paths.update(matches)
        else:
            paths.add(path)
    available = None if args.skip_imports else installed()
    for path in sorted(paths):
        try:
            doc = json.loads(path.read_text(encoding="utf-8-sig"))
            issues = check(doc, available, args.max_output_bytes,
                           warn_unused=args.warn_unused, warn_unexecuted=args.warn_unexecuted)
            results.append((path, issues, ""))
        except (OSError, ValueError, RecursionError) as exc:
            results.append((path, [], str(exc)))
    status = 0
    for path, issues, error in results:
        level = 2 if error else 1 if issues else 0
        status = max(status, level)
        if args.json:
            continue
        stream = sys.stderr if error else sys.stdout
        color = args.color == "always" or (
            args.color == "auto" and stream.isatty() and "NO_COLOR" not in os.environ)
        for message in issues or [error or "OK"]:
            line = f"{path}: {message}"
            if color:
                line = f"\033[{(32, 33, 31)[level]}m{line}\033[0m"
            print(line, file=stream)
    if args.json:
        files = [
            {"path": str(path), "findings": issues, "error": error or None}
            for path, issues, error in results
        ]
        print(json.dumps({
            "files": files,
            "summary": {
                "checked": sum(not error for _, _, error in results),
                "findings": sum(len(issues) for _, issues, _ in results),
                "errors": sum(bool(error) for _, _, error in results),
            },
        }))
    if args.html:
        from notebook_report import render
        try:
            if args.html.suffix.lower() not in {".html", ".htm"}:
                parser.error("report path must end with .html or .htm")
            if args.html.is_symlink() or any(
                args.html.exists() and path.exists() and args.html.samefile(path)
                for path, _, _ in results
            ):
                parser.error("refusing to overwrite an input or symbolic link")
            args.html.write_text(render(results), encoding="utf-8", errors="replace")
        except OSError as exc:
            print(f"Cannot write report: {exc}", file=sys.stderr)
            return 2
    return status


if __name__ == "__main__":
    sys.exit(main())
