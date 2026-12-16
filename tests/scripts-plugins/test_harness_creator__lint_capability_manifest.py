"""run-build-skill/scripts/lint-capability-manifest.py の genuine 機能テスト。

PostToolUse:Edit|Write hook。stdin の hook JSON から編集されたパスを取り
(Claude Code は tool_input.file_path、Codex は apply_patch の tool_input.command)、
対象ファイル(SKILL.md / plugin-composition.yaml / commands|agents の *.md)の
YAML frontmatter を CapabilityManifest schema で検証する。違反は stdout の
hookSpecificOutput.additionalContext で返し(stderr は exit 0 のときモデルに届かない)、
stderr には hook 内部の不具合だけを出す。常に exit 0(非ブロック)。
実通信・実 keychain なし。tmp_path で repo 非汚染。

純関数を実ファイルから importlib でロードして実入力で assert。main は
in-process(monkeypatch sys.stdin/io.StringIO + capsys)で全分岐を踏み、
さらに subprocess(sys.executable)で end-to-end の exit code/stdout/stderr も確認。
違反の中身(errors / schema_used)は _lint_file の戻り値で確かめ、main は
additionalContext の文に対象パスと違反が載ることを確かめる。

カバー分岐:
- read_payload(共通部品 hook_payload): 正常 JSON / 空入力 → {} / 不正 JSON → {}
- _is_target: SKILL.md / plugin-composition.yaml / commands・agents の .md /
  非対象 .md / 非 .md 拡張子
- _extract_frontmatter: frontmatter なし → None / 正常抽出 / quote 除去 /
  コメント・空行・ネスト/リスト行の無視 / 末尾空白除去
- _load_schema: 実在 schema ロード / 不在 → None / 例外 → None
- _fallback_check: name/description 欠落検出 / 充足 → []
- main:
  * file_path 空 → 早期 return 0(stdout・stderr とも無出力)
  * 非対象/不存在ファイル → return 0(無出力)
  * frontmatter なし → "frontmatter not found" を additionalContext に / return 0
  * jsonschema 経路: 合格(無出力) / 違反(additionalContext、schema_used true)
  * Codex の apply_patch: patch 本文の Add File・Update File を検査し、Delete File は見ない
  * kind=agent の tools 宣言: 文字列・配列・tools-inherit は合格 /
    無宣言・併記・tools: inherit・空は違反
  * validator 例外経路(schema 破損で validate が ValidationError 以外を投げる)
  * fallback 経路(HAS_JSONSCHEMA=False / schema=None): name 欠落検出
  * トップレベル例外 → return 0 のまま internal error を stderr に出す

network: false, keychain: なし, 実 repo 書換: なし。
"""
import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "plugins"
    / "harness-creator"
    / "skills"
    / "run-build-skill"
    / "scripts"
    / "lint-capability-manifest.py"
)

SPEC = importlib.util.spec_from_file_location("lint_capability_manifest_uut", SCRIPT)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


VALID_FM = (
    "---\n"
    "name: run-foo\n"
    "description: 十分に長い説明文(10文字以上)です\n"
    "kind: run\n"
    "version: 1.0.0\n"
    "owner: team-x\n"
    "---\n"
    "# 本文\n"
)


# ── read_payload (hook_payload の共通部品) ─────────────────────────────────────
def test_read_payload_valid(monkeypatch):
    monkeypatch.setattr(MOD.sys, "stdin", io.StringIO('{"a": 1}'))
    assert MOD.read_payload() == {"a": 1}


def test_read_payload_empty_returns_empty(monkeypatch):
    monkeypatch.setattr(MOD.sys, "stdin", io.StringIO("   \n"))
    assert MOD.read_payload() == {}


def test_read_payload_invalid_returns_empty(monkeypatch):
    monkeypatch.setattr(MOD.sys, "stdin", io.StringIO("{ not json"))
    assert MOD.read_payload() == {}


# ── _is_target ───────────────────────────────────────────────────────────────
def test_is_target_skill_md():
    assert MOD._is_target(Path("/x/skills/foo/SKILL.md")) is True


def test_is_target_plugin_composition_yaml():
    assert MOD._is_target(Path("/x/plugin-composition.yaml")) is True


def test_is_target_commands_md():
    assert MOD._is_target(Path("/p/commands/do.md")) is True


def test_is_target_agents_md():
    assert MOD._is_target(Path("/p/agents/eval.md")) is True


def test_is_target_plain_md_not_in_commands_or_agents():
    assert MOD._is_target(Path("/p/docs/readme.md")) is False


def test_is_target_non_md_extension():
    assert MOD._is_target(Path("/p/commands/do.txt")) is False


# ── _extract_frontmatter ─────────────────────────────────────────────────────
def test_extract_frontmatter_none_when_absent():
    assert MOD._extract_frontmatter("本文のみで frontmatter 無し") is None


def test_extract_frontmatter_basic():
    fm = MOD._extract_frontmatter("---\nname: foo\ndescription: bar\n---\nbody")
    assert fm == {"name": "foo", "description": "bar"}


def test_extract_frontmatter_strips_quotes_and_skips_noise():
    txt = (
        "---\n"
        'name: "quoted-name"\n'
        "# これはコメント\n"
        "\n"
        "description: 'single'\n"
        "tags:\n"
        "  - a\n"  # リスト行(先頭空白)は無視
        "nested: top\n"
        "  indented: y\n"  # ネスト行(先頭空白)は無視
        "noColonLine\n"  # ':' 無し行は無視
        "---\n"
        "body\n"
    )
    fm = MOD._extract_frontmatter(txt)
    assert fm["name"] == "quoted-name"
    assert fm["description"] == "single"
    assert fm["nested"] == "top"
    assert fm["tags"] == ""  # 空値はそのまま空文字
    assert "indented" not in fm
    assert "noColonLine" not in fm


# ── _load_schema ─────────────────────────────────────────────────────────────
def test_load_schema_real_file_returns_dict():
    schema = MOD._load_schema()
    assert isinstance(schema, dict)
    assert schema.get("title") == "CapabilityManifest"


def test_load_schema_missing_path_returns_none(monkeypatch, tmp_path):
    monkeypatch.setattr(MOD, "SCHEMA_PATH", tmp_path / "nope.json")
    assert MOD._load_schema() is None


def test_load_schema_corrupt_returns_none(monkeypatch, tmp_path):
    bad = tmp_path / "schema.json"
    bad.write_text("{ not valid json", encoding="utf-8")
    monkeypatch.setattr(MOD, "SCHEMA_PATH", bad)
    assert MOD._load_schema() is None


# ── _fallback_check ──────────────────────────────────────────────────────────
def test_fallback_check_all_present():
    assert MOD._fallback_check({"name": "x", "description": "y"}) == []


def test_fallback_check_missing_name():
    errs = MOD._fallback_check({"description": "y"})
    assert errs == ["missing required key: name"]


def test_fallback_check_missing_both():
    errs = MOD._fallback_check({})
    assert "missing required key: name" in errs
    assert "missing required key: description" in errs


def test_fallback_check_empty_value_counts_as_missing():
    errs = MOD._fallback_check({"name": "", "description": "ok"})
    assert errs == ["missing required key: name"]


# ── main: in-process helpers ─────────────────────────────────────────────────
def _run_main(monkeypatch, payload):
    monkeypatch.setattr(MOD.sys, "stdin", io.StringIO(json.dumps(payload)))
    return MOD.main()


def _context(capsys):
    """main の出力を読み、additionalContext の文を返す (無出力なら None)。

    違反は stdout の hookSpecificOutput に載り、stderr は内部の不具合だけなので空のはず。
    """
    captured = capsys.readouterr()
    assert captured.err == ""
    if not captured.out.strip():
        return None
    hso = json.loads(captured.out)["hookSpecificOutput"]
    assert hso["hookEventName"] == "PostToolUse"
    return hso["additionalContext"]


def _assert_silent(capsys):
    """合格・対象外のときは stdout にも stderr にも何も出さない。"""
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def _write_target(tmp_path, content, name="SKILL.md"):
    p = tmp_path / name
    p.write_text(content, encoding="utf-8")
    return p


# ── main: 早期 return 経路 ───────────────────────────────────────────────────
def test_main_empty_file_path_returns_0_no_output(monkeypatch, capsys):
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": ""}})
    assert rc == 0
    _assert_silent(capsys)


def test_main_no_tool_input_returns_0(monkeypatch, capsys):
    rc = _run_main(monkeypatch, {})
    assert rc == 0
    _assert_silent(capsys)


def test_main_non_target_file_returns_0(monkeypatch, capsys, tmp_path):
    p = _write_target(tmp_path, VALID_FM, name="README.md")  # 非対象
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": str(p)}})
    assert rc == 0
    _assert_silent(capsys)


def test_main_nonexistent_target_returns_0(monkeypatch, capsys, tmp_path):
    p = str(tmp_path / "SKILL.md")  # 対象名だが存在しない
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": p}})
    assert rc == 0
    _assert_silent(capsys)


# ── main: frontmatter 無し ───────────────────────────────────────────────────
def test_main_no_frontmatter_emits_error(monkeypatch, capsys, tmp_path):
    p = _write_target(tmp_path, "frontmatter 無しの本文\n")
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": str(p)}})
    assert rc == 0
    ctx = _context(capsys)
    assert ctx.startswith("lint-capability-manifest:")
    assert f"- {p}: frontmatter not found" in ctx
    assert MOD._lint_file(p) == {
        "file": str(p),
        "errors": ["frontmatter not found"],
        "schema_used": False,
    }


# ── main: jsonschema 合格/違反 ───────────────────────────────────────────────
def test_main_valid_frontmatter_no_errors(monkeypatch, capsys, tmp_path):
    assert MOD.HAS_JSONSCHEMA, "このテストは jsonschema 有り環境を前提"
    p = _write_target(tmp_path, VALID_FM)
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": str(p)}})
    assert rc == 0
    _assert_silent(capsys)  # 合格時は無出力


def test_main_schema_violation_missing_kind(monkeypatch, capsys, tmp_path):
    assert MOD.HAS_JSONSCHEMA
    fm = (
        "---\n"
        "name: run-foo\n"
        "description: 十分に長い説明文です(10文字以上)\n"
        "version: 1.0.0\n"
        "owner: team-x\n"  # kind 欠落 → required 違反
        "---\n"
    )
    p = _write_target(tmp_path, fm)
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": str(p)}})
    assert rc == 0
    ctx = _context(capsys)
    assert str(p) in ctx and "kind" in ctx
    report = MOD._lint_file(p)
    assert report["schema_used"] is True
    assert any("kind" in e for e in report["errors"])


def test_main_schema_violation_bad_version_pattern(monkeypatch, capsys, tmp_path):
    fm = (
        "---\n"
        "name: run-foo\n"
        "description: 十分に長い説明文です(10文字以上)\n"
        "kind: run\n"
        "version: 1.0\n"  # SemVer パターン違反
        "owner: team-x\n"
        "---\n"
    )
    p = _write_target(tmp_path, fm)
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": str(p)}})
    assert rc == 0
    assert str(p) in _context(capsys)
    report = MOD._lint_file(p)
    assert report["errors"]
    assert any("1.0" in e or "match" in e for e in report["errors"])


# ── main: kind=agent の tools 宣言 (HarnessHub-eh99) ─────────────────────────
AGENT_FM_HEAD = (
    "---\n"
    "name: foo-reviewer\n"
    "description: 十分に長い説明文を持つテスト用 agent です\n"
    "kind: agent\n"
    "version: 1.0.0\n"
    "owner: team-x\n"
)


def _write_agent(tmp_path, tools_block, isolation_block="context_isolation: fork\n"):
    p = tmp_path / "agents" / "foo-reviewer.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(AGENT_FM_HEAD + isolation_block + tools_block + "---\n# 本文\n", encoding="utf-8")
    return p


@pytest.mark.parametrize(
    "tools_block",
    [
        "tools: Read, Glob, Bash(python3 *)\n",  # Claude Code の実形式 (build-subagent.py の出力形)
        "tools: [Read, Glob]\n",
        "tools:\n  - Read\n  - Bash(python3 *)\n",
        "tools-inherit: true\n",  # tools を省いた全ツール継承の明示宣言
    ],
)
def test_main_agent_tools_shapes_accepted(monkeypatch, capsys, tmp_path, tools_block):
    assert MOD.HAS_JSONSCHEMA
    p = _write_agent(tmp_path, tools_block)
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": str(p)}})
    assert rc == 0
    _assert_silent(capsys)


@pytest.mark.parametrize(
    "tools_block",
    [
        "",  # tools も継承宣言も無い → 従来どおり違反
        "tools: Read\ntools-inherit: true\n",  # 併記は矛盾
        "tools-inherit: false\n",
        "tools: inherit\n",  # ツール名でない値は全継承にならない
        "tools: Read, inherit\n",
        "tools: []\n",
        "tools:\n",
    ],
)
def test_main_agent_tools_violations(monkeypatch, capsys, tmp_path, tools_block):
    assert MOD.HAS_JSONSCHEMA
    p = _write_agent(tmp_path, tools_block)
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": str(p)}})
    assert rc == 0
    assert str(p) in _context(capsys)
    report = MOD._lint_file(p)
    assert report["schema_used"] is True
    assert report["errors"]



# ── main: kind=agent の context_isolation (公式 isolation: worktree との分離) ──────
@pytest.mark.parametrize(
    "isolation_block",
    [
        "context_isolation: fork\n",
        "context_isolation: inherit\n",
        "context_isolation: fork\nisolation: worktree\n",  # 公式の worktree とは併記できる
        "isolation: fork\n",  # 移行期間だけ受け付ける旧表記
        "isolation: inherit\n",
    ],
)
def test_main_agent_isolation_shapes_accepted(monkeypatch, capsys, tmp_path, isolation_block):
    assert MOD.HAS_JSONSCHEMA
    p = _write_agent(tmp_path, "tools: Read\n", isolation_block)
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": str(p)}})
    assert rc == 0
    _assert_silent(capsys)


@pytest.mark.parametrize(
    "isolation_block",
    [
        "",  # どちらも無い
        "isolation: worktree\n",  # 公式の値だけでは context の分け方が決まらない
        "context_isolation: worktree\n",
        "isolation: weird\n",
        "context_isolation: fork\nisolation: fork\n",  # 旧表記との併記は矛盾
        "context_isolation: inherit\nisolation: inherit\n",
    ],
)
def test_main_agent_isolation_violations(monkeypatch, capsys, tmp_path, isolation_block):
    assert MOD.HAS_JSONSCHEMA
    p = _write_agent(tmp_path, "tools: Read\n", isolation_block)
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": str(p)}})
    assert rc == 0
    assert str(p) in _context(capsys)
    report = MOD._lint_file(p)
    assert report["schema_used"] is True
    assert report["errors"]

def test_main_validator_unexpected_error_path(monkeypatch, capsys, tmp_path):
    # jsonschema.validate が ValidationError 以外を投げる経路を踏む。
    # _load_schema を不正スキーマ(参照不能 $ref)に差し替え、validate 内部で
    # ValidationError 以外の例外を誘発する。
    def _broken_schema():
        return {"type": "object", "properties": {"name": {"type": 12345}}}

    monkeypatch.setattr(MOD, "_load_schema", _broken_schema)
    p = _write_target(tmp_path, VALID_FM)
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": str(p)}})
    assert rc == 0
    assert "validator error" in _context(capsys)


# ── main: fallback 経路(jsonschema 無し / schema None) ───────────────────────
def test_main_fallback_when_no_jsonschema_detects_missing_name(
    monkeypatch, capsys, tmp_path
):
    monkeypatch.setattr(MOD, "HAS_JSONSCHEMA", False)
    fm = "---\ndescription: 説明あり\nkind: run\n---\n"  # name 欠落
    p = _write_target(tmp_path, fm)
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": str(p)}})
    assert rc == 0
    assert "missing required key: name" in _context(capsys)
    report = MOD._lint_file(p)
    assert "missing required key: name" in report["errors"]
    assert report["schema_used"] is False


def test_main_fallback_when_schema_none_passes_with_required_keys(
    monkeypatch, capsys, tmp_path
):
    # schema=None でも fallback で name/description 充足なら無出力
    monkeypatch.setattr(MOD, "_load_schema", lambda: None)
    fm = "---\nname: run-foo\ndescription: 説明あり\nkind: run\n---\n"
    p = _write_target(tmp_path, fm)
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": str(p)}})
    assert rc == 0
    _assert_silent(capsys)


def test_main_top_level_exception_reported_not_swallowed(monkeypatch, capsys, tmp_path):
    # _is_target が例外を投げても return 0 (非ブロック) のまま、内部の不具合を stderr に出す
    # (違反ではないので additionalContext には載せない)。
    def _boom(_path):
        raise RuntimeError("boom")

    monkeypatch.setattr(MOD, "_is_target", _boom)
    p = _write_target(tmp_path, VALID_FM)
    rc = _run_main(monkeypatch, {"tool_input": {"file_path": str(p)}})
    assert rc == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    err = json.loads(captured.err)
    assert err["error"] == "internal error: RuntimeError: boom"


# ── main: subprocess end-to-end ──────────────────────────────────────────────
def _run_subprocess(payload):
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
    )


def test_subprocess_valid_exit0_no_output(tmp_path):
    p = _write_target(tmp_path, VALID_FM)
    res = _run_subprocess({"tool_input": {"file_path": str(p)}})
    assert res.returncode == 0
    assert res.stdout.strip() == ""
    assert res.stderr.strip() == ""


def test_subprocess_violation_exit0_with_additional_context(tmp_path):
    fm = (
        "---\n"
        "name: run-foo\n"
        "description: 十分に長い説明文です(10文字以上)\n"
        "version: 1.0.0\n"
        "owner: team-x\n"  # kind 欠落
        "---\n"
    )
    p = _write_target(tmp_path, fm)
    res = _run_subprocess({"tool_input": {"file_path": str(p)}})
    assert res.returncode == 0  # 非ブロック
    assert res.stderr.strip() == ""
    hso = json.loads(res.stdout)["hookSpecificOutput"]
    assert hso["hookEventName"] == "PostToolUse"
    assert str(p) in hso["additionalContext"] and "kind" in hso["additionalContext"]


def test_subprocess_empty_stdin_exit0(tmp_path):
    res = subprocess.run(
        [sys.executable, str(SCRIPT)],
        input="",
        text=True,
        capture_output=True,
    )
    assert res.returncode == 0
    assert res.stdout.strip() == ""
    assert res.stderr.strip() == ""


# ── Codex の apply_patch (tool_input.command の patch 本文) ─────────────────────
def _apply_patch_payload(*lines):
    return {"tool_name": "apply_patch", "tool_input": {"command": "\n".join(lines)}}


def test_main_codex_apply_patch_update_file_is_linted(monkeypatch, capsys, tmp_path):
    # Codex は file_path を渡さない。patch 本文の Update File の行から対象を取る。
    p = _write_target(tmp_path, "frontmatter 無しの本文\n")
    payload = _apply_patch_payload("*** Begin Patch", f"*** Update File: {p}", "*** End Patch")
    assert _run_main(monkeypatch, payload) == 0
    assert f"- {p}: frontmatter not found" in _context(capsys)


def test_main_codex_apply_patch_reports_every_target(monkeypatch, capsys, tmp_path):
    bad = _write_target(tmp_path, "frontmatter 無し\n")
    agents = tmp_path / "agents"
    agents.mkdir()
    bad_agent = agents / "foo-reviewer.md"
    bad_agent.write_text(AGENT_FM_HEAD + "---\n", encoding="utf-8")  # tools 無し
    payload = _apply_patch_payload(
        "*** Begin Patch",
        f"*** Add File: {bad}",
        f"*** Update File: {tmp_path / 'README.md'}",  # 対象外
        f"*** Update File: {bad_agent}",
        "*** End Patch",
    )
    assert _run_main(monkeypatch, payload) == 0
    ctx = _context(capsys)
    assert f"- {bad}:" in ctx and f"- {bad_agent}:" in ctx
    assert "README.md" not in ctx


def test_main_codex_apply_patch_delete_file_is_ignored(monkeypatch, capsys, tmp_path):
    # Delete File は消えたパスなので検査しない (存在しない SKILL.md を違反にしない)。
    gone = tmp_path / "SKILL.md"
    payload = _apply_patch_payload("*** Begin Patch", f"*** Delete File: {gone}", "*** End Patch")
    assert _run_main(monkeypatch, payload) == 0
    _assert_silent(capsys)


def test_main_command_without_apply_patch_tool_name_is_ignored(monkeypatch, capsys, tmp_path):
    # tool_input.command は apply_patch のときだけ patch 本文として読む (Bash の command を誤読しない)。
    p = _write_target(tmp_path, "frontmatter 無し\n")
    payload = {"tool_name": "Bash", "tool_input": {"command": f"*** Update File: {p}"}}
    assert _run_main(monkeypatch, payload) == 0
    _assert_silent(capsys)
