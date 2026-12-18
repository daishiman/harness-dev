#!/usr/bin/env python3
# /// script
# name: build-resume-receipt
# version: 0.2.0
# purpose: Build a digest-bound C19 resume receipt only after the canonical evaluator report and fork ledger pass validation.
# inputs: [argv --repo-root --spec-dir --report --fork-ledger --session --runtime claude|codex --output --print-artifact-snapshot]
# outputs: [system-spec/resume-receipt.json, stdout JSON or artifact snapshot JSON]
# contexts: [E]
# network: false
# write-scope: caller-repo/system-spec/resume-receipt.json, OS temp dir (snapshot で取ったゲート入力の写し。終了時に消す)
# dependencies: [aggregate-completeness.py, audit_fork_attribution.py, compile-spec-doc.py]
# requires-python = ">=3.11"
# ///
"""Materialize the production resume receipt owned by the completeness evaluator."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from audit_fork_attribution import select_runtime, load_fork_ledger, LEDGER_ENV, LEDGER_RELPATH
PLUGIN_ROOT = SCRIPT_DIR.parents[2]
MANIFEST = PLUGIN_ROOT / ".claude-plugin" / "plugin.json"
AGGREGATE = SCRIPT_DIR / "aggregate-completeness.py"
RECEIPT_SCHEMA = SCRIPT_DIR.parent / "schemas" / "resume-receipt.schema.json"
GATE_IDS = {
    "coverage": "G-matrix",
    "source_citation": "G-source-citation",
    "knowledge_graph": "G-knowledge-graph",
}
SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:[-+].*)?$")
COVERAGE = PLUGIN_ROOT / "scripts" / "validate-coverage-matrix.py"
SOURCE_CITATION = PLUGIN_ROOT / "scripts" / "validate-source-citation.py"
SNAPSHOT_SCHEMA_VERSION = "system-spec-artifact-snapshot/v1"
COMPILER = PLUGIN_ROOT / "skills/run-system-spec-compile/scripts/compile-spec-doc.py"


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON object required: {path}")
    return value


def contained(root: Path, value: Path, *, must_exist: bool) -> Path:
    candidate = value if value.is_absolute() else root / value
    candidate = candidate.resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"path escapes repo root: {value}") from exc
    if must_exist and not candidate.is_file():
        raise ValueError(f"file is missing: {candidate}")
    return candidate


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def supported_version(value: Any) -> bool:
    match = SEMVER.fullmatch(value) if isinstance(value, str) else None
    if not match:
        return False
    version = tuple(int(part) for part in match.groups())
    return (0, 1, 0) <= version < (1, 0, 0)


def receipt_contract() -> tuple[set[str], Path, Path, Path]:
    """Read canonical artifact paths from the public receipt schema SSOT."""
    schema = load_json(RECEIPT_SCHEMA)
    properties = schema.get("properties")
    artifacts_schema = properties.get("artifacts") if isinstance(properties, dict) else None
    evaluator_schema = properties.get("evaluator") if isinstance(properties, dict) else None
    required = artifacts_schema.get("required") if isinstance(artifacts_schema, dict) else None
    evaluator_properties = (
        evaluator_schema.get("properties") if isinstance(evaluator_schema, dict) else None
    )
    report_value = (
        evaluator_properties.get("report_path", {}).get("const")
        if isinstance(evaluator_properties, dict) else None
    )
    if (
        not isinstance(required, list)
        or not all(isinstance(item, str) and item for item in required)
        or not isinstance(report_value, str)
    ):
        raise ValueError("resume receipt schema lacks canonical artifact paths")
    by_name = {Path(item).name: Path(item) for item in required}
    try:
        return set(required), Path(report_value), by_name["spec-state.json"], by_name["fetched-references.json"]
    except KeyError as exc:
        raise ValueError(f"resume receipt schema lacks gate artifact: {exc}") from exc


def compiler(*args: str) -> str:
    process = subprocess.run([sys.executable, "-I", "-B", str(COMPILER), *args],
                             capture_output=True, text=True, check=False)
    if process.returncode:
        raise ValueError(process.stderr.strip() or process.stdout.strip() or f"compile-spec-doc.py {args[0]} failed")
    return process.stdout.strip()


def resolve_docset(root: Path, spec_dir: Path | None) -> dict[str, Path]:
    """Resolve the evaluated docset and its inputs with the compiler's single path resolver."""
    docset = spec_dir if spec_dir is not None else Path(compiler("paths", "--repo-root", str(root), "--field", "out_dir"))
    resolved = json.loads(compiler("paths", "--docset", str(docset), "--repo-root", str(root)))
    return {name: Path(value) for name, value in resolved.items()}


def snapshot_artifacts(root: Path, paths: dict[str, Path], docset_files: set[str]) -> set[str]:
    """Bind every docset Markdown body in addition to the fixed gate inputs."""
    files = {paths["out_dir"] / name for name in docset_files}
    files |= {path for path in paths["out_dir"].rglob("*.md") if path.is_file()}
    return {contained(root, path, must_exist=True).relative_to(root).as_posix() for path in files}


# G-matrix と G-source-citation が判定する入力。snapshot で取った bytes をそのまま判定に渡す。
GATE_INPUTS = ("spec_state", "references")


def capture_artifacts(
    root: Path, paths: dict[str, Path], docset_files: set[str]
) -> tuple[dict[str, Any], dict[str, bytes]]:
    """Capture the exact evaluator inputs, excluding its self-referential report.

    ゲートの入力 (spec-state と出典) は compile の照合より前に 1 度だけ読み、その bytes の digest が
    snapshot の記録と同じことを確かめて返す。receipt のゲートはこの bytes を判定し、spec-state を
    読み直さないので、snapshot の後で入力を差し替えても、判定した中身と receipt の digest は離れない。
    """
    held = {name: paths[name].read_bytes() for name in GATE_INPUTS}
    bound = json.loads(compiler("paths", "--docset", str(paths["out_dir"]), "--repo-root", str(root), "--snapshot"))
    if any(Path(bound["paths"][name]) != path for name, path in paths.items()):
        raise ValueError("生成証跡に記録した場所が途中で変わりました。compile を再実行してください")
    artifacts = bound["artifacts"]
    for name, data in held.items():
        relative = contained(root, paths[name], must_exist=False).relative_to(root).as_posix()
        if artifacts.get(relative) != hashlib.sha256(data).hexdigest():
            raise ValueError(f"{relative}: snapshot を取る間に中身が違うものに変わりました。評価をやり直してください")
    # 人が追記した章も評価する。入力と証跡は compile が検査したときの digest をそのまま使う。
    for relative in sorted(snapshot_artifacts(root, paths, docset_files) - artifacts.keys()):
        artifacts[relative] = digest(root / relative)
    return {"schema_version": SNAPSHOT_SCHEMA_VERSION, "artifacts": artifacts}, held


def build_artifact_snapshot(root: Path, paths: dict[str, Path], docset_files: set[str]) -> dict[str, Any]:
    """Capture the exact evaluator inputs, excluding its self-referential report."""
    return capture_artifacts(root, paths, docset_files)[0]


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def checked_gate(command: list[str], *, label: str) -> None:
    process = subprocess.run(command, capture_output=True, text=True, check=False)
    if process.returncode != 0:
        raise ValueError(f"{label} failed: {process.stderr or process.stdout}")


def checked_json_gate(command: list[str], *, label: str) -> dict[str, Any]:
    process = subprocess.run(command, capture_output=True, text=True, check=False)
    if process.returncode != 0:
        raise ValueError(f"{label} failed: {process.stderr or process.stdout}")
    try:
        result = json.loads(process.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label} returned invalid JSON: {exc}") from exc
    if not isinstance(result, dict):
        raise ValueError(f"{label} returned a non-object result")
    return result


def knowledge_gate_projection(result: Any) -> tuple[Any, ...] | None:
    """Ignore volatile command paths while preserving the complete profile verdict set."""
    if not isinstance(result, dict) or not isinstance(result.get("subgates"), list):
        return None
    profiles = []
    for subgate in result["subgates"]:
        if not isinstance(subgate, dict) or not isinstance(subgate.get("profile"), str):
            return None
        profiles.append((subgate["profile"], subgate.get("exit_code")))
    if len({profile for profile, _ in profiles}) != len(profiles):
        return None
    return (
        result.get("id"),
        result.get("name"),
        result.get("exit_code"),
        tuple(sorted(profiles)),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument(
        "--spec-dir",
        type=Path,
        help="the docset compile wrote (default: the compiler's default output under --repo-root)",
    )
    parser.add_argument("--report", type=Path, help="canonical completeness report (schema default)")
    parser.add_argument("--fork-ledger", type=Path)
    parser.add_argument("--runtime", choices=("claude", "codex"))
    parser.add_argument("--session")
    parser.add_argument("--output", type=Path, help="canonical sibling resume receipt (schema default)")
    parser.add_argument(
        "--print-artifact-snapshot",
        action="store_true",
        help="print the evaluator-input snapshot without validating a report or writing a receipt",
    )
    args = parser.parse_args(argv)
    try:
        runtime = select_runtime(args.runtime)
        root = args.repo_root.resolve(strict=True)
        artifacts_required, canonical_report, state_relative, references_relative = receipt_contract()
        fixed_inputs = {canonical_report, state_relative, references_relative}
        docset_files = {Path(item).name for item in artifacts_required} - {item.name for item in fixed_inputs}
        paths = resolve_docset(root, args.spec_dir)
        current_snapshot, held = capture_artifacts(root, paths, docset_files)
        if args.print_artifact_snapshot:
            print(json.dumps(current_snapshot, ensure_ascii=False, indent=2))
            return 0
        canonical = {
            "out_dir": (root / canonical_report.parent).resolve(),
            "spec_state": (root / state_relative).resolve(),
            "references": (root / references_relative).resolve(),
        }
        if any(paths[name] != location for name, location in canonical.items()):
            raise ValueError(
                "a resume receipt binds only the docset compiled to the canonical location: "
                f"{canonical_report.parent.as_posix()}"
            )

        canonical_output = canonical_report.with_name("resume-receipt.json")
        report_arg = args.report or canonical_report
        output_arg = args.output or canonical_output
        report_path = contained(root, report_arg, must_exist=True)
        ledger_arg = args.fork_ledger or Path(os.environ.get(LEDGER_ENV, str(LEDGER_RELPATH)))
        if runtime == "codex":
            if not ledger_arg.is_absolute():
                raise ValueError("Codex requires the absolute protected host ledger path")
            ledger_path = ledger_arg.resolve(strict=True)
            native_ledger = load_fork_ledger(ledger_path, runtime=runtime)
            if (not native_ledger.get("exists") or native_ledger.get("malformed")
                    or native_ledger.get("runtime_violations") or not native_ledger.get("native_receipts")):
                raise ValueError("Codex native ledger is not exclusively verified protected schema 2.0")
        else:
            ledger_path = contained(root, ledger_arg, must_exist=True)
        output_path = contained(root, output_arg, must_exist=False)
        if report_path != (root / canonical_report).resolve():
            raise ValueError(f"--report must be the canonical path: {canonical_report}")
        if output_path != (root / canonical_output).resolve():
            raise ValueError(f"--output must be the canonical path: {canonical_output}")
        if args.session == "unknown" or not isinstance(args.session, str) or not args.session.strip():
            raise ValueError("a concrete evaluator session is required")

        manifest = load_json(MANIFEST)
        version = manifest.get("version")
        if manifest.get("name") != "system-spec-harness" or not supported_version(version):
            raise ValueError("system-spec-harness manifest name/version is unsupported")

        process = subprocess.run(
            [
                sys.executable,
                str(AGGREGATE),
                "--report",
                str(report_path),
                "--fork-ledger",
                str(ledger_path),
                "--session",
                args.session,
                "--runtime",
                runtime,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if process.returncode != 0:
            raise ValueError(f"canonical evaluator validation failed: {process.stderr or process.stdout}")

        # 2 つのゲートは snapshot で取った bytes を判定する。ゲートの CLI はファイルを受けるので、
        # その bytes を一時 dir へ写して渡す (canonical の spec-state を読み直す経路を持たない)。
        with tempfile.TemporaryDirectory(prefix="resume-receipt-gates-") as scratch:
            copies = {name: Path(scratch) / f"{name}.json" for name in GATE_INPUTS}
            for name, path in copies.items():
                path.write_bytes(held[name])
            checked_gate(
                [
                    sys.executable,
                    str(COVERAGE),
                    "--matrix",
                    str(copies["spec_state"]),
                    "--require-complete",
                ],
                label="G-matrix",
            )
            checked_gate(
                [
                    sys.executable,
                    str(SOURCE_CITATION),
                    "--targets",
                    str(copies["spec_state"]),
                    "--references",
                    str(copies["references"]),
                    "--state",
                    str(copies["spec_state"]),
                    "--repo-root",
                    str(root),
                ],
                label="G-source-citation",
            )
        current_knowledge_gate = checked_json_gate(
            [sys.executable, str(AGGREGATE), "--knowledge-graph"],
            label="G-knowledge-graph",
        )

        # report は 1 度だけ読み、判定・snapshot の照合・receipt の digest を同じ bytes から作る。
        report_bytes = report_path.read_bytes()
        report = json.loads(report_bytes.decode("utf-8"))
        if not isinstance(report, dict):
            raise ValueError(f"JSON object required: {report_path}")
        report_digest = hashlib.sha256(report_bytes).hexdigest()
        if report.get("verdict") != "PASS":
            raise ValueError("only a canonical PASS evaluator report can produce a resume receipt")
        report_snapshot = report.get("artifact_snapshot")
        if report_snapshot != current_snapshot:
            raise ValueError(
                "artifact snapshot differs from the evaluator report; restart evaluation on the current inputs"
            )
        gate_results = report.get("gate_results")
        by_id = {
            item.get("id"): item
            for item in gate_results
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        } if isinstance(gate_results, list) else {}
        for gate_id in GATE_IDS.values():
            if not isinstance(by_id.get(gate_id), dict) or by_id[gate_id].get("exit_code") != 0:
                raise ValueError(f"canonical evaluator report lacks passing gate: {gate_id}")
        if knowledge_gate_projection(by_id["G-knowledge-graph"]) != knowledge_gate_projection(
            current_knowledge_gate
        ):
            raise ValueError(
                "canonical evaluator report knowledge profiles differ from the current deterministic gate"
            )

        artifacts = dict(report_snapshot["artifacts"])
        artifacts[canonical_report.as_posix()] = report_digest
        receipt = {
            "schema_version": "1.2",
            "producer": {
                "plugin": "system-spec-harness",
                "version": version,
                "entry_point": "assign-system-spec-completeness-evaluator",
            },
            "verdict": "PASS",
            "gates": {
                "coverage": "PASS",
                "source_citation": "PASS",
                "knowledge_graph": "PASS",
                "evaluator": "PASS",
            },
            "artifacts": artifacts,
            "evaluator": {
                "report_path": report_path.relative_to(root).as_posix(),
                "report_sha256": report_digest,
                "fork_ledger_path": ledger_path.relative_to(root).as_posix(),
                "session_id": args.session,
            },
            "created_at": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        }
        atomic_json(output_path, receipt)
        print(json.dumps({"status": "PASS", "output": output_path.relative_to(root).as_posix(), "receipt_sha256": digest(output_path)}, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
