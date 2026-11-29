import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _method(name):
    tree = ast.parse((ROOT / "main.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    raise AssertionError(f"{name} not found")


def test_auto_loop_runs_automatic_treatment_for_active_illness():
    node = _method("_auto_loop")
    calls = [
        child for child in ast.walk(node)
        if isinstance(child, ast.Call)
        and isinstance(child.func, ast.Attribute)
        and child.func.attr == "treat"
    ]
    assert calls
    assert any(
        keyword.arg == "auto"
        and isinstance(keyword.value, ast.Constant)
        and keyword.value.value is True
        for call in calls for keyword in call.keywords
    )
    source = ast.unparse(node)
    assert "if info.get('sick') and self._bool('auto_treat', True):" in source


def test_sickness_event_is_emitted_before_auto_treatment():
    node = _method("_auto_loop")
    source = ast.unparse(node)
    assert source.index("self._emit_health_event()") < source.index("await asyncio.wait_for(self.treat(auto=True)")
