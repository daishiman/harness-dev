"""起動面の回帰契約。

script-launch-cases.jsonl は 1 行が 1 つの書き方で、行を 1 つ足せば書き方を足せる。欄は次のとおり。

- surface: 置く場所 (hooks.json の command、.mcp.json の command、SKILL.md、skills/*/prompts/* など)。
- form: 書き方の抜き書き。人が読むための欄で、試験は files から作る。
- files / links / modes: 試験の木に展開するファイル、symlink、権限。
- expect: 現行の終了コード、違反パス、状態。状態は detected (違反を検出)、unresolved (未解決)、
  excluded (対象外)、pass (通る)、inert (起動の指示でない文書) のどれか。
- shapes: 起動の形をした参照の数 (網の総数)。網は解析器の記録と全件で一致し、拾い直しは 0 件。
- covers: その行の期待値で検出する、起動位置・字句・網の規則の変異名。
- l8d: 9ffe4bd1 の検査器 (L8d) で --repo を実行した終了コードと違反パス。
- l8e: dd44f346 と、その時点で未追跡だった L8e の 5 本の検査器 (L8e) で実行した終了コードと違反パス。
- l8g・l8h: L8g と L8h (L8i の起点 2b2cb945 と未追跡の 6 本) の検査器で実行した終了コードと違反パス。記録だけで、試験は比べない。
- l8f_exception・l8i_exception: L8e の違反を保たない理由。L8e が誤って違反とした行に限り、試験が id の一覧を固定する。
- outside_reason: 文書に定めた除外 (CHANGELOG・README)。L8d の結果を保たなくてよい。
- l8d_note: L8d の結果を保たない理由。形は 2 つに限る (test_l8d_is_preserved)。
- note: その行を足した、または期待を変えた理由。現行が L8e と違う行には必ず付ける。

l8d・l8e を計り直すには、その版の lint-script-frontmatter.py、extract-script-launch-references.py、
lint-matrix.json、validate-hook-retirement.py、lint-vendored-ssot.py を元の相対位置で別ディレクトリに置く。
そこに置いた lint-script-frontmatter.py の絶対パスを SCRIPT_LAUNCH_L8D か SCRIPT_LAUNCH_L8E に指定して、
この試験を流す。通常の試験は、Git の履歴が無くても再現できるように記録した値を使う。
"""
import json
import hashlib
import os
import random
import runpy
import string
import subprocess
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest


PLUGIN = Path(__file__).resolve().parents[1]
CHECKOUT = PLUGIN.parents[1]
SCRIPT = PLUGIN / "scripts/lint-script-frontmatter.py"
EXTRACTOR = PLUGIN / "scripts/extract-script-launch-references.py"
VENDOR = CHECKOUT / "plugins/skill-intake/vendor/python/typing_extensions.py"
GOOD = (
    "#!/usr/bin/env python3\n# /// script\n# name: s\n# purpose: p\n# inputs: []\n# outputs: []\n"
    "# contexts: [E]\n# network: false\n# write-scope: none\n# dependencies: []\n# ///\n"
)
CASES = [json.loads(line) for line in Path(__file__).with_name("script-launch-cases.jsonl").read_text().splitlines()]
STATES = {"detected", "unresolved", "excluded", "pass", "inert"}
COMPARE = {"l8d": "SCRIPT_LAUNCH_L8D", "l8e": "SCRIPT_LAUNCH_L8E"}


@pytest.fixture(scope="module")
def lint():
    return runpy.run_path(str(SCRIPT))


def prepare_fixture(root, case):
    for name, content in case["files"].items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, str):
            path.write_text(content, encoding="utf-8")
        elif "good" in content:
            path.write_text(GOOD, encoding="utf-8")
        elif "vendor" in content:
            path.write_bytes(VENDOR.read_bytes() + content["vendor"].encode())
        else:
            path.write_bytes(bytes.fromhex(content["bytes"]))
    for name, target in case.get("links", {}).items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(target)
    for name, mode in case.get("modes", {}).items():
        (root / name).chmod(mode)


def outcome(exit_code, stdout):
    return {"exit": exit_code, "violations": [line.split(": ", 1)[0] for line in stdout.splitlines()]}


def run_repo(lint, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--repo"])
    current = lint["main"]()
    stdout, stderr = capsys.readouterr()
    return outcome(current, stdout), stderr


def scan_repo(lint):
    return lint["_prepare_repo"](Path("plugins"))[3]


def shaped(scan, candidate):
    last = candidate.line if candidate.last is None else candidate.last
    return any(candidate.line <= row <= last for row in scan.shapes[candidate.source])


def test_fixture_columns():
    ids = [case["id"] for case in CASES]
    assert len(ids) == len(set(ids))
    for case in CASES:
        assert case["surface"] and case["form"], case["id"]
        assert case["expect"]["status"] in STATES, case["id"]
        assert isinstance(case["shapes"], int) and case["shapes"] >= 0, case["id"]
        for column in COMPARE:
            assert set(case[column]) == {"exit", "violations"}, case["id"]
        current = {key: case["expect"][key] for key in ("exit", "violations")}
        if current != case["l8e"]:
            assert case.get("note") or case.get("l8d_note") or case.get("l8g"), case["id"]
        if case.get("outside_reason"):
            names = {Path(name).stem.lower() for name in case["files"]}
            assert names & {"readme", "changelog"}, case["id"]


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_script_frontmatter_launch_cases(lint, case, tmp_path, monkeypatch, capsys):
    prepare_fixture(tmp_path, case)
    monkeypatch.chdir(tmp_path)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    for column, variable in COMPARE.items():
        if linter := os.environ.get(variable):
            options = ["-X", f"pycache_prefix={sys.pycache_prefix}"] if sys.pycache_prefix else []
            previous = subprocess.run([sys.executable, "-I", *options, linter, "--repo"], check=False,
                                      capture_output=True, text=True)
            assert outcome(previous.returncode, previous.stdout) == case[column], previous.stderr
    check_case(lint, case, result, stderr)


def check_case(lint, case, result, stderr):
    """1 行の期待を、作業 dir に置いた fixture で確かめる。変異試験 (test_script_launch_mutations.py) も同じ判定を使う。"""
    expected = case["expect"]
    assert result == {key: expected[key] for key in ("exit", "violations")}, stderr
    if "reason" in case:
        assert case["reason"] in stderr
    scan = scan_repo(lint)
    partition = Counter()
    for row in scan.candidates:
        assert row.result and row.result.reason, row
        assert row.result.status in {"resolved", "unresolved", "excluded", "inert"}
        partition[row.source, row.result.status] += 1
        if row.result.status == "inert":
            # 起動の指示でない文書に移すのは、起動の形をした参照を含まない未解決だけ。
            assert not shaped(scan, row) and row.origin != "sweep" and not row.result.error, row
    assert scan.discovered.keys() == {source for source, _ in partition}
    counts = scan.counts()
    assert len(scan.candidates) == sum(counts.values())
    for source, total in scan.discovered.items():
        assert total == sum(partition[source, state] for state in counts)
    assert f"candidates={len(scan.candidates)}" in stderr

    # 網は解析器の記録と全件で一致する。fixture の書き方はどれも解析器が扱える。
    shapes = case["shapes"]
    assert scan.sweep_total == scan.sweep_matched == shapes
    assert not scan.recovered and not any(row.origin == "sweep" for row in scan.candidates)
    assert f"起動の形をした参照 (total={shapes} matched={shapes} recovered=0)" in stderr

    status = expected["status"]
    if status == "detected":
        assert result["exit"] == 1 and result["violations"]
    elif status == "unresolved":
        assert result["exit"] == 2 or counts["unresolved"] > 0
        assert "起動先未解決" in stderr or "実行される経路を読めません" in stderr
    elif status == "excluded":
        assert result["exit"] == 0 and counts["resolved"] == counts["unresolved"] == 0
    elif status == "pass":
        assert result["exit"] == 0 and counts["unresolved"] == 0
    else:
        assert counts["inert"] > 0
        assert counts["resolved"] == counts["unresolved"] == 0


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_l8d_is_preserved(case):
    """L8d が出した終了コードを下回らず、L8d の違反を今も出す。例外は文書に定めた除外と l8d_note だけ。"""
    if case.get("outside_reason"):
        return
    before, now = case["l8d"], case["expect"]
    if case.get("l8d_note"):
        # L8d の終了 2 が起動先の読み違いで、今は同じ書き方を違反として検出する。
        misread = before["exit"] == 2 and not before["violations"] and now["exit"] == 1 and now["violations"]
        # L8d が別の位置を指すと読んだ参照が、今は指す先の無い未解決 (終了 2) になる。
        relocated = before["exit"] == 1 and now["exit"] == 2
        runtime_cwd = before["exit"] == 2 and now["exit"] == 1 and now["status"] == "unresolved" and case.get("l8g")
        assert misread or relocated or runtime_cwd, case["id"]
        return
    assert now["exit"] >= before["exit"], case["id"]
    assert set(before["violations"]) <= set(now["violations"]), case["id"]


def test_l8e_is_preserved():
    exceptions = {case["id"] for case in CASES if case.get("l8f_exception")}
    assert exceptions == {
        "quoted-substitution-is-data", "quoted-redirect-is-data", "comment-is-data", "heredoc-quoted-is-data",
        "mcp-argv-is-not-shell", "r4-does-not-treat-command-arguments-as-shell-operators-1", "md-diff-is-data",
        "unsupported-with-missing-ref", "broken-quote-sweep", "r4-launch-surfaces-4",
    }
    # L8i 所見 4・5: L8e は作業 dir の移動 (cd …、詰めた -C) を読まず、プラグインのルートの同名を違反にしていた。
    # L8i 所見 7: 基準の分からない相対参照は、近い基準 (文書の skill の dir) で見つかったものだけが起動先。
    corrected = {case["id"] for case in CASES if case.get("l8i_exception")}
    assert corrected == {"l8i-label-cd", "l8i-hook-env-chdir-packed", "d-ambiguous"}
    exceptions |= corrected
    for case in CASES:
        if case["l8e"]["exit"] == 1:
            if case["id"] in {"l8h-command-query-v", "l8h-command-query-V"}:
                assert case["expect"]["status"] == "excluded" and case["shapes"] == 0
                continue
            assert case["expect"]["exit"] in {1, 2}, case["id"]
            if case["id"] not in exceptions:
                assert set(case["l8e"]["violations"]) <= set(case["expect"]["violations"]), case["id"]


def blind_runpy(lint, omitted=None):
    """解析器の記録と、その記録に伴う検査対象の追加を抑えて網を検証する。"""
    real = runpy

    class Runpy:
        @staticmethod
        def run_path(path, *args, **kwargs):
            namespace = real.run_path(path, *args, **kwargs)
            if Path(path).resolve() == EXTRACTOR:
                result = namespace["Result"]

                class Blind(namespace["LaunchScan"]):
                    recovering = 0

                    def resolve(self, plugin, path, **kwargs):
                        if omitted is None and not self.recovering:
                            # シェルの読み取りは続ける。Python は解析器から検査対象に追加させない。
                            if path in self.inventory and (
                                kwargs.get("shell") or path.suffix in namespace["SHELL_SUFFIXES"]
                                or namespace["interpreter"](path) in namespace["SHELLS"]
                            ):
                                return super().resolve(plugin, path, **kwargs)
                            return result("excluded", "試験: 解析器の検査対象から外す")
                        return super().resolve(plugin, path, **kwargs)

                    def module(self, plugin, base, module):
                        if omitted is None and not self.recovering:
                            return result("excluded", "試験: 解析器のモジュール検査を止める")
                        return super().module(plugin, base, module)

                    def argv(self, source, plugin, base, tokens, documented, bridge, variables, shell, prose,
                             view, chunk, start):
                        if omitted and omitted(chunk):
                            return result("excluded", "試験: 後半の起動を落とす"), base
                        return super().argv(source, plugin, base, tokens, documented, bridge, variables, shell,
                                            prose, view, chunk, start)

                    def sweep(self, source, plugin, view, base, first, argv=None, **kwargs):
                        if omitted is None:
                            for candidate in self.candidates[first:]:
                                if candidate.source == source and candidate.origin != "sweep":
                                    candidate.result = result("excluded", "試験: 解析器の分類をすべて対象外にする")
                        self.recovering += 1
                        try:
                            return super().sweep(source, plugin, view, base, first, argv, **kwargs)
                        finally:
                            self.recovering -= 1

                namespace["LaunchScan"] = Blind
            return namespace

    return Runpy


@pytest.mark.parametrize("case", [case for case in CASES if case["shapes"]], ids=lambda case: case["id"])
def test_sweep_is_independent_of_parser(lint, case, tmp_path, monkeypatch, capsys):
    prepare_fixture(tmp_path, case)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setitem(lint["_prepare_repo"].__globals__, "runpy", blind_runpy(lint))
    scan = scan_repo(lint)
    swept = [row for row in scan.candidates if row.origin == "sweep"]
    assert scan.sweep_total == len(swept) == sum(scan.recovered.values()) == case["shapes"]
    assert scan.sweep_matched == 0
    assert all(row.location and row.reference for row in swept)
    lint["_report_launches"](scan, scan.counts())
    stderr = capsys.readouterr().err
    for reason, number in scan.recovered.items():
        assert f"  拾い直し {number}: {reason}" in stderr
    listed = [line for line in stderr.splitlines() if "拾い直し: " in line]
    assert all(any(line.startswith(f"  {row.source}:{row.line}") for line in listed) for row in swept)


def without_key(mapping, key):
    return {name: value for name, value in mapping.items() if name != key}


def launch_rule_mutations(rules):
    for table, label in (("PROSE_WORD_CLASSES", "word-class"), ("PROSE_WORD_CHARACTERS", "word-character"),
                         ("WORD_QUOTES", "quote"), ("SWEEP_FORMS", "shape")):
        for row in sorted(rules[table]):
            values = rules[table]
            changed = without_key(values, row) if isinstance(values, dict) else values - {row}
            yield f"{label}:{row}", table, changed

    escapes = rules["WORD_ESCAPES"]
    modes = {"": "unquoted", '"': "double"}
    for char, syntax in escapes.items():
        yield f"escape:{char}", "WORD_ESCAPES", without_key(escapes, char)
        for mode, allowed in syntax.items():
            yield f"escape-mode:{modes[mode]}", "WORD_ESCAPES", {**escapes, char: without_key(syntax, mode)}
            for escaped in sorted(allowed or ()):
                yield (f"escape-char:{modes[mode]}:{escaped!r}", "WORD_ESCAPES",
                       {**escapes, char: {**syntax, mode: allowed - {escaped}}})

    position = rules["COMMAND_POSITION"]
    for section, label in (("assignments", "assignment"), ("controls", "control"), ("wrappers", "wrapper")):
        for row in position[section]:
            yield f"{label}:{row}", "COMMAND_POSITION", {**position, section: without_key(position[section], row)}
    for name, wrapper in position["wrappers"].items():
        for field, label in (("values", "value"), ("flags", "flag"), ("arguments", "argument"),
                             ("cwd_options", "cwd"), ("queries", "query")):
            values = getattr(wrapper, field)
            for value in values:
                changed = replace(wrapper, **{field: tuple(item for item in values if item != value)})
                if field == "values":
                    changed = replace(changed, flags=(*changed.flags, value))
                yield (f"{label}:{name}:{value}", "COMMAND_POSITION",
                       {**position, "wrappers": {**position["wrappers"], name: changed}})


def test_l8h_each_launch_rule_has_a_failing_case(lint, tmp_path, monkeypatch, capsys):
    mutations = {name: (table, mutated) for name, table, mutated in launch_rule_mutations(runpy.run_path(str(EXTRACTOR)))}
    covered = {name for case in CASES for name in case.get("covers", ())}
    assert mutations.keys() == covered
    witnesses = {}
    for case in CASES:
        if not case.get("covers"):
            continue
        repository = tmp_path / case["id"]
        prepare_fixture(repository, case)
        monkeypatch.chdir(repository)

        def agrees():
            result, stderr = run_repo(lint, monkeypatch, capsys)
            want = {key: case["expect"][key] for key in ("exit", "violations")}
            shapes = case["shapes"]
            return (result == want and f"total={shapes} matched={shapes} recovered=0" in stderr
                    and case.get("reason", "") in stderr)

        assert agrees(), case["id"]
        for name in case["covers"]:
            if name in witnesses:
                continue
            table, mutated = mutations[name]

            class MutatingLoader:
                @staticmethod
                def run_path(path, *args, **kwargs):
                    loaded = runpy.run_path(path, *args, **kwargs)
                    if Path(path).resolve() == EXTRACTOR:
                        loaded["launch_shapes"].__globals__[table] = mutated
                    return loaded

            with monkeypatch.context() as patch:
                patch.setitem(lint["_prepare_repo"].__globals__, "runpy", MutatingLoader)
                if not agrees():
                    witnesses[name] = case["id"]
    assert witnesses.keys() == mutations.keys(), f"変異を検出できない規則: {sorted(mutations.keys() - witnesses.keys())}"
    with capsys.disabled():
        for name, case in sorted(witnesses.items()):
            print(f"規則変異\t{name}\t{case}")


def missing_launches(count):
    return "".join(f"python3 ${{CLAUDE_PLUGIN_ROOT}}/scripts/missing{index}.py\n" for index in range(count))


def install_ledger(lint, capsys, monkeypatch):
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--repo", "--emit-unresolved-ledger"])
    assert lint["main"]() == 0
    path = lint["LEDGER_PATH"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(capsys.readouterr().out, encoding="utf-8")
    return path


def test_unresolved_list_is_limited(lint, tmp_path, monkeypatch, capsys):
    limit = lint["UNRESOLVED_LIST_LIMIT"]
    extra = 7
    prepare_fixture(tmp_path, {"files": {
        "plugins/p/scripts/active.py": {"good": True},
        "plugins/p/skills/s/SKILL.md": f"```bash\n{missing_launches(limit + extra)}```\n",
    }})
    monkeypatch.chdir(tmp_path)
    install_ledger(lint, capsys, monkeypatch)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result["exit"] == 0
    listed = [line for line in stderr.splitlines() if line.startswith("  plugins/p/skills/s/SKILL.md:")]
    assert len(listed) == limit
    assert f"一覧に出さなかった未解決の理由別 (lines={extra} unresolved={extra}):" in stderr


def test_unresolved_copies_are_bundled(lint, tmp_path, monkeypatch, capsys):
    files = {"plugins/p/scripts/active.py": {"good": True}}
    for name in ("a", "b", "c"):
        files[f"plugins/{name}/skills/s/SKILL.md"] = f"```bash\n{missing_launches(1)}```\n"
    twice = missing_launches(1).strip()
    files["plugins/a/skills/t/SKILL.md"] = f"```bash\n{twice}; {twice}\n```\n"
    prepare_fixture(tmp_path, {"files": files})
    monkeypatch.chdir(tmp_path)
    install_ledger(lint, capsys, monkeypatch)
    _, stderr = run_repo(lint, monkeypatch, capsys)
    bundled = [line for line in stderr.splitlines() if "(3 プラグイン)" in line]
    assert len(bundled) == 1 and bundled[0].startswith("  plugins/*/skills/s/SKILL.md:2 (3 プラグイン): ")
    assert "plugins/*/scripts/missing0.py" in bundled[0]
    # 1 つのファイルの同じ行の 2 件は、プラグインの数ではなく件数で書く。
    assert any(line.startswith("  plugins/a/skills/t/SKILL.md:2 (2 件): ") for line in stderr.splitlines())
    assert "プラグイン" not in next(line for line in stderr.splitlines() if "skills/t/SKILL.md" in line)


ACTIVE = "plugins/p/scripts/active.py"
SAMPLE = "plugins/p/tests/sample.py"
SKILL = "plugins/p/skills/s/SKILL.md"
HOOK = "plugins/p/hooks/hooks.json"
ROOT_SAMPLE = "${CLAUDE_PLUGIN_ROOT}/tests/sample.py"
CACHE = "plugins/harness-creator/skills/ref-yaml-spec-fetcher/references/yaml-spec-cache.md"


def test_sweep_claims_each_occurrence_and_recovers_its_header(lint, tmp_path, monkeypatch, capsys):
    text = (
        'echo "$(python3 ' + ROOT_SAMPLE + ')"; python3 ' + ROOT_SAMPLE + '\n'
        'cd "${CLAUDE_PLUGIN_ROOT}/skills/a" && echo "$(python3 ./tests/sample.py)"; '
        'cd "${CLAUDE_PLUGIN_ROOT}/skills/b" && python3 -I ./tests/sample.py'
    )
    missing = "plugins/p/skills/b/tests/sample.py"
    raw = json.dumps({"hooks": [{"command": text}]}, indent=2)
    prepare_fixture(tmp_path, {"files": {
        ACTIVE: {"good": True}, SAMPLE: {"good": True}, HOOK: raw,
        "plugins/p/skills/a/tests/sample.py": {"good": True}, missing: "pass\n",
    }})
    monkeypatch.chdir(tmp_path)
    original = scan_repo(lint)
    assert original.sweep_total == original.sweep_matched == 4
    candidates = [row for row in original.candidates if row.result.ref == ROOT_SAMPLE and row.source == Path(HOOK)]
    assert len(candidates) == 2
    line = next(line for line in raw.splitlines() if ROOT_SAMPLE in line)
    starts = [line.index(ROOT_SAMPLE), line.rindex(ROOT_SAMPLE)]
    assert [row.location for row in candidates] == [(4, start + 1, 4, start + len(ROOT_SAMPLE) + 1) for start in starts]

    def omit_second(chunk):
        return (chunk.text.startswith("python3 " + ROOT_SAMPLE) and chunk.starts[0] > raw.index("; python3 "))

    monkeypatch.setitem(lint["_prepare_repo"].__globals__, "runpy", blind_runpy(lint, omit_second))
    partial = scan_repo(lint)
    assert partial.sweep_total == 4 and partial.sweep_matched == 3
    recovered = [row for row in partial.candidates if row.origin == "sweep"]
    assert [(row.location, row.reference) for row in recovered] == [(candidates[1].location, ROOT_SAMPLE)]

    monkeypatch.setitem(lint["_prepare_repo"].__globals__, "runpy",
                        blind_runpy(lint, lambda chunk: chunk.text.startswith("python3 -I ./tests/")))
    distinct = scan_repo(lint)
    assert distinct.sweep_total == 4 and distinct.sweep_matched == 3
    recovered = [row for row in distinct.candidates if row.origin == "sweep"]
    assert [(row.reference, row.result.reason) for row in recovered] == [("./tests/sample.py", missing)]
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": [missing]}, stderr


@pytest.mark.parametrize(("command", "target"), [
    (f'検証: python3 "${{CLAUDE_PLUGIN_ROOT}}/tests/space name.py"', "plugins/p/tests/space name.py"),
    (f"検証: A=1 {ROOT_SAMPLE}", SAMPLE),
    (f"検証: >output 2>&1 <input {ROOT_SAMPLE}", SAMPLE),
    (f'検証: eval "{ROOT_SAMPLE}"', SAMPLE),
    (f'検証: eval "python3 -I" "{ROOT_SAMPLE}"', SAMPLE),
    ("検証: pipx run ./tests/sample.py", SAMPLE),
    ("検証: uvx ./tests/sample.py", SAMPLE),
    (f"検証: uv run --no-project {ROOT_SAMPLE}", SAMPLE),
    (f"検証: bash {ROOT_SAMPLE}", SAMPLE),
], ids=["quoted-space", "assignment", "redirects", "eval", "eval-args", "pipx", "uvx", "uv", "shell"])
def test_sweep_shell_forms(command, target, lint, tmp_path, monkeypatch, capsys):
    prepare_fixture(tmp_path, {"files": {
        ACTIVE: {"good": True}, target: "pass\n", "plugins/p/SKILL.md": command,
    }})
    monkeypatch.chdir(tmp_path)
    scan = scan_repo(lint)
    assert scan.sweep_total == scan.sweep_matched == 1
    assert not scan.recovered
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": [target]}, stderr


@pytest.mark.parametrize("substitution", [
    ': "${VAR:-$(python3 ${CLAUDE_PLUGIN_ROOT}/tests/runner)}"',
    'echo "`python3 ${CLAUDE_PLUGIN_ROOT}/tests/runner`"',
], ids=["parameter-default", "backticks"])
def test_builtin_substitution_reaches_extensionless_python(substitution, lint, tmp_path, monkeypatch, capsys):
    target = "plugins/p/tests/runner"
    prepare_fixture(tmp_path, {"files": {
        ACTIVE: {"good": True}, target: "pass\n", HOOK: json.dumps({"command": substitution}),
    }})
    monkeypatch.chdir(tmp_path)
    scan = scan_repo(lint)
    assert scan.sweep_total == 0
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": [target]}, stderr


@pytest.mark.parametrize(("command", "reference", "reason"), [
    ('eval "$COMMAND ${CLAUDE_PLUGIN_ROOT}/tests/sample.py"', "$COMMAND", "eval の引数が実行時に決まります"),
    ('python3 "$(dirname "$0")/x.py"', '$(dirname "$0")/x.py', "スクリプト自身の位置に依存するパス"),
    ('python3 "$ROOT"/x.py', "$ROOT/x.py", "実行時の変数または展開に依存するパス"),
    ('python3 -c \'import runpy; runpy.run_path("x.py")\'', "x.py", "Python -c の runpy.run_path の実行時パス"),
], ids=["dynamic-eval", "dirname", "variable", "runpy"])
def test_dynamic_reference_reasons(command, reference, reason, lint, tmp_path, monkeypatch, capsys):
    prepare_fixture(tmp_path, {"files": {ACTIVE: {"good": True}, HOOK: json.dumps({"command": command})}})
    monkeypatch.chdir(tmp_path)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": []}
    assert any(reference in line and reason in line for line in stderr.splitlines() if "新しい未解決" in line), stderr


@pytest.mark.parametrize(("name", "body"), [
    ("commands/x.md", '!`python3 ./tests/sample.py`'),
    ("commands/x.md", '```bash\npython3 ./tests/sample.py\n```'),
    ("skills/s/prompts/x.md", '```sh\npython3 ./tests/sample.py\n```'),
    ("skills/s/references/x.md", '`python3 ./tests/sample.py`'),
    ("hooks/hooks.json", json.dumps({"command": "python3 ./tests/sample.py"})),
    (".mcp.json", json.dumps({"s": {"command": "python3", "args": ["./tests/sample.py"]}})),
], ids=["bang", "command-fence", "prompt-fence", "inline", "hook", "mcp"])
def test_runtime_cwd_candidates_and_missing(name, body, lint, tmp_path, monkeypatch, capsys):
    source = Path("plugins/p") / name
    local = source.parent / "tests/sample.py"
    prepare_fixture(tmp_path, {"files": {ACTIVE: {"good": True}, str(source): body}})
    monkeypatch.chdir(tmp_path)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": []}
    assert "実行時の dir に依存するパス" in stderr
    prepare_fixture(tmp_path, {"files": {SAMPLE: "pass\n", str(local): "pass\n"}})
    result, stderr = run_repo(lint, monkeypatch, capsys)
    # L8i 所見 7: 近い基準 (プラグインのルート) の SAMPLE だけが起動先。文書の dir の写しは、
    # 検査の母集団にあれば母集団として検査し、hooks/tests のように母集団の外なら検査しない。
    population = {SAMPLE} | (set() if name == "hooks/hooks.json" else {str(local)})
    assert result == {"exit": 1, "violations": sorted(population)}, stderr


def test_document_references_keep_three_bases(lint, tmp_path, monkeypatch, capsys):
    document = "plugins/p/skills/s/references/x.md"
    scripts = {
        "plugins/p/tests/repo.py": "pass\n",
        "plugins/p/skills/s/references/tests/doc.py": "pass\n",
        "plugins/p/skills/s/tests/skill.py": "pass\n",
    }
    body = "python3 plugins/p/tests/repo.py\npython3 ./tests/doc.py\npython3 tests/skill.py\n"
    prepare_fixture(tmp_path, {"files": {ACTIVE: {"good": True}, document: body, **scripts}})
    monkeypatch.chdir(tmp_path)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": sorted(scripts)}, stderr


def test_manual_cli_and_antigravity_packaging_have_explicit_bases(lint, tmp_path, monkeypatch, capsys):
    manual = "plugins/skill-intake/references/execution-contract.md"
    packaging = "plugins/harness-creator/references/antigravity-packaging.md"
    cross_check = "plugins/skill-intake/scripts/cross_check.py"
    bridge = "plugins/harness-creator/scripts/antigravity-hook-bridge.py"
    # 実際の変更禁止文書の該当行を使い、テスト専用の相対表記を作らない。
    prepare_fixture(tmp_path, {"files": {
        manual: (CHECKOUT / manual).read_text().splitlines()[27],
        packaging: (CHECKOUT / packaging).read_text().splitlines()[28],
        cross_check: {"good": True}, bridge: {"good": True},
    }})
    monkeypatch.chdir(tmp_path)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 0, "violations": []}, stderr
    assert {Path(cross_check), Path(bridge)} <= scan_repo(lint).targets


def test_document_can_declare_cwd(lint, tmp_path, monkeypatch, capsys):
    prepare_fixture(tmp_path, {"files": {
        ACTIVE: {"good": True}, SAMPLE: "pass\n",
        SKILL: "cwd: リポジトリのルート\n\n```sh\npython3 ./plugins/p/tests/sample.py\n```\n",
    }})
    monkeypatch.chdir(tmp_path)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": [SAMPLE]}, stderr


def test_new_and_stale_ledger_entries_fail_beyond_display_limit(lint, tmp_path, monkeypatch, capsys):
    prepare_fixture(tmp_path, {"files": {ACTIVE: {"good": True}, SKILL: missing_launches(100)}})
    monkeypatch.chdir(tmp_path)
    ledger = install_ledger(lint, capsys, monkeypatch)
    baseline = json.loads(ledger.read_text())
    assert len(baseline["entries"]) == 100
    assert run_repo(lint, monkeypatch, capsys)[0]["exit"] == 0
    Path(SKILL).write_text("\n" + missing_launches(101))  # 行番号のずれは台帳を変えない。
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result["exit"] == 1
    assert "known=100 new=1 stale=0" in stderr
    assert f"新しい未解決 {SKILL}:102:" in stderr and "scripts/missing100.py" in stderr
    Path(SKILL).write_text(missing_launches(100))
    removed = baseline["entries"].pop()
    ledger.write_text(json.dumps(baseline))
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result["exit"] == 1 and "known=99 new=1 stale=0" in stderr and removed["reference"] in stderr
    baseline["entries"].extend([removed, {**removed, "reference": "obsolete.py"}])
    ledger.write_text(json.dumps(baseline))
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result["exit"] == 1 and "known=100 new=0 stale=1" in stderr
    assert f"台帳にだけある未解決 {SKILL}: obsolete.py" in stderr


def test_generated_cache_requires_digest_and_never_inerts_launch_shapes(lint, tmp_path, monkeypatch, capsys):
    base = "python3\n"  # 起動先を持たない例は索引と一致するときだけ inert。
    shaped = 'python3 -m review_module_does_not_exist\npython3 "$ROOT"/x.py\n'
    index = Path(CACHE).with_name("yaml-spec-index.json")
    prepare_fixture(tmp_path, {"files": {
        ACTIVE: {"good": True}, CACHE: "```bash\n" + base + "```\n",
    }})
    monkeypatch.chdir(tmp_path)
    cache = Path(CACHE)

    def index_cache():
        index.write_text(json.dumps({"cache": cache.name, "cache_sha256": hashlib.sha256(cache.read_bytes()).hexdigest()}))

    index_cache()
    install_ledger(lint, capsys, monkeypatch)
    assert run_repo(lint, monkeypatch, capsys)[0]["exit"] == 0
    assert scan_repo(lint).counts()["inert"] == 1
    cache.write_text("```bash\n" + base + shaped + "```\n")
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result["exit"] == 1 and scan_repo(lint).counts()["inert"] == 0
    assert "review_module_does_not_exist" in stderr and "$ROOT/x.py" in stderr
    index_cache()
    scan = scan_repo(lint)
    assert scan.counts()["inert"] == 1 and scan.counts()["unresolved"] == 2 and scan.sweep_total == 2


def test_l8h_unresolved_ledger_counts_occurrences(lint, tmp_path, monkeypatch, capsys):
    prompt = "plugins/p/skills/s/prompts/R1.md"
    base = "```bash\npython3 scripts/run.py\n```\n"
    extra = "\n手順2\n```bash\npython3 scripts/run.py --apply\n```\n"
    prepare_fixture(tmp_path, {"files": {ACTIVE: {"good": True}, prompt: base}})
    monkeypatch.chdir(tmp_path)
    ledger = install_ledger(lint, capsys, monkeypatch)
    assert json.loads(ledger.read_text())["entries"][0]["count"] == 1
    assert run_repo(lint, monkeypatch, capsys)[0]["exit"] == 0

    Path(prompt).write_text("\n" + base + extra)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": []}, stderr
    assert f"台帳との件数差 {prompt}: scripts/run.py" in stderr
    assert "(ledger=1 current=2)" in stderr

    install_ledger(lint, capsys, monkeypatch)
    Path(prompt).write_text(base)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": []}, stderr
    assert "(ledger=2 current=1)" in stderr


@pytest.mark.parametrize("count", [0, -1, True, "1", 1.5, None])
def test_l8h_ledger_requires_positive_integer_count(count, lint, tmp_path, monkeypatch, capsys):
    prepare_fixture(tmp_path, {"files": {ACTIVE: {"good": True}, SKILL: missing_launches(1)}})
    monkeypatch.chdir(tmp_path)
    ledger = install_ledger(lint, capsys, monkeypatch)
    data = json.loads(ledger.read_text())
    data["entries"][0]["count"] = count
    ledger.write_text(json.dumps(data))
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result["exit"] == 2 and "台帳の項目が不正" in stderr


def test_l8h_inert_additions_fail_even_with_updated_index(lint, tmp_path, monkeypatch, capsys):
    cache = Path(CACHE)
    index = cache.with_name("yaml-spec-index.json")
    prepare_fixture(tmp_path, {"files": {ACTIVE: {"good": True}, CACHE: ""}})
    monkeypatch.chdir(tmp_path)

    def regenerate(commands, addition=""):
        cache.write_text("```bash\n" + commands + "```\n" + addition)
        index.write_text(json.dumps({"cache": cache.name, "cache_sha256": hashlib.sha256(cache.read_bytes()).hexdigest()}))

    dynamic = 'python3 "$X"\n'
    regenerate("python3\n")
    install_ledger(lint, capsys, monkeypatch)
    assert run_repo(lint, monkeypatch, capsys)[0]["exit"] == 0
    regenerate("python3\n", dynamic)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": []}
    assert "inert=2" in stderr and "新しい inert " in stderr and "$X" in stderr

    ledger = install_ledger(lint, capsys, monkeypatch)
    regenerate("python3\n" + dynamic, dynamic)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": []}
    assert f"台帳との件数差 {CACHE}: $X " in stderr and "(ledger=1 current=2)" in stderr
    updated = [row for row in json.loads(install_ledger(lint, capsys, monkeypatch).read_text())["entries"] if row["reference"] == "$X"]
    assert len(updated) == 1 and updated[0]["count"] == 2
    emitted = ledger.read_bytes()
    assert run_repo(lint, monkeypatch, capsys)[0]["exit"] == 0
    assert install_ledger(lint, capsys, monkeypatch).read_bytes() == emitted


def test_l8h_runtime_relative_prefers_near_base_even_with_old_ledger(lint, tmp_path, monkeypatch, capsys):
    """L8i 所見 7 で期待を訂正。近い基準 (文書の skill の dir) にあるファイルだけを起動先にする。"""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    first = "plugins/p/skills/s/tests/helper.py"
    second = "plugins/p/skills/t/tests/helper.py"
    prepare_fixture(tmp_path, {"files": {
        ACTIVE: {"good": True}, ".gitignore": "plugins/p/skills/ignored/\n",
        "plugins/p/skills/s/prompts/R1.md": "```sh\npython3 tests/helper.py\n```\n",
    }})
    monkeypatch.chdir(tmp_path)
    install_ledger(lint, capsys, monkeypatch)
    assert run_repo(lint, monkeypatch, capsys)[0]["exit"] == 0
    prepare_fixture(tmp_path, {"files": {
        first: "pass\n", second: "pass\n", "plugins/p/skills/ignored/tests/helper.py": "pass\n",
        "plugins/p/skills/t/tests/xtests/helper.py": "pass\n", "plugins/q/skills/s/tests/helper.py": "pass\n",
    }})
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": [first]}, stderr
    assert "stale=1" in stderr and "unresolved=0" in stderr
    prepare_fixture(tmp_path, {"files": {first: {"good": True}, second: {"good": True}}})
    install_ledger(lint, capsys, monkeypatch)
    assert run_repo(lint, monkeypatch, capsys)[0]["exit"] == 0


def test_l8i_near_base_ignored_launch_is_a_violation(lint, tmp_path, monkeypatch, capsys):
    """所見 7: 近い基準で見つかったファイルが Git で無視されていれば、遠くの追跡されたファイルで代えずに違反にする。"""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    near = "plugins/p/skills/a/scripts/gen.py"
    prepare_fixture(tmp_path, {"files": {
        ACTIVE: {"good": True}, ".gitignore": f"/{near}\n", near: "pass\n",
        "plugins/p/skills/a/SKILL.md": "`python3 scripts/gen.py` を実行する。\n",
        "plugins/p/skills/b/scripts/gen.py": {"good": True},
    }})
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--repo"])
    assert lint["main"]() == 1
    stdout, stderr = capsys.readouterr()
    source = "plugins/p/skills/a/SKILL.md:1:10-1:24"
    assert stdout.splitlines() == [f"{near}: {lint['IGNORED_VIOLATION']} (起動元: {source})"], stderr


def test_l8i_suffix_candidates_follow_the_population_definition(lint, tmp_path, monkeypatch, capsys):
    """所見 7: 近い基準で見つからないときの末尾の一致は、検査の母集団の外 (tests の下) を候補にしない。

    外す dir は _plan_repo と同じ定義 (_outside_population) から来るので、母集団の定義を変えると候補も同じに変わる。
    """
    fixture = "plugins/p/skills/b/tests/fixtures/scripts/run.py"
    prepare_fixture(tmp_path, {"files": {
        ACTIVE: {"good": True}, fixture: "pass\n",
        "plugins/p/skills/a/SKILL.md": "```sh\npython3 scripts/run.py\n```\n",
    }})
    monkeypatch.chdir(tmp_path)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": []}, stderr
    assert "scripts/run.py [実行時の dir に依存するパス]" in stderr
    assert [row.result.status for row in scan_repo(lint).candidates] == ["unresolved"]
    scope = lint["_repo_scope"]
    # runpy が返すのは写しなので、関数が読む名前空間を差し替える。
    monkeypatch.setitem(lint["_prepare_repo"].__globals__, "_repo_scope", lambda matrix: ({"vendor"}, scope(matrix)[1]))
    assert [row.result.reason for row in scan_repo(lint).candidates] == [fixture]
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": [fixture]}, stderr


SURFACE_FORMS = {
    "hook": lambda body: (HOOK, json.dumps({"hooks": {"Stop": [{"hooks": [{"type": "command", "command": body}]}]}})),
    "シェルの囲み": lambda body: (SKILL, f"```sh\n{body}\n```\n"),
    "行内コード": lambda body: (SKILL, f"`{body}`\n"),
    "ラベル付きの地の文": lambda body: (SKILL, f"検証: {body}\n"),
    "diff の囲み": lambda body: (SKILL, f"```diff\n+{body}\n```\n"),
}
LOCAL_SAMPLE = "plugins/p/skills/s/tests/sample.py"


def surface_outcomes(lint, body, files, tmp_path, monkeypatch, capsys):
    """同じ起動を各面に置き、終了値・違反・resolved と unresolved の数を面ごとに返す。"""
    outcomes = {}
    for index, (surface, form) in enumerate(SURFACE_FORMS.items()):
        source, text = form(body)
        root = tmp_path / f"surface-{index}"
        prepare_fixture(root, {"files": {ACTIVE: {"good": True}, SAMPLE: "pass\n", **files, source: text}})
        monkeypatch.chdir(root)
        result, stderr = run_repo(lint, monkeypatch, capsys)
        summary = next(line for line in stderr.splitlines() if line.startswith("起動候補 ("))
        counts = dict(item.split("=") for item in summary[summary.index("(") + 1:-1].split())
        outcomes[surface] = (result["exit"], tuple(result["violations"]), int(counts["resolved"]),
                             int(counts["unresolved"]))
    return outcomes


@pytest.mark.parametrize(("body", "files", "expected"), [
    (f"python3 {ROOT_SAMPLE}", {}, (1, (SAMPLE,), 1, 0)),
    ('python3 "$X"', {}, (1, (), 0, 1)),
    (f">/dev/null {ROOT_SAMPLE}", {}, (1, (SAMPLE,), 1, 0)),
    (f"nice -n5 {ROOT_SAMPLE}", {}, (1, (SAMPLE,), 1, 0)),
    (f"nice -- {ROOT_SAMPLE}", {}, (1, (SAMPLE,), 1, 0)),
    (f"timeout -- 5 {ROOT_SAMPLE}", {}, (1, (SAMPLE,), 1, 0)),
    (f"sudo {ROOT_SAMPLE}", {}, (1, (), 0, 1)),
    ("env -C ${CLAUDE_PLUGIN_ROOT}/skills/s python3 tests/sample.py", {LOCAL_SAMPLE: "pass\n"},
     (1, (LOCAL_SAMPLE,), 1, 0)),
    ("cd ${CLAUDE_PLUGIN_ROOT}/skills/s && python3 tests/sample.py", {LOCAL_SAMPLE: "pass\n"},
     (1, (LOCAL_SAMPLE,), 1, 0)),
    (f"gtimeout 5 {ROOT_SAMPLE}", {}, (1, (), 0, 1)),
    (f"stdbuf -oL {ROOT_SAMPLE}", {}, (1, (), 0, 1)),
    (f"builtin exec {ROOT_SAMPLE}", {}, (1, (), 0, 1)),
    ("cd ${CLAUDE_PLUGIN_ROOT}/../.. && python3 plugins/p/tests/sample.py", {}, (1, (), 0, 2)),
], ids=["static", "dynamic", "redirect", "packed-option", "nice-dashdash", "timeout-dashdash", "sudo", "env-chdir",
        "cd", "gtimeout", "stdbuf", "builtin-exec", "cd-outside"])
def test_l8i_each_surface_reads_the_same_launch(body, files, expected, lint, tmp_path, monkeypatch, capsys):
    """所見 1・3・4・5・6: 囲み・hook・行内コード・ラベル付きの地の文・diff の囲みで、同じ起動は同じ結果になる。"""
    outcomes = surface_outcomes(lint, body, files, tmp_path, monkeypatch, capsys)
    assert set(outcomes.values()) == {expected}, outcomes


def test_l8i_unknown_prefix_words_are_unresolved_on_every_surface(lint, tmp_path, monkeypatch, capsys):
    """所見 6: 表にない英字の語を前に置いたスクリプトのパスは、どの面でも未解決になり、台帳に無ければ終了 1。"""
    extractor = runpy.run_path(str(EXTRACTOR))
    position = extractor["COMMAND_POSITION"]
    # 表に名のある語を除く。起点の版で試験を走らせても API の差 (KeyError) で落ちないよう、無い表は空とみなす。
    known = ({*position["controls"], *position["wrappers"],
              *(word for table in ("BUILTINS", "SHELLS", "NOT_LAUNCH_COMMANDS", "SOURCE_COMMANDS", "DYNAMIC_COMMANDS")
                for word in extractor.get(table, ()))}
             | {"cd", "eval", "uv", "uvx", "pipx", "builtin", "python", "python3"})
    generator = random.Random(20261216)
    words = []
    while len(words) < 4:
        word = "".join(generator.choice(string.ascii_lowercase) for _ in range(generator.randint(3, 8)))
        if word not in known and not extractor["PYTHON"].match(word):
            words.append(word)
    for word in words:
        outcomes = surface_outcomes(lint, f"{word} {ROOT_SAMPLE}", {}, tmp_path / word, monkeypatch, capsys)
        assert set(outcomes.values()) == {(1, (), 0, 1)}, (word, outcomes)


@pytest.mark.parametrize("reference,files", [
    ("${CLAUDE_PLUGIN_ROOT}/tests/missing.py", {}),
    ('"${CLAUDE_PLUGIN_ROOT}/tests/sample name.py"', {"plugins/p/tests/sample name.py": "pass\n"}),
])
def test_l8j_path_sweep_counts_explicit_missing_and_quoted_paths(reference, files, lint, tmp_path, monkeypatch, capsys):
    outcomes = surface_outcomes(lint, f"qzxv {reference}", files, tmp_path, monkeypatch, capsys)
    assert set(outcomes.values()) == {(1, (), 0, 1)}, outcomes


@pytest.mark.parametrize("addition", [
    '```diff\n+python3 "$X"\n```\n', '```patch\n-bash "$X"\n```\n', '```diff\n python3 "$X"\n```\n',
], ids=["diff-plus", "patch-minus", "diff-context"])
def test_l8i_inert_document_counts_dynamic_diff_lines(addition, lint, tmp_path, monkeypatch, capsys):
    """所見 1: inert の文書に足した diff・patch の囲みの動的な起動も、新しい inert として数える。"""
    cache = Path(CACHE)
    index = cache.with_name("yaml-spec-index.json")
    prepare_fixture(tmp_path, {"files": {ACTIVE: {"good": True}, CACHE: ""}})
    monkeypatch.chdir(tmp_path)

    def regenerate(text):
        cache.write_text(text)
        index.write_text(json.dumps({"cache": cache.name, "cache_sha256": hashlib.sha256(cache.read_bytes()).hexdigest()}))

    regenerate("```bash\npython3\n```\n")
    install_ledger(lint, capsys, monkeypatch)
    assert run_repo(lint, monkeypatch, capsys)[0]["exit"] == 0
    regenerate("```bash\npython3\n```\n" + addition)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": []}, stderr
    assert "新しい inert " in stderr and "$X" in stderr


@pytest.mark.parametrize(("command", "place"), [
    ("cd ${CLAUDE_PLUGIN_ROOT}/../.. && python3 plugins/p/tests/sample.py", "リポジトリのルート"),
    ('cd "${CLAUDE_PLUGIN_ROOT}/skills/s/scripts/../../../../.." && python3 x.py', "リポジトリのルート"),
    ("cd ${CLAUDE_PLUGIN_ROOT}/.. && python3 p/tests/sample.py", "plugins"),
    ("cd /tmp && python3 x.py", "/tmp"),
], ids=["dotdot", "strict-validate", "plugins", "absolute"])
def test_l8i_cd_outside_plugin_names_the_destination(command, place, lint, tmp_path, monkeypatch, capsys):
    """所見 16: 行き先が静的に決まりプラグインの外なら、作業 dir を特定できないのではなく、外へ出たことを理由にする。"""
    # bash の cd は .. の前の dir が実在しないと失敗するので、scripts の dir を置く (実ツリーの run-plugin-validate-strict.sh と同じ形)。
    prepare_fixture(tmp_path, {"files": {ACTIVE: {"good": True}, SAMPLE: "pass\n", "plugins/p/skills/s/scripts/.gitkeep": "",
                                         HOOK: json.dumps({"command": command})}})
    monkeypatch.chdir(tmp_path)
    reasons = [row.result.reason for row in scan_repo(lint).candidates if row.result.status == "unresolved"]
    words = command.split(" && ")[0]
    outside = ("作業ディレクトリがプラグインの外へ移り、以後の相対パスをプラグインの中で解決できません "
               f"(移動先: {place}; {words.replace(chr(34), '')})")
    assert outside in reasons, reasons
    assert not any("作業ディレクトリを特定できません" in reason for reason in reasons)


def test_l8i_cd_to_unknown_directory_is_still_unknown(lint, tmp_path, monkeypatch, capsys):
    prepare_fixture(tmp_path, {"files": {ACTIVE: {"good": True}, HOOK: json.dumps({"command": 'cd "$X" && python3 x.py'})}})
    monkeypatch.chdir(tmp_path)
    reasons = [row.result.reason for row in scan_repo(lint).candidates if row.result.status == "unresolved"]
    assert any(reason.startswith("作業ディレクトリを特定できません") for reason in reasons), reasons


@pytest.mark.parametrize("change", ["same-row", "different-count", "outside-plugins", "dotdot"])
def test_l8i_ledger_rejects_duplicates_and_invalid_sources(change, lint, tmp_path, monkeypatch, capsys):
    """所見 12: 台帳の同じ項目が 2 行あれば (count が違っても)、後勝ちにせず終了 2 にする。"""
    prepare_fixture(tmp_path, {"files": {ACTIVE: {"good": True}, SKILL: missing_launches(1)}})
    monkeypatch.chdir(tmp_path)
    ledger = install_ledger(lint, capsys, monkeypatch)
    data = json.loads(ledger.read_text())
    row = data["entries"][0]
    if change == "same-row":
        data["entries"].append(dict(row))
    elif change == "different-count":
        data["entries"].append({**row, "count": row["count"] + 1})
    elif change == "outside-plugins":
        data["entries"].append({**row, "source": "elsewhere/SKILL.md"})
    else:
        data["entries"].append({**row, "source": "plugins/p/../p/skills/s/SKILL.md"})
    ledger.write_text(json.dumps(data))
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result["exit"] == 2 and "台帳の重複または無効な文書パス" in stderr, stderr


def test_repo_inventory_uses_git_ignore_and_position_based_tests(lint, tmp_path, monkeypatch, capsys):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    paths = {
        "plugins/p/vendor/cache/ignored.py": "pass\n",
        "plugins/p/vendor/cache/SKILL.md": f"python3 {ROOT_SAMPLE}\n",
        "plugins/p/vendor/cache/tracked.py": "pass\n",
        "plugins/p/scripts/untracked.py": "pass\n",
        "plugins/p/skills/tests/scripts/tool.py": "pass\n",
        "plugins/p/scripts/tests/fixture.py": "pass\n",
    }
    prepare_fixture(tmp_path, {"files": {
        ACTIVE: {"good": True}, SAMPLE: "pass\n", ".gitignore": "plugins/p/vendor/cache/\n", **paths,
    }})
    assert subprocess.run(["git", "-C", str(tmp_path), "add", "-f", "plugins/p/vendor/cache/tracked.py"]).returncode == 0
    monkeypatch.chdir(tmp_path)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert not "ファイルシステムから" in stderr
    assert result == {"exit": 1, "violations": [
        "plugins/p/scripts/untracked.py", "plugins/p/skills/tests/scripts/tool.py", "plugins/p/vendor/cache/tracked.py",
    ]}, stderr
    assert scan_repo(lint).sweep_total == 0


def test_l8h_git_inventory_preserves_broken_symlink(lint, tmp_path, monkeypatch):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    link = "plugins/p/tests/broken.py"
    prepare_fixture(tmp_path, {"files": {ACTIVE: {"good": True}}, "links": {link: "./missing.py"}})
    subprocess.run(["git", "-C", str(tmp_path), "add", "--", link], check=True)
    monkeypatch.chdir(tmp_path)
    assert Path(link) in scan_repo(lint).inventory


def test_l8h_shell_words_keep_punctuation_and_count_comment_examples(lint, tmp_path, monkeypatch, capsys):
    target = "plugins/p/tests/sample：name.py"
    commands = f'# {{"command": "{ROOT_SAMPLE}"}}\npython3 ${{CLAUDE_PLUGIN_ROOT}}/tests/sample：name.py'
    prepare_fixture(tmp_path, {"files": {
        ACTIVE: {"good": True}, SAMPLE: "pass\n", target: "pass\n", HOOK: json.dumps({"command": commands}),
    }})
    monkeypatch.chdir(tmp_path)
    result, stderr = run_repo(lint, monkeypatch, capsys)
    assert result == {"exit": 1, "violations": [SAMPLE, target]}, stderr
    assert "total=2 matched=2 recovered=0" in stderr


def test_vendor_digest_generation_and_check(lint, monkeypatch, tmp_path, capsys):
    import hashlib
    import shutil

    path = Path("plugins/test/vendor/pkg/dependency.py")
    (tmp_path / path).parent.mkdir(parents=True)
    (tmp_path / path).write_bytes(b"value = 1\r\n")
    script = tmp_path / SCRIPT.relative_to(CHECKOUT)
    script.parent.mkdir(parents=True)
    shutil.copyfile(SCRIPT, script)
    matrix_path = lint["MATRIX_PATH"]
    (tmp_path / matrix_path).parent.mkdir(parents=True)
    data = json.loads((CHECKOUT / matrix_path).read_text())
    scope = next(c["ci_scope"] for c in data["lints"] if c["id"] == "script-frontmatter")
    expected = hashlib.sha256(b"value = 1\r\n").hexdigest()
    scope["vendored_third_party"] = {"pkg": {"version": "1", "reason": "試験", "files": {str(path): expected}}}
    (tmp_path / matrix_path).write_text(json.dumps(data), encoding="utf-8")
    temporary_lint = runpy.run_path(str(script))
    monkeypatch.setattr(sys, "argv", [str(script), "--vendor-digests"])

    assert temporary_lint["main"]() == 0
    assert capsys.readouterr().out == f"{expected}  {path}\n"
    sys.argv.append("--check")
    assert temporary_lint["main"]() == 0
    (tmp_path / path).write_bytes(b"value = 1\n")
    assert temporary_lint["main"]() == 1
    assert "SHA-256 が不一致" in capsys.readouterr().err
