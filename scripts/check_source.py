"""Check syntax, documentation and Academy physical source limits."""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRS = ("core", "apps", "tests", "scripts")
MAX_FILE_LINES = 400
MAX_METHOD_LINES = 14
MAX_LINE_LENGTH = 79
LEGACY_MIGRATIONS = {
    Path("apps/auth_app/migrations/0001_initial.py"),
    Path("apps/quiz_app/migrations/0001_initial.py"),
}


def python_files():
    """Yield project Python files without the virtual environment."""
    yield ROOT / "manage.py"
    for directory in SOURCE_DIRS:
        yield from sorted((ROOT / directory).rglob("*.py"))


def check_functions(path, tree):
    """Check complete function lengths and prohibit debug prints."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            length = node.end_lineno - node.lineno + 1
            if length > MAX_METHOD_LINES:
                yield f"{path}:{node.lineno}: {node.name} has {length} lines"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == "print":
                yield f"{path}:{node.lineno}: print() is not allowed"


def check_lines(path, lines):
    """Check file size and line lengths, preserving initial migrations."""
    if len(lines) > MAX_FILE_LINES:
        yield f"{path}: {len(lines)} lines exceeds {MAX_FILE_LINES}"
    if path in LEGACY_MIGRATIONS:
        return
    for number, line in enumerate(lines, start=1):
        if len(line) > MAX_LINE_LENGTH:
            yield f"{path}:{number}: line exceeds {MAX_LINE_LENGTH} characters"


def check_docstrings(path, tree):
    """Require documentation on modules, classes and functions."""
    if not ast.get_docstring(tree):
        yield f"{path}: missing module docstring"
    for node in ast.walk(tree):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef,
                             ast.AsyncFunctionDef)):
            if not ast.get_docstring(node):
                yield f"{path}:{node.lineno}: {node.name} lacks a docstring"


def check_file(path):
    """Parse each file and report syntax and source-limit violations."""
    relative = path.relative_to(ROOT)
    source = path.read_text(encoding="utf-8")
    yield from check_lines(relative, source.splitlines())
    try:
        tree = ast.parse(source, filename=str(relative))
    except SyntaxError as exc:
        yield f"{relative}:{exc.lineno}: {exc.msg}"
        return
    yield from check_functions(relative, tree)
    yield from check_docstrings(relative, tree)


def main():
    """Return a nonzero exit code when any source check fails."""
    files = list(python_files())
    issues = [issue for path in files for issue in check_file(path)]
    if issues:
        sys.stderr.write("\n".join(issues) + "\n")
        return 1
    sys.stdout.write(f"Source checks passed for {len(files)} Python files.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
