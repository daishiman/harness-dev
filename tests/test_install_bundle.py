from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def bundle_runner(tmp_path: Path):
    repo = tmp_path / "repo"
    (repo / "scripts").mkdir(parents=True)
    (repo / ".claude-plugin").mkdir()
    scripts = repo / "plugins/harness-creator/scripts"
    scripts.mkdir(parents=True)
    (scripts / "sync-native-surfaces.py").touch()
    shutil.copy2(ROOT / "scripts/install-bundle.sh", repo / "scripts/install-bundle.sh")
    (repo / ".claude-plugin/bundles.json").write_text(
        json.dumps({"bundles": [{"name": "demo", "description": "試験用", "plugins": ["one", "two"]}]}),
        encoding="utf-8",
    )
    calls = tmp_path / "calls.jsonl"
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    python = bin_dir / "python3"
    python.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "if sys.argv[1] == '-c':\n"
        f"    os.execv({sys.executable!r}, [{sys.executable!r}, *sys.argv[1:]])\n"
        "with open(os.environ['BUNDLE_TEST_CALLS'], 'a', encoding='utf-8') as log:\n"
        "    print(json.dumps(sys.argv[1:]), file=log)\n"
        "if sys.argv[1].endswith('/install-local-plugins.py'):\n"
        "    sys.exit(int(os.environ['BUNDLE_TEST_RC']))\n",
        encoding="utf-8",
    )
    python.chmod(0o755)
    (tmp_path / "home").mkdir()

    def run(*argv, install_rc=0, platforms=None):
        env = {
            "PATH": os.pathsep.join((str(bin_dir), "/usr/bin", "/bin")),
            "HOME": str(tmp_path / "home"),
            "BUNDLE_TEST_CALLS": str(calls),
            "BUNDLE_TEST_RC": str(install_rc),
        }
        if platforms is not None:
            env["PLATFORMS"] = platforms
        result = subprocess.run(
            ["/bin/bash", str(repo / "scripts/install-bundle.sh"), *argv],
            cwd=tmp_path, env=env, capture_output=True, text=True, check=False,
        )
        records = [json.loads(line) for line in calls.read_text().splitlines()] if calls.exists() else []
        return result, records

    return repo, scripts, run


def test_install_bundle_applies_then_checks_native_settings(bundle_runner):
    repo, scripts, run = bundle_runner
    result, calls = run("demo", "--trust-grok", platforms="grok,antigravity")

    assert result.returncode == 0, result.stderr
    assert calls == [
        [str(scripts / "install-local-plugins.py"), "--repo-root", str(repo),
         "--bundle", "demo", "--platform", "grok,antigravity", "--trust-grok"],
        [str(scripts / "sync-native-surfaces.py"), "--repo-root", str(repo), "--apply"],
        [str(scripts / "sync-native-surfaces.py"), "--repo-root", str(repo), "--check"],
    ]


def test_install_bundle_checks_without_applying_native_settings(bundle_runner):
    repo, scripts, run = bundle_runner
    result, calls = run("demo", "--check", platforms="antigravity")

    assert result.returncode == 0, result.stderr
    assert calls == [
        [str(scripts / "install-local-plugins.py"), "--repo-root", str(repo),
         "--bundle", "demo", "--platform", "antigravity", "--check"],
        [str(scripts / "sync-native-surfaces.py"), "--repo-root", str(repo), "--check"],
    ]


@pytest.mark.parametrize("install_rc", [1, 3])
def test_install_bundle_does_not_apply_settings_after_failed_install(bundle_runner, install_rc):
    _, scripts, run = bundle_runner
    result, calls = run("demo", install_rc=install_rc)

    assert result.returncode == install_rc
    assert len(calls) == 1
    assert calls[0][0] == str(scripts / "install-local-plugins.py")
    assert calls[0][-2:] == ["--platform", "installed"]


def test_install_bundle_passes_bundle_name_as_data_not_python_source(bundle_runner):
    _, _, run = bundle_runner
    name = "demo' ; exit 0"
    result, calls = run(name, install_rc=3)

    assert result.returncode == 3
    assert calls[0][3:5] == ["--bundle", name]


def test_install_bundle_passes_antigravity_home_to_installer(bundle_runner, tmp_path):
    repo, scripts, run = bundle_runner
    home = tmp_path / "isolated Antigravity"
    result, calls = run("demo", "--antigravity-home", str(home), platforms="antigravity")

    assert result.returncode == 0, result.stderr
    assert calls[0] == [
        str(scripts / "install-local-plugins.py"), "--repo-root", str(repo),
        "--bundle", "demo", "--platform", "antigravity", "--antigravity-home", str(home),
    ]


def test_install_bundle_without_arguments_prints_usage_and_data(bundle_runner):
    _, _, run = bundle_runner
    result, calls = run()

    assert result.returncode == 2
    assert "PLATFORMS=" in result.stderr
    assert "demo: 試験用" in result.stderr
    assert calls == []
