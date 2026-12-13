"""Phase 6 の options.json の検査 (run-intake-option-catalog の IN1・IN2)。

validate-options-json.py は schema・カタログの id 列・id の重複を見て、違反は exit 1、
壊れた入力は exit 2 を返す。
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = PLUGIN_ROOT / "skills" / "run-intake-option-catalog" / "scripts" / "validate-options-json.py"

VALID = {
    "selected_integrations": [{"id": "notion", "name": "Notion", "tier": "required"}],
    "rejected": [{"id": "slack", "reason": "完了の通知は要らない"}],
}


def _run(tmp_path: Path, payload: object | str) -> subprocess.CompletedProcess[str]:
    path = tmp_path / "options.json"
    path.write_text(payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(VALIDATOR), str(path)], capture_output=True, text=True, check=False
    )


def _with(**changes) -> dict:
    data = json.loads(json.dumps(VALID))
    data.update(changes)
    return data


def test_valid_options_pass(tmp_path: Path) -> None:
    proc = _run(tmp_path, VALID)
    assert proc.returncode == 0, proc.stderr


def test_empty_arrays_and_mode_p_fields_pass(tmp_path: Path) -> None:
    payload = {"selected_integrations": [], "rejected": [], "plugin_scale": True, "component_requests": ["hook"]}
    proc = _run(tmp_path, payload)
    assert proc.returncode == 0, proc.stderr


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        (_with(selected_integrations=[{"id": "notion", "name": "Notion", "tier": "must"}]), "selected_integrations.0.tier"),
        (_with(selected_integrations=[{"id": "notion", "tier": "required"}]), "selected_integrations.0"),
        (_with(rejected=[{"id": "slack", "reason": "   "}]), "rejected.0.reason"),
        (_with(rejected=[{"id": "slack"}]), "rejected.0"),
        (_with(selected_integrations=[{"id": "Notion", "name": "Notion", "tier": "required"}]), "selected_integrations.0.id"),
        (_with(plugin_scale="yes"), "plugin_scale"),
        (_with(extra=1), "extra"),
        ({"selected_integrations": []}, "rejected"),
    ],
)
def test_schema_violation_exits_1(tmp_path: Path, payload: dict, field: str) -> None:
    proc = _run(tmp_path, payload)
    assert proc.returncode == 1
    assert "FAIL:" in proc.stderr and field in proc.stderr


@pytest.mark.parametrize(
    ("payload", "needle"),
    [
        (_with(selected_integrations=[{"id": "linear", "name": "Linear", "tier": "optional"}]), "'linear'"),
        (_with(rejected=[{"id": "slack-notify", "reason": "通知不要"}]), "'slack-notify'"),
        (_with(rejected=[{"id": "notion", "reason": "重複"}]), "'notion' が 2 回"),
    ],
)
def test_catalog_violation_exits_1(tmp_path: Path, payload: dict, needle: str) -> None:
    proc = _run(tmp_path, payload)
    assert proc.returncode == 1
    assert needle in proc.stderr


def test_broken_json_exits_2(tmp_path: Path) -> None:
    proc = _run(tmp_path, "{not json")
    assert proc.returncode == 2


def test_catalog_ids_cover_all_13_services() -> None:
    spec = importlib.util.spec_from_file_location("validate_options_json", VALIDATOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ids = mod.catalog_ids()
    assert len(ids) == 13
    assert {"notion", "slack", "google-drive", "whisper"} <= ids
