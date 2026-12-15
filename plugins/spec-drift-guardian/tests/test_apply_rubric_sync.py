"""候補の検証と、適用失敗時の復元を一時ディレクトリで検証する。"""
import difflib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from test_check_triage_complete import C10, ISSUE, base_audit, base_proposal, base_report, base_verdict


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/apply-rubric-sync.py"
SOURCE = '{\n  "rubric_version": "1.0.0",\n  "rules": [],\n  "first": "old",\n  "middle": 0,\n  "second": "old"\n}\n'


def write_artifacts(root, edits):
    artifact_dir = root / ".spec-drift" / str(ISSUE)
    artifact_dir.mkdir(parents=True)
    report, verdict = base_report(), base_verdict()
    impacts, items = [], []
    for name, axis, before, after in edits:
        relative = f"plugins/harness-creator/{name}/rubric.json"
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(SOURCE, encoding="utf-8")
        impacts.append({
            **report["impacts"][0], "artifact_path": relative, "axis": axis,
        })
        items.append({
            "target_path": relative, "axis": axis, "before": "old", "after": "new",
            "proposed_diff": "".join(difflib.unified_diff(
                before.splitlines(keepends=True), after.splitlines(keepends=True),
                f"a/{relative}", f"b/{relative}", n=1,
            )),
            "pre_image_sha256": C10.sha256_file(path), "post_image_sha256": None,
            "validator_results": [],
        })
    report["impacts"] = impacts
    verdict["rederived_impacts"] = impacts
    verdict["verdict_sha256"] = C10.triage_verdict_digest(verdict)
    proposal = base_proposal(status="proposed", proposals=items)
    for name, data in (
        ("triage-report", report), ("triage-verdict", verdict),
        ("sync-proposal", proposal), ("sync-audit-verdict", base_audit(proposal=proposal)),
    ):
        (artifact_dir / (name + ".json")).write_text(json.dumps(data), encoding="utf-8")
    return artifact_dir, items


def run_apply(root):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--issue", str(ISSUE), "--target-root", str(root)],
        capture_output=True, text=True, check=False,
    )


def load_apply_module():
    spec = importlib.util.spec_from_file_location("apply_rubric_sync", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_applies_multiple_axes_on_one_candidate_then_writes_receipt(tmp_path):
    first = SOURCE.replace('"first": "old"', '"first": "new"')
    second = SOURCE.replace('"second": "old"', '"second": "new"')
    artifact_dir, items = write_artifacts(tmp_path, [
        ("one", "enum", SOURCE, first), ("one", "name", SOURCE, second),
    ])

    result = run_apply(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    target = tmp_path / items[0]["target_path"]
    assert target.read_text(encoding="utf-8") == first.replace('"second": "old"', '"second": "new"')
    receipt = json.loads((artifact_dir / "sync-proposal.json").read_text(encoding="utf-8"))
    assert receipt["status"] == "applied_verified"
    assert all(row["post_image_sha256"] == C10.sha256_file(target) for row in receipt["proposals"])
    assert all(row["validator_results"][0]["passed"] for row in receipt["proposals"])


def test_rejects_invalid_second_candidate_before_writing_any_target(tmp_path):
    updated = SOURCE.replace('"first": "old"', '"first": "new"')
    invalid = SOURCE.replace('"rules": []', '"rules": false')
    artifact_dir, items = write_artifacts(tmp_path, [
        ("one", "enum", SOURCE, updated), ("two", "type", SOURCE, invalid),
    ])
    proposal = artifact_dir / "sync-proposal.json"
    before = proposal.read_bytes()

    result = run_apply(tmp_path)
    assert result.returncode == 1
    assert "rules が必要" in result.stdout
    for item in items:
        assert (tmp_path / item["target_path"]).read_text(encoding="utf-8") == SOURCE
    assert proposal.read_bytes() == before


def test_restores_first_target_if_second_replace_fails(tmp_path, monkeypatch):
    updated = SOURCE.replace('"first": "old"', '"first": "new"')
    artifact_dir, items = write_artifacts(tmp_path, [
        ("one", "enum", SOURCE, updated), ("two", "type", SOURCE, updated),
    ])
    proposal = artifact_dir / "sync-proposal.json"
    before = proposal.read_bytes()
    module = load_apply_module()
    real_replace = module.replace_bytes

    def replace(path, payload, mode):
        if path == tmp_path / items[1]["target_path"]:
            raise OSError("test write failure")
        real_replace(path, payload, mode)

    monkeypatch.setattr(module, "replace_bytes", replace)
    with pytest.raises(OSError, match="test write failure"):
        module.apply(tmp_path, artifact_dir, ISSUE)
    for item in items:
        assert (tmp_path / item["target_path"]).read_text(encoding="utf-8") == SOURCE
    assert proposal.read_bytes() == before


def test_rejects_changed_audit_before_writing_targets(tmp_path, monkeypatch):
    updated = SOURCE.replace('"first": "old"', '"first": "new"')
    artifact_dir, items = write_artifacts(tmp_path, [("one", "enum", SOURCE, updated)])
    module = load_apply_module()
    real_prepare = module.prepare_candidates

    def prepare(root, stage, proposal):
        result = real_prepare(root, stage, proposal)
        audit = artifact_dir / "sync-audit-verdict.json"
        audit.write_bytes(audit.read_bytes() + b"\n")
        return result

    monkeypatch.setattr(module, "prepare_candidates", prepare)
    with pytest.raises(ValueError, match="証跡が候補検証中に変更された"):
        module.apply(tmp_path, artifact_dir, ISSUE)
    assert (tmp_path / items[0]["target_path"]).read_text(encoding="utf-8") == SOURCE


@pytest.mark.parametrize(("name", "text", "validator"), [
    ("script.py", "value = 1", "python-ast"),
    ("document.yml", "enabled: true", "yaml-parse"),
    ("document.md", "# 見出し", "utf8-nonempty"),
])
def test_template_candidate_validator_matches_format(name, text, validator):
    module = load_apply_module()
    assert module.validate_candidate(Path(name), text.encode("utf-8")) == validator
