"""Genuine functional tests for
plugins/harness-creator/skills/run-build-skill/scripts/build-subagent.py.

SKILL.md から Claude Code subagent markdown を生成する決定論スクリプト。
network / keychain は無し (純粋なファイル I/O とテキスト変換)。

スクリプトを実ファイルパスから importlib でロードし、

- parse_frontmatter: frontmatter 無し / 区切り不足 / scalar / クォート除去 /
  inline list ([] / 空) / "  - " 継続 list / コメント行 (#) スキップ / 空行スキップ
- extract_section: 見出し抽出 / 次の ## までで打ち切り / 末尾まで / 不在で ""
- map_tools: str 入力 / list 入力 / "Bash(python3 *)" の括弧除去 / 重複除去 / 空/None
- main: SKILL.md 不在 exit2 / 正常生成 (description / tools / model 行) /
  goal-seek 節優先 / legacy Steps フォールバック / steps 不在の placeholder /
  ### 見出しの抽出 / Purpose 節の role 反映 / 出力先 mkdir / stdout=生成パス /
  description フォールバック / tools 無しなら tools 行省略
- kindAgent 契約: 文字列形 allowed-tools の分割 / tools 既定は Read (全継承は --tools-inherit
  明示時だけ tools-inherit: true) / advisor と --tools-inherit の組み合わせは exit 2 /
  kind・version・owner・context_isolation の出力 (version・owner は推測で埋めない) /
  生成物が lint-capability-manifest・validate-frontmatter・lint-agent-prompt-content を通る

を tmp_path 配下の fixture で実入力 assert + main を subprocess(sys.executable) と
in-process(monkeypatch sys.argv) の両経路で確認。repo は汚さない。
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (
    ROOT
    / "plugins"
    / "harness-creator"
    / "skills"
    / "run-build-skill"
    / "scripts"
    / "build-subagent.py"
)
LINT = SCRIPT.parent / "lint-capability-manifest.py"
VALIDATE_FM = ROOT / "plugins" / "skill-governance-lint" / "scripts" / "validate-frontmatter.py"
CONTENT_LINT = ROOT / "plugins" / "harness-creator" / "scripts" / "lint-agent-prompt-content.py"

_SPEC = importlib.util.spec_from_file_location("build_subagent_s3", SCRIPT)
BS = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(BS)


def _write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


GOAL_SEEK_SKILL = """---
name: run-build-skill
description: Build a skill from a brief
allowed-tools:
  - Bash(python3 *)
  - Read
  - Write
---

## Purpose & Output Contract

Generate artifacts from a SKILL brief and emit a build trace.

## ゴールシーク実行

### Step 1: 要件を読む

最初に要件を把握する。

### Step 2: 生成する

成果物を生成する。

## 次の節

無視されるべき本文。
"""

# commonCore (name/description/kind/version/owner) を満たす SKILL.md
FULL_SKILL = """---
name: run-foo
description: 十分に長い説明文を持つテスト用スキルです
kind: run
version: 2.3.4
owner: team-x
allowed-tools:
  - Bash(python3 *)
  - Read
---
## Steps
### A: x
"""


# ===================== parse_frontmatter =====================

def test_parse_frontmatter_no_leading_marker():
    fm, body = BS.parse_frontmatter("no frontmatter\njust body\n")
    assert fm == {}
    assert body == "no frontmatter\njust body\n"


def test_parse_frontmatter_insufficient_markers():
    # "---" は一つだけ → split で parts < 3
    fm, body = BS.parse_frontmatter("---\nname: foo\n")
    assert fm == {}


def test_parse_frontmatter_scalar_and_quote_strip():
    fm, body = BS.parse_frontmatter('---\nname: foo\ndescription: "a b"\n---\nBODY\n')
    assert fm["name"] == "foo"
    assert fm["description"] == "a b"
    assert "BODY" in body


def test_parse_frontmatter_inline_list():
    fm, _ = BS.parse_frontmatter("---\nallowed-tools: [Read, Write]\n---\n")
    assert fm["allowed-tools"] == ["Read", "Write"]


def test_parse_frontmatter_empty_inline_list():
    fm, _ = BS.parse_frontmatter("---\nallowed-tools: []\n---\n")
    assert fm["allowed-tools"] == []


def test_parse_frontmatter_block_list():
    fm, _ = BS.parse_frontmatter(
        "---\nallowed-tools:\n  - Read\n  - Write\n---\n")
    assert fm["allowed-tools"] == ["Read", "Write"]


def test_parse_frontmatter_comment_and_blank_lines_skipped():
    fm, _ = BS.parse_frontmatter(
        "---\n# a comment\n\nname: foo\n---\n")
    assert fm == {"name": "foo"}


def test_parse_frontmatter_unmatched_line_ignored():
    # ": " も "  - " も無い行 (key 抽出失敗) は無視
    fm, _ = BS.parse_frontmatter("---\nname: foo\nthis line has no colon\n---\n")
    assert fm == {"name": "foo"}


def test_parse_frontmatter_list_item_without_active_key():
    # cur_list_key が無い状態の "  - " は list へ加えられず regex で skip される
    fm, _ = BS.parse_frontmatter("---\n  - orphan\nname: foo\n---\n")
    assert fm == {"name": "foo"}


def test_parse_frontmatter_strips_inline_comment_of_unquoted_scalar():
    # version に注記を付けた SKILL.md (run-build-skill など) から注記ごと version を写さない
    fm, _ = BS.parse_frontmatter(
        '---\nversion: 0.3.0 # + 注記\nowner: "team # x"\ntag: C#\n---\n')
    assert fm["version"] == "0.3.0"
    assert fm["owner"] == "team # x"  # 引用符の中の # はコメントではない
    assert fm["tag"] == "C#"          # 空白の後でない # はコメントではない


# ===================== extract_section =====================

def test_extract_section_basic():
    body = "## A\nalpha\n## B\nbeta\n"
    assert BS.extract_section(body, "## A") == "alpha"
    assert BS.extract_section(body, "## B") == "beta"


def test_extract_section_to_end_when_no_next():
    body = "## Only\nline1\nline2\n"
    assert BS.extract_section(body, "## Only") == "line1\nline2"


def test_extract_section_missing_returns_empty():
    assert BS.extract_section("## A\nx\n", "## Missing") == ""


# ===================== map_tools =====================

def test_map_tools_str_input():
    assert BS.map_tools("Read") == "Read"


def test_map_tools_list_strips_parens():
    assert BS.map_tools(["Bash(python3 *)", "Read"]) == "Bash, Read"


def test_map_tools_dedup():
    assert BS.map_tools(["Read", "Read", "Write"]) == "Read, Write"


def test_map_tools_strips_space_args():
    # 空白区切りの引数も base のみ残す
    assert BS.map_tools(["Bash echo hi"]) == "Bash"


def test_map_tools_empty_list():
    assert BS.map_tools([]) == ""


def test_map_tools_comma_string_splits_each_tool():
    # 文字列形 allowed-tools は 1 トークン扱いせず、カンマで個々のツールへ分ける
    assert BS.map_tools("Read, Write, Bash(python3 *)") == "Read, Write, Bash"


def test_map_tools_space_string_keeps_paren_args_together():
    # 空白区切りでも、括弧内の空白・カンマでは分けない
    assert BS.map_tools("Read Bash(git add, git commit) Grep") == "Read, Bash, Grep"


def test_map_tools_unclosed_paren_does_not_leak_args():
    assert BS.map_tools("Read, Bash(python3 *") == "Read, Bash"


def test_map_tools_none():
    assert BS.map_tools(None) == ""


# ===================== main() in-process =====================

def _run_main_inproc(monkeypatch, capsys, **kwargs):
    argv = ["build-subagent.py"]
    for k, v in kwargs.items():
        flag = f"--{k.replace('_', '-')}"
        # True は値を取らないフラグ (--tools-inherit など) として渡す
        argv += [flag] if v is True else [flag, str(v)]
    monkeypatch.setattr(sys, "argv", argv)
    rc = BS.main()
    out = capsys.readouterr().out
    return rc, out


def test_main_skill_md_not_found(tmp_path, monkeypatch, capsys):
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="x", skill_md=str(tmp_path / "nope.md"),
        output_dir=str(tmp_path / "out"))
    assert rc == 2


def test_main_full_goal_seek_generation(tmp_path, monkeypatch, capsys):
    skill = tmp_path / "SKILL.md"
    _write(skill, GOAL_SEEK_SKILL)
    out_dir = tmp_path / "agents"
    rc, stdout = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="run-build-skill", skill_md=str(skill),
        output_dir=str(out_dir), model="opus")
    assert rc == 0
    out_path = out_dir / "run-build-skill-subagent.md"
    assert out_path.exists()
    assert str(out_path) in stdout
    content = out_path.read_text(encoding="utf-8")
    # frontmatter
    assert "name: run-build-skill-subagent" in content
    assert 'description: "Build a skill from a brief"' in content
    assert "tools: Bash, Read, Write" in content
    assert "model: opus" in content
    # role 節は Purpose を反映
    assert "Generate artifacts from a SKILL brief" in content
    # goal-seek の ### Step 見出しが箇条書きに変換される
    assert "- Step 1: 要件を読む" in content
    assert "- Step 2: 生成する" in content
    # 次の節の本文は混入しない
    assert "無視されるべき本文" not in content


def test_main_legacy_steps_fallback(tmp_path, monkeypatch, capsys):
    skill = tmp_path / "SKILL.md"
    _write(skill,
           "---\nname: legacy\ndescription: legacy skill\n---\n"
           "## Steps\n\n### S1: do this\nbody\n\n## End\n")
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="legacy", skill_md=str(skill), output_dir=str(out_dir))
    assert rc == 0
    content = (out_dir / "legacy-subagent.md").read_text(encoding="utf-8")
    assert "- S1: do this" in content


def test_main_steps_without_subheadings_keeps_raw(tmp_path, monkeypatch, capsys):
    # Steps 節はあるが ### が一つも無い → 生テキストが残る (lines 空分岐)
    skill = tmp_path / "SKILL.md"
    _write(skill,
           "---\nname: raw\ndescription: raw skill\n---\n"
           "## Steps\nplain step text only\n## End\n")
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="raw", skill_md=str(skill), output_dir=str(out_dir))
    assert rc == 0
    content = (out_dir / "raw-subagent.md").read_text(encoding="utf-8")
    assert "plain step text only" in content


def test_main_no_steps_section_placeholder(tmp_path, monkeypatch, capsys):
    skill = tmp_path / "SKILL.md"
    _write(skill, "---\nname: nosteps\ndescription: d\n---\n## Other\nx\n")
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="nosteps", skill_md=str(skill), output_dir=str(out_dir))
    assert rc == 0
    content = (out_dir / "nosteps-subagent.md").read_text(encoding="utf-8")
    assert "Return the requested result with traceable evidence" in content


def test_main_no_purpose_uses_description_and_placeholder(tmp_path, monkeypatch, capsys):
    skill = tmp_path / "SKILL.md"
    _write(skill, "---\nname: np\ndescription: just a desc\n---\n## Steps\n### A: x\n")
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="np", skill_md=str(skill), output_dir=str(out_dir))
    assert rc == 0
    content = (out_dir / "np-subagent.md").read_text(encoding="utf-8")
    # role 節は purpose が無いので description を採用
    assert "## Goal\n\njust a desc" in content
    # 出力節は purpose 不在の placeholder
    assert "Report unmet criteria and observations to the parent." in content


def test_main_no_description_fallback(tmp_path, monkeypatch, capsys):
    # description が空 → fallback "Subagent derived from <name>"
    skill = tmp_path / "SKILL.md"
    _write(skill, "---\nname: nodesc\n---\n## Steps\n### A: x\n")
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="nodesc", skill_md=str(skill), output_dir=str(out_dir))
    assert rc == 0
    content = (out_dir / "nodesc-subagent.md").read_text(encoding="utf-8")
    assert 'description: "Subagent derived from nodesc"' in content


def test_main_no_tools_defaults_to_read(tmp_path, monkeypatch, capsys):
    # allowed-tools 無し → 全道具を継承させないよう tools: Read を出す
    skill = tmp_path / "SKILL.md"
    _write(skill, "---\nname: notools\ndescription: d\n---\n## Steps\n### A: x\n")
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="notools", skill_md=str(skill), output_dir=str(out_dir))
    assert rc == 0
    content = (out_dir / "notools-subagent.md").read_text(encoding="utf-8")
    assert "tools: Read" in content
    assert "tools-inherit" not in content  # 全継承は既定にしない (明示したときだけ)
    # model 行は常にある
    assert "model: inherit" in content


def test_main_tools_inherit_flag_declares_inherit(tmp_path, monkeypatch, capsys):
    # --tools-inherit を明示したときだけ、tools の値ではなく別キーで全ツール継承を宣言する
    skill = tmp_path / "SKILL.md"
    _write(skill, "---\nname: inh\ndescription: d\n---\n## Steps\n### A: x\n")
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="inh", skill_md=str(skill), output_dir=str(out_dir),
        tools_inherit=True)
    assert rc == 0
    content = (out_dir / "inh-subagent.md").read_text(encoding="utf-8")
    assert "tools-inherit: true" in content
    assert "\ntools:" not in content
    assert "Write only within the parent-authorized scope" in content  # 全ツール継承は書き込みの道具を含むので auto は writer


def test_main_tools_inherit_overrides_allowed_tools(tmp_path, monkeypatch, capsys):
    skill = tmp_path / "SKILL.md"
    _write(skill, FULL_SKILL)
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="run-foo", skill_md=str(skill), output_dir=str(out_dir),
        tools_inherit=True)
    assert rc == 0
    content = (out_dir / "run-foo-subagent.md").read_text(encoding="utf-8")
    assert "tools-inherit: true" in content
    assert "\ntools:" not in content  # tools と tools-inherit は併記しない


@pytest.mark.parametrize("allowed", ["", "allowed-tools: [Read, Grep]\n"])
def test_advisor_with_tools_inherit_is_rejected(tmp_path, allowed):
    # 全ツール継承は書き込みの道具を含むので、読み取り専用の advisor とは組み合わせられない
    skill = tmp_path / "SKILL.md"
    _write(skill, f"---\nname: run-x\ndescription: d\n{allowed}---\n## Purpose & Output Contract\nx\n")
    r = subprocess.run([sys.executable, str(SCRIPT), "--skill-name", "run-x", "--skill-md", str(skill),
                        "--output-dir", str(tmp_path / "agents"), "--role", "advisor", "--tools-inherit"],
                       capture_output=True, text=True)
    assert r.returncode == 2, r.stdout + r.stderr
    assert "advisor role cannot" in r.stderr and "--tools-inherit" in r.stderr
    assert not (tmp_path / "agents" / "run-x-subagent.md").exists()


def test_main_emits_capability_manifest_fields(tmp_path, monkeypatch, capsys):
    skill = tmp_path / "SKILL.md"
    _write(skill, FULL_SKILL)
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="run-foo", skill_md=str(skill), output_dir=str(out_dir))
    assert rc == 0
    content = (out_dir / "run-foo-subagent.md").read_text(encoding="utf-8")
    assert "kind: agent" in content
    assert 'version: "2.3.4"' in content  # SKILL.md の version を引き継ぐ
    assert 'owner: "team-x"' in content
    assert "\ncontext_isolation: inherit\n" in content
    assert "\nisolation:" not in content  # worktree を頼まない限り公式の isolation は出さない


def test_main_version_comment_is_not_copied(tmp_path, monkeypatch, capsys):
    skill = tmp_path / "SKILL.md"
    _write(skill, FULL_SKILL.replace("version: 2.3.4\n", "version: 2.3.4 # 変種の注記\n"))
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="run-foo", skill_md=str(skill), output_dir=str(out_dir))
    assert rc == 0
    content = (out_dir / "run-foo-subagent.md").read_text(encoding="utf-8")
    assert 'version: "2.3.4"\n' in content


def test_main_version_and_owner_not_guessed(tmp_path, monkeypatch, capsys):
    # version と owner は同じ規則: SKILL.md に無ければ省き、lint に欠落を報告させる (0.1.0 で補わない)
    skill = tmp_path / "SKILL.md"
    _write(skill, "---\nname: bare\ndescription: d\n---\n## Steps\n### A: x\n")
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="bare", skill_md=str(skill), output_dir=str(out_dir))
    assert rc == 0
    content = (out_dir / "bare-subagent.md").read_text(encoding="utf-8")
    assert "version:" not in content
    assert "owner:" not in content


def test_main_assign_skill_defaults_to_fork(tmp_path, monkeypatch, capsys):
    skill = tmp_path / "SKILL.md"
    _write(skill, "---\nname: assign-x\ndescription: d\n---\n## Steps\n### A: x\n")
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="assign-x", skill_md=str(skill), output_dir=str(out_dir))
    assert rc == 0
    content = (out_dir / "assign-x-subagent.md").read_text(encoding="utf-8")
    assert "\ncontext_isolation: fork\n" in content


def test_main_isolation_flag_overrides_default(tmp_path, monkeypatch, capsys):
    skill = tmp_path / "SKILL.md"
    _write(skill, "---\nname: assign-y\ndescription: d\n---\n## Steps\n### A: x\n")
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="assign-y", skill_md=str(skill), output_dir=str(out_dir),
        isolation="worktree")
    assert rc == 0
    content = (out_dir / "assign-y-subagent.md").read_text(encoding="utf-8")
    # 旧引数 --isolation worktree は --worktree として扱い、context 分離は既定 (assign-* は fork) のまま
    assert "\nisolation: worktree\n" in content
    assert "\ncontext_isolation: fork\n" in content


@pytest.mark.parametrize("flags,expected,worktree", [
    ({"context_isolation": "inherit"}, "inherit", False),
    ({"isolation": "inherit"}, "inherit", False),  # 旧引数は --context-isolation の別名
    ({"worktree": True}, "fork", True),
    ({"context_isolation": "inherit", "worktree": True}, "inherit", True),
])
def test_main_context_isolation_and_worktree_flags(tmp_path, monkeypatch, capsys, flags, expected, worktree):
    skill = tmp_path / "SKILL.md"
    _write(skill, "---\nname: assign-z\ndescription: d\n---\n## Steps\n### A: x\n")
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="assign-z", skill_md=str(skill), output_dir=str(out_dir), **flags)
    assert rc == 0
    content = (out_dir / "assign-z-subagent.md").read_text(encoding="utf-8")
    assert f"\ncontext_isolation: {expected}\n" in content
    assert ("\nisolation: worktree\n" in content) is worktree


def test_main_rejects_both_isolation_spellings(tmp_path, monkeypatch, capsys):
    skill = tmp_path / "SKILL.md"
    _write(skill, "---\nname: run-q\ndescription: d\n---\n## Steps\n### A: x\n")
    with pytest.raises(SystemExit) as excinfo:
        _run_main_inproc(
            monkeypatch, capsys,
            skill_name="run-q", skill_md=str(skill), output_dir=str(tmp_path / "agents"),
            context_isolation="fork", isolation="inherit")
    assert excinfo.value.code == 2


def test_main_creates_nested_output_dir(tmp_path, monkeypatch, capsys):
    skill = tmp_path / "SKILL.md"
    _write(skill, "---\nname: nest\ndescription: d\n---\n## Steps\n### A: x\n")
    out_dir = tmp_path / "deep" / "nested" / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="nest", skill_md=str(skill), output_dir=str(out_dir))
    assert rc == 0
    assert (out_dir / "nest-subagent.md").exists()


def test_main_custom_model(tmp_path, monkeypatch, capsys):
    skill = tmp_path / "SKILL.md"
    _write(skill, "---\nname: cm\ndescription: d\n---\n## Steps\n### A: x\n")
    out_dir = tmp_path / "agents"
    rc, _ = _run_main_inproc(
        monkeypatch, capsys,
        skill_name="cm", skill_md=str(skill), output_dir=str(out_dir),
        model="sonnet")
    assert rc == 0
    content = (out_dir / "cm-subagent.md").read_text(encoding="utf-8")
    assert "model: sonnet" in content


# ===================== main() via subprocess (__main__ 経路) =====================

def test_subprocess_full_generation(tmp_path):
    skill = tmp_path / "SKILL.md"
    _write(skill, GOAL_SEEK_SKILL)
    out_dir = tmp_path / "agents"
    r = subprocess.run(
        [sys.executable, str(SCRIPT),
         "--skill-name", "run-build-skill",
         "--skill-md", str(skill),
         "--output-dir", str(out_dir)],
        capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    out_path = out_dir / "run-build-skill-subagent.md"
    assert out_path.exists()
    assert r.stdout.strip() == str(out_path)


def test_subprocess_skill_md_not_found(tmp_path):
    r = subprocess.run(
        [sys.executable, str(SCRIPT),
         "--skill-name", "x",
         "--skill-md", str(tmp_path / "ghost.md"),
         "--output-dir", str(tmp_path / "out")],
        capture_output=True, text=True)
    assert r.returncode == 2
    assert "SKILL.md not found" in r.stderr


def test_subprocess_missing_required_arg(tmp_path):
    # --skill-name 必須 → argparse が exit 2
    r = subprocess.run(
        [sys.executable, str(SCRIPT), "--skill-md", str(tmp_path / "x.md")],
        capture_output=True, text=True)
    assert r.returncode == 2
    assert "required" in r.stderr.lower() or "usage" in r.stderr.lower()


# ===================== 生成物 × tools 宣言の消費側 lint 契約 (HarnessHub-eh99) =====================
# schema・生成器・lint の tools 表現がずれると、生成器どおりの agent 定義ほど lint で赤になる。

def _generate(tmp_path, skill_text, skill_name="run-foo", extra=()):
    skill = tmp_path / "SKILL.md"
    _write(skill, skill_text)
    r = subprocess.run(
        [sys.executable, str(SCRIPT),
         "--skill-name", skill_name,
         "--skill-md", str(skill),
         "--output-dir", str(tmp_path / "agents"), *extra],
        capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return Path(r.stdout.strip())


def _lint_context(path: Path) -> str:
    """lint hook が返す additionalContext の文 (違反が無ければ空文字)。

    違反は stdout の hookSpecificOutput.additionalContext に載り、stderr は hook 内部の不具合だけ。
    """
    r = subprocess.run(
        [sys.executable, str(LINT)],
        input=json.dumps({"tool_input": {"file_path": str(path)}}),
        capture_output=True, text=True)
    assert r.returncode == 0
    assert r.stderr.strip() == ""
    if not r.stdout.strip():
        return ""
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]


def test_generated_agent_with_tools_passes_lint(tmp_path):
    out = _generate(tmp_path, FULL_SKILL)
    assert "tools: Bash, Read" in out.read_text(encoding="utf-8")
    assert _lint_context(out) == ""


def test_generated_inherit_agent_passes_lint(tmp_path):
    # 全継承は --tools-inherit を明示したときだけ (allowed-tools 無しの既定は tools: Read)
    no_tools = "\n".join(
        ln for ln in FULL_SKILL.splitlines()
        if ln != "allowed-tools:" and not ln.startswith("  - ")) + "\n"
    out = _generate(tmp_path, no_tools, extra=("--tools-inherit",))
    assert "tools-inherit: true" in out.read_text(encoding="utf-8")
    assert _lint_context(out) == ""


def test_generated_agent_without_owner_is_flagged_by_lint(tmp_path):
    # owner を推測で埋めないので、SKILL.md 側の欠落はそのまま lint が報告する
    no_owner = FULL_SKILL.replace("owner: team-x\n", "")
    out = _generate(tmp_path, no_owner)
    ctx = _lint_context(out)
    assert str(out) in ctx and "owner" in ctx


def test_generated_agent_without_version_is_flagged_by_lint(tmp_path):
    # version も owner と同じ規則 (0.1.0 で補わない)
    no_version = FULL_SKILL.replace("version: 2.3.4\n", "")
    out = _generate(tmp_path, no_version)
    ctx = _lint_context(out)
    assert str(out) in ctx and "version" in ctx


@pytest.mark.parametrize("extra", [(), ("--tools-inherit",)])
def test_generated_agent_passes_validate_frontmatter_and_content_lint(tmp_path, extra):
    # tools と tools-inherit: true のどちらの生成物も、frontmatter と本文 7 層の lint を通る
    out = _generate(tmp_path, FULL_SKILL, extra=extra)
    r = subprocess.run([sys.executable, str(VALIDATE_FM), str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    r = subprocess.run([sys.executable, str(CONTENT_LINT), "--mode", "agent", "--plugins-dir", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr

@pytest.mark.parametrize('language', ['ja', 'en'])
@pytest.mark.parametrize('role,tools', [('advisor', '[Read, Glob]'), ('writer', '[Read, Write]')])
def test_generated_agents_pass_consumer_lints_and_keep_japanese_purpose(tmp_path, language, role, tools):
    skill = tmp_path / 'SKILL.md'
    skill.write_text(f'---\nname: run-example\ndescription: 日本語の生成契約\nallowed-tools: {tools}\n---\n# run-example\n\n## 目的と出力契約\n\n依頼された出力に必須項目と根拠を保持する。\n\n## ゴールシーク実行\n\n### 検証\n必要な出力契約を確かめる。\n')
    result = subprocess.run([sys.executable, str(SCRIPT), '--skill-name', 'run-example', '--skill-md', str(skill), '--output-dir', str(tmp_path / 'agents'), '--language', language, '--role', role], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    agent = tmp_path / 'agents/run-example-subagent.md'
    assert '依頼された出力に必須項目と根拠を保持する。' in agent.read_text()
    plugin = SCRIPT.parents[3]
    verifier = plugin / 'scripts/lint-agent-prompt-content.py'
    result = subprocess.run([sys.executable, str(verifier), '--mode', 'agent', '--plugins-dir', str(tmp_path)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    section_lint = plugin.parent / 'skill-governance-lint/scripts/lint-agent-prompt-section.py'
    result = subprocess.run([sys.executable, str(section_lint), str(agent)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_advisor_cannot_receive_write_tools(tmp_path):
    skill = tmp_path / 'SKILL.md'
    skill.write_text('---\nname: run-example\ndescription: example\nallowed-tools: [Read, Write]\n---\n## Purpose & Output Contract\nReturn output.\n')
    result = subprocess.run([sys.executable, str(SCRIPT), '--skill-name', 'run-example', '--skill-md', str(skill), '--output-dir', str(tmp_path / 'agents'), '--role', 'advisor'], capture_output=True, text=True)
    assert result.returncode == 2
    assert 'advisor role cannot' in result.stderr
    assert not (tmp_path / 'agents/run-example-subagent.md').exists()

@pytest.mark.parametrize('value', ['Read, Write, Bash(python3 *)', ['Read', 'Write', 'Bash(python3 *)']])
def test_tools_scalar_and_list_have_the_same_permissions(value):
    assert BS.map_tools(value) == 'Read, Write, Bash'


@pytest.mark.parametrize('tools', ['Read, Write, Bash(python3 *)', '[Read, Edit, Bash(python3 *)]'])
def test_auto_writer_role_and_advisor_rejection_share_normalized_tools(tmp_path, tools):
    skill = tmp_path / 'SKILL.md'
    skill.write_text(f'---\nname: run-example\ndescription: example\nallowed-tools: {tools}\n---\n## Purpose & Output Contract\nProduce the requested artifact.\n')
    args = [sys.executable, str(SCRIPT), '--skill-name', 'run-example', '--skill-md', str(skill), '--output-dir', str(tmp_path / 'agents')]
    result = subprocess.run(args, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    content = (tmp_path / 'agents/run-example-subagent.md').read_text()
    assert 'tools: Read, ' in content and ', Bash\n' in content
    assert 'Write only within the parent-authorized scope' in content
    result = subprocess.run(args + ['--role', 'advisor'], capture_output=True, text=True)
    assert result.returncode == 2
    assert 'advisor role cannot' in result.stderr


# ===================== review B の [低] の回帰 =====================

@pytest.mark.parametrize("tools", ["[Read, MultiEdit]", "[Read, NotebookEdit]", "Read MultiEdit"])
def test_advisor_rejects_every_write_tool(tmp_path, tools):
    """Write・Edit 以外の書き込みの道具 (MultiEdit・NotebookEdit) でも advisor を拒否する。"""
    skill = tmp_path / "SKILL.md"
    _write(skill, f"---\nname: run-x\ndescription: d\nallowed-tools: {tools}\n---\n## Purpose & Output Contract\nx\n")
    base = [sys.executable, str(SCRIPT), "--skill-name", "run-x", "--skill-md", str(skill),
            "--output-dir", str(tmp_path / "agents")]
    r = subprocess.run(base + ["--role", "advisor"], capture_output=True, text=True)
    assert r.returncode == 2 and "advisor role cannot" in r.stderr
    r = subprocess.run(base, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "Write only within the parent-authorized scope" in (tmp_path / "agents/run-x-subagent.md").read_text(encoding="utf-8")


def test_map_tools_space_separated_scalar_keeps_every_tool():
    assert BS.map_tools("Read Grep Glob") == "Read, Grep, Glob"
    assert BS.map_tools("Read Bash(python3 *) Grep") == "Read, Bash, Grep"


@pytest.mark.parametrize("name", ["../esc", "a/b", "..", ""])
def test_invalid_skill_name_is_rejected(tmp_path, name):
    skill = tmp_path / "SKILL.md"
    _write(skill, "---\nname: x\ndescription: d\n---\n")
    r = subprocess.run([sys.executable, str(SCRIPT), "--skill-name", name, "--skill-md", str(skill),
                        "--output-dir", str(tmp_path / "r" / "c")], capture_output=True, text=True)
    assert r.returncode == 2
    assert not list(tmp_path.rglob("*-subagent.md"))


def test_output_dir_is_file_and_non_utf8_skill_are_input_errors(tmp_path):
    skill = tmp_path / "SKILL.md"
    _write(skill, "---\nname: x\ndescription: d\n---\n")
    blocker = tmp_path / "blocker"
    blocker.write_text("x", encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPT), "--skill-name", "x", "--skill-md", str(skill),
                        "--output-dir", str(blocker)], capture_output=True, text=True)
    assert r.returncode == 2 and "Traceback" not in r.stderr
    skill.write_bytes(b"\xff---\n")
    r = subprocess.run([sys.executable, str(SCRIPT), "--skill-name", "x", "--skill-md", str(skill),
                        "--output-dir", str(tmp_path / "a")], capture_output=True, text=True)
    assert r.returncode == 2 and "Traceback" not in r.stderr


def test_quoted_description_escapes_are_decoded():
    fm, _ = BS.parse_frontmatter('---\ndescription: "say \\"hi\\""\nname: \'it\'\'s\'\n---\n')
    assert fm["description"] == 'say "hi"'
    assert fm["name"] == "it's"


def test_derived_read_only_agent_keeps_boundary_and_completion():
    body = BS.render_agent_body("x-subagent", "p", "", "ja", "advisor")
    assert "読み取り専用" in body
    assert "## ゴール" in body and "## 完了条件" in body
    assert "自己採点" not in body


def test_header_documents_language_and_role():
    head = SCRIPT.read_text(encoding="utf-8").split('"""', 1)[0]
    assert "--language" in head and "--role" in head


# ===================== 引用符付きの道具名 (advisor のすり抜け) の回帰 =====================

@pytest.mark.parametrize("tools_block", [
    "allowed-tools:\n  - Read\n  - \"Write\"\n",
    "allowed-tools:\n  - Read\n  - 'Edit'\n",
    "allowed-tools: [\"Write\"]\n",
    "allowed-tools: [Read, 'MultiEdit']\n",
    "allowed-tools: Read \"Write\"\n",
])
def test_advisor_rejects_quoted_write_tools(tmp_path, tools_block):
    """引用符で囲んだ書き込みの道具も、advisor では exit 2 で止める。"""
    skill = tmp_path / "SKILL.md"
    _write(skill, f"---\nname: run-x\ndescription: d\n{tools_block}---\n## Purpose & Output Contract\nx\n")
    r = subprocess.run([sys.executable, str(SCRIPT), "--skill-name", "run-x", "--skill-md", str(skill),
                        "--output-dir", str(tmp_path / "agents"), "--role", "advisor"],
                       capture_output=True, text=True)
    assert r.returncode == 2, r.stdout + r.stderr
    assert "advisor role cannot" in r.stderr
    assert not (tmp_path / "agents" / "run-x-subagent.md").exists()


def test_parse_frontmatter_unquotes_list_items():
    fm, _ = BS.parse_frontmatter('---\na:\n  - "Write"\n  - \'Edit\'\nb: ["Read", Grep]\n---\n')
    assert fm["a"] == ["Write", "Edit"]
    assert fm["b"] == ["Read", "Grep"]
    assert BS.map_tools(fm["a"]) == "Write, Edit"
