#!/usr/bin/env python3
# /// script
# name: apply-rubric-sync
# purpose: 構造監査と明示承認が揃った提案を候補上で検証し、実ファイルと適用証跡を更新する。
# inputs:
#   - argv: --issue ISSUE --target-root REPO
# outputs:
#   - JSON: applied_verified または停止理由
#   - files: allowlist 対象と .spec-drift/<issue>/sync-proposal.json
# contexts: [C, E]
# network: false
# write-scope: approved allowlist targets and .spec-drift
# dependencies: [git, jsonschema, pyyaml]
# requires-python: ">=3.10"
# ///
"""適用前の検証と、候補ファイルの検証を終えてから正本を更新する。"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

_GATE_SPEC = importlib.util.spec_from_file_location(
    "triage_complete", Path(__file__).with_name("check-triage-complete.py")
)
gate = importlib.util.module_from_spec(_GATE_SPEC)
_GATE_SPEC.loader.exec_module(gate)


def run_patch(stage: Path, diff: str, *options: str) -> bytes:
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment["GIT_CEILING_DIRECTORIES"] = str(stage.parent)
    result = subprocess.run(
        ["git", "apply", "--whitespace=nowarn", *options, "-"],
        input=diff.encode("utf-8"),
        cwd=stage,
        env=environment,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", errors="replace").strip())
    return result.stdout


def validate_candidate(path: Path, payload: bytes) -> str:
    text = payload.decode("utf-8")
    if not text.strip() or "\0" in text:
        raise ValueError(f"{path}: 空欄または NUL を含む候補")
    if path.suffix == ".py":
        ast.parse(text, filename=str(path))
        return "python-ast"
    if path.suffix in (".yaml", ".yml"):
        import yaml

        yaml.safe_load(text)
        return "yaml-parse"
    if path.suffix != ".json":
        return "utf8-nonempty"
    document = json.loads(text)
    if path.name.endswith(".schema.json"):
        from jsonschema.validators import validator_for

        validator_for(document).check_schema(document)
        return "jsonschema-meta-schema"
    if path.name == "rubric.json":
        if (
            not isinstance(document, dict)
            or not isinstance(document.get("rubric_version"), str)
            or not document["rubric_version"].strip()
            or not isinstance(document.get("rules"), list)
        ):
            raise ValueError(f"{path}: rubric_version と rules が必要")
        return "rubric-required-fields"
    return "json-parse"


def replace_bytes(path: Path, payload: bytes, mode: int) -> None:
    fd, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    pending = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        pending.chmod(mode)
        os.replace(pending, path)
    finally:
        pending.unlink(missing_ok=True)


ARTIFACTS = {
    "triage-report": gate.validate_triage_report,
    "triage-verdict": gate.validate_triage_verdict,
    "sync-proposal": gate.validate_sync_proposal,
    "sync-audit-verdict": gate.validate_sync_audit_verdict,
}


def snapshot_artifacts(directory: Path) -> dict[str, bytes]:
    if directory.is_symlink() or directory.parent.is_symlink():
        raise ValueError("証跡ディレクトリにシンボリックリンクがある")
    artifacts = {}
    for label in ARTIFACTS:
        path = directory / (label + ".json")
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"{path}: 証跡の通常ファイルが必要")
        artifacts[label] = path.read_bytes()
    return artifacts


def parse_artifacts(artifacts: dict[str, bytes]) -> tuple:
    errors = []
    documents = []
    for label, validator in ARTIFACTS.items():
        document = json.loads(artifacts[label].decode("utf-8"))
        validator(document, errors)
        documents.append(document)
    if errors:
        raise ValueError("\n".join(errors))
    return tuple(documents)


def prepare_candidates(root: Path, stage: Path, proposal: dict) -> tuple[dict, dict]:
    originals = {}
    candidates = {}
    for item in sorted(proposal["proposals"], key=lambda row: row["target_path"]):
        relative = gate.normalize_target_path(item["target_path"])
        actual = gate.resolve_target(root, relative)
        candidate = stage / relative
        if relative not in originals:
            original = actual.read_bytes() if actual.is_file() else None
            if original is not None and hashlib.sha256(original).hexdigest() != item["pre_image_sha256"]:
                raise ValueError(f"{relative}: 候補作成中に pre-image が変化した")
            if original is None and item["pre_image_sha256"] is not None:
                raise ValueError(f"{relative}: pre-image が消失した")
            mode = stat.S_IMODE(actual.stat().st_mode) if original is not None else 0o644
            originals[relative] = original, mode
            candidate.parent.mkdir(parents=True, exist_ok=True)
            if original is not None:
                candidate.write_bytes(original)
                candidate.chmod(mode)
        diff = item["proposed_diff"]
        stats = run_patch(stage, diff, "--numstat", "-z").split(b"\0")
        if len(stats) != 2 or stats[1] or stats[0].split(b"\t", 2)[-1] != relative.encode("utf-8"):
            raise ValueError(f"{relative}: 提案差分はこの1ファイルだけを変更できる")
        run_patch(stage, diff)
        if candidate.is_symlink() or not candidate.is_file():
            raise ValueError(f"{relative}: 提案差分の結果が通常ファイルでない")
    for relative in originals:
        candidate = stage / relative
        payload = candidate.read_bytes()
        if payload == originals[relative][0]:
            raise ValueError(f"{relative}: 提案がファイルの内容を変更しない")
        validator = validate_candidate(candidate, payload)
        candidates[relative] = payload, validator
    return originals, candidates


def apply(root: Path, directory: Path, issue: int | str) -> None:
    artifact = directory / "sync-proposal.json"
    evidence = snapshot_artifacts(directory)
    report, verdict, proposal, audit = parse_artifacts(evidence)
    result, _, reasons = gate.evaluate_pre_apply(issue, proposal, audit, root, verdict, report)
    if result != "OK":
        raise ValueError("\n".join(reasons))
    with tempfile.TemporaryDirectory(prefix="rubric-sync-") as stage:
        originals, candidates = prepare_candidates(root, Path(stage), proposal)
    if snapshot_artifacts(directory) != evidence:
        raise ValueError("提案、監査または独立検証の証跡が候補検証中に変更された")
    result, _, reasons = gate.evaluate_pre_apply(issue, proposal, audit, root, verdict, report)
    if result != "OK":
        raise ValueError("\n".join(reasons))

    written = []
    created_dirs = []
    try:
        for relative, (payload, _) in candidates.items():
            target = gate.resolve_target(root, relative)
            original, mode = originals[relative]
            if (target.read_bytes() if target.is_file() else None) != original:
                raise ValueError(f"{relative}: 適用直前に pre-image が変化した")
            for parent in reversed(list(target.parent.relative_to(root).parents)):
                ancestor = root / parent
                if not ancestor.exists():
                    ancestor.mkdir()
                    created_dirs.append(ancestor)
            if not target.parent.exists():
                target.parent.mkdir()
                created_dirs.append(target.parent)
            replace_bytes(target, payload, mode)
            written.append(relative)
        for item in proposal["proposals"]:
            relative = gate.normalize_target_path(item["target_path"])
            expected, validator = candidates[relative]
            actual = gate.resolve_target(root, relative).read_bytes()
            if actual != expected:
                raise ValueError(f"{relative}: 適用結果が検証済み候補と一致しない")
            item["post_image_sha256"] = hashlib.sha256(expected).hexdigest()
            item["validator_results"] = [{"validator": validator, "exit_code": 0, "passed": True}]
        proposal["status"] = "applied_verified"
        receipt = (json.dumps(proposal, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        if snapshot_artifacts(directory) != evidence:
            raise ValueError("提案、監査または独立検証の証跡が適用中に変更された")
        replace_bytes(artifact, receipt, stat.S_IMODE(artifact.stat().st_mode))
    except (OSError, ValueError) as exc:
        recovery_errors = []
        for relative in reversed(written):
            try:
                target = gate.resolve_target(root, relative)
                before, mode = originals[relative]
                if target.read_bytes() != candidates[relative][0]:
                    raise ValueError("外部の変更を検出した")
                if before is None:
                    target.unlink()
                else:
                    replace_bytes(target, before, mode)
            except (OSError, ValueError) as recovery:
                recovery_errors.append(f"{relative}: {recovery}")
        for parent in reversed(created_dirs):
            try:
                parent.rmdir()
            except OSError:
                pass
        if recovery_errors:
            raise ValueError(f"{exc}\n復元未完了: " + "、".join(recovery_errors)) from exc
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--issue", required=True)
    parser.add_argument("--target-root", type=Path, required=True)
    args = parser.parse_args(argv)
    issue = int(args.issue) if args.issue.isascii() and args.issue.isdigit() else args.issue
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", args.issue):
        parser.error("不正な issue")
    root = args.target_root.resolve()
    store = root / ".spec-drift"
    directory = store / str(issue)
    if any(path.is_symlink() for path in (store, directory, directory / "sync-proposal.json")):
        parser.error("適用証跡のパスにシンボリックリンクがある")
    lock = store / ".rubric-sync-apply.lock"
    try:
        with lock.open("x", encoding="utf-8") as stream:
            stream.write(str(issue) + "\n")
        try:
            apply(root, directory, issue)
        finally:
            lock.unlink()
    except Exception as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps({"status": "applied_verified", "issue": issue}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
