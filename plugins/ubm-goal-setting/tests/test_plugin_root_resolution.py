"""プラグインのルートの解決が、3 製品の manifest のどれでも働くことを固定する。

正本は harness-creator の runtime-portability.md (3 種の manifest と name の確認)。
このプラグインは自前で祖先をたどらず、vendored の scripts/extract-plugin-root.py を使う
(references/agent-root-contract.md の plugin_root の行)。Antigravity の配布物は
.antigravity-plugin/ しか持たないので、そこだけでも解決できることを確かめる。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
RESOLVER = PLUGIN_ROOT / "scripts" / "extract-plugin-root.py"
NAME = "ubm-goal-setting"
MANIFEST_DIRS = (".claude-plugin", ".codex-plugin", ".antigravity-plugin")
SKILLS = (
    "run-ubm-challenge", "run-ubm-consult", "run-ubm-goal-setting",
    "run-ubm-journal", "run-ubm-knowledge-sync", "run-ubm-youtube-ingest",
)


def _resolve(script: Path, home: Path) -> subprocess.CompletedProcess:
    # 利用者の install 状況に結果を左右させないよう、home を空の一時ディレクトリにする。
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home),
           "CLAUDE_CONFIG_DIR": str(home / ".claude"), "CODEX_HOME": str(home / ".codex")}
    return subprocess.run([sys.executable, "-I", str(script), NAME],
                          text=True, capture_output=True, env=env)


def _distribution(root: Path, manifest_dir: str, name: str) -> Path:
    (root / "scripts").mkdir(parents=True)
    shutil.copy2(RESOLVER, root / "scripts" / RESOLVER.name)
    (root / manifest_dir).mkdir()
    (root / manifest_dir / "plugin.json").write_text(json.dumps({"name": name}), encoding="utf-8")
    return root / "scripts" / RESOLVER.name


def test_resolver_returns_this_plugin_root(tmp_path: Path) -> None:
    result = _resolve(RESOLVER, tmp_path / "home")
    assert result.returncode == 0, result.stderr
    assert Path(result.stdout.strip()) == PLUGIN_ROOT.resolve()


@pytest.mark.parametrize("manifest_dir", MANIFEST_DIRS)
def test_single_manifest_distribution_resolves_itself(tmp_path: Path, manifest_dir: str) -> None:
    root = tmp_path / "dist" / NAME
    script = _distribution(root, manifest_dir, NAME)
    result = _resolve(script, tmp_path / "home")
    assert result.returncode == 0, result.stderr
    assert Path(result.stdout.strip()) == root.resolve()


def test_manifest_with_other_name_stops(tmp_path: Path) -> None:
    script = _distribution(tmp_path / "dist" / NAME, ".antigravity-plugin", "other-plugin")
    result = _resolve(script, tmp_path / "home")
    assert result.returncode == 1
    assert result.stdout == ""


def test_root_contract_points_to_vendored_resolver() -> None:
    contract = (PLUGIN_ROOT / "references" / "agent-root-contract.md").read_text(encoding="utf-8")
    assert f'/../../scripts/extract-plugin-root.py" {NAME}' in contract
    for manifest_dir in MANIFEST_DIRS:
        assert f"`{manifest_dir}/`" in contract


@pytest.mark.parametrize("skill", SKILLS)
def test_skill_root_section_names_all_three_manifests(skill: str) -> None:
    text = (PLUGIN_ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
    section = text.split("## 実行時のルートの決め方", 1)[1].split("\n## ", 1)[0]
    for manifest_dir in MANIFEST_DIRS:
        assert f"`{manifest_dir}/`" in section
