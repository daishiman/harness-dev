"""成果物の写しと修正の追跡を CLI から確かめる。"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import unicodedata

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/record-revision.py"
NAMESPACE = "harness-creator"


def invoke(root, *args, code=0, namespace=NAMESPACE):
    env = dict(os.environ)
    env.pop("CLAUDE_PROJECT_DIR", None)
    options = [] if namespace is None else ["--namespace", namespace]
    result = subprocess.run([sys.executable, "-I", str(SCRIPT), *options, *map(str, args)],
                            cwd=root, env=env, text=True, capture_output=True)
    assert result.returncode == code, result.stderr
    return json.loads(result.stdout) if code == 0 else result.stderr


def review_and_refresh(root, path, key):
    reviewed = invoke(root, "diff", "--artifact", path, "--key", key)
    return invoke(root, "baseline", "--artifact", path, "--key", key, "--diff-sha256", reviewed["diff_sha256"])


@pytest.mark.parametrize("version_control", [False, True])
def test_revision_cycle(tmp_path, version_control):
    if version_control:
        subprocess.run(["git", "init", "-q", tmp_path], check=True)
    path = tmp_path / "products" / "memo.md"
    path.parent.mkdir()
    path.write_text("草稿\n", encoding="utf-8")
    base = invoke(tmp_path, "baseline", "--artifact", path, "--adopted", "EXT-123,EXT-456")
    key = base["key"]
    state = (tmp_path / ".git/harness-creator" if version_control else tmp_path / ".harness") / "revisions/v1" / NAMESPACE
    manifest = json.loads((state / key / "manifest.json").read_text())
    assert manifest["artifact"] == "products/memo.md"
    assert manifest["files"] == [{"path": "memo.md", "bytes": 7, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}]
    assert (state / key / "snapshot" / manifest["snapshot"] / "memo.md").read_bytes() == path.read_bytes()
    assert invoke(tmp_path, "diff", "--artifact", path)["status"] == "unchanged"
    path.write_text("完成稿\n", encoding="utf-8")
    args = ("diff", "--artifact", path, "--key", key)
    diff = invoke(tmp_path, *args)
    assert diff["status"] == "changed"
    assert diff["files"] == [{"path": "memo.md", "status": "modified", "added": 1, "removed": 1}]
    assert "\n-草稿\n+完成稿\n" in diff["excerpt"]
    assert diff["diff_sha256"] == invoke(tmp_path, *args)["diff_sha256"]
    assert diff["adopted"] == ["EXT-123", "EXT-456"]
    assert diff["baseline_created_at"] == manifest["created_at"]
    assert invoke(tmp_path, "pending")["pending"][0]["key"] == key
    updated = review_and_refresh(tmp_path, path, key)
    assert updated["key"] == key
    assert sorted(p.name for p in (state / key / "snapshot").iterdir()) == [updated["snapshot"]]
    assert invoke(tmp_path, "pending") == {"pending": [], "remaining": 0}


def test_missing_and_pending_limit(tmp_path):
    first, second = tmp_path / "first.md", tmp_path / "second.md"
    first.touch()
    second.touch()
    assert invoke(tmp_path, "diff", "--artifact", first)["status"] == "no_baseline"
    base = invoke(tmp_path, "baseline", "--artifact", first)
    invoke(tmp_path, "baseline", "--artifact", second)
    first.unlink()
    second.write_text("改訂\n", encoding="utf-8")
    result = invoke(tmp_path, "pending", "--limit", 1)
    assert result["remaining"] == 1
    assert [(entry["artifact"], entry["status"]) for entry in result["pending"]] == [("first.md", "missing")]
    diff = invoke(tmp_path, "diff", "--artifact", first)
    assert diff["status"] == "missing"
    assert diff["files"][0]["status"] == "removed"
    assert diff["diff_sha256"] != hashlib.sha256(b"").hexdigest()
    review_and_refresh(tmp_path, first, base["key"])
    assert [entry["artifact"] for entry in invoke(tmp_path, "pending")["pending"]] == ["second.md"]


@pytest.mark.parametrize("outer_first", [True, False])
def test_rejects_nested_baselines_in_either_order(tmp_path, outer_first):
    outer = tmp_path / "plugin"
    inner = outer / "skills" / "child.md"
    inner.parent.mkdir(parents=True)
    inner.touch()
    first, second = (outer, inner) if outer_first else (inner, outer)
    baseline = invoke(tmp_path, "baseline", "--artifact", first)
    error = invoke(tmp_path, "baseline", "--artifact", second, code=2)
    assert baseline["key"] in error
    assert baseline["artifact"] in error
    # 別の skill が同じ成果物を観測することはできる。
    invoke(tmp_path, "baseline", "--artifact", second, namespace="run-other")


@pytest.mark.parametrize("outer_first", [True, False])
def test_rejects_case_variant_overlaps_in_either_order(tmp_path, outer_first):
    outer = tmp_path / "plug"
    inner = tmp_path / "PLUG" / "skills" / "s"
    outer.mkdir()
    if not inner.parents[1].exists():
        pytest.skip("大文字・小文字を区別するボリューム")
    inner.mkdir(parents=True)
    first, second = (outer, inner) if outer_first else (inner, outer)
    baseline = invoke(tmp_path, "baseline", "--artifact", first)
    error = invoke(tmp_path, "baseline", "--artifact", second, code=2)
    assert f"key={baseline['key']} path={baseline['artifact']}" in error


@pytest.mark.parametrize("outer_first", [True, False])
def test_rejects_unicode_alias_overlaps_in_either_order(tmp_path, outer_first):
    outer = tmp_path / unicodedata.normalize("NFC", "プラグ")
    inner = tmp_path / unicodedata.normalize("NFD", "プラグ") / "skills" / "s"
    outer.mkdir()
    if not inner.parents[1].exists():
        pytest.skip("Unicode 正規化形を区別するボリューム")
    inner.mkdir(parents=True)
    first, second = (outer, inner) if outer_first else (inner, outer)
    base = invoke(tmp_path, "baseline", "--artifact", first)
    error = invoke(tmp_path, "baseline", "--artifact", second, code=2)
    assert f"key={base['key']} path={base['artifact']}" in error


@pytest.fixture(scope="module")
def revision():
    spec = importlib.util.spec_from_file_location("record_revision", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_same_path_compares_existing_files_and_folds_missing_names(revision, tmp_path):
    first = tmp_path / "first"
    hard_link = tmp_path / "hard-link"
    separate = tmp_path / "separate"
    first.touch()
    os.link(first, hard_link)
    separate.touch()
    assert revision.same_path(first, hard_link)
    assert not revision.same_path(first, separate)

    upper, lower = tmp_path / "Abc", tmp_path / "abc"
    assert not upper.exists() and not lower.exists()
    assert revision.same_path(upper, lower)


def test_path_identity_uses_samefile_and_normalizes_missing_paths(revision, monkeypatch, tmp_path):
    # 大文字小文字を区別するボリュームでは、両方が存在し実体が異なりうる。
    calls = []

    def separate_files(left, right):
        calls.append((left, right))
        return False

    monkeypatch.setattr(os.path, "samefile", separate_files)
    upper, lower = tmp_path / "Docs", tmp_path / "docs"
    assert not revision.covers(upper, lower / "x")
    assert (upper, lower) in calls

    def missing_file(left, right):
        raise FileNotFoundError

    monkeypatch.setattr(os.path, "samefile", missing_file)
    assert revision.covers(upper, lower / "x")
    nfc = tmp_path / unicodedata.normalize("NFC", "プラグ")
    nfd = tmp_path / unicodedata.normalize("NFD", "プラグ")
    assert revision.covers(nfc, nfd / "skills" / "s")


def test_sibling_baselines_and_refresh_after_nested_edit(tmp_path):
    plugin = tmp_path / "plugin"
    inner = plugin / "child.md"
    plugin.mkdir()
    inner.touch()
    sibling = tmp_path / "plugin-extra"
    sibling.touch()
    outer = invoke(tmp_path, "baseline", "--artifact", plugin)
    other = invoke(tmp_path, "baseline", "--artifact", sibling)
    invoke(tmp_path, "baseline", "--artifact", plugin, "--key", "second-key", code=2)
    inner.write_text("利用者の修正\n", encoding="utf-8")
    invoke(tmp_path, "baseline", "--artifact", inner, code=2)
    assert [item["key"] for item in invoke(tmp_path, "pending")["pending"]] == [outer["key"]]
    sibling.write_text("独立の修正\n", encoding="utf-8")
    review_and_refresh(tmp_path, plugin, outer["key"])
    assert [item["key"] for item in invoke(tmp_path, "pending")["pending"]] == [other["key"]]


def test_recovers_legacy_nested_baselines_after_reviewing_both_diffs(tmp_path):
    plugin = tmp_path / "plugin"
    inner = plugin / "child.md"
    plugin.mkdir()
    inner.write_text("内側の旧稿\n", encoding="utf-8")
    child = invoke(tmp_path, "baseline", "--artifact", inner, namespace="old")
    inner.write_text("外側の旧稿\n", encoding="utf-8")
    outer = invoke(tmp_path, "baseline", "--artifact", plugin)
    state = tmp_path / ".harness/revisions/v1"
    (state / "old" / child["key"]).rename(state / NAMESPACE / child["key"])
    assert invoke(tmp_path, "pending")["legacy_overlaps"] == [{
        "outer": {"key": outer["key"], "artifact": outer["artifact"]},
        "inner": {"key": child["key"], "artifact": child["artifact"]},
    }]
    inner.write_text("利用者の修正\n", encoding="utf-8")
    pending = invoke(tmp_path, "pending", "--limit", 1)
    assert [item["key"] for item in pending["pending"]] == [outer["key"]]
    assert pending["remaining"] == 0
    outer_diff = invoke(tmp_path, "diff", "--artifact", plugin, "--key", outer["key"])
    child_diff = invoke(tmp_path, "diff", "--artifact", inner, "--key", child["key"])
    assert "-外側の旧稿" in outer_diff["excerpt"]
    assert "-内側の旧稿" in child_diff["excerpt"]
    assert "-内側の旧稿" not in outer_diff["excerpt"]
    assert child["key"] in invoke(tmp_path, "baseline", "--artifact", plugin, "--key", outer["key"], code=2)

    retire = ("retire-covered", "--artifact", inner, "--key", child["key"], "--diff-sha256")
    inner.write_text("確認後の利用者の修正\n", encoding="utf-8")
    assert "差分が変わった" in invoke(tmp_path, *retire, child_diff["diff_sha256"], code=2)
    reviewed = invoke(tmp_path, "diff", "--artifact", inner, "--key", child["key"])
    assert "+確認後の利用者の修正" in reviewed["excerpt"]
    retired = invoke(tmp_path, *retire, reviewed["diff_sha256"])
    assert retired["status"] == "retired"
    archive = Path(retired["archive"])
    assert {**json.loads(archive.read_text()), "status": "ok"} == child
    assert (archive.parent / "snapshot" / child["snapshot"] / inner.name).read_text() == "内側の旧稿\n"
    review_and_refresh(tmp_path, plugin, outer["key"])
    assert invoke(tmp_path, "pending") == {"pending": [], "remaining": 0}


def test_baselines_uncovered_files_when_outer_baseline_is_rejected(tmp_path):
    plugin = tmp_path / "plug"
    skill = plugin / "skills/a"
    skill.mkdir(parents=True)
    document = skill / "SKILL.md"
    document.write_text("旧稿\n", encoding="utf-8")
    inner = invoke(tmp_path, "baseline", "--artifact", skill)
    document.write_text("今回の稿\n", encoding="utf-8")
    manifest = plugin / "plugin.json"
    manifest.write_text('{"name": "plug"}\n', encoding="utf-8")
    error = invoke(tmp_path, "baseline", "--artifact", plugin, code=2)
    assert inner["key"] in error
    review_and_refresh(tmp_path, skill, inner["key"])
    invoke(tmp_path, "baseline", "--artifact", manifest)
    manifest.write_text('{"name": "plug", "version": "1.0.0"}\n', encoding="utf-8")
    assert [entry["artifact"] for entry in invoke(tmp_path, "pending")["pending"]] == ["plug/plugin.json"]


def test_unreviewed_change_beyond_pending_limit_keeps_baseline(tmp_path):
    paths = [tmp_path / f"f{index}.md" for index in range(1, 7)]
    keys = []
    for path in paths:
        path.write_text("旧稿\n", encoding="utf-8")
        keys.append(invoke(tmp_path, "baseline", "--artifact", path)["key"])
        path.write_text(f"利用者の修正 {path.stem}\n", encoding="utf-8")
    pending = invoke(tmp_path, "pending")
    assert pending["remaining"] == 1
    assert [entry["key"] for entry in pending["pending"]] == keys[:5]
    for path, key in zip(paths[:5], keys[:5], strict=True):
        review_and_refresh(tmp_path, path, key)

    last = paths[-1]
    pre_edit = invoke(tmp_path, "diff", "--artifact", last)
    last.write_text("利用者の修正 f6\n今回の追記\n", encoding="utf-8")
    baseline = ("baseline", "--artifact", last)
    assert "未確認の差分" in invoke(tmp_path, *baseline, code=2)
    assert "差分が変わった" in invoke(tmp_path, *baseline, "--diff-sha256", pre_edit["diff_sha256"], code=2)
    assert [entry["artifact"] for entry in invoke(tmp_path, "pending")["pending"]] == ["f6.md"]
    assert "+利用者の修正 f6\n" in invoke(tmp_path, "diff", "--artifact", last)["excerpt"]
    review_and_refresh(tmp_path, last, keys[-1])
    assert invoke(tmp_path, "pending") == {"pending": [], "remaining": 0}


def test_secrets_binary_and_oversize(tmp_path):
    artifact = tmp_path / "成果物"
    artifact.mkdir()
    secrets = [".env.test", "a.pem", "b.key", "my-credentials", "auth.json", "settings.local.json"]
    for name in secrets:
        (artifact / name).write_text("除外する試験データ", encoding="utf-8")
    for directory in (".git", "__pycache__", "node_modules"):
        (artifact / directory).mkdir()
        (artifact / directory / "ignore.md").touch()
    (artifact / "linked.md").symlink_to(artifact / ".env.test")
    binary = artifact / "sample.bin"
    binary.write_bytes(b"\x00\xff")
    huge = artifact / "large.md"
    huge.write_bytes(b"x" * (8 * 1024**2 + 1))
    text = artifact / "text.md"
    text.write_text("前\n", encoding="utf-8")
    state = tmp_path / "state"
    opts = ("--state-dir", state)
    base = invoke(tmp_path, *opts, "baseline", "--artifact", artifact)
    assert set(base["warnings"]) == {*secrets, "linked.md", "large.md"}
    snapshot = state / NAMESPACE / base["key"] / "snapshot" / base["snapshot"]
    assert sorted(p.name for p in snapshot.iterdir()) == ["text.md"]
    assert {entry["path"] for entry in base["files"]} == {"sample.bin", "large.md", "text.md"}
    binary.write_bytes(b"\x00\xfa")
    with huge.open("ab") as handle:
        handle.write(b"y")
    text.write_text(("更新\n" * 3000), encoding="utf-8")
    diff = invoke(tmp_path, *opts, "diff", "--artifact", artifact)
    assert set(diff["warnings"]) == set(base["warnings"])
    assert diff["truncated"]
    assert len(diff["excerpt"].encode("utf-8")) <= 12 * 1024
    assert {entry["path"]: (entry["added"], entry["removed"]) for entry in diff["files"]} == {
        "sample.bin": (0, 0), "large.md": (0, 0), "text.md": (3000, 1),
    }
    assert "除外する試験データ" not in diff["excerpt"]


def test_file_limit(tmp_path):
    artifact = tmp_path / "many"
    artifact.mkdir()
    for index in range(501):
        (artifact / f"{index:03}.md").touch()
    base = invoke(tmp_path, "baseline", "--artifact", artifact)
    assert base["warnings"] == ["500.md"]
    assert len(base["files"]) == 501
    (artifact / "500.md").write_text("対象外の差分", encoding="utf-8")
    diff = invoke(tmp_path, "diff", "--artifact", artifact)
    assert diff["truncated"] and diff["warnings"] == ["500.md"]


def test_rejects_state_inside_artifact_and_key_escape(tmp_path):
    artifact = tmp_path / "out"
    artifact.mkdir()
    nested = artifact / "state"
    assert "状態の置き場" in invoke(tmp_path, "--state-dir", nested, "baseline", "--artifact", artifact, code=2)
    assert not nested.exists()
    assert "key" in invoke(tmp_path, "baseline", "--artifact", artifact, "--key", "../dir", code=2)


@pytest.mark.parametrize("namespace", [None, "../run-x", "-x", "", "x" * 81])
def test_namespace_required_and_validated(tmp_path, namespace):
    assert "--namespace" in invoke(tmp_path, "pending", code=2, namespace=namespace)
    assert not (tmp_path / ".harness").exists()


@pytest.mark.parametrize("explicit_state", [False, True])
def test_pending_isolated_by_namespace(tmp_path, explicit_state):
    state = tmp_path / "state" if explicit_state else tmp_path / ".harness/revisions/v1"
    options = ("--state-dir", state) if explicit_state else ()
    artifacts = {"harness-creator": "first.md", "run-x": "second.md"}
    for namespace, name in artifacts.items():
        path = tmp_path / name
        path.touch()
        invoke(tmp_path, *options, "baseline", "--artifact", path, "--key", "shared", namespace=namespace)
        assert (state / namespace / "shared/manifest.json").is_file()
        path.write_text("利用者の修正\n", encoding="utf-8")
    for namespace, name in artifacts.items():
        result = invoke(tmp_path, *options, "pending", namespace=namespace)
        assert [item["artifact"] for item in result["pending"]] == [name]
        assert result["remaining"] == 0


def test_rejects_project_root_outside_path_and_unwritable_state(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    artifact = project / "out.md"
    artifact.touch()
    state = tmp_path / "state"
    assert "ルートそのもの" in invoke(project, "--state-dir", state, "baseline", "--artifact", project, code=2)
    assert "プロジェクト内" in invoke(project, "baseline", "--artifact", tmp_path / "out.md", code=2)
    state.touch()
    assert str(state) in invoke(project, "--state-dir", state, "baseline", "--artifact", artifact, code=2)
