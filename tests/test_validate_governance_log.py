"""scripts/validate-governance-log.py の試験。

確かめること:
  - 必須の欄は policy の change_log.required_fields から読む (script に欄の名前を写さない)。
  - 境目 (LEGACY_ROWS = 59) までの行の欠けは WARN だけで exit 0、境目から先の行の欠けは exit 1。--strict-from で動く。
  - 値の null は認め、空の文字列は欠けと数える。category は policy の分類、timestamp は時差つきの ISO 8601。
  - post_review を求める分類 (P2_content) の行で post_review の欄が無ければ WARN だけ。
  - 壊れた行 (JSON でない・object でない・途中の空の行) は exit 2。U+2028 で行を割らない。
  - --base: merge-base からの追記だけなら exit 0、前の行の削除・書き換え・並べ替えは exit 1 で最初の行を出す。
    同じ変更を guard-change-category.py も止める (exit 2)。
  - repo の今の governance-log が既定の設定で通る (既存の 59 行で止まらない)。
  - CI の governance-check.yml がこの script を呼ぶ。
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate-governance-log.py"
GUARD = ROOT / "scripts" / "guard-change-category.py"
POLICY_REL = "plugins/skill-governance-config/config/governance-policy.json"
POLICY = ROOT / POLICY_REL
LOG_REL = ".claude/changelog/governance-log.jsonl"
WORKFLOW = ROOT / ".github" / "workflows" / "governance-check.yml"


def _load():
    spec = importlib.util.spec_from_file_location("validate_governance_log_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


V = _load()
REAL_POLICY = json.loads(POLICY.read_text(encoding="utf-8"))
REQUIRED = REAL_POLICY["change_log"]["required_fields"]


def _full_row(**over) -> dict:
    """policy の必須の欄を全部持つ行。"""
    row = {f: f"value-{f}" for f in REQUIRED}
    row.update(category="P1_structural", timestamp="2026-11-27T00:00:00+00:00")
    row.update(over)
    return row


def _write_log(path: Path, rows: list) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return path


def _run(*args, cwd: Path = ROOT, env: dict | None = None):
    return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], cwd=str(cwd), env=env,
                          capture_output=True, text=True, encoding="utf-8")


# --- policy から読む ----------------------------------------------------------


def test_required_fields_are_not_copied_into_the_script():
    source = SCRIPT.read_text(encoding="utf-8")
    # timestamp と category は形の検査で名指しするので除く。ほかの欄の名前は script に書かない
    for field in set(REQUIRED) - {"timestamp", "category"}:
        assert f'"{field}"' not in source and f"'{field}'" not in source, field
    assert V.required_fields(REAL_POLICY) == REQUIRED


def test_a_field_added_to_the_policy_is_required_without_changing_the_script(tmp_path):
    policy = json.loads(json.dumps(REAL_POLICY))
    policy["change_log"]["required_fields"].append("new_field_for_test")
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(json.dumps(policy), encoding="utf-8")
    log = _write_log(tmp_path / "log.jsonl", [_full_row()])
    r = _run("--log", str(log), "--policy", str(policy_path), "--strict-from", "1")
    assert r.returncode == 1, r.stderr
    assert "new_field_for_test" in r.stderr


@pytest.mark.parametrize("broken", [
    {},
    {"change_log": {"required_fields": []}, "change_categories": {"P1_structural": {}}},
    {"change_log": {"required_fields": ["a"]}, "change_categories": {}},
])
def test_unusable_policy_is_exit_2(tmp_path, broken):
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(json.dumps(broken), encoding="utf-8")
    log = _write_log(tmp_path / "log.jsonl", [_full_row()])
    assert _run("--log", str(log), "--policy", str(policy_path)).returncode == 2


# --- 境目 ---------------------------------------------------------------------


def test_legacy_boundary_is_59_rows_and_default_strict_from_is_60():
    assert V.LEGACY_ROWS == 59
    assert V._parser().parse_args([]).strict_from == 60


def test_missing_fields_before_the_boundary_only_warn(tmp_path):
    rows = [{"timestamp": "2026-01-01T00:00:00Z", "category": "P1_structural"}] * 3
    log = _write_log(tmp_path / "log.jsonl", rows)
    r = _run("--log", str(log), "--policy", str(POLICY), "--strict-from", "4")
    assert r.returncode == 0, r.stderr
    assert r.stderr.count("WARN:") == 3 and "ERROR" not in r.stderr


def test_missing_field_from_the_boundary_is_exit_1(tmp_path):
    dropped = REQUIRED[-1]
    bad = _full_row()
    del bad[dropped]
    log = _write_log(tmp_path / "log.jsonl", [_full_row(), bad])
    r = _run("--log", str(log), "--policy", str(POLICY), "--strict-from", "2", "--json")
    assert r.returncode == 1, r.stderr
    payload = json.loads(r.stdout)
    assert [e["line"] for e in payload["errors"]] == [2]
    assert dropped in payload["errors"][0]["message"]


def test_strict_from_moves_the_boundary(tmp_path):
    bad = _full_row()
    del bad[REQUIRED[-1]]
    log = _write_log(tmp_path / "log.jsonl", [_full_row(), bad])
    assert _run("--log", str(log), "--policy", str(POLICY), "--strict-from", "3").returncode == 0
    assert _run("--log", str(log), "--policy", str(POLICY), "--strict-from", "2").returncode == 1


def test_strict_from_below_1_is_usage_error(tmp_path):
    log = _write_log(tmp_path / "log.jsonl", [_full_row()])
    assert _run("--log", str(log), "--policy", str(POLICY), "--strict-from", "0").returncode == 2


# --- 1 行の形 -----------------------------------------------------------------


def test_null_is_accepted_but_blank_string_is_missing():
    field = REQUIRED[-1]
    assert V.row_problems(_full_row(**{field: None}), REAL_POLICY)[0] == []
    problems, _ = V.row_problems(_full_row(**{field: "  "}), REAL_POLICY)
    assert problems and field in problems[0]


def test_unknown_category_is_a_problem():
    problems, _ = V.row_problems(_full_row(category="P2_naming"), REAL_POLICY)
    assert any("P2_naming" in p for p in problems)


@pytest.mark.parametrize("value", ["2026-13-01T00:00:00Z", "yesterday", "2026-11-27T00:00:00", 20261127])
def test_bad_timestamp_is_a_problem(value):
    problems, _ = V.row_problems(_full_row(timestamp=value), REAL_POLICY)
    assert any("timestamp" in p for p in problems)


def test_z_and_offset_timestamps_are_accepted():
    for value in ("2026-11-27T00:00:00Z", "2026-11-27T00:00:00.123456+09:00"):
        assert V.row_problems(_full_row(timestamp=value), REAL_POLICY)[0] == []


def test_post_review_category_without_post_review_only_warns(tmp_path):
    assert "P2_content" in V.post_review_categories(REAL_POLICY)
    log = _write_log(tmp_path / "log.jsonl", [_full_row(category="P2_content")])
    r = _run("--log", str(log), "--policy", str(POLICY), "--strict-from", "1")
    assert r.returncode == 0, r.stderr
    assert "post_review" in r.stderr and "WARN:" in r.stderr
    with_review = _write_log(tmp_path / "log2.jsonl", [_full_row(category="P2_content", post_review={})])
    r = _run("--log", str(with_review), "--policy", str(POLICY), "--strict-from", "1")
    assert r.returncode == 0 and "post_review" not in r.stderr


# --- 読めない行 ---------------------------------------------------------------


@pytest.mark.parametrize("text", [
    '{"a": 1}\nnot json\n',
    '{"a": 1}\n[1, 2]\n',
    '{"a": 1}\n\n{"a": 2}\n',
])
def test_broken_rows_are_exit_2(tmp_path, text):
    log = tmp_path / "log.jsonl"
    log.write_text(text, encoding="utf-8")
    r = _run("--log", str(log), "--policy", str(POLICY))
    assert r.returncode == 2, (r.stdout, r.stderr)
    assert "2 行目" in r.stderr


def test_line_separator_inside_a_string_does_not_split_rows(tmp_path):
    log = _write_log(tmp_path / "log.jsonl", [_full_row(rationale="前\u2028後")])
    assert V.read_rows(log)[0]["rationale"] == "前\u2028後"
    assert _run("--log", str(log), "--policy", str(POLICY), "--strict-from", "1").returncode == 0


def test_missing_log_is_exit_2(tmp_path):
    assert _run("--log", str(tmp_path / "none.jsonl"), "--policy", str(POLICY)).returncode == 2


# --- 追記だけか (--base) ------------------------------------------------------


def test_first_changed_line():
    base = b'{"a":1}\n{"a":2}\n'
    assert V.first_changed_line(base, base + b'{"a":3}\n') is None
    assert V.first_changed_line(base, b'{"a":1}\n{"a":9}\n') == 2
    assert V.first_changed_line(base, b'{"a":2}\n{"a":1}\n') == 1
    assert V.first_changed_line(base, b'{"a":1}\n') == 2


def _repo(tmp_path: Path, *, log_in_base: bool = True):
    """policy (と governance-log の 2 行) を base に commit した repo。利用者の git 設定は読まない。"""
    empty = tmp_path / "empty.gitconfig"
    empty.write_text("", encoding="utf-8")
    env = dict(os.environ, GIT_CONFIG_GLOBAL=str(empty), GIT_CONFIG_NOSYSTEM="1", PYTHONDONTWRITEBYTECODE="1")
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
                       cwd=repo, env=env, check=True, capture_output=True)

    (repo / POLICY_REL).parent.mkdir(parents=True)
    (repo / POLICY_REL).write_text(POLICY.read_text(encoding="utf-8"), encoding="utf-8")
    old_rows = [_full_row(proposal_id="old-1"), _full_row(proposal_id="old-2")]
    if log_in_base:
        _write_log(repo / LOG_REL, old_rows)
    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    git("tag", "base")

    def commit(text: str):
        (repo / LOG_REL).parent.mkdir(parents=True, exist_ok=True)
        (repo / LOG_REL).write_text(text, encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", "change")

    return repo, env, commit


def test_append_only_passes_with_base(tmp_path):
    repo, env, commit = _repo(tmp_path)
    log = repo / LOG_REL
    commit(log.read_text(encoding="utf-8") + json.dumps(_full_row(proposal_id="new")) + "\n")
    r = _run("--base", "base", "--strict-from", "1", "--json", cwd=repo, env=env)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["append_only"] == {"checked": True, "ok": True, "first_changed_line": None}


EDITS = [
    (lambda lines: lines[1:], 1),  # 前の行を消す
    (lambda lines: [lines[0].replace("old-1", "old-X")] + lines[1:], 1),  # 書き換える
    (lambda lines: lines[::-1], 1),  # 並べ替える
    (lambda lines: lines[:1], 2),  # 末尾の行を消す
]


@pytest.mark.parametrize("edit,line", EDITS)
def test_non_append_change_is_exit_1_with_first_changed_line(tmp_path, edit, line):
    repo, env, commit = _repo(tmp_path)
    lines = (repo / LOG_REL).read_text(encoding="utf-8").splitlines(keepends=True)
    commit("".join(edit(lines)))
    r = _run("--base", "base", "--strict-from", "1", "--json", cwd=repo, env=env)
    assert r.returncode == 1, (r.stdout, r.stderr)
    payload = json.loads(r.stdout)
    assert payload["append_only"]["ok"] is False
    assert payload["append_only"]["first_changed_line"] == line
    assert "追記以外" in r.stderr


@pytest.mark.parametrize("edit,line", EDITS[:3])
def test_guard_change_category_stops_the_same_non_append_change(tmp_path, edit, line):
    """同じ規則を持つ guard-change-category.py とずれていないか (guard は exit 2、こちらは exit 1)。"""
    repo, env, commit = _repo(tmp_path)
    lines = (repo / LOG_REL).read_text(encoding="utf-8").splitlines(keepends=True)
    commit("".join(edit(lines)))
    guard = subprocess.run([sys.executable, "-I", str(GUARD), "--base", "base"], cwd=str(repo), env=env,
                           capture_output=True, text=True, encoding="utf-8")
    ours = _run("--base", "base", "--strict-from", "1", cwd=repo, env=env)
    assert (guard.returncode, ours.returncode) == (2, 1), (guard.stderr, ours.stderr)


def test_base_without_the_log_is_not_checked(tmp_path):
    repo, env, commit = _repo(tmp_path, log_in_base=False)
    commit(json.dumps(_full_row()) + "\n")
    r = _run("--base", "base", "--strict-from", "1", "--json", cwd=repo, env=env)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["append_only"]["checked"] is False


def test_unknown_base_is_a_git_failure_exit_2(tmp_path):
    repo, env, _ = _repo(tmp_path)
    r = _run("--base", "no-such-ref", "--strict-from", "1", cwd=repo, env=env)
    assert r.returncode == 2, (r.stdout, r.stderr)
    assert "git" in r.stderr


def test_unsafe_base_is_usage_error(tmp_path):
    log = _write_log(tmp_path / "log.jsonl", [_full_row()])
    for ref in ("--all", "a..b", "a b", ""):
        assert _run("--log", str(log), "--policy", str(POLICY), "--base", ref).returncode == 2, ref


# --- repo の今の log と CI ----------------------------------------------------


def test_current_repo_log_passes_with_defaults():
    r = _run(cwd=ROOT)
    assert r.returncode == 0, r.stderr[-2000:]


def test_governance_check_workflow_runs_the_validator():
    """PR ならその向き先、push と手元では main と比べる。式 (${{ }}) にすると手元の CI 再現が段を飛ばす。"""
    text = WORKFLOW.read_text(encoding="utf-8")
    assert 'python3 scripts/validate-governance-log.py --base "origin/${GITHUB_BASE_REF:-main}"' in text
