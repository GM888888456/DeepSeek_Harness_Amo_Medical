import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _tree(path):
    return ast.parse((ROOT / path).read_text(encoding="utf-8"))


def _node(path, name):
    tree = _tree(path)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == name:
            return node
    raise AssertionError(f"{name} not found in {path}")


def test_health_state_persists_auto_treatment_defer_timestamp():
    cls = _node("catalog.py", "HealthState")
    source = ast.unparse(cls)
    assert "auto_treat_after" in source
    assert '"auto_treat_after"' in source or "'auto_treat_after'" in source


def test_auto_treatment_deferral_is_persisted_and_rechecked():
    treat = _node("main.py", "treat")
    source = ast.unparse(treat)
    assert "if auto:" in source
    assert "retry_at > _now()" in source
    assert "self._health.auto_treat_after = _now() + wait_seconds" in source
    assert "self._save()" in source
    assert "休息后再评估" in source


def test_manual_treatment_is_not_blocked_by_auto_deferral():
    treat = _node("main.py", "treat")
    source = ast.unparse(treat)
    assert "if auto:" in source
    assert "auto_treat_after" in source
    guarded = [
        node for node in ast.walk(treat)
        if isinstance(node, ast.If)
        and isinstance(node.test, ast.Name)
        and node.test.id == "auto"
    ]
    assert any("auto_treat_after" in ast.unparse(node) for node in guarded)


def test_auto_roll_and_progression_respect_master_enable_switch():
    for name in ("_auto_roll", "_progress_roll"):
        source = ast.unparse(_node("main.py", name))
        assert "self._bool('enable', True)" in source
        assert "医疗总开关关闭" in source


def test_worsening_resets_previous_auto_treatment_defer():
    source = ast.unparse(_node("main.py", "worsen"))
    assert "self._health.auto_treat_after = 0.0" in source
