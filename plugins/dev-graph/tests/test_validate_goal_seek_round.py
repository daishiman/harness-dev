"""失敗したゲートの後続実行と、当該周回の証跡による判定を検証する。"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
PREFIX = "run-dev-graph-system-spec"
SCRIPT = PLUGIN / "skills" / PREFIX / "scripts" / "validate-goal-seek-round.py"


@pytest.fixture
def context(tmp_path):
    root = tmp_path / "caller repo"
    root.mkdir()
    receipt = tmp_path / "context.json"
    receipt.write_text(json.dumps({
        "mode": "write",
        "repository_id": "fixture",
        "repo_root": str(root),
        "content_roots": {"repository": str(root), "system_spec": str(root / "my specs")},
        "local_state_paths": {"graph": str(root / "my graph.json")},
    }), encoding="utf-8")
    return root, receipt


def invoke(script, receipt, command, *args):
    return subprocess.run(
        [sys.executable, "-OB", str(script), command, "--context-receipt", str(receipt), *args],
        cwd=receipt.parent, capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize(("statuses", "expected_exit", "imported"), [
    ((4, 3, 0), 1, []), ((0, 0, 0), 0, ["spec-auth", "arch-store"]),
])
def test_all_gates_run_and_report_their_own_exit_and_time(tmp_path, context, statuses, expected_exit, imported):
    root, receipt = context
    system = tmp_path / "installed spec plugin"
    plugin = tmp_path / "installed graph plugin"
    installed_script = plugin / "skills" / PREFIX / "scripts" / SCRIPT.name
    installed_script.parent.mkdir(parents=True)
    shutil.copyfile(SCRIPT, installed_script)
    (system / "scripts").mkdir(parents=True)
    (plugin / "scripts").mkdir()
    state = str(root / "my specs" / "spec-state.json")
    commands = [
        (system / "scripts/validate-coverage-matrix.py",
         ["--matrix", state, "--require-complete", "--require-basis", "--require-foundation"]),
        (system / "scripts/validate-source-citation.py",
         ["--targets", state, "--references", str(root / "my specs/fetched-references.json"),
          "--state", state, "--repo-root", str(root)]),
        (plugin / "scripts/validate-graph-schema.py",
         ["--graph", str(root / "my graph.json"), "--repo-root", str(root),
          *[value for node in sorted(imported) for value in ("--require-ready-node", node)]]),
    ]
    for (script, args), status in zip(commands, statuses):
        script.write_text(
            f"import sys\nassert sys.argv[1:] == {args!r}\nprint({script.name!r})\nsys.exit({status})\n",
            encoding="utf-8",
        )

    inputs = []
    if imported:
        applied = root / "receipts" / "node-r000001-add.json"
        applied.parent.mkdir()
        payload = {"repository_id": "fixture", "graph_path": "my graph.json",
                   "owner": "C02/run-dev-graph-node", "operation": "add", "status": "applied",
                   "receipt_path": applied.relative_to(root).as_posix(), "node_ids": imported,
                   "applied_count": len(imported)}
        applied.write_text(json.dumps({**payload, "status": "preview"}), encoding="utf-8")
        inputs.extend(("--import-receipt", str(applied)))
        refused = invoke(installed_script, receipt, "run-gates", "--system-spec-root", str(system),
                         "--round", "2", *inputs)
        assert refused.returncode == 2 and "C02" in refused.stderr
        applied.write_text(json.dumps(payload), encoding="utf-8")

    result = invoke(installed_script, receipt, "run-gates", "--system-spec-root", str(system), "--round", "2", *inputs)

    assert result.returncode == expected_exit, result.stderr
    assert result.stderr.splitlines() == [script.name for script, _ in commands]
    runs = json.loads(result.stdout)
    assert [(run["round"], run["gate"], run["exit"]) for run in runs] == [
        (2, gate, status) for gate, status in zip(("coverage", "citation", "schema"), statuses)
    ]
    timestamps = [datetime.strptime(run["ran_at"], "%Y-%m-%dT%H:%M:%SZ") for run in runs]
    assert timestamps == sorted(timestamps)
    assert [p.name for p in root.iterdir()] == (["receipts"] if imported else [])


@pytest.fixture
def records(context):
    root, receipt = context
    logs = root / "eval-log"
    logs.mkdir()
    paths = {kind: logs / f"{PREFIX}-{kind}.{ext}" for kind, ext in (
        ("goal-spec", "json"), ("intermediate", "jsonl"), ("progress", "json"),
    )}
    goal = "確定仕様を取り込む"
    row = {
        "original_goal": goal, "original_goal_hash": hashlib.sha256(goal.encode()).hexdigest(),
        "current_goal_snapshot": goal, "delta_from_original": "", "merged_directive_for_next": "",
        "drift_signal": "none",
    }
    runs = [
        {"round": number, "gate": gate, "exit": 0, "ran_at": f"2026-12-12T00:00:0{number}Z"}
        for number in (1, 2) for gate in ("coverage", "citation", "schema")
    ]
    paths["goal-spec"].write_text(json.dumps({"original_goal": goal}), encoding="utf-8")
    paths["intermediate"].write_text("\n".join(json.dumps(row) for _ in range(2)), encoding="utf-8")
    return receipt, paths, runs


def write_progress(path, runs, status="PASS"):
    path.write_text(json.dumps({
        "gate_runs": runs,
        "feedback_criteria": [{"id": "IN1", "status": status}, {"id": "OUT1", "status": "external_pending"}],
    }), encoding="utf-8")


def test_accepts_pass_for_current_round_and_unfinished_round(records):
    receipt, paths, runs = records
    write_progress(paths["progress"], runs)
    result = invoke(SCRIPT, receipt, "check-records")
    assert result.returncode == 0, result.stderr
    write_progress(paths["progress"], runs[:3], status="not_achieved")
    result = invoke(SCRIPT, receipt, "check-records")
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(("change", "diagnostic"), [
    (lambda runs: runs[:3], "揃っていません"),
    (lambda runs: runs[:-1], "揃っていません"),
    (lambda runs: [*runs, {**runs[-1], "exit": 1}], "揃っていません"),
    (lambda runs: [*runs, {**runs[-1], "ran_at": "2026-12-12T00:00:00Z"}], "逆行"),
    (lambda runs: [*runs, {**runs[-1], "round": 1}], "逆行"),
])
def test_rejects_pass_with_incomplete_failed_or_out_of_order_evidence(records, change, diagnostic):
    receipt, paths, runs = records
    write_progress(paths["progress"], change(runs))
    result = invoke(SCRIPT, receipt, "check-records")
    assert result.returncode == 1
    assert diagnostic in result.stderr


@pytest.mark.parametrize("key", ["original_goal", "original_goal_hash"])
def test_rejects_edit_to_original_goal_or_hash(records, key):
    receipt, paths, runs = records
    write_progress(paths["progress"], runs)
    rows = paths["intermediate"].read_text(encoding="utf-8").splitlines()
    row = json.loads(rows[-1])
    row[key] = "changed"
    paths["intermediate"].write_text("\n".join([rows[0], json.dumps(row)]), encoding="utf-8")
    result = invoke(SCRIPT, receipt, "check-records")
    assert result.returncode == 1
    assert "SHA-256 が一致しません" in result.stderr


def test_rejects_missing_progress_record(records):
    receipt, _, _ = records
    result = invoke(SCRIPT, receipt, "check-records")
    assert result.returncode == 1
    assert "progress.json" in result.stderr
