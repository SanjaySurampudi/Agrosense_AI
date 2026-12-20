"""Automated test + multi-thread line-coverage runner for AgroSense AI (works offline with stdlib trace or pytest-cov)."""

import ast
from collections import defaultdict
import pathlib
import sys
import threading
import unittest


APP_ROOT = pathlib.Path(__file__).resolve().parent / "app"
MIN_COVERAGE_PCT = 60.0


def _executable_lines(py_file: pathlib.Path) -> set[int]:
    """Return executable statement line numbers in a Python module (excluding docstrings)."""
    src = py_file.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(py_file))
    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt):
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                continue
            lines.add(node.lineno)
    return lines


def run_with_pytest() -> int | None:
    try:
        import pytest  # type: ignore
        import pytest_cov  # noqa: F401
    except ImportError:
        return None
    return pytest.main(["-v", "--cov=app", "--cov-report=term-missing", f"--cov-fail-under={int(MIN_COVERAGE_PCT)}"])


def run_with_stdlib_trace() -> int:
    app_prefix = str(APP_ROOT.resolve())
    executed_by_file: dict[str, set[int]] = defaultdict(set)

    def _trace_fn(frame, event, arg):
        if event == "line":
            fname = frame.f_code.co_filename
            if fname.startswith(app_prefix):
                executed_by_file[str(pathlib.Path(fname).resolve())].add(frame.f_lineno)
        return _trace_fn

    sys.settrace(_trace_fn)
    threading.settrace(_trace_fn)
    try:
        loader = unittest.TestLoader()
        suite = loader.discover(start_dir="tests", pattern="test_*.py")
        runner = unittest.TextTestRunner(verbosity=2)
        test_res = runner.run(suite)
    finally:
        threading.settrace(None)
        sys.settrace(None)

    total_stmts = 0
    total_hit = 0
    print("\n=== Backend Code Coverage Report (app/) ===")
    print(f"{'Module':<46} {'Stmts':>6} {'Hit':>6} {'Cover':>8}")
    print("-" * 70)

    for py_file in sorted(APP_ROOT.rglob("*.py")):
        if "__pycache__" in py_file.parts:
            continue
        exec_lines = _executable_lines(py_file)
        if not exec_lines:
            continue
        hit_lines = executed_by_file.get(str(py_file.resolve()), set()) & exec_lines
        pct = (len(hit_lines) / len(exec_lines)) * 100.0
        total_stmts += len(exec_lines)
        total_hit += len(hit_lines)
        rel = py_file.relative_to(APP_ROOT.parent).as_posix()
        print(f"{rel:<46} {len(exec_lines):>6} {len(hit_lines):>6} {pct:>7.1f}%")

    overall = (total_hit / max(1, total_stmts)) * 100.0
    print("-" * 70)
    print(f"{'TOTAL':<46} {total_stmts:>6} {total_hit:>6} {overall:>7.1f}%")
    print(f"Minimum required coverage: {MIN_COVERAGE_PCT:.0f}%")

    if not test_res.wasSuccessful():
        return 1
    if overall < MIN_COVERAGE_PCT:
        print(f"FAIL: Coverage {overall:.1f}% is below {MIN_COVERAGE_PCT:.0f}% threshold.")
        return 1
    print(f"PASS: All tests passed with {overall:.1f}% coverage (>= {MIN_COVERAGE_PCT:.0f}%).")
    return 0


if __name__ == "__main__":
    code = run_with_pytest()
    if code is None:
        code = run_with_stdlib_trace()
    sys.exit(code)
