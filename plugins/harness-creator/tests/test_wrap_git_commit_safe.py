"""wrap-git-commit-safe の 2 script（commit 前 scan と PreToolUse preflight）の契約テスト。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SKILL_SCRIPTS = Path(__file__).resolve().parent.parent / "skills/wrap-git-commit-safe/scripts"
SCAN = SKILL_SCRIPTS / "pre-commit-secret-scan.py"
PREFLIGHT = SKILL_SCRIPTS / "preflight-git-commit.py"
PUBLIC_HOOK = SKILL_SCRIPTS.parents[2] / "hooks/wrap-git-commit-safe.py"
# 利用者の global / system の git 設定（hook・署名・template）を fixture repo に持ち込まない。
ISOLATED_ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def test_public_hook_blocks_when_delegate_is_missing(tmp_path: Path) -> None:
    wrapper = tmp_path / "hooks" / PUBLIC_HOOK.name
    wrapper.parent.mkdir()
    wrapper.write_bytes(PUBLIC_HOOK.read_bytes())
    result = subprocess.run(
        [sys.executable, str(wrapper)], input="{}", capture_output=True, text=True,
    )
    assert result.returncode == 2
    assert "delegate target missing" in result.stderr


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=ISOLATED_ENV)


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q")
    (tmp_path / "ok.txt").write_text("hello\n", encoding="utf-8")
    _git(tmp_path, "add", "ok.txt")
    return tmp_path


def _scan(repo: Path, *commit_args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCAN), "--repo-root", str(repo), "--", *commit_args],
        capture_output=True, text=True, env=ISOLATED_ENV,
    )


def test_scan_passes_message_flags_through_double_dash(repo: Path) -> None:
    r = _scan(repo, "-m", "docs: 誤字を直す")
    assert r.returncode == 0, r.stderr


@pytest.mark.parametrize("flag", ["--no-verify", "-n", "-an", "--no-veri", "--no-gpg-sign"])
def test_scan_blocks_hook_bypass(repo: Path, flag: str) -> None:
    r = _scan(repo, flag, "-m", "x")
    assert r.returncode == 2
    assert json.loads(r.stderr)["status"] == "block"


def test_scan_reads_message_value_as_value_not_flag(repo: Path) -> None:
    assert _scan(repo, "-m", "-n は no-verify").returncode == 0
    assert _scan(repo, "--message", "-n").returncode == 0


# scan は index しか読まない。git が commit 直前に作業ツリーの内容を index へ入れる引数は、
# scan していない内容を commit に入れるので止める。
@pytest.mark.parametrize("args", [
    ("-a", "-m", "x"),
    ("--all", "-m", "x"),
    ("-am", "x"),
    ("-i", "-m", "x", "ok.txt"),
    ("-o", "-m", "x", "ok.txt"),
    ("--only", "-m", "x", "ok.txt"),
    ("-p", "-m", "x"),
    ("--interactive", "-m", "x"),
    ("--pathspec-from-file=paths.txt", "-m", "x"),
    ("-m", "x", "ok.txt"),
    ("-m", "x", "--", "ok.txt"),
])
def test_scan_blocks_args_that_commit_unscanned_content(repo: Path, args: tuple) -> None:
    r = _scan(repo, *args)
    assert r.returncode == 2, r.stderr
    assert any("unscanned arg" in f for f in json.loads(r.stderr)["findings"])


def test_scan_records_every_problem_in_one_short_cluster(repo: Path) -> None:
    findings = json.loads(_scan(repo, "-an", "-m", "x").stderr)["findings"]
    assert len(findings) == 2  # -a（未検査の内容）と -n（hook bypass）


@pytest.mark.parametrize("args", [
    ("-uno", "-m", "x"),
    ("-m", "x", "--allow-empty"),
    ("-s", "-m", "x"),
])
def test_scan_does_not_block_attached_values_or_safe_flags(repo: Path, args: tuple) -> None:
    r = _scan(repo, *args)
    assert r.returncode == 0, r.stderr


def test_scan_usage_error_is_not_block(repo: Path) -> None:
    r = subprocess.run(
        [sys.executable, str(SCAN), "--repo-root", str(repo), "-m", "x"],
        capture_output=True, text=True,
    )
    assert r.returncode == 1


def test_scan_git_failure_is_not_pass(tmp_path: Path) -> None:
    assert _scan(tmp_path, "-m", "x").returncode == 1  # git repo ではない


def test_scan_reads_index_blob_not_worktree(repo: Path) -> None:
    secret = "AKIA" + "ABCDEFGHIJKLMNOP"
    (repo / "conf.txt").write_text(f"key={secret}\n", encoding="utf-8")
    _git(repo, "add", "conf.txt")
    (repo / "conf.txt").write_text("key=removed\n", encoding="utf-8")  # 作業ツリーだけ直した
    assert _scan(repo, "-m", "x").returncode == 2


def test_scan_ignores_staged_deletion_of_secret_name(repo: Path) -> None:
    (repo / ".env").write_text("A=1\n", encoding="utf-8")
    _git(repo, "add", "-f", ".env")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "seed")
    _git(repo, "rm", "-q", "--cached", ".env")
    assert _scan(repo, "-m", "x").returncode == 0


def _preflight(command: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(PREFLIGHT)],
        input=json.dumps({"tool_input": {"command": command}}),
        capture_output=True, text=True,
    )


@pytest.mark.parametrize("command", [
    "git push --force origin main",
    "git push -f origin master",
    "git push origin main --force-with-lease",
    "git push origin +main",
    "git -C repo push -f origin HEAD:main",
    "git status && git push --force origin refs/heads/main",
])
def test_preflight_denies_force_push_to_main_or_master(command: str) -> None:
    assert _preflight(command).returncode == 2


@pytest.mark.parametrize("command", [
    "git push --force origin feature/x",
    "git push -f",
    "git push origin main",
])
def test_preflight_does_not_deny_other_pushes(command: str) -> None:
    assert _preflight(command).returncode == 0


@pytest.mark.parametrize("command", [
    "git push -f",
    "git push --force",
    "git push -f origin",
    "git push --force origin HEAD",
    "git push -u origin @ --force-with-lease",
    "git push -f -o ci.skip origin",
    "git push --all --force origin",
    "git push --mirror origin",
])
def test_preflight_asks_when_force_push_target_is_unknown(command: str) -> None:
    # 押し先を書かない force push は main/master かを決められず、取り消せないので利用者に確かめる
    r = _preflight(command)
    assert r.returncode == 0
    specific = json.loads(r.stdout)["hookSpecificOutput"]
    assert specific["hookEventName"] == "PreToolUse"
    assert specific["permissionDecision"] == "ask"
    assert specific["permissionDecisionReason"]


@pytest.mark.parametrize("command", [
    "git push --force-with-lease origin feature/x",
    "git push origin +feature/x",
    "git push origin '+HEAD:feature/x'",
    "git push origin feature/x",
    "git push origin HEAD",
    "git add .",
    "git commit --amend --no-verify -m x",
])
def test_preflight_passes_other_git_commands_silently(command: str) -> None:
    # 手元で取り消せる操作と、押し先を書いた force push には何も出さない（HC-10）
    r = _preflight(command)
    assert r.returncode == 0 and r.stdout == ""


@pytest.mark.parametrize("command", [
    "git -C sub add .env",
    'git -C "my repo" add .env',
    "git --git-dir=.git add .env",
    "git --no-pager commit -m update .env",
    "git stage .env",
])
def test_preflight_denies_direct_secret_staging(command: str) -> None:
    assert _preflight(command).returncode == 2


def test_preflight_denies_secret_name_passed_to_commit() -> None:
    # add と同じく、commit に機密の名前を pathspec で渡す形も止める
    assert _preflight("git commit -m x credentials.json").returncode == 2


def test_preflight_does_not_join_separate_lines() -> None:
    # heredoc の本文など、別の行にある git 呼び出しと .env を 1 つのコマンドと読まない。
    command = "python3 - <<'EOF'\nprint('git commit を走らせる')\nprint('.env は読まない')\nEOF"
    assert _preflight(command).returncode == 0


def test_preflight_joins_backslash_continuation() -> None:
    # 行末の `\` で続けた 1 つの git 呼び出しは、続きの行まで含めて読む。
    assert _preflight("git commit -m x \\\n  .env").returncode == 2
