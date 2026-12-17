"""Check Academy conventions on application functions."""
import ast
from pathlib import Path


def violations(path):
    """Report excessive function lengths and missing docstrings."""
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if not ast.get_docstring(node):
            yield f"{path}:{node.lineno}: missing docstring"
        body = node.body[1:] if ast.get_docstring(node) else node.body
        if body and node.end_lineno - body[0].lineno + 1 > 14:
            yield f"{path}:{node.lineno}: function body exceeds 14 lines"


def main():
    """Exit with a readable error if source conventions are violated."""
    paths = (p for p in Path("apps").rglob("*.py") if "migrations" not in p.parts)
    errors = [error for path in paths for error in violations(path)]
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    main()
