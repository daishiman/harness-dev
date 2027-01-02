"""assign-plugin-package-evaluator/scripts/validate-plugin-package.py の genuine 機能テスト。

PKG-002〜008 / PKG-014 の各 sub-check を実ファイルパスから importlib でロードし、tmp_path に
合格 fixture / 各違反 fixture を作って純関数を直接呼び、findings の内容を assert する。
さらに main を subprocess (sys.executable) で起動し、exit code / JSON 出力 / 引数エラー
(--check 不正, plugin 不在) を検証する。network/keychain は一切叩かない。

実 repo の plugins は一切書き換えず、全 fixture は tmp_path 配下に構築する。
"""
from __future__ import annotations

import importlib.util
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "plugins" / "harness-creator" / "skills" / "assign-plugin-package-evaluator"
    / "scripts" / "validate-plugin-package.py"
)

SPEC = importlib.util.spec_from_file_location("validate_plugin_package_uut", SCRIPT)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


# --- helpers -----------------------------------------------------------------

def _plugin(base: Path, name: str = "demo") -> Path:
    """tmp_path/<name> を plugin ルートとして返す (.claude-plugin は呼び出し側で作成)。"""
    d = base / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def _write_plugin_json(plugin_dir: Path, data: dict | None) -> None:
    cp = plugin_dir / ".claude-plugin"
    cp.mkdir(parents=True, exist_ok=True)
    if data is None:
        # 壊れた JSON を書く
        (cp / "plugin.json").write_text("{not json", encoding="utf-8")
    else:
        (cp / "plugin.json").write_text(json.dumps(data), encoding="utf-8")


def _write_package_contract(plugin_dir: Path, data: dict | None = None) -> None:
    """references/package-contract.json を書く (PKG-002 の contract 側必須ファイル)。"""
    refs = plugin_dir / "references"
    refs.mkdir(parents=True, exist_ok=True)
    if data is None:
        data = {"package_mode": "bundle", "entry_points": {}}
    (refs / "package-contract.json").write_text(json.dumps(data), encoding="utf-8")


def _write_skill(plugin_dir: Path, name: str, frontmatter: str | None,
                 body: str = "本文") -> Path:
    sk = plugin_dir / "skills" / name
    sk.mkdir(parents=True, exist_ok=True)
    md = sk / "SKILL.md"
    if frontmatter is None:
        md.write_text(body, encoding="utf-8")
    else:
        md.write_text(f"---\n{frontmatter}\n---\n{body}\n", encoding="utf-8")
    return md


def _full_required_fm() -> str:
    return (
        "name: demo-skill\n"
        "description: a demo\n"
        "kind: run\n"
        "responsibility_refs:\n  - r1\n"
        "schema_refs:\n  - s1\n"
        "manifest: m1"
    )


# ============================================================================
# now_iso / make_finding (純関数)
# ============================================================================

def test_now_iso_format():
    s = MOD.now_iso()
    # 2026-06-24T01:02:03Z 形式
    assert s.endswith("Z")
    assert "T" in s
    assert len(s) == 20


def test_make_finding_id_and_fields():
    f = MOD.make_finding("PKG-004", 7, "loc/x", "evi", severity="P1",
                         suggested_fix="fix it", auto_fixable=True)
    assert f["id"] == "F-PKG004-007"
    assert f["pkg_id"] == "PKG-004"
    assert f["severity"] == "P1"
    assert f["location"] == "loc/x"
    assert f["evidence"] == "evi"
    assert f["suggested_fix"] == "fix it"
    assert f["auto_fixable"] is True


def test_make_finding_defaults():
    f = MOD.make_finding("PKG-002", 1, "l", "e")
    assert f["severity"] == "P0"
    assert f["auto_fixable"] is False
    assert f["suggested_fix"] == ""


# ============================================================================
# parse_frontmatter
# ============================================================================

def test_parse_frontmatter_scalar_and_list():
    text = "---\nname: foo\nkind: run\nrefs:\n  - a\n  - b\n---\nbody"
    fm = MOD.parse_frontmatter(text)
    assert fm["name"] == "foo"
    assert fm["kind"] == "run"
    assert fm["refs"] == ["a", "b"]


def test_parse_frontmatter_no_opening_fence_returns_none():
    assert MOD.parse_frontmatter("no frontmatter here") is None


def test_parse_frontmatter_unterminated_returns_none():
    assert MOD.parse_frontmatter("---\nname: foo\nno closing fence") is None


def test_parse_frontmatter_dangling_list_item_ignored():
    # current_key が無い状態の "- x" は無視される
    text = "---\n- orphan\nname: foo\n---\nb"
    fm = MOD.parse_frontmatter(text)
    assert fm == {"name": "foo"}


# ============================================================================
# load_plugin_json / get_package_mode
# ============================================================================

def test_load_plugin_json_ok(tmp_path):
    p = _plugin(tmp_path)
    _write_plugin_json(p, {"name": "x", "package_mode": "bundle"})
    data = MOD.load_plugin_json(p)
    assert data["name"] == "x"


def test_load_plugin_json_missing_returns_none(tmp_path):
    p = _plugin(tmp_path)
    assert MOD.load_plugin_json(p) is None


def test_load_plugin_json_broken_returns_none(tmp_path):
    p = _plugin(tmp_path)
    _write_plugin_json(p, None)
    assert MOD.load_plugin_json(p) is None


def test_get_package_mode_default_skill_only(tmp_path):
    p = _plugin(tmp_path)
    assert MOD.get_package_mode(p) == "skill-only"


def test_get_package_mode_from_json(tmp_path):
    p = _plugin(tmp_path)
    _write_plugin_json(p, {"name": "x", "package_mode": "bundle"})
    assert MOD.get_package_mode(p) == "bundle"


@pytest.mark.parametrize("value", ["plugin", "", 3, None])
def test_get_package_mode_out_of_range_runs_as_bundle(tmp_path, value):
    """enum の外の値は skill-only として check を飛ばさず、bundle として全 check を流す。"""
    p = _plugin(tmp_path)
    _write_package_contract(p, {"package_mode": value, "entry_points": {}})
    assert MOD.get_package_mode(p) == "bundle"


def test_package_modes_match_schema_enums():
    """PACKAGE_MODES は package-contract.schema と findings.schema の enum と同じ。"""
    skills = SCRIPT.parents[2]
    for schema_path in (
        skills / "ref-pkg-contract" / "schemas" / "package-contract.schema.json",
        skills / "assign-plugin-package-evaluator" / "schemas" / "findings.schema.json",
    ):
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        assert list(MOD.PACKAGE_MODES) == schema["properties"]["package_mode"]["enum"], schema_path


# ============================================================================
# check_pkg_002 : plugin.json 必須キー
# ============================================================================

def test_pkg_002_missing_plugin_json(tmp_path):
    p = _plugin(tmp_path)
    fs = MOD.check_pkg_002(p)
    assert len(fs) == 1
    assert "plugin.json が存在しない" in fs[0]["evidence"]


def test_pkg_002_all_keys_present_no_findings(tmp_path):
    p = _plugin(tmp_path)
    _write_plugin_json(p, {k: "v" for k in MOD.PLUGIN_JSON_REQUIRED})
    _write_package_contract(p, {"package_mode": "bundle", "entry_points": {}})
    assert MOD.check_pkg_002(p) == []


def test_pkg_002_out_of_range_package_mode_is_finding(tmp_path):
    p = _plugin(tmp_path)
    _write_plugin_json(p, {k: "v" for k in MOD.PLUGIN_JSON_REQUIRED})
    _write_package_contract(p, {"package_mode": "plugin", "entry_points": {}})
    fs = MOD.check_pkg_002(p)
    assert len(fs) == 1
    assert fs[0]["location"].endswith("package-contract.json#package_mode")
    assert "'plugin'" in fs[0]["evidence"]


def test_pkg_002_missing_some_keys(tmp_path):
    p = _plugin(tmp_path)
    _write_plugin_json(p, {"name": "x", "version": "1"})
    _write_package_contract(p, {})
    fs = MOD.check_pkg_002(p)
    evid = {f["evidence"] for f in fs}
    # plugin.json 側 description / contract 側 package_mode + entry_points が欠落
    assert any("package_mode" in e for e in evid)
    assert any("entry_points" in e for e in evid)
    assert any("description" in e for e in evid)
    assert len(fs) == 3


def test_pkg_002_missing_package_contract(tmp_path):
    p = _plugin(tmp_path)
    _write_plugin_json(p, {k: "v" for k in MOD.PLUGIN_JSON_REQUIRED})
    fs = MOD.check_pkg_002(p)
    assert len(fs) == 1
    assert "package-contract.json" in fs[0]["evidence"]


def test_pkg_002_accepts_scoped_dependencies_within_allow_list(tmp_path):
    p = _plugin(tmp_path)
    _write_plugin_json(p, {k: "v" for k in MOD.PLUGIN_JSON_REQUIRED})
    _write_package_contract(p, {
        "package_mode": "bundle",
        "entry_points": {"skills": ["run-a", "run-b"]},
        "depends_on": ["dependency-a"],
        "skill_dependencies": {"run-a": ["dependency-a"], "run-b": []},
    })
    assert MOD.check_pkg_002(p) == []


def test_pkg_002_rejects_invalid_scoped_dependency_projection(tmp_path):
    p = _plugin(tmp_path)
    _write_plugin_json(p, {k: "v" for k in MOD.PLUGIN_JSON_REQUIRED})
    _write_package_contract(p, {
        "package_mode": "bundle",
        "entry_points": {"skills": ["run-a"]},
        "depends_on": ["dependency-a"],
        "skill_dependencies": {
            "run-missing": ["dependency-a"],
            "run-a": ["dependency-b", "dependency-b"],
        },
    })
    evidence = [item["evidence"] for item in MOD.check_pkg_002(p)]
    assert any("entry_points.skills 未宣言" in item for item in evidence)
    assert any("重複" in item for item in evidence)
    assert any("depends_on 外" in item for item in evidence)


@pytest.mark.parametrize("skills_value, depends_value", [(3, ["dependency-a"]), (["run-a"], 3)])
def test_pkg_002_non_list_entry_points_with_skill_dependencies_does_not_crash(
        tmp_path, skills_value, depends_value):
    # entry_points.skills / depends_on が配列でなくても TypeError にせず、宣言なしとして finding にする
    p = _plugin(tmp_path)
    _write_plugin_json(p, {k: "v" for k in MOD.PLUGIN_JSON_REQUIRED})
    _write_package_contract(p, {
        "package_mode": "bundle",
        "entry_points": {"skills": skills_value},
        "depends_on": depends_value,
        "skill_dependencies": {"run-a": ["dependency-a"]},
    })
    evidence = [item["evidence"] for item in MOD.check_pkg_002(p)]
    assert any("entry_points.skills 未宣言" in e or "depends_on 外" in e for e in evidence), evidence


# ============================================================================
# check_pkg_003 : skill/agent 名前衝突 (実体 vs symlink)
# ============================================================================

def test_pkg_003_no_collision(tmp_path):
    p = _plugin(tmp_path, "demo")
    _write_plugin_json(p, {"name": "demo"})
    _write_skill(p, "uniq-skill", _full_required_fm())
    assert MOD.check_pkg_003(p) == []


def test_pkg_003_skill_name_collision(tmp_path):
    a = _plugin(tmp_path, "demo")
    b = _plugin(tmp_path, "other")
    _write_plugin_json(a, {"name": "demo"})
    _write_plugin_json(b, {"name": "other"})
    _write_skill(a, "shared", _full_required_fm())
    _write_skill(b, "shared", _full_required_fm())
    fs = MOD.check_pkg_003(a)
    assert len(fs) == 1
    assert "shared" in fs[0]["evidence"]
    assert "衝突" in fs[0]["evidence"]


def test_pkg_003_symlink_not_owner(tmp_path):
    a = _plugin(tmp_path, "demo")
    b = _plugin(tmp_path, "other")
    _write_plugin_json(a, {"name": "demo"})
    _write_plugin_json(b, {"name": "other"})
    real = _write_skill(a, "shared", _full_required_fm())
    # b は a の skill ディレクトリへの symlink (共有配備) -> 所有者カウント対象外
    (b / "skills").mkdir(parents=True, exist_ok=True)
    os.symlink(real.parent, b / "skills" / "shared")
    # demo (実体所有) のみ owner -> 衝突なし
    assert MOD.check_pkg_003(a) == []


def test_pkg_003_byte_identical_vendored_feedback_skill_is_shared(tmp_path):
    a = _plugin(tmp_path, "demo")
    b = _plugin(tmp_path, "other")
    _write_plugin_json(a, {"name": "demo"})
    _write_plugin_json(b, {"name": "other"})
    for plug in (a, b):
        skill = _write_skill(plug, "run-skill-feedback", _full_required_fm())
        (skill.parent / "workflow-manifest.json").write_text(
            '{"name":"run-skill-feedback"}\n', encoding="utf-8"
        )

    assert MOD.check_pkg_003(a) == []


def test_pkg_003_bytecode_cache_does_not_break_shared_feedback_copy(tmp_path):
    # py_compile や import で片方の写しにだけ __pycache__ ができても、配布物の一致は崩れない
    a = _plugin(tmp_path, "demo")
    b = _plugin(tmp_path, "other")
    _write_plugin_json(a, {"name": "demo"})
    _write_plugin_json(b, {"name": "other"})
    for plug in (a, b):
        _write_skill(plug, "run-skill-feedback", _full_required_fm())
        (plug / "skills" / "run-skill-feedback" / "scripts").mkdir()
        (plug / "skills" / "run-skill-feedback" / "scripts" / "x.py").write_text("x = 0\n", encoding="utf-8")
    cache = a / "skills" / "run-skill-feedback" / "scripts" / "__pycache__"
    cache.mkdir()
    (cache / "x.cpython-312.pyc").write_bytes(b"\x00compiled")
    (a / "skills" / "run-skill-feedback" / "stray.pyo").write_bytes(b"\x00")

    assert MOD.check_pkg_003(a) == []

    # ソースの違いは引き続き衝突として検出する
    (a / "skills" / "run-skill-feedback" / "scripts" / "x.py").write_text("x = 1\n", encoding="utf-8")
    assert len(MOD.check_pkg_003(a)) == 1


def test_pkg_003_ds_store_does_not_break_shared_feedback_copy(tmp_path):
    # Finder で開いた写しにだけ .DS_Store ができても、配布物の一致は崩れない (.gitignore 対象で CI には無い)
    a = _plugin(tmp_path, "demo")
    b = _plugin(tmp_path, "other")
    _write_plugin_json(a, {"name": "demo"})
    _write_plugin_json(b, {"name": "other"})
    for plug in (a, b):
        _write_skill(plug, "run-skill-feedback", _full_required_fm())
    (a / "skills" / "run-skill-feedback" / ".DS_Store").write_bytes(b"\x00finder")

    assert MOD.check_pkg_003(a) == []


def test_pkg_003_pytest_cache_does_not_break_shared_feedback_copy(tmp_path):
    # 写しの中で pytest を回して .pytest_cache ができても、配布物の一致は崩れない (.gitignore 対象で CI には無い)
    a = _plugin(tmp_path, "demo")
    b = _plugin(tmp_path, "other")
    _write_plugin_json(a, {"name": "demo"})
    _write_plugin_json(b, {"name": "other"})
    for plug in (a, b):
        _write_skill(plug, "run-skill-feedback", _full_required_fm())
    cache = a / "skills" / "run-skill-feedback" / ".pytest_cache" / "v" / "cache"
    cache.mkdir(parents=True)
    (cache / "lastfailed").write_text("{}", encoding="utf-8")

    assert MOD.check_pkg_003(a) == []

    # 名前が似ているだけのファイルは配布物として数え、違いは衝突として検出する
    (a / "skills" / "run-skill-feedback" / ".pytest_cache.md").write_text("note\n", encoding="utf-8")
    assert len(MOD.check_pkg_003(a)) == 1


def _load_ssot():
    path = Path(__file__).resolve().parents[2] / "plugins" / "harness-creator" / "scripts" / "feedback_contract_ssot.py"
    spec = importlib.util.spec_from_file_location("feedback_contract_ssot_for_parity", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize(
    "shape", ["plain", "empty_dir", "nested_empty_dir", "symlink", "bytecode", "nested_pycache_md", "ds_store", "pytest_cache"])
def test_tree_fingerprint_matches_feedback_contract_ssot(tmp_path, shape):
    # PKG-003 の一致判定と feedback_contract_ssot.is_vendored_feedback_skill を食い違わせない。
    # 除外の定数と算出を写しているので、同じツリーで同じ digest になることを固定する
    ssot = _load_ssot()
    assert (MOD._BYTECODE_CACHE_DIR, MOD._BYTECODE_SUFFIXES, MOD._PYTEST_CACHE_DIR, MOD._FINDER_METADATA) == (
        ssot._BYTECODE_CACHE_DIR, ssot._BYTECODE_SUFFIXES, ssot._PYTEST_CACHE_DIR, ssot._FINDER_METADATA)
    root = tmp_path / "skill"
    (root / "scripts").mkdir(parents=True)
    (root / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")
    (root / "scripts" / "x.py").write_text("x = 0\n", encoding="utf-8")
    if shape == "empty_dir":
        (root / "references").mkdir()
    elif shape == "nested_empty_dir":
        (root / "references" / "empty").mkdir(parents=True)
        (root / "references" / ".DS_Store").write_bytes(b"\x00finder")
    elif shape == "symlink":
        (root / "link.md").symlink_to("SKILL.md")
    elif shape == "bytecode":
        (root / "scripts" / "__pycache__").mkdir()
        (root / "scripts" / "__pycache__" / "x.cpython-312.pyc").write_bytes(b"\x00")
        (root / "stray.pyo").write_bytes(b"\x00")
    elif shape == "nested_pycache_md":
        (root / "scripts" / "__pycache__").mkdir()
        (root / "scripts" / "__pycache__" / "note.md").write_text("x", encoding="utf-8")
    elif shape == "ds_store":
        (root / ".DS_Store").write_bytes(b"\x00finder")
        (root / "scripts" / ".DS_Store").write_bytes(b"\x00finder")
    elif shape == "pytest_cache":
        (root / ".pytest_cache" / "v" / "cache").mkdir(parents=True)
        (root / ".pytest_cache" / "v" / "cache" / "lastfailed").write_text("{}", encoding="utf-8")
        (root / ".pytest_cache.md").write_text("note\n", encoding="utf-8")
    assert MOD._tree_fingerprint(root) == ssot.directory_content_sha256(root)


def test_pkg_003_empty_dir_matches_but_symlink_difference_is_a_collision(tmp_path):
    # 空のディレクトリだけの違いは無視し、symlink の違いは配布コピーの不一致として扱う。
    a = _plugin(tmp_path, "demo")
    b = _plugin(tmp_path, "other")
    _write_plugin_json(a, {"name": "demo"})
    _write_plugin_json(b, {"name": "other"})
    for plug in (a, b):
        _write_skill(plug, "run-skill-feedback", _full_required_fm())
    assert MOD.check_pkg_003(a) == []
    references = a / "skills" / "run-skill-feedback" / "references"
    references.mkdir()
    assert MOD.check_pkg_003(a) == []
    (references / "link").symlink_to("../SKILL.md")
    assert len(MOD.check_pkg_003(a)) == 1


def test_unreadable_input_exits_2_not_1(tmp_path, monkeypatch, capsys):
    a = _plugin(tmp_path, "demo")
    _write_plugin_json(a, {"name": "demo"})
    _write_skill(a, "run-x", _full_required_fm())

    def boom(*_args, **_kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(MOD, "run_checks", boom)
    monkeypatch.setattr(sys, "argv", ["validate-plugin-package.py", "--plugin-dir", str(a)])
    assert MOD.main() == 2
    assert "入力を読めない" in capsys.readouterr().err


def test_non_utf8_skill_md_exits_2(tmp_path):
    a = _plugin(tmp_path, "demo")
    _write_plugin_json(a, {"name": "demo"})
    d = a / "skills" / "run-x"
    d.mkdir(parents=True)
    (d / "SKILL.md").write_bytes(b"---\nname: \xff\n---\n")
    proc = subprocess.run([sys.executable, str(SCRIPT), "--check", "pkg-004", "--plugin-dir", str(a)],
                          capture_output=True, text=True)
    assert proc.returncode == 2
    assert "Traceback" not in proc.stderr


@pytest.mark.parametrize("value", ["pkg-004", "PKG-004", "004"])
def test_check_value_spellings(tmp_path, value):
    a = _plugin(tmp_path, "demo")
    _write_plugin_json(a, {"name": "demo"})
    proc = subprocess.run([sys.executable, str(SCRIPT), "--check", value, "--plugin-dir", str(a)],
                          capture_output=True, text=True)
    assert proc.returncode in (0, 1)
    assert list(json.loads(proc.stdout)["pkg_checks"]) == ["PKG-004"]


def test_pkg_003_drifted_vendored_feedback_skill_still_collides(tmp_path):
    a = _plugin(tmp_path, "demo")
    b = _plugin(tmp_path, "other")
    _write_plugin_json(a, {"name": "demo"})
    _write_plugin_json(b, {"name": "other"})
    _write_skill(a, "run-skill-feedback", _full_required_fm(), body="canonical")
    _write_skill(b, "run-skill-feedback", _full_required_fm(), body="drifted")

    findings = MOD.check_pkg_003(a)
    assert len(findings) == 1
    assert "run-skill-feedback" in findings[0]["evidence"]


def test_pkg_003_agent_name_collision(tmp_path):
    a = _plugin(tmp_path, "demo")
    b = _plugin(tmp_path, "other")
    _write_plugin_json(a, {"name": "demo"})
    _write_plugin_json(b, {"name": "other"})
    for plug in (a, b):
        (plug / "agents").mkdir(parents=True, exist_ok=True)
        (plug / "agents" / "judge.md").write_text("agent", encoding="utf-8")
    fs = MOD.check_pkg_003(a)
    assert len(fs) == 1
    assert "agent" in fs[0]["evidence"]
    assert "judge" in fs[0]["evidence"]


def test_pkg_003_agent_symlink_not_owner(tmp_path):
    a = _plugin(tmp_path, "demo")
    b = _plugin(tmp_path, "other")
    _write_plugin_json(a, {"name": "demo"})
    _write_plugin_json(b, {"name": "other"})
    (a / "agents").mkdir(parents=True)
    real_agent = a / "agents" / "judge.md"
    real_agent.write_text("agent", encoding="utf-8")
    (b / "agents").mkdir(parents=True)
    # b は a の agent ファイルへの symlink -> 所有者カウント対象外 (line 132-133)
    os.symlink(real_agent, b / "agents" / "judge.md")
    assert MOD.check_pkg_003(a) == []


def test_pkg_003_ignores_dirs_without_manifest(tmp_path):
    # plugins_root に .claude-plugin を持たないディレクトリがあると continue (line 121-122)
    a = _plugin(tmp_path, "demo")
    _write_plugin_json(a, {"name": "demo"})
    _write_skill(a, "uniq", _full_required_fm())
    # マニフェスト無しディレクトリ + 通常ファイルを兄弟に配置
    (tmp_path / "nomanifest").mkdir()
    (tmp_path / "nomanifest" / "skills").mkdir()
    (tmp_path / "loose.txt").write_text("x", encoding="utf-8")
    assert MOD.check_pkg_003(a) == []


# ============================================================================
# check_pkg_004 : SKILL.md frontmatter 必須/推奨キー
# ============================================================================

def test_pkg_004_no_skills_dir(tmp_path):
    p = _plugin(tmp_path)
    assert MOD.check_pkg_004(p) == []


def test_pkg_004_full_frontmatter_clean(tmp_path):
    p = _plugin(tmp_path)
    _write_skill(p, "sk", _full_required_fm())
    assert MOD.check_pkg_004(p) == []


def test_pkg_004_reasoned_manifest_exemption_is_mechanical_alternative(tmp_path):
    p = _plugin(tmp_path)
    fm = (
        "name: demo-skill\n"
        "description: a demo\n"
        "kind: run\n"
        "responsibility_refs: [prompts/R1.md]\n"
        "schema_refs: [schemas/output.schema.json]\n"
        "completeness_exempt:\n"
        "  - \"manifest: inline goal loop is the runtime SSOT\""
    )
    _write_skill(p, "sk", fm)
    assert MOD.check_pkg_004(p) == []


def test_pkg_004_empty_values_and_unreasoned_exemption_fail(tmp_path):
    p = _plugin(tmp_path)
    fm = (
        "name: demo-skill\n"
        "description: a demo\n"
        "kind: run\n"
        "responsibility_refs: []\n"
        "schema_refs: \"\"\n"
        "manifest: \"\"\n"
        "completeness_exempt:\n"
        "  - \"manifest:\""
    )
    _write_skill(p, "sk", fm)
    fs = MOD.check_pkg_004(p)
    evid = {f["evidence"] for f in fs}
    assert any("responsibility_refs" in e for e in evid)
    assert any("schema_refs" in e for e in evid)
    assert any("manifest" in e for e in evid)


def test_pkg_004_respects_prompt_and_schema_exemptions_for_their_own_fields(tmp_path):
    p = _plugin(tmp_path)
    _write_skill(p, "sk", (
        "name: demo-skill\n"
        "description: a demo\n"
        "kind: ref\n"
        "completeness_exempt:\n"
        '  - "prompts: the lookup uses only the body"\n'
        '  - "schemas: the lookup returns prose"'
    ))
    findings = MOD.check_pkg_004(p)
    assert len(findings) == 1
    assert "manifest" in findings[0]["evidence"]


def test_pkg_004_reports_commented_empty_fields(tmp_path):
    p = _plugin(tmp_path)
    _write_skill(p, "sk", (
        "name: demo-skill\n"
        'description: "見出し # 1" # メモ\n'
        "kind: ref\n"
        "responsibility_refs: [prompts/R1.md]\n"
        "schema_refs: [] # 値は空\n"
        "manifest: # 値は空"
    ))
    assert len(MOD.check_pkg_004(p)) == 2


def test_pkg_004_no_frontmatter(tmp_path):
    p = _plugin(tmp_path)
    _write_skill(p, "sk", None)
    fs = MOD.check_pkg_004(p)
    assert len(fs) == 1
    assert "frontmatter が解析できない" in fs[0]["evidence"]


def test_pkg_004_missing_required_and_recommended(tmp_path):
    p = _plugin(tmp_path)
    # name のみ -> description/kind が必須欠落、推奨 3 つも欠落
    _write_skill(p, "sk", "name: only")
    fs = MOD.check_pkg_004(p)
    evid = [f["evidence"] for f in fs]
    assert any("必須キー欠落: description" in e for e in evid)
    assert any("必須キー欠落: kind" in e for e in evid)
    # 推奨キーは P1
    p1 = [f for f in fs if f["severity"] == "P1"]
    assert len(p1) == 3


# ============================================================================
# check_pkg_005 : subagent_refs 宣言と実体の整合
# ============================================================================

def test_pkg_005_no_agents_dir(tmp_path):
    p = _plugin(tmp_path)
    _write_skill(p, "sk", _full_required_fm())
    assert MOD.check_pkg_005(p) == []


def _write_agent(plugin_dir: Path, stem: str, name: str | None = None) -> Path:
    """agents/<stem>.md を書く。name を省くと stem を frontmatter name にする。"""
    agents = plugin_dir / "agents"
    agents.mkdir(parents=True, exist_ok=True)
    md = agents / f"{stem}.md"
    md.write_text(f"---\nname: {stem if name is None else name}\ndescription: d\n---\n本文\n", encoding="utf-8")
    return md


def test_pkg_005_declared_agent_missing(tmp_path):
    p = _plugin(tmp_path)
    _write_agent(p, "present")
    fm = _full_required_fm() + "\nsubagent_refs:\n  - present\n  - ghost"
    _write_skill(p, "sk", fm)
    fs = MOD.check_pkg_005(p)
    assert len(fs) == 1
    assert "ghost" in fs[0]["evidence"]


def test_pkg_005_all_declared_present(tmp_path):
    p = _plugin(tmp_path)
    _write_agent(p, "judge")
    fm = _full_required_fm() + "\nsubagent_refs:\n  - judge"
    _write_skill(p, "sk", fm)
    assert MOD.check_pkg_005(p) == []


def test_pkg_005_flow_list_refs_are_checked(tmp_path):
    # `subagent_refs: [a, b]` の flow 形式も block list と同じに読む (以前は素通りしていた)
    p = _plugin(tmp_path)
    _write_agent(p, "judge")
    _write_skill(p, "sk", _full_required_fm() + "\nsubagent_refs: [judge, \"ghost\"]")
    fs = MOD.check_pkg_005(p)
    assert [f["location"] for f in fs] == [f"{p}/agents/ghost.md"]


def test_pkg_005_path_style_ref_resolves_to_agent_stem(tmp_path):
    p = _plugin(tmp_path)
    _write_agent(p, "judge")
    _write_skill(p, "sk", _full_required_fm() + "\nsubagent_refs:\n  - agents/judge.md")
    assert MOD.check_pkg_005(p) == []


def test_pkg_005_refs_without_agents_dir_are_missing(tmp_path):
    # agents/ が無くても、宣言した agent が無いことは見逃さない
    p = _plugin(tmp_path)
    _write_skill(p, "sk", _full_required_fm() + "\nsubagent_refs:\n  - judge")
    fs = MOD.check_pkg_005(p)
    assert len(fs) == 1
    assert "judge" in fs[0]["evidence"]


@pytest.mark.parametrize("name", ["other", None])
def test_pkg_005_agent_name_must_match_file_stem(tmp_path, name):
    p = _plugin(tmp_path)
    md = _write_agent(p, "judge", name="other")
    if name is None:
        md.write_text("---\ndescription: d\n---\n本文\n", encoding="utf-8")
    fs = MOD.check_pkg_005(p)
    assert len(fs) == 1
    assert fs[0]["location"] == str(md)
    assert "judge" in fs[0]["evidence"]


def test_pkg_005_quoted_agent_name_matches(tmp_path):
    p = _plugin(tmp_path)
    _write_agent(p, "judge", name='"judge"')
    assert MOD.check_pkg_005(p) == []


# ============================================================================
# check_pkg_006 : hook 実体と settings/plugin.json 登録の整合
# ============================================================================

def test_pkg_006_no_hooks_dir(tmp_path):
    p = _plugin(tmp_path)
    assert MOD.check_pkg_006(p) == []


def test_pkg_006_unregistered_hook(tmp_path):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir(parents=True)
    (p / "hooks" / "orphan.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1
    assert "未登録" in fs[0]["evidence"]
    assert "orphan.py" in fs[0]["suggested_fix"]


@pytest.mark.parametrize("name, shebang", [("old.py", ""), ("old.sh", "#!/bin/sh\n")])
def test_pkg_006_unregistered_retired_hook_passes(tmp_path, name, shebang):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    body = "cat >/dev/null\nexit 0\n" if name.endswith(".sh") else "import sys\n\nsys.stdin.buffer.read()\n"
    (p / "hooks" / name).write_text(
        shebang + "# retired-hook: since=2025-01-02 replaced_by=none\n" + body,
        encoding="utf-8",
    )
    assert MOD.check_pkg_006(p) == []


@pytest.mark.parametrize("entry", ["old.py", "hooks/old.py"])
def test_pkg_006_registered_retired_hook_fails(tmp_path, entry):
    p = _plugin(tmp_path)
    retired = p / "hooks" / "old.py"
    retired.parent.mkdir()
    retired.write_text("# retired-hook: since=2025-01-02 replaced_by=none\nimport sys\n\nsys.stdin.buffer.read()\n", encoding="utf-8")
    _write_package_contract(p, {"package_mode": "bundle", "entry_points": {"hooks": [entry]}})

    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1
    assert fs[0]["location"] == str(retired)
    assert "退役済み" in fs[0]["evidence"]


def test_pkg_006_registered_via_plugin_json_hooks(tmp_path):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir(parents=True)
    (p / "hooks" / "guard.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    _write_plugin_json(p, {
        "name": "demo",
        "hooks": {
            "PreToolUse": [
                {"hooks": [{"command": "python3 ${CLAUDE_PLUGIN_ROOT}/hooks/guard.py"}]}
            ]
        },
    })
    assert MOD.check_pkg_006(p) == []


def test_pkg_006_registered_via_plugin_json_hook_file(tmp_path):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir(parents=True)
    (p / "hooks" / "guard.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    (p / "hooks" / "hooks.json").write_text(json.dumps({
        "hooks": {
            "PreToolUse": [
                {"hooks": [{"command": "python3 ${PLUGIN_ROOT}/hooks/guard.py"}]}
            ]
        }
    }), encoding="utf-8")
    _write_plugin_json(p, {
        "name": "demo",
        "hooks": "./hooks/hooks.json",
    })

    assert MOD.check_pkg_006(p) == []


def test_pkg_006_hook_file_reference_cannot_escape_plugin_root(tmp_path):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir(parents=True)
    (p / "hooks" / "guard.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    outside = tmp_path / "outside-hooks.json"
    outside.write_text(json.dumps({
        "hooks": {
            "PreToolUse": [
                {"hooks": [{"command": "python3 ${PLUGIN_ROOT}/hooks/guard.py"}]}
            ]
        }
    }), encoding="utf-8")
    _write_plugin_json(p, {
        "name": "demo",
        "hooks": "../outside-hooks.json",
    })

    fs = MOD.check_pkg_006(p)
    assert {f["pkg_id"] for f in fs} == {"PKG-006"}
    evidence = [f["evidence"] for f in fs]
    # plugin の外の hooks file は読まない。指す先が無いことと、guard.py が未登録のままであることの 2 件
    assert any("plugin の中に無い: ../outside-hooks.json" in e for e in evidence), evidence
    assert any("未登録" in e for e in evidence), evidence
    assert len(fs) == 2


def test_pkg_006_registered_via_entry_points(tmp_path):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir(parents=True)
    (p / "hooks" / "guard.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    _write_plugin_json(p, {
        "name": "demo",
        "entry_points": {"hooks": ["hooks/guard.py"]},
    })
    assert MOD.check_pkg_006(p) == []


def test_pkg_006_registered_via_package_contract_sidecar(tmp_path):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir(parents=True)
    (p / "hooks" / "guard.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    _write_plugin_json(p, {
        "name": "demo",
        "version": "1.0.0",
        "description": "native manifest without harness-only keys",
    })
    _write_package_contract(p, {
        "package_mode": "bundle",
        "entry_points": {"hooks": ["guard.py"]},
        "distribution": {"distributable": False},
        "pkg_checks": {},
    })

    assert MOD.check_pkg_006(p) == []



def test_pkg_006_entry_point_resolves_to_script_wired_from_hooks_json(tmp_path):
    # hooks/ に別名を置かず、hooks.json が scripts/ の実体を直接呼ぶ。契約の同じ名前はそこへ解決する。
    p = _plugin(tmp_path)
    (p / "hooks").mkdir(parents=True)
    (p / "scripts").mkdir()
    (p / "scripts" / "guard.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    (p / "hooks" / "hooks.json").write_text(json.dumps({
        "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": 'python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/guard.py" pretool'}
        ]}]}
    }), encoding="utf-8")
    _write_plugin_json(p, {"name": "demo", "version": "1.0.0", "description": "wired script hook"})
    _write_package_contract(p, {
        "package_mode": "bundle",
        "entry_points": {"hooks": ["guard.py"]},
        "distribution": {"distributable": False},
        "pkg_checks": {},
    })

    assert MOD.check_pkg_006(p) == []

    (p / "scripts" / "guard.py").unlink()
    fs = MOD.check_pkg_006(p)
    assert fs and {f["pkg_id"] for f in fs} == {"PKG-006"}


def test_pkg_006_contract_basename_resolves_to_active_replacement(tmp_path):
    p = _plugin(tmp_path)
    retired = p / "hooks" / "guard.py"
    retired.parent.mkdir()
    retired.write_text(
        "# retired-hook: since=2025-01-02 replaced_by=scripts/guard.py\n"
        + MOD.PYTHON_FORWARD.format(relative='"../scripts/guard.py"'),
        encoding="utf-8",
    )
    active = p / "scripts" / "guard.py"
    active.parent.mkdir()
    active.write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    hook_file = p / "hooks" / "hooks.json"
    hook_file.write_text(
        _hooks_json('python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/guard.py"'),
        encoding="utf-8",
    )
    contract = {"package_mode": "bundle", "entry_points": {"hooks": ["guard.py"]}}
    _write_package_contract(p, contract)
    assert MOD.check_pkg_006(p) == []

    # 現行の移動先も登録されていても、旧パスの明示的な登録は失敗する。
    contract["entry_points"]["hooks"].append("hooks/guard.py")
    _write_package_contract(p, contract)
    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1
    assert fs[0]["location"] == str(retired)
    assert "退役済み" in fs[0]["evidence"]

    contract["entry_points"]["hooks"].pop()
    _write_package_contract(p, contract)
    hook_file.write_text(
        _hooks_json('python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/hooks/guard.py"'),
        encoding="utf-8",
    )
    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1
    assert fs[0]["location"] == str(retired)
    assert "hooks/hooks.json" in fs[0]["evidence"]


def test_pkg_006_registered_via_settings(tmp_path):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir(parents=True)
    (p / "hooks" / "guard.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    (p / "settings").mkdir(parents=True)
    (p / "settings" / "s.json").write_text(json.dumps({
        "hooks": {"PreToolUse": [{"command": "guard.py"}]}
    }), encoding="utf-8")
    assert MOD.check_pkg_006(p) == []


def test_pkg_006_plugin_json_broken_json(tmp_path):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir(parents=True)
    (p / "hooks" / "guard.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    _write_plugin_json(p, None)  # broken JSON -> data={} -> 未登録扱い
    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1


def test_pkg_006_settings_broken_json_skipped(tmp_path):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir(parents=True)
    (p / "hooks" / "guard.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    (p / "settings").mkdir(parents=True)
    (p / "settings" / "bad.json").write_text("{broken", encoding="utf-8")
    # settings は壊れていて skip、registered 空 -> 未登録 finding
    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1


def test_pkg_006_invalid_shlex_command_is_not_a_registration(tmp_path):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir(parents=True)
    (p / "hooks" / "guard.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    # 閉じない引用符の command は実行できない。split で登録成功に読み替えない。
    _write_plugin_json(p, {
        "name": "demo",
        "hooks": {
            "PreToolUse": [
                {"hooks": [{"command": "python3 'unclosed /hooks/guard.py"}]}
            ]
        },
    })
    fs = MOD.check_pkg_006(p)
    assert any("構造または command が不正" in f["evidence"] for f in fs)
    assert any("未登録" in f["evidence"] for f in fs)


def test_pkg_006_registered_command_without_file_is_finding(tmp_path):
    # 登録だけあって実体が無い方向。hooks/ ディレクトリ自体が無くても見る
    p = _plugin(tmp_path)
    _write_plugin_json(p, {
        "name": "demo",
        "hooks": {
            "PreToolUse": [
                {"hooks": [{"command": "python3 ${CLAUDE_PLUGIN_ROOT}/hooks/gone.py"}]}
            ]
        },
    })
    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1
    assert fs[0]["location"] == str(p / "hooks" / "gone.py")
    assert "gone.py" in fs[0]["evidence"]


@pytest.mark.parametrize("entry", ["gone", "hooks/gone.py"])
def test_pkg_006_package_contract_entry_without_file_is_finding(tmp_path, entry):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    (p / "hooks" / "guard.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    _write_package_contract(p, {"package_mode": "bundle", "entry_points": {"hooks": ["guard.py", entry]}})
    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1
    assert "package-contract entry_points.hooks" in fs[0]["evidence"]
    assert entry in fs[0]["evidence"]


def test_pkg_006_hook_outside_plugin_command_is_not_resolved(tmp_path):
    # ~/.claude/hooks/ や .git/hooks/ は plugin の外。実体の有無はこの plugin の検査対象にしない
    p = _plugin(tmp_path)
    _write_plugin_json(p, {
        "name": "demo",
        "hooks": {
            "Stop": [
                {"hooks": [{"command": "bash ~/.claude/hooks/x.sh && bash .git/hooks/pre-commit"}]}
            ]
        },
    })
    assert MOD.check_pkg_006(p) == []


def test_pkg_006_entry_point_escaping_plugin_root_is_finding(tmp_path):
    p = _plugin(tmp_path)
    (tmp_path / "outside.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    _write_package_contract(p, {"package_mode": "bundle", "entry_points": {"hooks": ["../outside.py"]}})
    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1
    assert "../outside.py" in fs[0]["evidence"]


@pytest.mark.parametrize("hooks_value", [3, "guard", {"guard": 1}])
def test_pkg_006_non_list_entry_point_hooks_does_not_crash(tmp_path, hooks_value):
    # entry_points.hooks が配列でないときは登録なしとして扱い、TypeError で落とさない
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    (p / "hooks" / "guard.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    _write_package_contract(p, {"package_mode": "bundle", "entry_points": {"hooks": hooks_value}})
    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1
    assert "未登録" in fs[0]["evidence"]


def _hooks_json(command: str) -> str:
    return json.dumps({"hooks": {"PreToolUse": [{"hooks": [{"command": command}]}]}})


def test_pkg_006_default_hooks_json_is_read_without_plugin_json_key(tmp_path):
    """plugin.json に hooks キーが無くても hooks/hooks.json の登録を読む (j 回目 p006d の再現)。"""
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    (p / "hooks" / "a.sh").write_text("#!/usr/bin/env bash\n", encoding="utf-8")
    (p / "hooks" / "hooks.json").write_text(
        _hooks_json("bash ${CLAUDE_PLUGIN_ROOT}/hooks/a.sh"), encoding="utf-8")
    _write_plugin_json(p, {"name": "demo"})
    assert MOD.check_pkg_006(p) == []


def test_pkg_006_default_hooks_json_typo_is_finding(tmp_path):
    """hooks/hooks.json の登録先の綴り違いは、実体の無い登録として落とす (j 回目 p006h の再現)。"""
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    (p / "hooks" / "hooks.json").write_text(
        _hooks_json("python3 ${CLAUDE_PLUGIN_ROOT}/hooks/gaurd-typo.py"), encoding="utf-8")
    _write_plugin_json(p, {"name": "demo"})
    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1
    assert "hooks/hooks.json" in fs[0]["evidence"]
    assert "gaurd-typo.py" in fs[0]["evidence"]


@pytest.mark.parametrize("content", ["{broken", "[1, 2]"])
def test_pkg_006_unreadable_default_hooks_json_is_finding(tmp_path, content):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    (p / "hooks" / "hooks.json").write_text(content, encoding="utf-8")
    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1
    assert "JSON の object として読めない" in fs[0]["evidence"]


def test_pkg_006_plugin_json_hooks_array_of_files(tmp_path):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    (p / "hooks" / "a.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    (p / "extra").mkdir()
    (p / "extra" / "more.json").write_text(
        _hooks_json("python3 ${CLAUDE_PLUGIN_ROOT}/hooks/a.py"), encoding="utf-8")
    _write_plugin_json(p, {"name": "demo", "hooks": ["./extra/more.json"]})
    assert MOD.check_pkg_006(p) == []


def test_pkg_006_default_hooks_json_named_in_plugin_json_is_read_once(tmp_path):
    """plugin.json が既定の hooks/hooks.json を指しても 2 回読まず、finding を重ねない。"""
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    (p / "hooks" / "hooks.json").write_text(
        _hooks_json("python3 ${CLAUDE_PLUGIN_ROOT}/hooks/gone.py"), encoding="utf-8")
    _write_plugin_json(p, {"name": "demo", "hooks": "./hooks/hooks.json"})
    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1
    assert "gone.py" in fs[0]["evidence"]


def test_pkg_006_registered_name_must_match_extension(tmp_path):
    """a.py の登録は a.sh の実体を満たさない。拡張子まで含めて完全一致で比べる。"""
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    (p / "hooks" / "a.sh").write_text("#!/usr/bin/env bash\n", encoding="utf-8")
    (p / "hooks" / "hooks.json").write_text(
        _hooks_json("python3 ${CLAUDE_PLUGIN_ROOT}/hooks/a.py"), encoding="utf-8")
    fs = MOD.check_pkg_006(p)
    evidence = [f["evidence"] for f in fs]
    assert len(fs) == 2, evidence
    assert any("未登録" in e for e in evidence)
    assert any("実体が plugin の中に無い" in e and "a.py" in e for e in evidence)


def test_pkg_006_extensionless_entry_point_does_not_match(tmp_path):
    """entry_points.hooks の "guard" は guard.py の登録にならない (stem 一致をやめた)。"""
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    (p / "hooks" / "guard.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    _write_package_contract(p, {"package_mode": "bundle", "entry_points": {"hooks": ["guard"]}})
    fs = MOD.check_pkg_006(p)
    evidence = [f["evidence"] for f in fs]
    assert len(fs) == 2, evidence
    assert any("未登録" in e for e in evidence)
    assert any("package-contract entry_points.hooks" in e and "guard" in e for e in evidence)


def test_pkg_006_import_only_support_module_is_exempt(tmp_path):
    """責務分割で hooks/ に生まれた import 専用 module は起動対象ではないので未登録でよい。"""
    p = _plugin(tmp_path)
    (p / "hooks").mkdir(parents=True)
    (p / "hooks" / "guard_commands.py").write_text(
        "\"\"\"guard 本体から import される判定関数群。\"\"\"\n\n\n"
        "def is_destructive(cmd):\n    return False\n",
        encoding="utf-8")
    assert MOD.check_pkg_006(p) == []


def test_pkg_006_underscore_hook_with_main_guard_still_fails(tmp_path):
    """underscore 名でも __main__ guard があれば実 hook なので、宣言漏れを素通りさせない。"""
    p = _plugin(tmp_path)
    (p / "hooks").mkdir(parents=True)
    (p / "hooks" / "guard_commands.py").write_text(
        "def main():\n    pass\n\n\nif __name__ == \"__main__\":\n    main()\n",
        encoding="utf-8")
    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1
    assert "guard_commands.py" in fs[0]["suggested_fix"]


# ============================================================================
# check_pkg_007 : script shebang / +x
# ============================================================================

def test_pkg_007_no_scripts_dir(tmp_path):
    p = _plugin(tmp_path)
    assert MOD.check_pkg_007(p) == []


def test_pkg_007_missing_shebang(tmp_path):
    """verb-hyphen 名 (import 不能 = 起動されるしかない) の shebang 欠落は従来どおり FAIL。"""
    p = _plugin(tmp_path)
    (p / "scripts").mkdir(parents=True)
    (p / "scripts" / "build-thing.py").write_text("print('hi')\n", encoding="utf-8")
    fs = MOD.check_pkg_007(p)
    assert any("shebang 欠落" in f["evidence"] for f in fs)


def test_pkg_007_shebang_but_not_executable(tmp_path):
    p = _plugin(tmp_path)
    (p / "scripts").mkdir(parents=True)
    sc = p / "scripts" / "ok.py"
    sc.write_text("#!/usr/bin/env python3\nprint('hi')\n", encoding="utf-8")
    sc.chmod(0o644)  # 実行ビットなし
    fs = MOD.check_pkg_007(p)
    assert any("実行可能ビットなし" in f["evidence"] for f in fs)
    assert any(f["auto_fixable"] for f in fs)


def test_pkg_007_shebang_and_executable_clean(tmp_path):
    p = _plugin(tmp_path)
    (p / "scripts").mkdir(parents=True)
    sc = p / "scripts" / "ok.py"
    sc.write_text("#!/usr/bin/env python3\nprint('hi')\n", encoding="utf-8")
    sc.chmod(sc.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    assert MOD.check_pkg_007(p) == []


def test_pkg_007_non_script_files_ignored(tmp_path):
    p = _plugin(tmp_path)
    (p / "scripts").mkdir(parents=True)
    (p / "scripts" / "data.txt").write_text("not a script", encoding="utf-8")
    (p / "scripts" / "subdir").mkdir()  # ディレクトリは is_file=False で無視
    assert MOD.check_pkg_007(p) == []


def test_pkg_007_import_only_support_module_is_exempt(tmp_path):
    """責務分割で生まれた import 専用 module に shebang を強要しない (偽陽性の解消)。"""
    p = _plugin(tmp_path)
    (p / "scripts").mkdir(parents=True)
    (p / "scripts" / "node_body.py").write_text(
        "\"\"\"共有ヘルパ。\"\"\"\n\n\ndef build_body(node):\n    return node\n",
        encoding="utf-8")
    assert MOD.check_pkg_007(p) == []


def test_pkg_007_underscore_module_with_main_guard_still_fails(tmp_path):
    """import 可能な名前でも __main__ guard があれば entry point なので shebang を要求する。"""
    p = _plugin(tmp_path)
    (p / "scripts").mkdir(parents=True)
    (p / "scripts" / "node_body.py").write_text(
        "def run():\n    pass\n\n\nif __name__ == \"__main__\":\n    run()\n",
        encoding="utf-8")
    fs = MOD.check_pkg_007(p)
    assert any("shebang 欠落" in f["evidence"] for f in fs)


# ============================================================================
# is_import_only_support_module : 起動される入口かどうかの構造判定
# ============================================================================

def test_support_module_predicate_accepts_import_only(tmp_path):
    py = tmp_path / "helper.py"
    py.write_text("def f():\n    return 1\n", encoding="utf-8")
    assert MOD.is_import_only_support_module(py) is True


def test_support_module_predicate_rejects_non_importable_name(tmp_path):
    py = tmp_path / "build-thing.py"
    py.write_text("x = 1\n", encoding="utf-8")
    assert MOD.is_import_only_support_module(py) is False


def test_support_module_predicate_rejects_non_python(tmp_path):
    sh = tmp_path / "helper.sh"
    sh.write_text("echo hi\n", encoding="utf-8")
    assert MOD.is_import_only_support_module(sh) is False


def test_support_module_predicate_rejects_shebang(tmp_path):
    py = tmp_path / "helper.py"
    py.write_text("#!/usr/bin/env python3\nx = 1\n", encoding="utf-8")
    assert MOD.is_import_only_support_module(py) is False


# ============================================================================
# check_pkg_008 : settings/*.json の $schema / JSON 妥当性
# ============================================================================

def test_pkg_008_no_settings_dir(tmp_path):
    p = _plugin(tmp_path)
    assert MOD.check_pkg_008(p) == []


def test_pkg_008_missing_schema(tmp_path):
    p = _plugin(tmp_path)
    (p / "settings").mkdir(parents=True)
    (p / "settings" / "s.json").write_text(json.dumps({"hooks": {}}), encoding="utf-8")
    fs = MOD.check_pkg_008(p)
    assert len(fs) == 1
    assert "$schema" in fs[0]["evidence"]
    assert fs[0]["severity"] == "P1"


def test_pkg_008_has_schema_clean(tmp_path):
    p = _plugin(tmp_path)
    (p / "settings").mkdir(parents=True)
    (p / "settings" / "s.json").write_text(
        json.dumps({"$schema": "x", "hooks": {}}), encoding="utf-8")
    assert MOD.check_pkg_008(p) == []


def test_pkg_008_broken_json(tmp_path):
    p = _plugin(tmp_path)
    (p / "settings").mkdir(parents=True)
    (p / "settings" / "bad.json").write_text("{broken", encoding="utf-8")
    fs = MOD.check_pkg_008(p)
    assert len(fs) == 1
    assert "JSON 解析エラー" in fs[0]["evidence"]


# ============================================================================
# check_pkg_014 : kind/combinator runtime contract
# ============================================================================

def _runtime_fm(*, kind: str = "run", combinators: str = "") -> str:
    extra = f"\ncombinators: {combinators}" if combinators else ""
    return _full_required_fm() + extra


def test_pkg_014_plain_run_without_optional_combinator_is_clean(tmp_path):
    p = _plugin(tmp_path)
    _write_skill(p, "run-demo", _runtime_fm(), body="# body")
    assert MOD.check_pkg_014(p) == []


def test_pkg_014_goal_seek_and_feedback_wiring_clean(tmp_path):
    p = _plugin(tmp_path)
    fm = _runtime_fm(combinators="[with-goal-seek, with-feedback-contract]") + (
        "\ngoal_seek:\n"
        "  engine: inline\n"
        "  fork: subagent\n"
        "  max_loops: 5\n"
        "feedback_contract:\n"
        "  max_iterations: 3\n"
        "  criteria:\n"
        "    - id: IN1\n"
        "      loop_scope: inner\n"
        "    - id: OUT1\n"
        "      loop_scope: outer"
    )
    _write_skill(p, "run-demo", fm, body="## ゴールシーク実行\nloop and stop")
    assert MOD.check_pkg_014(p) == []


def test_pkg_014_declared_goal_seek_requires_runtime_mapping_and_body(tmp_path):
    p = _plugin(tmp_path)
    _write_skill(p, "run-demo", _runtime_fm(combinators="[with-goal-seek]"))
    fs = MOD.check_pkg_014(p)
    evid = {f["evidence"] for f in fs}
    assert any("goal_seek mapping" in e for e in evid)
    assert any("ゴールシーク実行配線" in e for e in evid)


def test_pkg_014_feedback_contract_requires_inner_and_outer(tmp_path):
    p = _plugin(tmp_path)
    fm = _runtime_fm(combinators="[with-feedback-contract]") + (
        "\nfeedback_contract:\n"
        "  max_iterations: 3\n"
        "  criteria:\n"
        "    - id: IN1\n"
        "      loop_scope: inner"
    )
    _write_skill(p, "run-demo", fm)
    fs = MOD.check_pkg_014(p)
    assert any("loop_scope=outer" in f["evidence"] for f in fs)


def test_pkg_014_runtime_mapping_without_combinator_fails(tmp_path):
    p = _plugin(tmp_path)
    fm = _runtime_fm() + "\ngoal_seek:\n  engine: inline\n  fork: inline\n  max_loops: 1"
    _write_skill(p, "run-demo", fm, body="## ゴールシーク実行")
    fs = MOD.check_pkg_014(p)
    assert any("with-goal-seek combinator が未宣言" in f["evidence"] for f in fs)


def test_pkg_014_feedback_skip_reason_is_explicit_runtime_exemption(tmp_path):
    p = _plugin(tmp_path)
    fm = _runtime_fm(kind="assign") + (
        "\nfeedback_contract:\n"
        "  skip_reason: assign evaluator uses its rubric and fail-closed aggregate gate"
    )
    _write_skill(p, "assign-demo", fm)
    assert MOD.check_pkg_014(p) == []


def test_pkg_014_nested_skip_reason_does_not_exempt_the_entire_contract(tmp_path):
    p = _plugin(tmp_path)
    fm = _runtime_fm(kind="assign") + (
        "\nfeedback_contract:\n"
        "  criteria:\n"
        "    - id: C1\n"
        "      skip_reason: individual criterion is not applicable"
    )
    _write_skill(p, "assign-demo", fm)
    assert any("with-feedback-contract" in row["evidence"] for row in MOD.check_pkg_014(p))


def test_pkg_014_symlinked_compatibility_skill_is_source_owned(tmp_path):
    p = _plugin(tmp_path)
    (p / "skills").mkdir()
    source = tmp_path / "source-skill"
    source.mkdir()
    (source / "SKILL.md").write_text(
        "---\n" + _runtime_fm() + "\nfeedback_contract:\n  max_iterations: 1\n---\n",
        encoding="utf-8",
    )
    os.symlink(source, p / "skills" / "run-shared")
    assert MOD.check_pkg_014(p) == []


def test_pkg_014_unknown_combinator_fails_closed(tmp_path):
    p = _plugin(tmp_path)
    _write_skill(p, "run-demo", _runtime_fm(combinators="[with-magic]"))
    fs = MOD.check_pkg_014(p)
    assert any("未定義 combinator" in f["evidence"] for f in fs)


# ============================================================================
# run_checks : package_mode と not_applicable 分岐
# ============================================================================

def test_run_checks_skill_only_na(tmp_path):
    p = _plugin(tmp_path, "demo")
    _write_plugin_json(p, {"name": "demo"})  # package_mode 無し -> skill-only
    result = MOD.run_checks(p, MOD.PKG_IDS)
    # skill-only では NA_FOR_SKILL_ONLY は not_applicable
    for pid in MOD.NA_FOR_SKILL_ONLY:
        assert result["pkg_checks"][pid]["status"] == "not_applicable"
        assert "skip_reason" in result["pkg_checks"][pid]
    # PKG-002/004 は実走
    assert result["pkg_checks"]["PKG-002"]["status"] in ("pass", "fail")
    assert result["verdict"]["total"] == 8
    assert result["verdict"]["not_applicable"] == 6


def test_run_checks_plugin_mode_runs_all(tmp_path):
    p = _plugin(tmp_path, "demo")
    _write_plugin_json(p, {
        "name": "demo", "version": "1", "package_mode": "bundle",
        "description": "d", "entry_points": {},
    })
    _write_skill(p, "sk", _full_required_fm())
    result = MOD.run_checks(p, MOD.PKG_IDS)
    # plugin mode では全 check が pass/fail (not_applicable は出ない)
    for pid in MOD.PKG_IDS:
        assert result["pkg_checks"][pid]["status"] in ("pass", "fail")
    assert result["package_mode"] == "bundle"
    assert result["target_plugin"] == "demo"
    assert "run_id" in result


def test_run_checks_single_id(tmp_path):
    p = _plugin(tmp_path, "demo")
    _write_plugin_json(p, {k: "v" for k in MOD.PLUGIN_JSON_REQUIRED})
    _write_package_contract(p)
    result = MOD.run_checks(p, ["PKG-002"])
    assert result["verdict"]["total"] == 1
    assert result["pkg_checks"]["PKG-002"]["status"] == "pass"


# ============================================================================
# main : subprocess で exit code / 出力 / 引数エラー
# ============================================================================

def _make_plugins_root(tmp_path, name="demo", mode="bundle") -> Path:
    root = tmp_path / "plugins"
    p = _plugin(root, name)
    pj = {"name": name, "version": "1", "description": "d", "entry_points": {}}
    if mode:
        pj["package_mode"] = mode
    _write_plugin_json(p, pj)
    _write_package_contract(p, {"package_mode": mode or "bundle", "entry_points": {}})
    return root


def _run_cli(args: list[str]) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, text=True, timeout=120, env=env,
    )


def test_main_plugin_not_found(tmp_path):
    root = _make_plugins_root(tmp_path)
    proc = _run_cli(["--plugin", "nope", "--plugins-root", str(root)])
    assert proc.returncode == 2
    assert "plugin not found" in proc.stderr


def test_main_unsupported_check(tmp_path):
    root = _make_plugins_root(tmp_path)
    proc = _run_cli(["--plugin", "demo", "--plugins-root", str(root),
                     "--check", "pkg-999"])
    assert proc.returncode == 2
    assert "unsupported --check value" in proc.stderr


def test_main_clean_plugin_exit0(tmp_path):
    """全 check pass する完全な plugin -> exit 0、JSON 出力。"""
    root = tmp_path / "plugins"
    p = _plugin(root, "demo")
    _write_plugin_json(p, {
        "name": "demo", "version": "1", "package_mode": "bundle",
        "description": "d", "entry_points": {},
    })
    _write_package_contract(p)
    _write_skill(p, "sk", _full_required_fm())
    proc = _run_cli(["--plugin", "demo", "--plugins-root", str(root)])
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["target_plugin"] == "demo"
    assert out["verdict"]["fail"] == 0


def test_main_plugin_dir_exit0_without_plugins_root(tmp_path):
    """marketplace 単独 install では --plugin-dir だけで検査対象を解決する。"""
    p = _plugin(tmp_path / "anywhere" / "harness-creator", "demo")
    _write_plugin_json(p, {
        "name": "demo", "version": "1", "package_mode": "bundle",
        "description": "d", "entry_points": {},
    })
    _write_package_contract(p)
    _write_skill(p, "sk", _full_required_fm())
    proc = _run_cli(["--plugin-dir", str(p)])
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["target_plugin"] == "demo"


def test_main_uses_claude_plugin_root_when_no_plugin_arg(tmp_path):
    p = _plugin(tmp_path / "marketplace-cache", "harness-creator")
    _write_plugin_json(p, {
        "name": "harness-creator", "version": "1", "package_mode": "bundle",
        "description": "d", "entry_points": {},
    })
    _write_package_contract(p)
    _write_skill(p, "sk", _full_required_fm())
    env = dict(os.environ)
    env["CLAUDE_PLUGIN_ROOT"] = str(p)
    proc = subprocess.run(
        [sys.executable, str(SCRIPT)],
        capture_output=True, text=True, timeout=120, env=env,
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["target_plugin"] == "harness-creator"


def test_main_failing_plugin_exit1(tmp_path):
    """PKG-002 必須キー欠落 -> fail -> exit 1。"""
    root = tmp_path / "plugins"
    p = _plugin(root, "demo")
    # package_mode は bundle にして全 check 走らせるが必須キー欠落で fail
    _write_plugin_json(p, {"name": "demo", "package_mode": "bundle"})
    proc = _run_cli(["--plugin", "demo", "--plugins-root", str(root)])
    assert proc.returncode == 1
    out = json.loads(proc.stdout)
    assert out["verdict"]["fail"] >= 1


def test_main_check_single_normalization(tmp_path):
    """--check 002 (PKG- 接頭辞なし) -> PKG-002 へ正規化されて走る。"""
    root = _make_plugins_root(tmp_path)
    proc = _run_cli(["--plugin", "demo", "--plugins-root", str(root), "--check", "002"])
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["verdict"]["total"] == 1
    assert "PKG-002" in out["pkg_checks"]


def test_main_check_runs_only_requested_subset(tmp_path):
    root = _make_plugins_root(tmp_path)
    proc = _run_cli(["--plugin", "demo", "--plugins-root", str(root),
                     "--check", "pkg-002,pkg-004,pkg-002"])
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert list(out["pkg_checks"]) == ["PKG-002", "PKG-004"]


def test_main_output_to_file(tmp_path):
    """--output <path> でファイルへ書き出す。"""
    root = _make_plugins_root(tmp_path)
    out_path = tmp_path / "out" / "result.json"
    proc = _run_cli(["--plugin", "demo", "--plugins-root", str(root),
                     "--output", str(out_path)])
    assert proc.returncode == 0, proc.stderr
    assert out_path.exists()
    data = json.loads(out_path.read_text())
    assert data["target_plugin"] == "demo"
    # stdout には JSON は出ない (ファイル出力モード)
    assert proc.stdout.strip() == ""


# ============================================================================
# main : in-process (sys.argv monkeypatch) で main() 本体の行を直接カバー
# ============================================================================

def _argv(monkeypatch, args: list[str]) -> None:
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), *args])


def test_main_inproc_plugin_not_found(tmp_path, monkeypatch, capsys):
    root = _make_plugins_root(tmp_path)
    _argv(monkeypatch, ["--plugin", "ghost", "--plugins-root", str(root)])
    rc = MOD.main()
    assert rc == 2
    assert "plugin not found" in capsys.readouterr().err


def test_main_inproc_unsupported_check(tmp_path, monkeypatch, capsys):
    root = _make_plugins_root(tmp_path)
    _argv(monkeypatch, ["--plugin", "demo", "--plugins-root", str(root),
                        "--check", "pkg-999"])
    rc = MOD.main()
    assert rc == 2
    assert "unsupported --check value" in capsys.readouterr().err


def test_main_inproc_all_clean_exit0(tmp_path, monkeypatch, capsys):
    root = tmp_path / "plugins"
    p = _plugin(root, "demo")
    _write_plugin_json(p, {
        "name": "demo", "version": "1", "package_mode": "bundle",
        "description": "d", "entry_points": {},
    })
    _write_package_contract(p)
    _write_skill(p, "sk", _full_required_fm())
    _argv(monkeypatch, ["--plugin", "demo", "--plugins-root", str(root)])
    rc = MOD.main()
    out = capsys.readouterr().out
    assert rc == 0
    data = json.loads(out)
    assert data["verdict"]["fail"] == 0


def test_main_inproc_failing_exit1(tmp_path, monkeypatch, capsys):
    root = tmp_path / "plugins"
    p = _plugin(root, "demo")
    _write_plugin_json(p, {"name": "demo", "package_mode": "bundle"})
    _argv(monkeypatch, ["--plugin", "demo", "--plugins-root", str(root)])
    rc = MOD.main()
    assert rc == 1
    data = json.loads(capsys.readouterr().out)
    assert data["verdict"]["fail"] >= 1


def test_main_inproc_check_all_branch(tmp_path, monkeypatch, capsys):
    """--check all -> PKG_IDS 全件 (line 379-380 の all 分岐)。"""
    root = _make_plugins_root(tmp_path)
    _argv(monkeypatch, ["--plugin", "demo", "--plugins-root", str(root),
                        "--check", "all"])
    rc = MOD.main()
    data = json.loads(capsys.readouterr().out)
    assert rc in (0, 1)
    assert data["verdict"]["total"] == 8


def test_main_inproc_bare_numeric_check_normalized(tmp_path, monkeypatch, capsys):
    """--check 002 (PKG- 接頭辞なし bare 数字) -> line 384 で PKG-002 へ正規化。"""
    root = _make_plugins_root(tmp_path)
    _argv(monkeypatch, ["--plugin", "demo", "--plugins-root", str(root),
                        "--check", "002"])
    rc = MOD.main()
    data = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert data["verdict"]["total"] == 1
    assert "PKG-002" in data["pkg_checks"]


def test_main_inproc_prefixed_check_passthrough(tmp_path, monkeypatch, capsys):
    """--check pkg-003 -> upper で PKG-003、startswith True -> line 388 でそのまま採用。"""
    root = tmp_path / "plugins"
    p = _plugin(root, "demo")
    _write_plugin_json(p, {
        "name": "demo", "version": "1", "package_mode": "bundle",
        "description": "d", "entry_points": {},
    })
    _argv(monkeypatch, ["--plugin", "demo", "--plugins-root", str(root),
                        "--check", "pkg-003"])
    rc = MOD.main()
    data = json.loads(capsys.readouterr().out)
    assert rc in (0, 1)
    assert "PKG-003" in data["pkg_checks"]
    assert data["verdict"]["total"] == 1


def test_main_inproc_output_to_file(tmp_path, monkeypatch, capsys):
    root = _make_plugins_root(tmp_path)
    out_path = tmp_path / "deep" / "r.json"
    _argv(monkeypatch, ["--plugin", "demo", "--plugins-root", str(root),
                        "--output", str(out_path)])
    rc = MOD.main()
    assert rc == 0
    assert out_path.exists()
    assert capsys.readouterr().out.strip() == ""


# --- 入力の形の境界（review B の [低] の回帰） ---------------------------------

@pytest.mark.parametrize("target", ["plugin.json", "package-contract.json"])
def test_main_array_json_is_finding_not_traceback(tmp_path, target):
    """plugin.json・package-contract.json が配列でも traceback (rc1) にせず、PKG-002 の fail にする。"""
    p = _plugin(tmp_path, "demo")
    _write_plugin_json(p, {"name": "demo", "version": "1", "description": "d"})
    _write_package_contract(p)
    path = (p / ".claude-plugin" / "plugin.json") if target == "plugin.json" \
        else (p / "references" / "package-contract.json")
    path.write_text("[1, 2]", encoding="utf-8")
    proc = _run_cli(["--plugin-dir", str(p), "--check", "pkg-002"])
    assert "Traceback" not in proc.stderr
    assert proc.returncode == 1
    data = json.loads(proc.stdout)
    evidence = [f["evidence"] for f in data["pkg_checks"]["PKG-002"]["findings"]]
    assert any("object として読めない" in e for e in evidence), evidence


def test_main_array_plugin_json_does_not_crash_pkg006(tmp_path):
    """hooks/ がある plugin の plugin.json が配列でも PKG-006 は落ちない。"""
    p = _plugin(tmp_path, "demo")
    _write_plugin_json(p, {"name": "demo", "version": "1", "description": "d"})
    (p / ".claude-plugin" / "plugin.json").write_text("[1]", encoding="utf-8")
    _write_package_contract(p)  # package_mode=bundle で PKG-006 を適用対象にする
    (p / "hooks").mkdir()
    (p / "hooks" / "h.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    proc = _run_cli(["--plugin-dir", str(p), "--check", "pkg-006"])
    assert "Traceback" not in proc.stderr
    assert proc.returncode == 1
    assert json.loads(proc.stdout)["pkg_checks"]["PKG-006"]["status"] == "fail"


def test_check_pkg_008_non_object_settings_is_finding(tmp_path):
    p = _plugin(tmp_path, "demo")
    (p / "settings").mkdir()
    (p / "settings" / "s.json").write_text("[]", encoding="utf-8")
    fs = MOD.check_pkg_008(p)
    assert len(fs) == 1
    assert "object でない" in fs[0]["evidence"]


def test_main_plugin_dir_is_regular_file_exit2(tmp_path):
    """--plugin-dir に通常ファイルを渡すと入力エラー (2)。fail (1) と混ぜない。"""
    f = tmp_path / "not-a-dir"
    f.write_text("x", encoding="utf-8")
    proc = _run_cli(["--plugin-dir", str(f)])
    assert proc.returncode == 2
    assert "plugin not found" in proc.stderr


def test_script_has_pep723_header():
    head = SCRIPT.read_text(encoding="utf-8").split('"""', 1)[0]
    assert "# /// script" in head
    for key in ("name", "purpose", "inputs", "outputs", "contexts", "network",
                "write-scope", "dependencies"):
        assert f"# {key}:" in head, key


@pytest.mark.parametrize("body", [
    "print('runs on import')\n",
    "count += 1\n",
    "if True:\n    run()\n",
    "def broken(:\n",
    "try:\n    run()\nexcept ImportError:\n    pass\n",
    "try:\n    import optional\nexcept Exception:\n    pass\n",
])
def test_support_module_ast_rejects_execution_or_invalid_syntax(tmp_path, body):
    script = tmp_path / "helper.py"
    script.write_text(body, encoding="utf-8")
    assert MOD.is_import_only_support_module(script) is False


@pytest.mark.parametrize("body", [
    '"""module docs"""\nimport os\nfrom pathlib import Path\nx = 1\ny: int = 2\n'
    'def f():\n    run()\nclass C:\n    pass\n',
    "try:\n    import optional\nexcept ImportError:\n    optional = None\n",
    "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from optional import Thing\n",
    "import typing\nif typing.TYPE_CHECKING:\n    from optional import Thing\n",
])
def test_support_module_ast_accepts_declarations_and_optional_imports(tmp_path, body):
    script = tmp_path / "helper.py"
    script.write_text(body, encoding="utf-8")
    assert MOD.is_import_only_support_module(script) is True


@pytest.mark.parametrize("source,hooks", [
    (source, value) for source in ("hooks-file", "plugin")
    for value in (None, 3, {"PreToolUse": {}}, {"PreToolUse": [3]})
] + [("hooks-file", [])])
def test_pkg_006_invalid_hooks_map_is_finding(tmp_path, source, hooks):
    p = _plugin(tmp_path)
    if source == "hooks-file":
        (p / "hooks").mkdir()
        (p / "hooks" / "hooks.json").write_text(json.dumps({"hooks": hooks}), encoding="utf-8")
    else:
        _write_plugin_json(p, {"name": "demo", "hooks": hooks})
    fs = MOD.check_pkg_006(p)
    assert fs
    assert all(Path(f["location"]).is_absolute() for f in fs)


@pytest.mark.parametrize("prefix", ["${NOT_PLUGIN_ROOT}", "${CLAUDE_PLUGIN_ROOT_EXTRA}", "~/.claude"])
def test_pkg_006_only_exact_plugin_root_tokens_register_hook(tmp_path, prefix):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    (p / "hooks" / "guard.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    (p / "hooks" / "hooks.json").write_text(
        _hooks_json(f"python3 {prefix}/hooks/guard.py"), encoding="utf-8")
    assert any("未登録" in f["evidence"] for f in MOD.check_pkg_006(p))


@pytest.mark.parametrize("kind", ["command", "default-hook-file"])
def test_pkg_006_symlink_cannot_depend_on_outside_plugin(tmp_path, kind):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    if kind == "command":
        outside = tmp_path / "outside.py"
        outside.write_text("#!/usr/bin/env python3\n", encoding="utf-8")
        (p / "hooks" / "guard.py").symlink_to(outside)
        (p / "hooks" / "hooks.json").write_text(
            _hooks_json("python3 ${CLAUDE_PLUGIN_ROOT}/hooks/guard.py"), encoding="utf-8")
    else:
        outside = tmp_path / "outside.json"
        outside.write_text(_hooks_json("true"), encoding="utf-8")
        (p / "hooks" / "hooks.json").symlink_to(outside)
    assert any("plugin の中に無い" in f["evidence"] for f in MOD.check_pkg_006(p))


def test_pkg_006_non_utf8_hook_file_is_finding(tmp_path):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    (p / "hooks" / "hooks.json").write_bytes(b"\xff")
    assert MOD.check_pkg_006(p)


@pytest.mark.parametrize("target", ["missing.json", "hooks.json"])
def test_pkg_006_broken_or_cyclic_default_hook_file_is_finding(tmp_path, target):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    (p / "hooks" / "hooks.json").symlink_to(target)
    assert MOD.check_pkg_006(p)


def test_pkg_006_hook_file_read_error_is_finding(tmp_path, monkeypatch):
    p = _plugin(tmp_path)
    (p / "hooks").mkdir()
    hook_file = p / "hooks" / "hooks.json"
    hook_file.write_text(_hooks_json("true"), encoding="utf-8")
    original = Path.read_text

    def read_text(path, *args, **kwargs):
        if path == hook_file:
            raise PermissionError("blocked hook file")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_text)
    fs = MOD.check_pkg_006(p)
    assert len(fs) == 1
    assert "JSON の object として読めない" in fs[0]["evidence"]


@pytest.mark.parametrize("slug", ["../other", "a/b", "/tmp/demo", "", "Demo", "a_b", "-demo", "demo-"])
def test_main_rejects_invalid_plugin_slug_before_resolution(tmp_path, slug):
    root = _make_plugins_root(tmp_path)
    proc = _run_cli([f"--plugin={slug}", "--plugins-root", str(root)])
    assert proc.returncode == 2
    assert "invalid --plugin" in proc.stderr
    assert proc.stdout == ""


@pytest.mark.parametrize("slug,accepted", [("1demo", False), ("a", False), ("demo--test", True)])
def test_main_plugin_slug_matches_contract_schema(tmp_path, slug, accepted):
    root = _make_plugins_root(tmp_path, name=slug)
    proc = _run_cli([f"--plugin={slug}", "--plugins-root", str(root), "--check", "pkg-007"])
    assert proc.returncode == (0 if accepted else 2)
    if not accepted:
        assert "invalid --plugin" in proc.stderr


# PKG-007: 明示 script_refs と配布内完結性の境界

def _pkg007_ref_skill(tmp_path, refs):
    root = tmp_path / 'plugin'
    folder = root / 'skills' / 'run-demo'
    folder.mkdir(parents=True)
    md = folder / 'SKILL.md'
    md.write_text('---\nname: run-demo\n' + refs + '\n---\n本文\n')
    return root, folder, md


def _pkg007_ref_script(path, text='#!/usr/bin/env python3\n', mode=0o755):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(mode)
    return path


@pytest.mark.parametrize('refs', [
    'script_refs:\n  - "scripts/check.py" # note',
    "script_refs: ['scripts/check.py'] # note",
])
def test_pkg_007_refs_yaml_block_flow_quotes_comments(tmp_path, refs):
    root, folder, _ = _pkg007_ref_skill(tmp_path, refs)
    _pkg007_ref_script(folder / 'scripts/check.py')
    assert MOD.check_pkg_007(root) == []


@pytest.mark.parametrize('refs', [
    'script_refs: scripts/check.py', 'script_refs: null', 'script_refs: [3]',
    'script_refs: [scripts/check.py',
    'script_refs: []\nscript_refs: []',
    'script_refs: [""]',
])
def test_pkg_007_refs_malformed_yaml_or_refs_fail_at_source(tmp_path, refs):
    root, _, md = _pkg007_ref_skill(tmp_path, refs)
    fs = MOD.check_pkg_007(root)
    assert len(fs) == 1
    assert fs[0]['location'] == str(md)


def test_pkg_007_refs_skill_candidate_precedes_plugin_candidate(tmp_path):
    root, folder, _ = _pkg007_ref_skill(tmp_path, 'script_refs: [scripts/check.py]')
    local = _pkg007_ref_script(folder / 'scripts/check.py', 'print(1)\n', 0o644)
    _pkg007_ref_script(root / 'scripts/check.py')
    fs = MOD.check_pkg_007(root)
    assert len(fs) == 1
    assert fs[0]['location'] == str(local)
    assert 'shebang' in fs[0]['evidence'] and '+x' in fs[0]['evidence']


@pytest.mark.parametrize('kind', ['broken', 'external'])
def test_pkg_007_refs_invalid_first_candidate_is_not_rescued(tmp_path, kind):
    root, folder, md = _pkg007_ref_skill(tmp_path, 'script_refs: [scripts/check.py]')
    local = folder / 'scripts/check.py'
    local.parent.mkdir()
    target = tmp_path / 'outside.py'
    if kind == 'external':
        _pkg007_ref_script(target)
    local.symlink_to(target)
    _pkg007_ref_script(root / 'scripts/check.py')
    fs = MOD.check_pkg_007(root)
    assert len(fs) == 1
    assert fs[0]['location'] == (str(md) if kind == 'broken' else str(target))


def test_pkg_007_refs_missing_reference_fails_even_without_root_scripts(tmp_path):
    root, _, md = _pkg007_ref_skill(tmp_path, 'script_refs: [scripts/missing.py]')
    fs = MOD.check_pkg_007(root)
    assert len(fs) == 1 and fs[0]['location'] == str(md)


def test_pkg_007_refs_explicit_helper_is_not_exempt(tmp_path):
    root, folder, _ = _pkg007_ref_skill(tmp_path, 'script_refs: [scripts/helper.py]')
    _pkg007_ref_script(folder / 'scripts/helper.py', 'def helper():\n    pass\n', 0o644)
    fs = MOD.check_pkg_007(root)
    assert len(fs) == 1 and 'shebang' in fs[0]['evidence'] and '+x' in fs[0]['evidence']


def test_pkg_007_refs_unreferenced_root_helper_keeps_existing_exemption(tmp_path):
    root, _, _ = _pkg007_ref_skill(tmp_path, 'script_refs: []')
    _pkg007_ref_script(root / 'scripts/helper.py', 'def helper():\n    pass\n', 0o644)
    assert MOD.check_pkg_007(root) == []


def test_pkg_007_refs_duplicate_aliases_and_root_scan_emit_one_finding(tmp_path):
    root, folder, _ = _pkg007_ref_skill(tmp_path, 'script_refs: [scripts/a.py, scripts/b.py, ../../scripts/check.py]')
    real = _pkg007_ref_script(root / 'scripts/check.py', 'print(1)\n', 0o644)
    (folder / 'scripts').mkdir()
    (folder / 'scripts/a.py').symlink_to(real)
    (folder / 'scripts/b.py').symlink_to(real)
    fs = MOD.check_pkg_007(root)
    assert len(fs) == 1
    assert fs[0]['location'] == str(real)
    assert 'scripts/a.py' in fs[0]['evidence'] and 'scripts/b.py' in fs[0]['evidence']


def test_pkg_007_refs_permission_contract_uses_mode_bits(tmp_path, monkeypatch):
    root, folder, _ = _pkg007_ref_skill(tmp_path, 'script_refs: [scripts/check.py]')
    _pkg007_ref_script(folder / 'scripts/check.py', mode=0o500)
    monkeypatch.setattr(os, 'access', lambda *args: False)
    assert MOD.check_pkg_007(root) == []


def test_pkg_007_refs_reference_directory_is_not_script(tmp_path):
    root, folder, _ = _pkg007_ref_skill(tmp_path, 'script_refs: [scripts/check.py]')
    (folder / 'scripts/check.py').mkdir(parents=True)
    fs = MOD.check_pkg_007(root)
    assert len(fs) == 1 and '通常ファイル' in fs[0]['evidence']


def test_pkg_007_declares_pyyaml_with_valid_pep723():
    tomllib = pytest.importorskip("tomllib")
    block = SCRIPT.read_text().split('# /// script\n', 1)[1].split('# ///', 1)[0]
    metadata = tomllib.loads('\n'.join(line.removeprefix('# ') for line in block.splitlines()))
    assert metadata['dependencies'] == ['PyYAML>=6.0']


@pytest.mark.parametrize("failure", ["unreadable", "non-utf8"])
def test_pkg_007_input_read_error_remains_exit2(tmp_path, monkeypatch, capsys, failure):
    root, _, md = _pkg007_ref_skill(tmp_path, 'script_refs: []')
    _write_package_contract(root)
    if failure == "non-utf8":
        md.write_bytes(b"\xff")
    else:
        original = Path.read_text

        def read_text(path, *args, **kwargs):
            if path == md:
                raise PermissionError("blocked skill")
            return original(path, *args, **kwargs)

        monkeypatch.setattr(Path, "read_text", read_text)
    _argv(monkeypatch, ["--plugin-dir", str(root), "--check", "pkg-007"])
    assert MOD.main() == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "入力を読めない" in captured.err
