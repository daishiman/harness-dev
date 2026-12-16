#!/usr/bin/env python3
# /// script
# name: validate-goal-seek-round
# purpose: C19 の 3 ゲートを実行し、当該周回の判定と記録を照合する。
# inputs: ["argv: run-gates --context-receipt PATH --system-spec-root PATH --round N [--import-receipt PATH]", "argv: check-records --context-receipt PATH [--system-spec-root PATH] [--run-dir PATH]"]
# outputs: ["run-gates stdout: JSON [{round, gate, exit, ran_at, import_receipts?, ready_node_ids?}]", "stderr: ゲート出力または検査診断"]
# requires-python = ">=3.10"
# dependencies: []
# contexts: [A, B, C, E]
# network: false
# write-scope: none
# ///
"""C19 の周回ゲートと記録を読み取り専用で検査する。"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[3]
GATES = {"coverage", "citation", "schema"}
RECORD_PREFIX = "run-dev-graph-system-spec"
UTC_TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


def absolute(path: str | Path) -> Path:
    path = Path(path)
    if not path.is_absolute():
        raise ValueError("絶対パスを指定してください")
    return path.resolve()


def within(path: str | Path, root: Path) -> Path:
    resolved = absolute(path)
    if resolved == root or not resolved.is_relative_to(root):
        raise ValueError(f"{path} は {root} の配下にある必要があります")
    return resolved


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_context(receipt_path: Path) -> tuple[Path, dict]:
    receipt = read_json(absolute(receipt_path))
    root = absolute(receipt["repo_root"])
    roots = receipt["content_roots"]
    if receipt["mode"] != "write" or not root.is_dir() or absolute(roots["repository"]) != root:
        raise ValueError("caller repo が一致する C24 の write receipt が必要です")
    return root, receipt


def imported_node_ids(root: Path, context: dict, graph: Path, paths: list[Path]) -> list[str]:
    ids = set()
    for path in paths:
        path = within(path, root)
        applied = read_json(path)
        nodes = applied["node_ids"]
        if (path.parent != graph.parent / "receipts"
                or applied.get("receipt_path") != path.relative_to(root).as_posix()
                or applied.get("owner") != "C02/run-dev-graph-node"
                or applied.get("repository_id") != context["repository_id"]
                or applied.get("graph_path") != graph.relative_to(root).as_posix()
                or applied.get("operation") not in {"add", "reimport-spec"}
                or applied.get("status") != "applied"
                or not isinstance(nodes, list) or not nodes
                or not all(isinstance(node, str) and node.startswith(("spec-", "arch-")) for node in nodes)
                or len(set(nodes)) != len(nodes)
                or applied.get("applied_count") != len(nodes)):
            raise ValueError(f"C02 の確定取込 receipt が必要です: {path}")
        ids.update(nodes)
    return sorted(ids)


def run_gates(root: Path, receipt: dict, system_root: Path, round_number: int, import_receipts: list[Path]) -> list[dict]:
    if round_number < 1:
        raise ValueError("周回番号には 1 以上を指定してください")
    scripts = absolute(system_root) / "scripts"
    spec = within(receipt["content_roots"]["system_spec"], root)
    graph = within(receipt["local_state_paths"]["graph"], root)
    state = within(spec / "spec-state.json", spec)
    references = within(spec / "fetched-references.json", spec)
    commands = {
        "coverage": [
            scripts / "validate-coverage-matrix.py", "--matrix", state,
            "--require-complete", "--require-basis", "--require-foundation",
        ],
        "citation": [
            scripts / "validate-source-citation.py", "--targets", state,
            "--references", references, "--state", state, "--repo-root", root,
        ],
        "schema": [
            PLUGIN_ROOT / "scripts/validate-graph-schema.py", "--graph", graph,
            "--repo-root", root,
        ],
    }
    ready_node_ids = imported_node_ids(root, receipt, graph, import_receipts)
    for node_id in ready_node_ids:
        commands["schema"].extend(("--require-ready-node", node_id))
    runs = []
    for gate, command in commands.items():
        ran_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        result = subprocess.run(
            [sys.executable, "-B", *command], stdout=sys.stderr, check=False,
        )
        run = {"round": round_number, "gate": gate, "exit": result.returncode, "ran_at": ran_at}
        if gate == "schema" and ready_node_ids:
            run["import_receipts"] = [within(path, root).relative_to(root).as_posix() for path in import_receipts]
            run["ready_node_ids"] = ready_node_ids
        runs.append(run)
    return runs


def validate_gate_runs(runs: list, round_count: int) -> dict[str, dict]:
    if not isinstance(runs, list):
        raise ValueError("gate_runs は配列である必要があります")
    previous_round, previous_time = 0, ""
    latest = {}
    for index, run in enumerate(runs, start=1):
        gate, code = run["gate"], run["exit"]
        round_number, ran_at = run["round"], run["ran_at"]
        if (gate not in GATES or type(code) is not int
                or type(round_number) is not int or not 1 <= round_number <= round_count
                or not UTC_TIMESTAMP.fullmatch(ran_at)):
            raise ValueError(f"gate_runs の {index} 件目に不正な値があります")
        if round_number < previous_round or ran_at < previous_time:
            raise ValueError(f"gate_runs の {index} 件目で周回番号または時刻が逆行しています")
        previous_round, previous_time = round_number, ran_at
        if round_number == round_count:
            latest[gate] = run
    return latest


def check_records(root: Path, receipt: dict, system_root: Path | None, run_dir: Path | None) -> None:
    required_keys = {
        "original_goal", "original_goal_hash", "current_goal_snapshot",
        "delta_from_original", "merged_directive_for_next", "drift_signal",
    }
    log = root / "eval-log"
    if run_dir is None:
        prefix = log / f"{RECORD_PREFIX}-"
    else:
        run_root = within(log / RECORD_PREFIX, root)
        prefix = within(run_dir, run_root)
    def record(name: str) -> Path:
        path = prefix / name if run_dir is not None else prefix.with_name(prefix.name + name)
        return within(path, root)
    goal_path = record("goal-spec.json")
    intermediate_path = record("intermediate.jsonl")
    progress_path = record("progress.json")
    original_goal = read_json(goal_path)["original_goal"]
    expected_hash = hashlib.sha256(original_goal.encode("utf-8")).hexdigest()
    rows = [line for line in intermediate_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise ValueError("intermediate.jsonl に周回記録がありません")
    for round_number, line in enumerate(rows, start=1):
        row = json.loads(line)
        if not isinstance(row, dict) or not required_keys <= row.keys():
            raise ValueError(f"周回 {round_number} の記録に必須キーがありません")
        if row["original_goal"] != original_goal or row["original_goal_hash"] != expected_hash:
            raise ValueError(f"周回 {round_number} の original_goal または SHA-256 が一致しません")
    progress = read_json(progress_path)
    latest = validate_gate_runs(progress.get("gate_runs", []), len(rows))
    criteria_rows = progress["feedback_criteria"]
    criteria = {criterion["id"]: criterion["status"] for criterion in criteria_rows}
    if (len(criteria_rows) != 2 or set(criteria) != {"IN1", "OUT1"}
            or criteria["IN1"] not in {"PASS", "not_achieved"} or criteria["OUT1"] != "external_pending"):
        raise ValueError("feedback_criteria は IN1 と OUT1 の各1件が必要です。OUT1 は external_pending を指定してください")
    if criteria["IN1"] == "PASS" and {gate: run["exit"] for gate, run in latest.items()} != dict.fromkeys(GATES, 0):
        raise ValueError(f"周回 {len(rows)} の IN1 PASS に必要な 3 ゲートの exit 0 が揃っていません")

    skill = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf-8")
    checklist_text = skill.split("\n### 完了チェックリスト\n", 1)[1].split("\n### ", 1)[0]
    expected = re.findall(r"^- \[ \] (.+)$", checklist_text, re.MULTILINE)
    checklist = progress["checklist"]
    if (not expected or not isinstance(checklist, list)
            or [item["item"] for item in checklist] != expected
            or any(item["status"] not in {"achieved", "not_achieved"}
                   or not isinstance(item["evidence"], str) or not item["evidence"].strip() for item in checklist)):
        raise ValueError("checklist は SKILL.md の全完了条件と各項目の判定・根拠が必要です")
    if all(item["status"] == "achieved" for item in checklist):
        if criteria["IN1"] != "PASS":
            raise ValueError("完了には IN1 PASS が必要です")
        schema = latest["schema"]
        refs = schema.get("import_receipts")
        if not isinstance(refs, list) or not refs or not all(isinstance(ref, str) and not Path(ref).is_absolute() for ref in refs):
            raise ValueError("完了には当該周回の schema ゲートで使った C02 の取込 receipt が必要です")
        graph = within(receipt["local_state_paths"]["graph"], root)
        imports = [root / ref for ref in refs]
        ready = imported_node_ids(root, receipt, graph, imports)
        if schema.get("ready_node_ids") != ready:
            raise ValueError("schema ゲートが検査したノードと C02 の取込 receipt が一致しません")
        if system_root is None:
            raise ValueError("完了には --system-spec-root を指定して現行入力を再検証する必要があります")
        failed = [run["gate"] for run in run_gates(root, receipt, system_root, len(rows), imports) if run["exit"] != 0]
        if failed:
            raise ValueError(f"現行入力で再検証したゲートが未達です: {', '.join(failed)}")
        spec_dir = within(receipt["content_roots"]["system_spec"], root)
        checked = subprocess.run(
            [sys.executable, "-B", PLUGIN_ROOT / "scripts/build-graph-node.py", "validate-spec-import",
             "--repo-root", root, "--graph", graph, "--spec-dir", spec_dir,
             *[arg for node_id in ready for arg in ("--node-id", node_id)]],
            capture_output=True, text=True, check=False,
        )
        if checked.returncode:
            raise ValueError(f"C02 の現行取込証拠が未達です: {checked.stdout.strip() or checked.stderr.strip()}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    run = subcommands.add_parser("run-gates", help="3 ゲートを実行する。exit 0 は全通過、1 はゲート未通過、2 は入力エラー")
    run.add_argument("--context-receipt", type=Path, required=True)
    run.add_argument("--system-spec-root", type=Path, required=True)
    run.add_argument("--round", type=int, required=True)
    run.add_argument("--import-receipt", action="append", default=[], type=Path, help="該当周回に C02 が保存した取込 receipt の絶対パス")
    check = subcommands.add_parser("check-records", help="記録を照合する。不整合があれば exit 1")
    check.add_argument("--context-receipt", type=Path, required=True)
    check.add_argument("--system-spec-root", type=Path, help="完了記録を現行入力で再検証するときに必要")
    check.add_argument("--run-dir", type=Path, help="eval-log/run-dev-graph-system-spec/ 配下の実行別ディレクトリの絶対パス")
    args = parser.parse_args()
    try:
        root, receipt = load_context(args.context_receipt)
        if args.command == "run-gates":
            runs = run_gates(root, receipt, args.system_spec_root, args.round, args.import_receipt)
            print(json.dumps(runs, ensure_ascii=False))
            return int(any(run["exit"] != 0 for run in runs))
        check_records(root, receipt, args.system_spec_root, args.run_dir)
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, RuntimeError) as exc:
        print(f"周回検証エラー: {exc}", file=sys.stderr)
        return 2 if args.command == "run-gates" else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
