"""feedback_contract_ssot (criteria 単一正本) の機械担保テスト。

検査対象:
  - validate_criteria: id pattern / verify_by enum / loop_scope / inner+outer 必須 / 重複
  - criteria_ids 抽出
  - is_loop_kind 判定
  - extract_frontmatter_feedback_contract (yaml fallback 含む)
"""
import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import feedback_contract_ssot as FC  # noqa: E402


def _ok_criteria():
    return [
        {"id": "IN1", "loop_scope": "inner", "text": "内側基準", "verify_by": "test"},
        {"id": "OUT1", "loop_scope": "outer", "text": "外側基準", "verify_by": "lint"},
    ]


def test_valid_criteria_passes():
    assert FC.validate_criteria(_ok_criteria()) == []


def test_empty_criteria_is_error():
    assert FC.validate_criteria([])
    assert FC.validate_criteria("oops")


def test_bad_id_pattern_is_error():
    c = _ok_criteria()
    c[0]["id"] = "X9"
    errs = FC.validate_criteria(c)
    assert any("must match" in e for e in errs)


def test_bad_verify_by_enum_is_error():
    c = _ok_criteria()
    c[0]["verify_by"] = "magic"
    errs = FC.validate_criteria(c)
    assert any("verify_by" in e and "magic" in e for e in errs)


def test_missing_outer_scope_is_error():
    c = [_ok_criteria()[0]]  # inner のみ
    errs = FC.validate_criteria(c)
    assert any("outer" in e for e in errs)


def test_missing_inner_scope_is_error():
    c = [_ok_criteria()[1]]  # outer のみ
    errs = FC.validate_criteria(c)
    assert any("inner" in e for e in errs)


def test_duplicate_id_is_error():
    c = _ok_criteria()
    c[1]["id"] = "IN1"
    errs = FC.validate_criteria(c)
    assert any("duplicated" in e for e in errs)


def test_require_both_scopes_false_allows_single():
    c = [_ok_criteria()[0]]
    assert FC.validate_criteria(c, require_both_scopes=False) == []


def test_criteria_ids():
    assert FC.criteria_ids(_ok_criteria()) == {"IN1", "OUT1"}
    assert FC.criteria_ids(None) == set()


def test_is_loop_kind():
    assert FC.is_loop_kind("run")
    assert FC.is_loop_kind("wrap")
    assert FC.is_loop_kind("delegate")
    assert not FC.is_loop_kind("ref")
    assert not FC.is_loop_kind("assign")
    assert not FC.is_loop_kind(None)


def test_vendored_feedback_skill_requires_exact_noncanonical_copy(tmp_path):
    plugins = tmp_path / "plugins"
    canonical = plugins / "harness-creator" / "skills" / "run-skill-feedback"
    copied = plugins / "consumer" / "skills" / "run-skill-feedback"
    canonical.mkdir(parents=True)
    copied.mkdir(parents=True)
    (canonical / "SKILL.md").write_text("same\n", encoding="utf-8")
    (copied / "SKILL.md").write_text("same\n", encoding="utf-8")

    assert not FC.is_vendored_feedback_skill(canonical, plugins_dir=plugins)
    assert FC.is_vendored_feedback_skill(copied, plugins_dir=plugins)

    (copied / "SKILL.md").write_text("changed\n", encoding="utf-8")
    assert not FC.is_vendored_feedback_skill(copied, plugins_dir=plugins)
    assert not FC.is_vendored_feedback_skill(copied.parent / "other", plugins_dir=plugins)


def test_vendored_feedback_skill_ignores_bytecode_caches(tmp_path):
    # py_compile は正本とコピーに別々の .pyc (元パス入り) を作る。
    # それでも配布コピーと判定できないと、全プラグインのコピーが重複計上される。
    # CI は PYTHONPYCACHEPREFIX で .pyc をツリーの外へ逃がすので、cfile を明示してツリーの中に作る。
    import py_compile

    plugins = tmp_path / "plugins"
    canonical = plugins / "harness-creator" / "skills" / "run-skill-feedback"
    copied = plugins / "consumer" / "skills" / "run-skill-feedback"
    for skill in (canonical, copied):
        (skill / "scripts").mkdir(parents=True)
        (skill / "SKILL.md").write_text("same\n", encoding="utf-8")
        script = skill / "scripts" / "check.py"
        script.write_text("VALUE = 1\n", encoding="utf-8")
        cfile = skill / "scripts" / "__pycache__" / f"check.{sys.implementation.cache_tag}.pyc"
        py_compile.compile(str(script), cfile=str(cfile), doraise=True)
    (copied / "scripts" / "legacy.pyc").write_bytes(b"legacy")

    assert any((canonical / "scripts" / "__pycache__").iterdir())
    assert FC.is_vendored_feedback_skill(copied, plugins_dir=plugins)

    (copied / "scripts" / "check.py").write_text("VALUE = 2\n", encoding="utf-8")
    assert not FC.is_vendored_feedback_skill(copied, plugins_dir=plugins)


def test_vendored_feedback_skill_ignores_caches_left_by_running_scripts(tmp_path):
    """Running a copy's scripts must not make it look different from canonical.

    Regression: bytecode caches once took part in the digest, so a copy whose
    scripts had been executed stopped being recognised as vendored and entered
    repository-wide quality measurement as a duplicate.
    """
    plugins = tmp_path / "plugins"
    canonical = plugins / "harness-creator" / "skills" / "run-skill-feedback"
    copied = plugins / "consumer" / "skills" / "run-skill-feedback"
    for skill in (canonical, copied):
        (skill / "scripts").mkdir(parents=True)
        (skill / "SKILL.md").write_text("same\n", encoding="utf-8")
        (skill / "scripts" / "run.py").write_text("print(1)\n", encoding="utf-8")
    assert FC.is_vendored_feedback_skill(copied, plugins_dir=plugins)

    cache = copied / "scripts" / "__pycache__"
    cache.mkdir()
    (cache / "run.cpython-313.pyc").write_bytes(b"\x00bytecode")
    assert FC.is_vendored_feedback_skill(copied, plugins_dir=plugins)

    canonical_cache = canonical / "scripts" / "__pycache__"
    canonical_cache.mkdir()
    (canonical_cache / "run.cpython-311.pyc").write_bytes(b"\x00other")
    assert FC.is_vendored_feedback_skill(copied, plugins_dir=plugins)

    (copied / "scripts" / "run.py").write_text("print(2)\n", encoding="utf-8")
    assert not FC.is_vendored_feedback_skill(copied, plugins_dir=plugins)


def test_vendored_feedback_skill_ignores_finder_metadata(tmp_path):
    # macOS の Finder は開いたディレクトリに .DS_Store を置く。片方だけにあっても配布コピーと判定する。
    plugins = tmp_path / "plugins"
    canonical = plugins / "harness-creator" / "skills" / "run-skill-feedback"
    copied = plugins / "consumer" / "skills" / "run-skill-feedback"
    for skill in (canonical, copied):
        (skill / "scripts").mkdir(parents=True)
        (skill / "SKILL.md").write_text("same\n", encoding="utf-8")
    (copied / ".DS_Store").write_bytes(b"\x00\x00\x00\x01Bud1")
    (copied / "scripts" / ".DS_Store").write_bytes(b"Bud1")

    assert FC.is_vendored_feedback_skill(copied, plugins_dir=plugins)
    assert FC.directory_content_sha256(copied) == FC.directory_content_sha256(canonical)


def test_pytest_cache_does_not_change_digests(tmp_path):
    # skill のディレクトリで pytest を回すと .pytest_cache ができる。.gitignore の対象で CI の checkout には無いので、
    # digest に入ると手元で記録した content-review の digest が CI で食い違い、配布コピーも重複計上される。
    plugins = tmp_path / "plugins"
    canonical = plugins / "harness-creator" / "skills" / "run-skill-feedback"
    copied = plugins / "consumer" / "skills" / "run-skill-feedback"
    for skill in (canonical, copied):
        (skill / "references").mkdir(parents=True)
        (skill / "SKILL.md").write_text("same\n", encoding="utf-8")
        (skill / "references" / "guide.md").write_text("guide\n", encoding="utf-8")
    review_digest = FC.content_review_dir_digest(copied)

    cache = copied / ".pytest_cache" / "v" / "cache"
    cache.mkdir(parents=True)
    (cache / "lastfailed").write_text('{"tests/test_x.py::test_a": true}', encoding="utf-8")
    (copied / ".pytest_cache" / "CACHEDIR.TAG").write_text("Signature: 8a477f597d28d172789f06886806bc55\n", encoding="utf-8")
    (copied / "references" / ".pytest_cache").mkdir()

    assert FC.content_review_dir_digest(copied) == review_digest
    assert FC.is_vendored_feedback_skill(copied, plugins_dir=plugins)
    assert FC.directory_content_sha256(copied) == FC.directory_content_sha256(canonical)

    # 名前が似ているだけの文書は digest に入ったまま (除くのは .pytest_cache という名の path 要素だけ)
    (copied / "references" / ".pytest_cache.md").write_text("note\n", encoding="utf-8")
    assert FC.content_review_dir_digest(copied) != review_digest
    assert not FC.is_vendored_feedback_skill(copied, plugins_dir=plugins)


@pytest.mark.parametrize(
    "artifact", ["references", "references/empty/nested", "references/__pycache__/x.pyc", "references/.DS_Store"]
)
def test_empty_directories_do_not_change_digests(tmp_path, artifact):
    (tmp_path / "SKILL.md").write_bytes(b"skill")
    (tmp_path / "guide.md").write_bytes(b"guide")
    full_before = FC.directory_content_sha256(tmp_path)
    review_before = FC.content_review_dir_digest(tmp_path)

    added = tmp_path / artifact
    if added.suffix == ".pyc" or added.name == ".DS_Store":
        added.parent.mkdir(parents=True)
        added.write_bytes(b"cache")
    else:
        added.mkdir(parents=True)

    assert FC.directory_content_sha256(tmp_path) == full_before
    assert FC.content_review_dir_digest(tmp_path) == review_before


def test_excluding_last_file_removes_ancestor_directories_from_digest(tmp_path):
    empty_digest = hashlib.sha256().hexdigest()
    nested = tmp_path / "references" / "nested"
    nested.mkdir(parents=True)
    (nested / "guide.md").write_bytes(b"guide")

    assert FC.directory_content_sha256(tmp_path) != empty_digest
    assert FC.directory_content_sha256(tmp_path, exclude=frozenset({"references/nested/guide.md"})) == empty_digest


def test_nonempty_directories_keep_digest_entry_format_and_order(tmp_path):
    (tmp_path / "references.txt").write_bytes(b"note")
    full_before = FC.directory_content_sha256(tmp_path)
    review_before = FC.content_review_dir_digest(tmp_path)
    nested = tmp_path / "references" / "nested"
    nested.mkdir(parents=True)
    (nested / "guide.md").write_bytes(b"guide")

    expected = hashlib.sha256(
        b"D\0references\0\0F\0references.txt\0note\0"
        b"D\0references/nested\0\0F\0references/nested/guide.md\0guide\0"
    ).hexdigest()
    assert FC.directory_content_sha256(tmp_path) == expected != full_before
    assert FC.content_review_dir_digest(tmp_path) == expected != review_before


def test_directory_symlink_keeps_parent_and_hashes_target_text(tmp_path):
    root = tmp_path / "skill"
    parent = root / "references"
    parent.mkdir(parents=True)
    target = tmp_path / "target"
    target.mkdir()
    (parent / "link").symlink_to("../../target")

    expected = hashlib.sha256(b"D\0references\0\0L\0references/link\0../../target\0").hexdigest()
    assert FC.directory_content_sha256(root) == expected
    assert FC.content_review_dir_digest(root) == expected

    (target / "guide.md").write_bytes(b"guide")
    assert FC.directory_content_sha256(root) == expected
    assert FC.content_review_dir_digest(root) == expected


def test_unreadable_symlink_target_yields_none(tmp_path, monkeypatch):
    # symlink の読み取りに失敗しても例外を投げず、digest を作れない (None) として返す。
    root = tmp_path / "skill"
    root.mkdir()
    (root / "link").symlink_to("target")
    assert FC.directory_content_sha256(root) is not None

    def broken_readlink(path):
        raise PermissionError("denied")

    monkeypatch.setattr(FC.os, "readlink", broken_readlink)
    assert FC.directory_content_sha256(root) is None


FRONTMATTER_SAMPLE = """---
name: run-x
kind: run
feedback_contract:
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: hello
      verify_by: test
    - id: OUT1
      loop_scope: outer
      text: world
      verify_by: lint
---
body text
"""


def test_extract_frontmatter_feedback_contract():
    fc = FC.extract_frontmatter_feedback_contract(FRONTMATTER_SAMPLE)
    assert isinstance(fc, dict)
    assert FC.criteria_ids(fc.get("criteria")) == {"IN1", "OUT1"}
    assert FC.validate_criteria(fc.get("criteria")) == []


def test_extract_no_feedback_contract_returns_none():
    md = "---\nname: run-y\nkind: run\n---\nbody"
    assert FC.extract_frontmatter_feedback_contract(md) is None


def test_extract_no_frontmatter_returns_none():
    assert FC.extract_frontmatter_feedback_contract("# just a heading") is None
