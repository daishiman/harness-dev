"""フィードバック実行資産の配備で、既存ファイルとリンク境界を守ることを検査する。"""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SYNC = ROOT / "plugins/harness-creator/skills/run-build-skill/scripts/sync-runtime-assets.py"


def test_explicit_feedback_refresh_updates_managed_files_and_preserves_extras(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("feedback_refresh_sync", SYNC)
    sync = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sync)
    source = tmp_path / "source"
    source.mkdir()
    (source / "SKILL.md").write_text("new canonical")
    (source / "scripts").mkdir()
    (source / "scripts" / "runtime.py").write_text("#!/usr/bin/env python3\n")
    (source / "__pycache__").mkdir()
    (source / "__pycache__" / "cache.pyc").write_bytes(b"local cache")
    monkeypatch.setattr(sync, "_feedback_loop_source", lambda: source)
    target = tmp_path / "demo"
    deployed = sync.apply_feedback_loop(target)
    (deployed / "SKILL.md").write_text("old canonical")
    (deployed / "local-note.txt").write_text("keep")
    sync.apply_feedback_loop(target)
    assert (deployed / "SKILL.md").read_text() == "old canonical"
    sync.apply_feedback_loop(target, refresh=True)
    assert (deployed / "SKILL.md").read_text() == "new canonical"
    assert (deployed / "local-note.txt").read_text() == "keep"
    assert not (deployed / "__pycache__").exists()
    sync.apply_feedback_loop(target, refresh=True)
    assert (deployed / "SKILL.md").read_text() == "new canonical"


@pytest.mark.parametrize("shape", ["file", "directory", "skills-parent"])
def test_feedback_refresh_refuses_symlinks_before_writing(tmp_path, monkeypatch, shape):
    spec = importlib.util.spec_from_file_location("feedback_refresh_symlink", SYNC)
    sync = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sync)
    source = tmp_path / "source"
    (source / "scripts").mkdir(parents=True)
    (source / "SKILL.md").write_text("new skill")
    (source / "scripts" / "tool.py").write_text("new canonical")
    monkeypatch.setattr(sync, "_feedback_loop_source", lambda: source)
    target = tmp_path / "demo"
    outside = tmp_path / "outside"
    outside.mkdir()
    protected = outside / "tool.py"
    protected.write_text("keep outside")
    dest = target / "skills" / "run-skill-feedback"
    if shape == "skills-parent":
        target.mkdir()
        (target / "skills").symlink_to(outside, target_is_directory=True)
    else:
        dest.mkdir(parents=True)
        (dest / "SKILL.md").write_text("keep before preflight")
        if shape == "directory":
            (dest / "scripts").symlink_to(outside, target_is_directory=True)
        else:
            (dest / "scripts").mkdir()
            (dest / "scripts" / "tool.py").symlink_to(protected)
    with pytest.raises(OSError, match="symlink"):
        sync.apply_feedback_loop(target, refresh=True)
    assert protected.read_text() == "keep outside"
    if shape != "skills-parent":
        assert (dest / "SKILL.md").read_text() == "keep before preflight"
