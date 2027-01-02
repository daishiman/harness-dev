#!/usr/bin/env python3
"""validate-design-knowledge-refs (knowledge_ref 実在ゲート) の acceptance tests。

``validate-coverage-matrix.py`` は design_applications の形状しか見ないため、存在しない
知識カードや綴り違いのファイル名を参照したままでも緑になる。参照先の無い設計解釈は「deep card に基づいて判断した」という
主張の根拠を持たないので、path の実在と anchor 見出しの実在の両方を fail-closed に検査する。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate-design-knowledge-refs.py"


def _load_mod():
    spec = importlib.util.spec_from_file_location("validate_design_knowledge_refs", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mod = _load_mod()


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    card = tmp_path / "refs" / "clean-architecture.md"
    card.parent.mkdir(parents=True)
    card.write_text("# タイトル\n\n## 中核概念\n\n本文\n", encoding="utf-8")
    return tmp_path


def _state(*refs: str) -> dict:
    return {
        "qa_log": [
            {
                "id": "qa-001",
                "design_applications": [{"knowledge_ref": ref} for ref in refs],
            }
        ]
    }


def test_existing_path_and_anchor_pass(repo):
    findings = mod.collect_findings(_state("refs/clean-architecture.md#中核概念"), repo)
    assert findings == []


def test_missing_file_is_reported(repo):
    findings = mod.collect_findings(_state("refs/testing-strategy.md#中核概念"), repo)
    assert len(findings) == 1 and "参照先が実在しない" in findings[0]


def test_missing_anchor_is_reported(repo):
    # ファイルは実在するが見出しが無い場合。path 実在だけでは引用の接地を保証できない。
    findings = mod.collect_findings(_state("refs/clean-architecture.md#存在しない見出し"), repo)
    assert len(findings) == 1 and "見出しが参照先に存在しない" in findings[0]


def test_path_without_anchor_is_accepted(repo):
    assert mod.collect_findings(_state("refs/clean-architecture.md"), repo) == []


@pytest.mark.parametrize("ref", ["/etc/passwd#x", "../outside.md#x", "  "])
def test_unsafe_or_empty_path_is_rejected(repo, ref):
    findings = mod.collect_findings(_state(ref), repo)
    assert len(findings) == 1


def test_non_string_ref_is_rejected(repo):
    state = {"qa_log": [{"id": "qa-001", "design_applications": [{"knowledge_ref": None}]}]}
    findings = mod.collect_findings(state, repo)
    assert len(findings) == 1 and "非空文字列必須" in findings[0]


def test_qa_without_design_applications_is_skipped(repo):
    assert mod.collect_findings({"qa_log": [{"id": "qa-001"}]}, repo) == []


def test_cli_returns_1_on_violation(repo, tmp_path, capsys):
    state_path = tmp_path / "spec-state.json"
    state_path.write_text(json.dumps(_state("refs/nope.md#中核概念"), ensure_ascii=False), encoding="utf-8")
    assert mod.main(["--matrix", str(state_path), "--repo-root", str(repo)]) == 1
    assert "VIOLATION" in capsys.readouterr().out


def test_cli_returns_0_when_clean(repo, tmp_path):
    state_path = tmp_path / "spec-state.json"
    state_path.write_text(
        json.dumps(_state("refs/clean-architecture.md#中核概念"), ensure_ascii=False), encoding="utf-8"
    )
    assert mod.main(["--matrix", str(state_path), "--repo-root", str(repo)]) == 0


def test_cli_returns_2_on_unreadable_state(tmp_path, repo):
    assert mod.main(["--matrix", str(tmp_path / "absent.json"), "--repo-root", str(repo)]) == 2


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_knowledge_tools_agree_on_bom_in_first_heading_and_catalog(tmp_path, encoding):
    plugin = SCRIPT.parents[1]
    cards = plugin / "skills/ref-system-design-knowledge"
    project_cards = tmp_path / "references"
    shutil.copytree(cards / "references", project_cards)
    catalog = project_cards / "knowledge-catalog.json"
    catalog.write_text(catalog.read_text(encoding="utf-8"), encoding=encoding)
    card = project_cards / "ddd.md"
    prelude, heading, sections = card.read_text(encoding="utf-8").partition("## 目的\n")
    assert heading
    # 先頭の必須節を BOM が隠すと、参照検査とカード深度検査の両方で露見する。
    card.write_text(heading + sections + "\n" + prelude, encoding=encoding)

    def write_state(path, reference):
        state = {"categories": [], "matrix": {}, "approval_log": [], "hearing_progress": {}, **_state(reference)}
        path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")

    broken_ref = "references/ddd.md#欠落した見出し"
    fixed_ref = "references/ddd.md#目的"
    broken = tmp_path / "broken.json"
    fixed = tmp_path / "fixed.json"
    repaired = tmp_path / "repaired.json"
    write_state(broken, broken_ref)
    write_state(fixed, fixed_ref)

    def run(script, *args):
        return subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)],
                              cwd=tmp_path, capture_output=True, text=True)

    writer = plugin / "skills/run-system-spec-elicit/scripts/apply-spec-transition.py"
    results = {
        "refs": run(SCRIPT, "--matrix", fixed, "--repo-root", tmp_path),
        "writer": run(writer, "fix-qa-knowledge-ref", "--state", broken, "--qa-id", "qa-001",
                      "--old-ref", broken_ref, "--new-ref", fixed_ref, "--repo-root", tmp_path, "--out", repaired),
        "cards": run(cards / "scripts/validate-knowledge-cards.py", "--root", tmp_path),
        "graph": run(plugin / "scripts/validate-knowledge-graph.py", "--profile", "knowledge", "--input", catalog),
    }
    assert {entry: result.stderr or result.stdout for entry, result in results.items() if result.returncode} == {}
    assert json.loads(repaired.read_text(encoding="utf-8"))["qa_log"][0]["design_applications"] == [
        {"knowledge_ref": fixed_ref}
    ]
    repoint = run(writer, "fix-qa-knowledge-ref", "--state", repaired, "--qa-id", "qa-001",
                  "--old-ref", fixed_ref, "--new-ref", "references/ddd.md#背景", "--repo-root", tmp_path)
    assert repoint.returncode == 1
    assert "実在する参照の付け替え" in repoint.stderr


# 利用側 repo には plugin の写しが無い。harness repo の配置で書いた C04 card 参照は、
# validator 自身が属する plugin root で解決されなければ、install 先によらず必ず落ちる。
CARD_IN_HARNESS_LAYOUT = "plugins/system-spec-harness/skills/ref-system-design-knowledge/references/ddd.md"


def test_harness_layout_card_resolves_via_plugin_root_in_consumer_repo(tmp_path):
    assert not (tmp_path / "plugins").exists()
    assert mod.collect_findings(_state(f"{CARD_IN_HARNESS_LAYOUT}#中核概念"), tmp_path) == []


def test_plugin_root_fallback_still_checks_anchor(tmp_path):
    findings = mod.collect_findings(_state(f"{CARD_IN_HARNESS_LAYOUT}#存在しない見出し"), tmp_path)
    assert len(findings) == 1 and "見出しが参照先に存在しない" in findings[0]


def test_repo_root_copy_wins_over_plugin_root(tmp_path):
    # harness repo 自身では repo root の card を正とし、install 済み plugin に読み替えない。
    card = tmp_path / CARD_IN_HARNESS_LAYOUT
    card.parent.mkdir(parents=True)
    card.write_text("# repo 側の写し\n\n## repo だけの見出し\n", encoding="utf-8")
    assert mod.collect_findings(_state(f"{CARD_IN_HARNESS_LAYOUT}#repo だけの見出し"), tmp_path) == []
    findings = mod.collect_findings(_state(f"{CARD_IN_HARNESS_LAYOUT}#中核概念"), tmp_path)
    assert len(findings) == 1 and "見出しが参照先に存在しない" in findings[0]


def test_other_plugin_prefix_is_not_rewritten(tmp_path):
    ref = "plugins/other-plugin/skills/ref-system-design-knowledge/references/ddd.md#中核概念"
    findings = mod.collect_findings(_state(ref), tmp_path)
    assert len(findings) == 1 and "参照先が実在しない" in findings[0]


# decisions[].knowledge_refs (任意 field) は「その判断に使った設計知識」を残す。qa の解釈と違い、
# 判断 1 件に複数の知識を並べるので、実在に加えて重複と C14 の位相順 (上位概念→下位概念) も課す。
# 順位は catalog の depends_on から計算する値なので、テストは並びを直書きせず先頭と末尾を使う。
CARD_DIR = "plugins/system-spec-harness/skills/ref-system-design-knowledge/references"


def _card(file_name: str, anchor: str = "中核概念") -> str:
    return f"{CARD_DIR}/{file_name}#{anchor}"


def _decision_state(refs) -> dict:
    return {"decisions": [{"id": "dec-a", "knowledge_refs": refs}]}


def _first_and_last_cards() -> tuple[str, str]:
    order = mod.knowledge_topo_files()
    assert len(order) >= 2
    return _card(order[0]), _card(order[-1])


def test_decision_refs_in_topo_order_pass(tmp_path):
    upper, lower = _first_and_last_cards()
    assert mod.collect_findings(_decision_state([upper, lower]), tmp_path) == []


def test_decision_refs_against_topo_order_are_reported(tmp_path):
    upper, lower = _first_and_last_cards()
    findings = mod.collect_findings(_decision_state([lower, upper]), tmp_path)
    assert len(findings) == 1
    assert "decisions[dec-a].knowledge_refs" in findings[0] and "位相順" in findings[0]


def test_decision_refs_duplicates_are_reported(tmp_path):
    upper, _ = _first_and_last_cards()
    findings = mod.collect_findings(_decision_state([upper, upper]), tmp_path)
    assert len(findings) == 1 and "重複" in findings[0]


@pytest.mark.parametrize("refs", [[], "plugins/x.md#y", None])
def test_decision_refs_must_be_a_non_empty_list(tmp_path, refs):
    findings = mod.collect_findings(_decision_state(refs), tmp_path)
    assert len(findings) == 1 and "非空の文字列配列必須" in findings[0]


def test_decision_refs_missing_card_and_anchor_are_reported(tmp_path):
    upper, _ = _first_and_last_cards()
    refs = [upper, f"{CARD_DIR}/no-such-card.md#中核概念", _card(mod.knowledge_topo_files()[-1], "無い見出し")]
    findings = mod.collect_findings(_decision_state(refs), tmp_path)
    assert len(findings) == 2
    assert "参照先が実在しない" in findings[0] and "見出しが参照先に存在しない" in findings[1]


def test_project_document_ranks_after_every_card_even_with_a_card_file_name(repo):
    # refs/clean-architecture.md は card と同じ file 名だが、card の配置ではないので card 扱いしない。
    # project の doctrine 文書は全 card の後ろに置く (card より先に置くと位相順違反)。
    upper, lower = _first_and_last_cards()
    project_doc = "refs/clean-architecture.md#中核概念"
    assert mod.collect_findings(_decision_state([upper, lower, project_doc]), repo) == []
    findings = mod.collect_findings(_decision_state([project_doc, upper]), repo)
    assert len(findings) == 1 and "位相順" in findings[0]


def test_decision_without_knowledge_refs_is_not_checked(tmp_path):
    state = {"decisions": [{"id": "dec-a"}, "not-a-dict"]}
    assert mod.collect_findings(state, tmp_path) == []
    assert mod.count_checked(state) == 0


def test_unavailable_topo_order_fails_closed(tmp_path, monkeypatch):
    # catalog が読めないとき、順位を推測で埋めて PASS にしない。
    upper, lower = _first_and_last_cards()
    monkeypatch.setattr(mod, "_TOPO_FILES", None)
    monkeypatch.setattr(mod, "_KNOWLEDGE_CATALOG", tmp_path / "absent-catalog.json")
    findings = mod.collect_findings(_decision_state([upper, lower]), tmp_path)
    assert len(findings) == 1 and "C14 の位相順を確かめられない" in findings[0]


def test_count_checked_includes_decision_refs(tmp_path):
    upper, lower = _first_and_last_cards()
    state = _state(_card("ddd.md"), _card("ddd.md"))
    state["decisions"] = [
        {"id": "dec-a", "knowledge_refs": [upper, lower]},
        {"id": "dec-b", "knowledge_refs": "not-a-list"},
        {"id": "dec-c"},
    ]
    # qa 2 件 + dec-a 2 件 + 形の壊れた dec-b を 1 件 (findings が出るのに検査 0 件と表示しない)。
    assert mod.count_checked(state) == 5


def test_cli_json_reports_decision_findings_and_checked(tmp_path, capsys):
    upper, lower = _first_and_last_cards()
    state = _decision_state([lower, upper])
    state_path = tmp_path / "spec-state.json"
    state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    assert mod.main(["--matrix", str(state_path), "--repo-root", str(tmp_path), "--json"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["checked"] == 2
    assert len(payload["findings"]) == 1 and "位相順" in payload["findings"][0]


def _resolved_payload(state: dict, repo: Path, tmp_path: Path) -> dict:
    state_path = tmp_path / "state" / "spec-state.json"
    state_path.parent.mkdir(exist_ok=True)
    state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    process = subprocess.run(
        [sys.executable, "-I", "-B", str(SCRIPT), "--matrix", str(state_path), "--repo-root", str(repo), "--json"],
        capture_output=True, text=True, check=False,
    )
    assert process.returncode in (0, 1), process.stderr
    return json.loads(process.stdout)


def test_cli_json_lists_every_resolved_target_whose_existence_decides_the_verdict(repo, tmp_path):
    """resolved は、合否がその実在 (と見出し) に依るファイルだけを並べる。compile はこれを入力として記録する。"""
    (repo / "refs" / "plain.md").write_text("# 見出しを引かない文書\n", encoding="utf-8")
    upper, _ = _first_and_last_cards()
    state = _state("refs/clean-architecture.md#中核概念", "refs/plain.md", "refs/missing.md")
    state["decisions"] = [{"id": "dec-a", "knowledge_refs": [upper]}]
    payload = _resolved_payload(state, repo, tmp_path)
    card = mod.resolve_knowledge_path(upper.partition("#")[0], repo)
    expected = {repo / "refs" / "clean-architecture.md", repo / "refs" / "plain.md", card}
    assert {Path(item) for item in payload["resolved"]} == expected
    assert payload["resolved"] == sorted(payload["resolved"])
    # digests は判定に使った bytes の SHA-256 で、compile はこれを読み直さずに記録する。
    assert payload["digests"] == {
        str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(expected, key=str)
    }
    state_bytes = (tmp_path / "state" / "spec-state.json").read_bytes()
    assert payload["matrix_sha256"] == hashlib.sha256(state_bytes).hexdigest()
    assert len(payload["findings"]) == 1 and "refs/missing.md" in payload["findings"][0]
    # 並べたファイルは、どれを消しても合否が変わる (判定に関わらないファイルを入力に数えない)。
    for name in ("clean-architecture.md", "plain.md"):
        target = repo / "refs" / name
        saved = target.read_bytes()
        target.unlink()
        assert len(_resolved_payload(state, repo, tmp_path)["findings"]) == 2
        target.write_bytes(saved)


@pytest.mark.parametrize("source", ["path", "stdin"])
@pytest.mark.parametrize("aliases", [False, True], ids=["direct", "two-names"])
def test_the_gate_opens_each_resolved_target_once_and_the_stdin_matrix_never(repo, tmp_path, source, aliases):
    """ゲートは参照先を 1 度ずつ開き (anchor の無い参照も digest のために読む)、開いたものだけを返す。

    `--matrix -` では spec-state を開かず、渡された bytes を判定して、その digest を返す。
    """
    runner = """
import collections, contextlib, hashlib, importlib.util, io, json, os, sys
from pathlib import Path
script, repo, matrix, source = sys.argv[1:]
repo = Path(repo).resolve()
spec = importlib.util.spec_from_file_location('gate_under_audit', script)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
data = Path(matrix).read_bytes()
if source == 'stdin':
    sys.stdin = io.TextIOWrapper(io.BytesIO(data), encoding='utf-8')
opened = collections.Counter()
def record(event, arguments):
    if event == 'open' and isinstance(arguments[0], (str, bytes)):
        path = Path(os.fsdecode(arguments[0])).resolve()
        if path.is_relative_to(repo):
            opened[str(path)] += 1
sys.addaudithook(record)
out = io.StringIO()
with contextlib.redirect_stdout(out):
    module.main(['--matrix', '-' if source == 'stdin' else matrix, '--repo-root', str(repo), '--json'])
payload = json.loads(out.getvalue())
matrix_path = str(Path(matrix).resolve())
assert opened.pop(matrix_path, 0) == (0 if source == 'stdin' else 1), opened
assert set(opened) == set(payload['resolved']) == set(payload['digests']), (opened, payload)
assert set(opened.values()) == {1}, opened
assert payload['matrix_sha256'] == hashlib.sha256(data).hexdigest()
"""
    state_path = repo / "spec-state.json"
    refs = ["refs/clean-architecture.md#中核概念", "refs/plain.md"]
    if aliases:
        for name in ("first.md", "second.md"):
            (repo / "refs" / name).symlink_to("clean-architecture.md")
        refs = ["refs/first.md#中核概念", "refs/second.md#中核概念"]
        checked = _resolved_payload(_state(*refs), repo, tmp_path)
        assert checked["reference_targets"] == {
            name.partition("#")[0]: str((repo / "refs/clean-architecture.md").resolve()) for name in refs
        }
    state_path.write_text(json.dumps(_state(*refs)), encoding="utf-8")
    (repo / "refs" / "plain.md").write_text("# 見出しを引かない文書\n", encoding="utf-8")
    process = subprocess.run(
        [sys.executable, "-I", "-B", "-c", runner, str(SCRIPT), str(repo), str(state_path), source],
        capture_output=True, text=True, check=False,
    )
    assert process.returncode == 0, process.stderr


def _case_insensitive(directory: Path) -> bool:
    """directory の FS が大文字小文字だけ違う名前を同じ file に解くか (試験の条件は code で決める)。"""
    probe = directory / "case-probe.txt"
    probe.write_text("x", encoding="utf-8")
    try:
        other = directory / "CASE-PROBE.TXT"
        return other.exists() and os.path.samefile(probe, other)
    finally:
        probe.unlink()


@pytest.mark.parametrize("alias", ["hardlink", "case"])
def test_the_gate_reads_one_entity_once_under_every_name(repo, tmp_path, alias):
    """同じ実体を別の名前 (hardlink・大文字小文字だけ違う名前) で引いても、ゲートは 1 度しか開かない。

    実パスで控えると名前ごとに開き、開く間に中身が替われば名前ごとに別の中身を判定しうる。
    控えの鍵は開いた file の (st_dev, st_ino) なので、どの名前でも同じ 1 回の読込を使う。
    """
    card = repo / "refs" / "clean-architecture.md"
    if alias == "hardlink":
        os.link(card, repo / "refs" / "hard.md")
        other = "refs/hard.md"
    else:
        if not _case_insensitive(repo / "refs"):
            pytest.skip("大文字小文字を区別する FS では、大文字小文字だけ違う名前は別の file")
        other = "refs/Clean-Architecture.md"
    refs = ["refs/clean-architecture.md#中核概念", f"{other}#中核概念"]
    state_path = repo / "spec-state.json"
    state_path.write_text(json.dumps(_state(*refs)), encoding="utf-8")
    runner = """
import contextlib, io, json, os, sys
from pathlib import Path
import importlib.util
script, repo, matrix, card = sys.argv[1:]
spec = importlib.util.spec_from_file_location('gate_under_audit', script)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
info = os.stat(card)
entity = (info.st_dev, info.st_ino)
opened = []
def record(event, arguments):
    if event == 'open' and isinstance(arguments[0], (str, bytes)):
        name = os.fsdecode(arguments[0])
        try:
            found = os.stat(name)
        except OSError:
            return
        if (found.st_dev, found.st_ino) == entity:
            opened.append(name)
sys.addaudithook(record)
out = io.StringIO()
with contextlib.redirect_stdout(out):
    code = module.main(['--matrix', matrix, '--repo-root', repo, '--json'])
print(json.dumps({'code': code, 'opened': opened, 'payload': json.loads(out.getvalue())}))
"""
    process = subprocess.run(
        [sys.executable, "-I", "-B", "-c", runner, str(SCRIPT), str(repo), str(state_path), str(card)],
        capture_output=True, text=True, check=False,
    )
    assert process.returncode == 0, process.stderr
    result = json.loads(process.stdout)
    assert result["code"] == 0 and result["payload"]["findings"] == [], result
    assert len(result["opened"]) == 1, result["opened"]
    digest = hashlib.sha256(card.read_bytes()).hexdigest()
    assert set(result["payload"]["digests"].values()) == {digest}, result["payload"]
    assert set(result["payload"]["reference_targets"]) == {ref.partition("#")[0] for ref in refs}


@pytest.mark.parametrize(
    "data,message",
    [(b"[]", "JSON object にする"), (b"\xff\xfe", "spec-state を読めない: stdin"), (b"{", "spec-state を読めない: stdin")],
    ids=["not-object", "not-utf8", "broken-json"],
)
def test_a_stdin_matrix_that_is_not_a_spec_state_is_an_input_error(repo, data, message):
    process = subprocess.run(
        [sys.executable, "-I", "-B", str(SCRIPT), "--matrix", "-", "--repo-root", str(repo), "--json"],
        input=data, capture_output=True, check=False,
    )
    assert process.returncode == 2
    assert message in process.stderr.decode("utf-8")


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root は chmod 000 のファイルも読めるので再現できない")
def test_an_unreadable_target_without_an_anchor_is_a_finding(repo, tmp_path):
    """digest を返せない参照先は、anchor が無くても確かめられないので違反にする (記録できない入力を残さない)。"""
    plain = repo / "refs" / "plain.md"
    plain.write_text("# 見出しを引かない文書\n", encoding="utf-8")
    plain.chmod(0)
    try:
        payload = _resolved_payload(_state("refs/plain.md"), repo, tmp_path)
    finally:
        plain.chmod(0o644)
    assert payload["resolved"] == [] and payload["digests"] == {}
    assert len(payload["findings"]) == 1 and "参照先を読めない: refs/plain.md" in payload["findings"][0]


# 見出しの規則は scripts/_knowledge_input.py の 1 か所にある。参照の検査 (refs)、参照を書き換える
# writer、カードの深度検査 (cards)、章の生成 (compile) が、記号の後の空白と空の見出しで同じ判定を
# しなければ、検査が通した参照の節を章が描かない、あるいは検査が拒んだ節を章が描く。
_PLUGIN = SCRIPT.parents[1]
_CARDS_SKILL = _PLUGIN / "skills/ref-system-design-knowledge"
_WRITER = _PLUGIN / "skills/run-system-spec-elicit/scripts/apply-spec-transition.py"
_COMPILER = _PLUGIN / "skills/run-system-spec-compile/scripts/compile-spec-doc.py"
_AFTER_EMPTY = "空見出しの次の行"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _judge_ddd_card(tmp_path: Path, edit, anchor: str) -> dict:
    """ddd.md を edit で書き換え、anchor と「目的」の節を 4 者がどう判定するかを返す。"""
    project_cards = tmp_path / "references"
    shutil.copytree(_CARDS_SKILL / "references", project_cards)
    card = project_cards / "ddd.md"
    text = edit(card.read_text(encoding="utf-8"))
    card.write_text(text, encoding="utf-8")

    broken_ref = "references/ddd.md#欠落した見出し"
    new_ref = f"references/ddd.md#{anchor}"
    base = {"categories": [], "matrix": {}, "approval_log": [], "hearing_progress": {}}
    broken = tmp_path / "broken.json"
    target = tmp_path / "target.json"
    broken.write_text(json.dumps({**base, **_state(broken_ref)}, ensure_ascii=False), encoding="utf-8")
    target.write_text(json.dumps({**base, **_state(new_ref)}, ensure_ascii=False), encoding="utf-8")

    def run(script, *args):
        return subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)],
                              cwd=tmp_path, capture_output=True, text=True)

    refs = run(SCRIPT, "--matrix", target, "--repo-root", tmp_path)
    writer = run(_WRITER, "fix-qa-knowledge-ref", "--state", broken, "--qa-id", "qa-001",
                 "--old-ref", broken_ref, "--new-ref", new_ref, "--repo-root", tmp_path,
                 "--out", tmp_path / "repaired.json")
    cards = run(_CARDS_SKILL / "scripts/validate-knowledge-cards.py", "--root", tmp_path)

    card_sections = _load(_CARDS_SKILL / "scripts/validate-knowledge-cards.py", "cards_under_test").sections(text)
    compiler = _load(_COMPILER, "compiler_heading_rules")
    sources = compiler._ChapterSources()
    sources.cards["ddd.md"] = text
    rendered = "\n".join(compiler._render_markdown_card("ddd.md", sources))
    purpose = rendered.split("#### 目的\n\n", 1)[1].split("\n\n#### ", 1)[0]
    return {
        "refs": refs.returncode == 0,
        "writer": writer.returncode == 0,
        "cards": cards.returncode == 0,
        "cards_purpose": card_sections.get("目的"),
        "compile_purpose": purpose,
        "compile_title": rendered.splitlines()[0],
        "outputs": {name: r.stderr or r.stdout for name, r in
                    (("refs", refs), ("writer", writer), ("cards", cards))},
    }


@pytest.mark.parametrize(
    "gap", [" ", "\t", "　", " "], ids=["space", "tab", "ideographic-space", "nbsp"]
)
def test_knowledge_tools_agree_on_whitespace_after_heading_marks(tmp_path, gap):
    original = (_CARDS_SKILL / "references/ddd.md").read_text(encoding="utf-8")
    body = _load(_CARDS_SKILL / "scripts/validate-knowledge-cards.py", "cards_original").sections(original)["目的"]
    title = original.splitlines()[0]
    assert title.startswith("# ")

    def separate_with_gap(text):
        return text.replace(title, f"#{gap}{title[2:]}", 1).replace("## 目的\n", f"##{gap}目的\n", 1)

    judged = _judge_ddd_card(tmp_path, separate_with_gap, "目的")
    assert (judged["refs"], judged["writer"], judged["cards"]) == (True, True, True), judged["outputs"]
    # 区切りの空白が何であっても、検査が数えた節と章が描いた節は同じ本文になる。
    assert judged["cards_purpose"] == judged["compile_purpose"] == body
    assert judged["compile_title"] == f"### {title[2:]}"


@pytest.mark.parametrize("marks", ["##", "##　", "## "], ids=["bare", "ideographic-space-only", "space-only"])
def test_knowledge_tools_agree_that_an_empty_heading_line_is_body_text(tmp_path, marks):
    def insert_empty_heading(text):
        head, sep, rest = text.partition("## 背景\n")
        assert sep
        return f"{head.rstrip()}\n{marks}\n{_AFTER_EMPTY}\n\n{sep}{rest}"

    judged = _judge_ddd_card(tmp_path, insert_empty_heading, _AFTER_EMPTY)
    # 記号だけの行は見出しではなく、次の行も見出しの本文にならない。
    assert (judged["refs"], judged["writer"]) == (False, False), judged["outputs"]
    assert judged["cards"], judged["outputs"]["cards"]
    assert judged["cards_purpose"] == judged["compile_purpose"]
    assert judged["compile_purpose"].endswith(f"{marks}\n{_AFTER_EMPTY}")


@pytest.mark.parametrize(
    ("script", "args"),
    [
        ("validate-design-knowledge-refs.py", ["--help"]),
        ("validate-knowledge-graph.py", ["--profile", "knowledge", "--input", "missing-catalog.json"]),
    ],
)
def test_validators_do_not_write_bytecode_for_the_shared_input_reader(tmp_path, script, args):
    """_knowledge_input を import する validator は、配布した plugin の中に __pycache__ を書かない。

    compile も /spec-compile もこの validator を -I で起動するので、PYTHONDONTWRITEBYTECODE は効かない。
    書き先を tmp の pycache_prefix へ向けて見る (plugin の中を見ると、前からある pyc と見分けられない)。
    """
    prefix = tmp_path / "pycache"
    subprocess.run(
        [sys.executable, "-I", "-X", f"pycache_prefix={prefix}", str(SCRIPT.parent / script), *args],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )
    assert not list(prefix.rglob("_knowledge_input*.pyc"))
