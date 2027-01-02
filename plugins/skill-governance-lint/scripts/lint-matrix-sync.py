#!/usr/bin/env python3
# /// script
# name: lint-matrix-sync
# purpose: 生成物の検査設定と CI の実行行を lint-matrix.json に照らして検査する。
# inputs:
#   - argv: lint-matrix.json path or --self-test
# outputs:
#   - stdout: 検査結果
#   - stderr: 不整合の箇所
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: []
# requires-python: ">=3.10"
# ///
"""lint-matrix.json の検査器、生成物への適用条件、CI の実行行を照合する。"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path


GENERATED_CONDITIONS = {
    "always", "governed-skill", "skill-loops", "skill-knowledge",
    "skill-task-graph", "build-trace", "governed-plugin",
}
GENERATED_ARGUMENTS = {"$document", "$skill", "$skills", "$target", "$manifest", "$trace", "$repo"}


def _ci_commands(consumers: dict, repo_root: Path, errors: list[str]) -> set[str]:
    ci = consumers.get("ci")
    if not isinstance(ci, list) or not ci:
        errors.append("consumers.ci に CI ファイルを指定してください")
        return set()
    scripts = set()
    for ref in ci:
        candidate = repo_root / str(ref)
        if not candidate.is_file():
            errors.append(f"consumers.ci の実体が不在: {ref}")
            continue
        for line in candidate.read_text(encoding="utf-8").splitlines():
            if "python3" in line and not line.lstrip().startswith("#"):
                scripts.update(re.findall(r"\b[\w-]+\.py\b", line.split(" #", 1)[0]))
    return scripts


def _check_generated(identifier: str, invocation: object, enabled: bool, errors: list[str]) -> None:
    if not enabled and invocation is None:
        return
    if not enabled or not isinstance(invocation, dict) or set(invocation) != {"when", "args"}:
        errors.append(f"{identifier}: generated context と when/args の宣言が不一致")
        return
    if not isinstance(invocation["when"], str) or invocation["when"] not in GENERATED_CONDITIONS:
        errors.append(f"{identifier}: generated.when が未知: {invocation['when']!r}")
    arguments = invocation["args"]
    if not isinstance(arguments, list) or any(
        not isinstance(item, str) or item.startswith("$") and item not in GENERATED_ARGUMENTS
        for item in arguments
    ):
        errors.append(f"{identifier}: generated.args が不正")


def check_matrix(matrix_path: Path, repo_root: Path) -> list[str]:
    errors: list[str] = []
    try:
        matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"{matrix_path}: 読込失敗 {exc}"]
    if not isinstance(matrix, dict) or matrix.get("version") != 2:
        return ["lint-matrix.json の version は 2 としてください"]
    consumers = matrix.get("consumers")
    entries = matrix.get("lints")
    if not isinstance(consumers, dict) or not isinstance(entries, list) or not entries:
        return ["consumers と空でない lints が必要です"]

    ref = consumers.get("generated")
    checker = repo_root / ref if isinstance(ref, str) and ref else None
    if checker is None or not checker.is_file():
        errors.append(f"consumers.generated の実体が不在: {ref}")
    elif not all(token in checker.read_text(encoding="utf-8") for token in ("check-generated", matrix_path.name)):
        errors.append("consumers.generated が check-generated と lint-matrix を参照していない")

    ci = _ci_commands(consumers, repo_root, errors)
    identifiers: set[str] = set()
    generated_count = 0
    for entry in entries:
        if not isinstance(entry, dict):
            errors.append("lints の項目はオブジェクトで指定してください")
            continue
        identifier = entry.get("id")
        if not isinstance(identifier, str) or not identifier or identifier in identifiers:
            errors.append(f"lints の ID が空または重複: {identifier!r}")
            continue
        identifiers.add(identifier)
        script = entry.get("script")
        reference = entry.get("script_path")
        if not isinstance(script, str) or not isinstance(reference, str) or Path(reference).name != script or not (repo_root / reference).is_file():
            errors.append(f"{identifier}: script_path の実体が不在または script 名と不一致: {reference}")
        contexts = entry.get("contexts")
        if not isinstance(contexts, list) or not contexts or not all(
            value in ("generated", "ci") for value in contexts
        ):
            errors.append(f"{identifier}: contexts は generated または ci")
            continue
        generated = "generated" in contexts
        generated_count += generated
        _check_generated(identifier, entry.get("generated"), generated, errors)
        if "ci" in contexts:
            if not isinstance(script, str) or script not in ci:
                errors.append(f"ci: matrix 宣言 {script} が CI workflow の実行行に不在")
        elif not str(entry.get("ci_exclusion_reason", "")).strip():
            errors.append(f"{identifier}: ci_exclusion_reason が空です")
    if generated_count == 0:
        errors.append("生成物に適用する検査がありません")
    return errors


def self_test() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "check.py").write_text("check-generated / lint-matrix.json", encoding="utf-8")
        (root / "lint-a.py").touch()
        (root / "ci.yml").write_text("run: python3 lint-a.py\n", encoding="utf-8")
        matrix_path = root / "lint-matrix.json"
        entry = {
            "id": "a", "script": "lint-a.py", "script_path": "lint-a.py",
            "contexts": ["generated", "ci"], "generated": {"when": "always", "args": []},
        }
        matrix = {"version": 2, "consumers": {"generated": "check.py", "ci": ["ci.yml"]}, "lints": [entry]}
        matrix_path.write_text(json.dumps(matrix), encoding="utf-8")
        assert check_matrix(matrix_path, root) == []
        entry["generated"]["when"] = "unknown"
        matrix_path.write_text(json.dumps(matrix), encoding="utf-8")
        assert any("generated.when" in error for error in check_matrix(matrix_path, root))
        (root / "ci.yml").write_text("# run: python3 lint-a.py\n", encoding="utf-8")
        assert any("実行行に不在" in error for error in check_matrix(matrix_path, root))
    print("self-test: ok (3 cases)")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        return self_test()
    paths = [arg for arg in argv if not arg.startswith("--")]
    if not paths:
        print("usage: lint-matrix-sync.py <lint-matrix.json> | --self-test", file=sys.stderr)
        return 2
    errors = [error for path in paths for error in check_matrix(Path(path), Path.cwd())]
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print("OK: lint-matrix と生成物の検査設定・CI が整合")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
