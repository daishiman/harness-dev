#!/usr/bin/env python3
# /// script
# name: validate-goal-seek-round
# purpose: C19 の 3 ゲートを実行し、当該周回の判定と記録を照合する。
# inputs: ["argv: source-info --context-receipt PATH --system-spec-root PATH", "argv: run-gates --context-receipt PATH --system-spec-root PATH --round N [--import-receipt PATH]", "argv: check-records --context-receipt PATH [--system-spec-root PATH] [--run-dir PATH]"]
# outputs: ["source-info stdout: JSON {source_version, entry_points}", "run-gates stdout: JSON [{round, gate, exit, ran_at, source_version, import_receipts?, ready_node_ids?}]", "check-records stdout: JSON {status, assurance, detail}", "stderr: ゲート出力または検査診断"]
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
ENTRY_POINTS = ("run-system-spec-elicit", "run-system-spec-doc-fetch", "run-system-spec-compile",
                "assign-system-spec-completeness-evaluator")
EVIDENCE_KINDS = ("context", "source", "delegation", "gates", "imports", "implementation-audit")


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


def load_context(receipt_path: Path) -> tuple[Path, dict, str]:
    data = absolute(receipt_path).read_bytes()
    receipt = json.loads(data)
    root = absolute(receipt["repo_root"])
    roots = receipt["content_roots"]
    if receipt["mode"] != "write" or not root.is_dir() or absolute(roots["repository"]) != root:
        raise ValueError("caller repo が一致する C24 の write receipt が必要です")
    return root, receipt, hashlib.sha256(data).hexdigest()


def source_info(system_root: Path) -> dict:
    system_root = absolute(system_root)
    manifests = [system_root / host / "plugin.json"
                 for host in (".claude-plugin", ".codex-plugin", ".antigravity-plugin")]
    versions = set()
    for path in manifests:
        if path.is_file():
            manifest = read_json(path)
            version = manifest.get("version")
            if manifest.get("name") != "system-spec-harness" or not isinstance(version, str) or not version.strip():
                raise ValueError(f"system-spec-harness の版を確認できません: {path}")
            versions.add(version)
    if len(versions) != 1:
        raise ValueError("system-spec-harness の manifest が無いか、版が一致しません")
    contract = read_json(system_root / "references/package-contract.json")
    declared = contract["entry_points"]["skills"]
    if any(skill not in declared or not (system_root / "skills" / skill / "SKILL.md").is_file() for skill in ENTRY_POINTS):
        raise ValueError("system-spec-harness の必須 entry points が揃っていません")
    compiler = system_root / "skills/run-system-spec-compile/scripts/compile-spec-doc.py"
    result = subprocess.run([sys.executable, "-B", "-I", str(compiler), "source-version"],
                            capture_output=True, text=True, check=False)
    version = result.stdout.strip()
    if result.returncode or not re.fullmatch(r"compile-v1:[a-f0-9]{64}", version):
        raise ValueError("章の生成契約の識別子を取得できません")
    return {"source_version": version, "entry_points": list(ENTRY_POINTS)}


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
    source = source_info(system_root)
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
        run = {"round": round_number, "gate": gate, "exit": result.returncode, "ran_at": ran_at,
               "source_version": source["source_version"]}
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


def evidence_path(evidence: dict, run_dir: Path) -> Path:
    ref = Path(evidence["path"])
    if ref.is_absolute() or ".." in ref.parts:
        raise ValueError("証跡は実行ディレクトリからの相対パスで指定してください")
    return within(run_dir / ref, run_dir)


def observed_file(evidence: dict, run_dir: Path) -> dict:
    path = evidence_path(evidence, run_dir)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != evidence["sha256"]:
        raise ValueError(f"証跡の SHA-256 が一致しません: {path.relative_to(run_dir)}")
    return json.loads(data)


def check_completion_evidence(evidence, run_dir, *, context_sha, source, round_number, refs):
    expected = {
        "context": {"kind": "context", "sha256": context_sha},
        "source": {"kind": "source", **source},
        "gates": {"kind": "gates", "round": round_number},
        "imports": {"kind": "imports", "receipt_paths": refs},
    }
    for kind, value in expected.items():
        if evidence[kind] != value:
            raise ValueError(f"完了条件 {kind} の証跡が当該実行と一致しません")
    delegation = evidence["delegation"]
    audit = evidence["implementation-audit"]
    if run_dir is None:
        raise ValueError("委譲と実装レビューには実行別ディレクトリが必要です")
    delegation_path, audit_path = evidence_path(delegation, run_dir), evidence_path(audit, run_dir)
    if delegation_path == audit_path or delegation_path.samefile(audit_path):
        raise ValueError("委譲と実装レビューには個別のファイルが必要です")
    calls = observed_file(delegation, run_dir)["calls"]
    paths = [call["skill"] for call in calls]
    required = list(ENTRY_POINTS)
    if paths not in (required, [skill for skill in required if skill != ENTRY_POINTS[1]]):
        raise ValueError("正規の Skill 呼出しに対応する申告記録が揃っていません")
    if len({evidence_path(call, run_dir) for call in calls}) != len(calls):
        raise ValueError("各 Skill 呼出しには別の申告記録が必要です")
    invocation_ids = set()
    for call in calls:
        observed = observed_file(call, run_dir)
        invocation = observed.get("invocation_id")
        if ((observed.get("skill"), observed.get("status")) != (call["skill"], "completed")
                or not isinstance(invocation, str) or not invocation.strip() or invocation in invocation_ids):
            raise ValueError(f"Skill 呼出しを照合できません: {call['skill']}")
        invocation_ids.add(invocation)
    review = observed_file(audit, run_dir)
    count, reviewer = review.get("duplicate_count"), review.get("reviewer")
    if (review.get("scope") != "dev-graph/elicitation-and-compile" or type(count) is not int or count != 0
            or not isinstance(reviewer, str) or not reviewer.strip()):
        raise ValueError("仕様生成の複製件数に関するレビューの申告記録が不足しています")


def check_records(root: Path, receipt: dict, system_root: Path | None, run_dir: Path | None, context_sha: str) -> None:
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
            or len(expected) != len(EVIDENCE_KINDS)
            or any(item["status"] not in {"achieved", "not_achieved"}
                   or (item["status"] == "achieved" and
                       (not isinstance(item["evidence"], dict) or item["evidence"].get("kind") != kind))
                   or (item["status"] == "not_achieved" and
                       (not isinstance(item["evidence"], str) or not item["evidence"].strip()))
                   for kind, item in zip(EVIDENCE_KINDS, checklist))):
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
        source = source_info(system_root)
        if {run.get("source_version") for run in latest.values()} != {source["source_version"]}:
            raise ValueError("当該周回の source_version が現在の生成元と一致しません")
        check_completion_evidence(dict(zip(EVIDENCE_KINDS, (item["evidence"] for item in checklist))),
                                  prefix if run_dir is not None else None,
                                  context_sha=context_sha, source=source, round_number=len(rows), refs=refs)
        failed = [run["gate"] for run in run_gates(root, receipt, system_root, len(rows), imports) if run["exit"] != 0]
        if failed:
            raise ValueError(f"現行入力で再検証したゲートが未達です: {', '.join(failed)}")
        spec_dir = within(receipt["content_roots"]["system_spec"], root)
        checked = subprocess.run(
            [sys.executable, "-B", PLUGIN_ROOT / "scripts/build-graph-node.py", "validate-spec-import",
             "--repo-root", root, "--graph", graph, "--spec-dir", spec_dir,
             "--source-version", source["source_version"],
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
    source = subcommands.add_parser("source-info", help="生成元の版と必須 entry points を返す")
    source.add_argument("--context-receipt", type=Path, required=True)
    source.add_argument("--system-spec-root", type=Path, required=True)
    check = subcommands.add_parser("check-records", help="記録を照合する。不整合があれば exit 1")
    check.add_argument("--context-receipt", type=Path, required=True)
    check.add_argument("--system-spec-root", type=Path, help="完了記録を現行入力で再検証するときに必要")
    check.add_argument("--run-dir", type=Path, help="eval-log/run-dev-graph-system-spec/ 配下の実行別ディレクトリの絶対パス")
    args = parser.parse_args()
    try:
        root, receipt, context_sha = load_context(args.context_receipt)
        if args.command == "source-info":
            print(json.dumps(source_info(args.system_spec_root), ensure_ascii=False))
            return 0
        if args.command == "run-gates":
            runs = run_gates(root, receipt, args.system_spec_root, args.round, args.import_receipt)
            print(json.dumps(runs, ensure_ascii=False))
            return int(any(run["exit"] != 0 for run in runs))
        check_records(root, receipt, args.system_spec_root, args.run_dir, context_sha)
        print(json.dumps({
            "status": "pass",
            "assurance": "record_consistency_only",
            "detail": "周回記録の整合を確認しました。Skill 呼出しとレビューは自己申告の記録として照合します。",
        }, ensure_ascii=False))
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, RuntimeError) as exc:
        print(f"周回検証エラー: {exc}", file=sys.stderr)
        return 2 if args.command == "run-gates" else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
