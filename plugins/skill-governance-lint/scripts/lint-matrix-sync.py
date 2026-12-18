#!/usr/bin/env python3
# /// script
# name: lint-matrix-sync
# purpose: 生成物の検査設定と CI の実行行を lint-matrix.json に照らして検査する。
# inputs:
#   - argv: lint-matrix.json path or --self-test
#   - 読むファイル: 台帳、consumers.generated と consumers.ci が指すファイル、script-frontmatter の script_path（最上位の定数を AST で読むだけで、実行しない）
#   - 存在の確認: 各 script_path と、ci_scope.vendored_third_party のファイルと SHA-256（作業ディレクトリ基準）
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

import ast
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path


GENERATED_CONDITIONS = {
    "always", "governed-skill", "skill-loops", "skill-knowledge",
    "skill-task-graph", "build-trace", "governed-plugin",
}
GENERATED_ARGUMENTS = {"$document", "$skill", "$skills", "$target", "$manifest", "$trace", "$repo"}
FRONTMATTER_SCRIPT = Path(__file__).with_name("lint-script-frontmatter.py")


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


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _string_set(value: ast.expr | None) -> frozenset[str] | None:
    """リテラルと set/frozenset のコンストラクターだけを評価する。"""
    call = isinstance(value, ast.Call)
    if call:
        if (
            not isinstance(value.func, ast.Name) or value.func.id not in {"set", "frozenset"}
            or value.keywords or len(value.args) > 1
        ):
            return None
        if not value.args:
            return frozenset()
        value = value.args[0]
        if isinstance(value, ast.Call):
            return _string_set(value)
    try:
        items = ast.literal_eval(value)
    except (SyntaxError, ValueError):
        return None
    types = (set, tuple, list) if call else (set, tuple)
    if isinstance(items, types) and all(isinstance(item, str) for item in items):
        return frozenset(items)
    return None


def _string_set_constants(script: Path | None) -> dict[str, frozenset[str] | None]:
    """script の最上位で代入した名前と、その値の文字列集合を返す。実行はしない。"""
    try:
        tree = ast.parse(script.read_text(encoding="utf-8")) if script is not None else None
    except (OSError, UnicodeDecodeError, SyntaxError, ValueError):
        tree = None
    constants: dict[str, frozenset[str] | None] = {}
    for node in tree.body if tree is not None else []:
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign):
            targets, value = [node.target], node.value
        else:
            continue
        for target in targets:
            if isinstance(target, ast.Name):
                # 後の代入が勝つので、集合リテラルでない再代入があれば正本として扱わない。
                constants[target.id] = _string_set(value)
    return constants


def _check_ci_scope(identifier: str, scope: object, script: Path | None, repo_root: Path, errors: list[str]) -> None:
    """frontmatter の範囲は実行側と同じ契約で照合する。他の項目は説明文を持てる。"""
    if identifier != "script-frontmatter":
        if not _text(scope):
            errors.append(f"{identifier}: ci_scope は空でない説明文で指定してください")
        return
    frontmatter = runpy.run_path(str(FRONTMATTER_SCRIPT))
    try:
        _, files = frontmatter["validate_repo_scope"](scope, _string_set_constants(script))
    except (TypeError, ValueError) as exc:
        errors.append(f"{identifier}: {exc}")
        return
    for path, digest in sorted(files.items()):
        if not frontmatter["vendor_digest_matches"](repo_root / path, repo_root, digest):
            errors.append(f"{identifier}: vendored_third_party のファイルが不在か SHA-256 が不一致です: {path}")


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
        script_file = None
        if not isinstance(script, str) or not isinstance(reference, str) or Path(reference).name != script or not (repo_root / reference).is_file():
            errors.append(f"{identifier}: script_path の実体が不在または script 名と不一致: {reference}")
        else:
            script_file = repo_root / reference
        if identifier == "script-frontmatter" or "ci_scope" in entry:
            _check_ci_scope(identifier, entry.get("ci_scope"), script_file, repo_root, errors)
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
    if "lint-script-frontmatter.py" in ci and "script-frontmatter" not in identifiers:
        errors.append("script-frontmatter: CI が使う検査台帳の項目が不在です")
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
        entry["id"] = "script-frontmatter"
        entry["ci_scope"] = "構造化されていない検査範囲"
        matrix_path.write_text(json.dumps(matrix), encoding="utf-8")
        assert any("ci_scope は object" in error for error in check_matrix(matrix_path, root))
    print("self-test: ok (4 cases)")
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
