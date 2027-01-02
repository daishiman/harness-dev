"""render-intake-final.py の入力検査。

- schema で必須の項目だけの context でも render が通る (template が optional 項目を guard している)
- template が context に無い項目を読んだら exit 1 で、書きかけの intake-final.md を残さない
- notion_target は intake.json から補わない。context に無ければ schema の required で落ちる
"""

from __future__ import annotations

import copy
import importlib.util
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from conftest import PLUGIN_ROOT, SCRIPTS, SMOKE_CONTEXT, run_script

RENDER = SCRIPTS / "render-intake-final.py"
SCHEMA = json.loads((PLUGIN_ROOT / "references" / "intake-final-schema.json").read_text(encoding="utf-8"))


def _smoke() -> dict[str, Any]:
    return json.loads(SMOKE_CONTEXT.read_text(encoding="utf-8"))


def _required_only(node: Any, schema: dict[str, Any]) -> Any:
    """schema で required に載っていない property を再帰的に落とした写しを返す。"""
    if isinstance(node, dict) and "properties" in schema:
        required = set(schema.get("required", []))
        props = schema["properties"]
        return {
            k: _required_only(v, props[k]) if k in props else v
            for k, v in node.items()
            if k not in props or k in required
        }
    if isinstance(node, list) and isinstance(schema.get("items"), dict):
        return [_required_only(item, schema["items"]) for item in node]
    return node


def _place(tmp_path: Path, context: dict[str, Any], intake: dict[str, Any] | None = None) -> Path:
    out = tmp_path / "out"
    out.mkdir()
    (out / "context.json").write_text(json.dumps(context, ensure_ascii=False), encoding="utf-8")
    if intake is not None:
        (out / "intake.json").write_text(json.dumps(intake, ensure_ascii=False), encoding="utf-8")
    return out


def test_required_only_context_renders(tmp_path: Path) -> None:
    minimal = _required_only(_smoke(), SCHEMA)
    assert "time_freed_intent" not in minimal["assumption"]
    assert "pattern_label" not in minimal["meta"]
    out = _place(tmp_path, minimal)

    result = run_script(RENDER, out)

    assert result.returncode == 0, result.stderr
    assert "## 1." in (out / "intake-final.md").read_text(encoding="utf-8")


def test_missing_notion_target_is_not_filled_from_intake_json(tmp_path: Path) -> None:
    context = _smoke()
    target = context.pop("notion_target")
    out = _place(tmp_path, context, intake={"notion_target": target})

    result = run_script(RENDER, out)

    assert result.returncode == 1
    assert "notion_target" in result.stderr
    assert not (out / "intake-final.md").exists()


def test_notion_target_mismatch_fails(tmp_path: Path) -> None:
    context = _smoke()
    other = copy.deepcopy(context["notion_target"])
    other["database_id"] = "0" * 32
    out = _place(tmp_path, context, intake={"notion_target": other})

    result = run_script(RENDER, out)

    assert result.returncode == 1
    assert "notion_target" in result.stderr
    assert not (out / "intake-final.md").exists()


def test_unguarded_template_read_is_an_input_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spec = importlib.util.spec_from_file_location("render_intake_final", RENDER)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.syspath_prepend(str(SCRIPTS))
    spec.loader.exec_module(module)

    refs = tmp_path / "refs"
    refs.mkdir()
    shutil.copyfile(PLUGIN_ROOT / "references" / module.SCHEMA_NAME, refs / module.SCHEMA_NAME)
    (refs / module.TEMPLATE_NAME).write_text("{{ meta.no_such_field }}\n", encoding="utf-8")
    monkeypatch.setattr(module, "REFERENCES", refs)
    out = _place(tmp_path, _smoke())

    assert module.main([str(out)]) == 1
    assert not (out / "intake-final.md").exists()
