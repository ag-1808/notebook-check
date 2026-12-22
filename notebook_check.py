"""Check saved Jupyter notebooks without running their code."""
import argparse
import ast
import importlib.metadata
import json
import pkgutil
import sys
from pathlib import Path


def installed():
    return set(sys.stdlib_module_names) | {
        mod.name for mod in pkgutil.iter_modules()
    } | set(importlib.metadata.packages_distributions())


def check(doc, available, limit=100_000):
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
    for i, cell in enumerate(doc["cells"], 1):
        if not isinstance(cell, dict) or "cell_type" not in cell:
            raise ValueError(f"invalid cell {i}")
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
        if available is None or not language.startswith("python"):
            continue
        try:
            tree = ast.parse(source)
        except (SyntaxError, ValueError):
            findings.append(prefix + "imports unchecked (syntax error or notebook magic)")
            continue
        imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                imports.add(node.module.split(".")[0])
        for name in sorted(imports - available):
            findings.append(prefix + f"module not found in this environment: {name}")
    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--max-output-bytes", type=int, default=100_000)
    parser.add_argument("--skip-imports", action="store_true")
    args = parser.parse_args(argv)
    if args.max_output_bytes < 0:
        parser.error("output limit must be nonnegative")
    paths = set()
    status = 0
    for path in args.paths:
        if path.is_dir():
            matches = [p for p in path.rglob("*.ipynb") if ".ipynb_checkpoints" not in p.parts]
            if not matches:
                print(f"{path}: no notebooks found", file=sys.stderr)
                status = 2
            paths.update(matches)
        else:
            paths.add(path)
    available = None if args.skip_imports else installed()
    for path in sorted(paths):
        try:
            doc = json.loads(path.read_text(encoding="utf-8-sig"))
            issues = check(doc, available, args.max_output_bytes)
        except (OSError, ValueError, RecursionError) as exc:
            print(f"{path}: {exc}", file=sys.stderr)
            status = 2
            continue
        for issue in issues:
            print(f"{path}: {issue}")
        if issues:
            status = max(status, 1)
        else:
            print(f"{path}: OK")
    return status


if __name__ == "__main__":
    sys.exit(main())
