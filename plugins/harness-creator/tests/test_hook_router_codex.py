"""hook-router の Codex 向け振る舞いを確かめる。

- Codex で plugin として有効な plugin の entry を router が配らないこと
- 子の stdout を 1 個の JSON にまとめること (強い判断が勝つ・Codex が拒む field を落とす)
- Skill tool 以外の tool_input.command を skill 名と読まないこと
- `--host auto` の推測の順序
- SessionEnd / Interrupt の締切を子で分け合うこと

利用者の Codex 設定を読まないよう、どの試験も CODEX_HOME と system config を
一時 dir に向ける (autouse fixture)。
"""
from __future__ import annotations

import importlib.util
import io
import json
import shlex
import sys
import time
from pathlib import Path

import pytest

ROUTER_PATH = Path(__file__).resolve().parent.parent / "scripts" / "hook-router.py"


def _load_router():
    spec = importlib.util.spec_from_file_location("hook_router_codex_under_test", ROUTER_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ROUTER = _load_router()


@pytest.fixture(autouse=True)
def hermetic_codex(tmp_path, monkeypatch):
    """利用者の ~/.codex と /etc/codex を読ませない。"""
    home = tmp_path / "codex-home"
    home.mkdir()
    monkeypatch.setenv("CODEX_HOME", str(home))
    monkeypatch.setattr(ROUTER, "SYSTEM_CONFIG", tmp_path / "etc" / "codex" / "config.toml")
    return home


# --- 組み立て用の小道具 ----------------------------------------------------------

def make_repo(root: Path, marketplace: str = "local-mk") -> Path:
    (root / ".git").mkdir(parents=True)
    (root / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    manifest = root / ".agents" / "plugins" / "marketplace.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"name": marketplace, "plugins": []}), encoding="utf-8")
    return root


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def enable(plugin: str, marketplace: str = "local-mk", value: bool = True) -> str:
    return f'[plugins."{plugin}@{marketplace}"]\nenabled = {"true" if value else "false"}\n'


def install(codex_home: Path, plugin: str, marketplace: str = "local-mk") -> None:
    (codex_home / "plugins" / "cache" / marketplace / plugin / "1.0.0").mkdir(parents=True)


def entry(entry_id: str, command: str = "true", **overrides) -> dict:
    base = {
        "id": entry_id,
        "plugin": "plug-a",
        "event": "PreToolUse",
        "tool_scoped": False,
        "matcher": {"claude": ".*", "codex": ".*"},
        "scope": {},
        "command": command,
        "timeout": None,
        "async": False,
        "products": ["claude", "codex"],
    }
    base.update(overrides)
    return base


def emit(text: str, code: int = 0, err: str = "") -> str:
    """text を stdout へ、err を stderr へ出して code で終わる shell command。"""
    parts = []
    if text:
        parts.append(f"printf '%s\\n' {shlex.quote(text)}")
    if err:
        parts.append(f"printf '%s\\n' {shlex.quote(err)} >&2")
    parts.append(f"exit {code}")
    return "; ".join(parts)


def run_main(monkeypatch, capsys, tmp_path, entries, *, event="PreToolUse", host="claude",
             payload=None, extra=()):
    registry = write(tmp_path / "registry.json", json.dumps({"entries": entries}))
    payload = {"tool_name": "Bash", **(payload or {})}
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    code = ROUTER.main(["--event", event, "--host", host, "--registry", str(registry), *extra])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


# --- Codex で plugin として有効な plugin を router が配らない ------------------------

def _enabled(tmp_path, cwd, codex_home):
    config, _ = ROUTER.load_codex_config(cwd, codex_home, ROUTER.SYSTEM_CONFIG)
    keys, problem = ROUTER.enabled_plugin_keys(config)
    assert problem is None
    return keys


def test_later_config_layers_win(tmp_path, hermetic_codex):
    repo = make_repo(tmp_path / "repo")
    write(ROUTER.SYSTEM_CONFIG, enable("plug-a") + enable("plug-b"))
    assert _enabled(tmp_path, repo, hermetic_codex) == {"plug-a@local-mk", "plug-b@local-mk"}

    write(hermetic_codex / "config.toml", enable("plug-a", value=False))
    assert _enabled(tmp_path, repo, hermetic_codex) == {"plug-b@local-mk"}

    write(repo / ".codex" / "config.toml", enable("plug-a") + enable("plug-b", value=False))
    assert _enabled(tmp_path, repo, hermetic_codex) == {"plug-a@local-mk"}


def test_project_layers_run_from_root_down_to_cwd(tmp_path, hermetic_codex):
    repo = make_repo(tmp_path / "repo")
    sub = repo / "pkg" / "deep"
    sub.mkdir(parents=True)
    write(repo / ".codex" / "config.toml", enable("plug-a", value=False))
    write(repo / "pkg" / ".codex" / "config.toml", enable("plug-a"))
    assert _enabled(tmp_path, sub, hermetic_codex) == {"plug-a@local-mk"}
    # cwd が root なら下の層は読まない。
    assert _enabled(tmp_path, repo, hermetic_codex) == set()


def test_project_layers_stop_at_project_root(tmp_path, hermetic_codex):
    """project root より上の .codex は project 層として読まない。"""
    outer = tmp_path / "outer"
    write(outer / ".codex" / "config.toml", enable("plug-a"))
    repo = make_repo(outer / "repo")
    assert _enabled(tmp_path, repo, hermetic_codex) == set()


def test_git_dir_without_head_is_not_a_root_marker(tmp_path, hermetic_codex):
    outer = make_repo(tmp_path / "outer")
    write(outer / ".codex" / "config.toml", enable("plug-a"))
    inner = outer / "inner"
    (inner / ".git").mkdir(parents=True)  # HEAD が無いので marker ではない
    assert _enabled(tmp_path, inner, hermetic_codex) == {"plug-a@local-mk"}


def test_git_file_marks_a_linked_worktree_root(tmp_path, hermetic_codex):
    outer = tmp_path / "outer"
    write(outer / ".codex" / "config.toml", enable("plug-a"))
    worktree = outer / "wt"
    write(worktree / ".git", "gitdir: /elsewhere\n")
    assert _enabled(tmp_path, worktree, hermetic_codex) == set()


def test_dot_codex_that_is_codex_home_is_read_once(tmp_path, monkeypatch):
    repo = make_repo(tmp_path / "repo")
    home = repo / ".codex"
    write(home / "config.toml", enable("plug-a"))
    _, used = ROUTER.load_codex_config(repo, home, ROUTER.SYSTEM_CONFIG)
    assert used == [home / "config.toml"]


def test_plugins_default_applies_only_without_explicit_enabled():
    config = {"plugins": {"_default": {"enabled": False},
                          "quiet@m": {},
                          "loud@m": {"enabled": True}}}
    assert ROUTER.enabled_plugin_keys(config) == ({"loud@m"}, None)
    config["plugins"]["_default"]["enabled"] = True
    assert ROUTER.enabled_plugin_keys(config) == ({"quiet@m", "loud@m"}, None)


def test_plugin_absent_from_config_is_not_enabled():
    assert ROUTER.enabled_plugin_keys({}) == (set(), None)
    assert ROUTER.enabled_plugin_keys({"plugins": {"_default": {"enabled": True}}}) == (set(), None)


@pytest.mark.parametrize("plugins", [
    {"p@m": {"enabled": "yes"}},
    {"p@m": True},
    {"_default": {}},
    {"p@m": {"enabled": True, "release_id": 3}},
])
def test_invalid_plugins_table_enables_nothing(plugins):
    keys, problem = ROUTER.enabled_plugin_keys({"plugins": plugins})
    assert keys == set() and problem


def _skips(tmp_path, codex_home, entries, repo=None, cwd=None):
    repo = repo or make_repo(tmp_path / "repo")
    return ROUTER.codex_plugin_skips(entries, {"cwd": str(cwd or repo)},
                                     codex_home=codex_home, repo_root=repo)


def test_enabled_and_installed_plugin_entries_are_skipped(tmp_path, hermetic_codex):
    write(hermetic_codex / "config.toml", enable("plug-a"))
    install(hermetic_codex, "plug-a")
    kept, skipped, notes = _skips(tmp_path, hermetic_codex,
                                  [entry("a1"), entry("b1", plugin="plug-b")])
    assert [e["id"] for e in kept] == ["b1"]
    assert [entry_id for entry_id, _ in skipped] == ["a1"]
    assert "plug-a@local-mk" in skipped[0][1] and notes == []


def test_marketplace_must_match_exactly(tmp_path, hermetic_codex):
    """別の marketplace の同名 plugin では外さない (外しすぎると guard が消える)。"""
    write(hermetic_codex / "config.toml", enable("plug-a", marketplace="other-mk"))
    install(hermetic_codex, "plug-a", marketplace="other-mk")
    kept, skipped, _ = _skips(tmp_path, hermetic_codex, [entry("a1")])
    assert [e["id"] for e in kept] == ["a1"] and skipped == []


def test_enabled_but_not_installed_plugin_is_still_dispatched(tmp_path, hermetic_codex):
    write(hermetic_codex / "config.toml", enable("plug-a"))
    kept, skipped, notes = _skips(tmp_path, hermetic_codex, [entry("a1")])
    assert [e["id"] for e in kept] == ["a1"] and skipped == []
    assert len(notes) == 1 and "plug-a@local-mk" in notes[0]


def test_broken_config_skips_nothing_and_says_why(tmp_path, hermetic_codex):
    write(hermetic_codex / "config.toml", enable("plug-a") + "[broken\n")
    install(hermetic_codex, "plug-a")
    kept, skipped, notes = _skips(tmp_path, hermetic_codex, [entry("a1")])
    assert [e["id"] for e in kept] == ["a1"] and skipped == []
    assert len(notes) == 1 and "config" in notes[0]


def test_invalid_root_markers_skip_nothing(tmp_path, hermetic_codex):
    # top-level key は表見出しより前に書く (後ろだと plugin 表の中のキーになる)。
    write(hermetic_codex / "config.toml", 'project_root_markers = ".git"\n' + enable("plug-a"))
    install(hermetic_codex, "plug-a")
    kept, skipped, notes = _skips(tmp_path, hermetic_codex, [entry("a1")])
    assert [e["id"] for e in kept] == ["a1"] and skipped == [] and notes


def test_invalid_plugins_table_skips_nothing(tmp_path, hermetic_codex):
    write(hermetic_codex / "config.toml",
          enable("plug-a") + '[plugins."plug-b@local-mk"]\nenabled = "yes"\n')
    install(hermetic_codex, "plug-a")
    kept, skipped, notes = _skips(tmp_path, hermetic_codex, [entry("a1")])
    assert [e["id"] for e in kept] == ["a1"] and skipped == [] and notes


def test_cross_event_companion_is_never_skipped(tmp_path, hermetic_codex):
    """別 event へ写した entry は plugin の hooks.json に無いので router が配り続ける。"""
    write(hermetic_codex / "config.toml", enable("plug-a"))
    install(hermetic_codex, "plug-a")
    companion = entry("plug-a:PreToolUse:1:0:codex-skill-invocation", event="UserPromptSubmit",
                      derived_from="plug-a:PreToolUse:1:0")
    timeout_copy = entry("plug-a:SessionEnd:0:0:codex-timeout", event="SessionEnd",
                         derived_from="plug-a:SessionEnd:0:0")
    kept, skipped, _ = _skips(tmp_path, hermetic_codex, [companion, timeout_copy])
    assert [e["id"] for e in kept] == [companion["id"]]
    assert [entry_id for entry_id, _ in skipped] == [timeout_copy["id"]]


def test_marketplace_name_follows_codex_manifest_order(tmp_path):
    repo = tmp_path / "repo"
    write(repo / ".claude-plugin" / "marketplace.json", json.dumps({"name": "claude-side"}))
    assert ROUTER.repo_marketplace_name(repo) == "claude-side"
    write(repo / ".agents" / "plugins" / "marketplace.json", json.dumps({"name": "codex-side"}))
    assert ROUTER.repo_marketplace_name(repo) == "codex-side"
    # 最初に見つかった manifest が壊れていれば、次へは進まない。
    write(repo / ".agents" / "plugins" / "marketplace.json", "{")
    assert ROUTER.repo_marketplace_name(repo) is None


def test_this_repo_marketplace_name_is_readable():
    assert ROUTER.repo_marketplace_name(ROUTER.REPO_ROOT)


def test_dry_run_reports_skipped_entries(tmp_path, monkeypatch, capsys, hermetic_codex):
    repo = make_repo(tmp_path / "repo")
    monkeypatch.setattr(ROUTER, "REPO_ROOT", repo)
    write(hermetic_codex / "config.toml", enable("plug-a"))
    install(hermetic_codex, "plug-a")
    code, out, err = run_main(monkeypatch, capsys, tmp_path,
                              [entry("a1"), entry("b1", plugin="plug-b")],
                              host="codex", payload={"cwd": str(repo)}, extra=["--dry-run"])
    assert code == 0
    assert json.loads(out) == {"host": "codex", "event": "PreToolUse",
                               "selected": ["b1"], "skipped": ["a1"]}
    assert "skip a1" in err and "plug-a@local-mk" in err


def test_skipped_entry_does_not_run(tmp_path, monkeypatch, capsys, hermetic_codex):
    repo = make_repo(tmp_path / "repo")
    monkeypatch.setattr(ROUTER, "REPO_ROOT", repo)
    write(hermetic_codex / "config.toml", enable("plug-a"))
    install(hermetic_codex, "plug-a")
    deny = json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                              "permissionDecision": "deny",
                                              "permissionDecisionReason": "no"}})
    code, out, err = run_main(monkeypatch, capsys, tmp_path, [entry("a1", emit(deny))],
                              host="codex", payload={"cwd": str(repo)})
    assert code == 0 and out == "" and "skip" not in err


def test_claude_host_never_consults_codex_config(tmp_path, monkeypatch, capsys, hermetic_codex):
    write(hermetic_codex / "config.toml", "[broken\n")
    code, out, err = run_main(monkeypatch, capsys, tmp_path,
                              [entry("a1", emit(json.dumps({"systemMessage": "ran"})))])
    assert code == 0 and json.loads(out) == {"systemMessage": "ran"}
    assert "config" not in err


# --- Skill tool 以外の tool_input.command を skill 名と読まない ------------------------

@pytest.mark.parametrize("payload, expected", [
    ({"tool_name": "Bash", "tool_input": {"command": "run-build-skill"}}, None),
    ({"tool_name": "apply_patch", "tool_input": {"command": "*** Begin Patch"}}, None),
    ({"tool_name": "mcp__fs__write", "tool_input": {"name": "run-build-skill"}}, None),
    ({"tool_name": "Skill", "tool_input": {"command": "run-build-skill"}}, "run-build-skill"),
    ({"tool_name": "Skill", "tool_input": {"skill": "run-other"}}, "run-other"),
    ({"prompt": "$run-build-skill 引数"}, "run-build-skill"),
])
def test_skill_name_comes_only_from_skill_tool_or_prompt(payload, expected):
    assert ROUTER.resolve_skill(payload) == expected


def test_shell_command_does_not_satisfy_skill_scope():
    registry = {"entries": [entry("a", scope={"skills": ["run-*"]}, tool_scoped=True,
                                  matcher={"claude": "Bash", "codex": "Bash"})]}
    payload = {"tool_name": "Bash", "tool_input": {"command": "run-build-skill"}}
    assert ROUTER.select(registry, "PreToolUse", "codex", payload) == []


# --- 子の stdout を 1 個にまとめる -------------------------------------------------

def _pre(decision, reason=None, **extra):
    specific = {"hookEventName": "PreToolUse", "permissionDecision": decision, **extra}
    if reason:
        specific["permissionDecisionReason"] = reason
    return {"hookSpecificOutput": specific}


def test_deny_beats_ask_beats_allow():
    merged = ROUTER.merge_outputs("PreToolUse", [
        ("a", _pre("allow", "fine")), ("b", _pre("deny", "secret")),
        ("c", _pre("ask", "check")), ("d", _pre("deny", "path")),
    ])
    specific = merged["hookSpecificOutput"]
    assert specific["permissionDecision"] == "deny"
    assert specific["permissionDecisionReason"] == "secret\npath"
    asked = ROUTER.merge_outputs("PreToolUse", [("a", _pre("allow")), ("c", _pre("ask", "check"))])
    assert asked["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_legacy_block_counts_as_deny_on_pre_tool_use():
    merged = ROUTER.merge_outputs("PreToolUse", [
        ("a", _pre("allow", updatedInput={"command": "ls"})),
        ("b", {"decision": "block", "reason": "blocked"}),
    ])
    assert "decision" not in merged and "reason" not in merged
    specific = merged["hookSpecificOutput"]
    assert specific["permissionDecision"] == "deny"
    assert specific["permissionDecisionReason"] == "blocked"
    assert "updatedInput" not in specific


def test_deny_without_reason_names_the_handler():
    merged = ROUTER.merge_outputs("PreToolUse", [("guard-x", _pre("deny"))])
    assert "guard-x" in merged["hookSpecificOutput"]["permissionDecisionReason"]


def test_contexts_and_messages_are_joined_in_child_order():
    merged = ROUTER.merge_outputs("SessionStart", [
        ("a", {"systemMessage": "one", "hookSpecificOutput": {"hookEventName": "SessionStart",
                                                              "additionalContext": "ctx-a"}}),
        ("b", "plain-b\n"),
        ("c", {"systemMessage": "two", "hookSpecificOutput": {"additionalContext": "ctx-c"}}),
    ])
    assert merged["systemMessage"] == "one\ntwo"
    assert merged["hookSpecificOutput"] == {"hookEventName": "SessionStart",
                                            "additionalContext": "ctx-a\nplain-b\nctx-c"}


def test_all_plain_output_is_kept_verbatim():
    assert ROUTER.merge_outputs("UserPromptSubmit", [("a", "one\n"), ("b", "two\n")]) == "one\ntwo\n"


def test_stop_and_block_win_with_joined_reasons():
    merged = ROUTER.merge_outputs("PostToolUse", [
        ("a", {"continue": True, "decision": "block", "reason": "r1"}),
        ("b", {"continue": False, "stopReason": "halt"}),
        ("c", {"decision": "block", "reason": "r2"}),
    ])
    assert merged["continue"] is False and merged["stopReason"] == "halt"
    assert merged["decision"] == "block" and merged["reason"] == "r1\nr2"


def test_permission_request_deny_wins():
    def request(behavior, message=None):
        decision = {"behavior": behavior}
        if message:
            decision["message"] = message
        return {"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": decision}}

    merged = ROUTER.merge_outputs("PermissionRequest", [
        ("a", request("allow")), ("b", request("deny", "m1")), ("c", request("deny", "m2")),
    ])
    assert merged["hookSpecificOutput"]["decision"] == {"behavior": "deny", "message": "m1\nm2"}


def test_codex_sanitize_drops_fields_codex_rejects():
    clean, dropped = ROUTER.codex_sanitize("PreToolUse", {
        "continue": False, "systemMessage": "note", "extra": 1,
        "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                               "permissionDecisionReason": "why", "additionalContext": "ctx"},
    })
    assert clean == {"systemMessage": "note",
                     "hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "ctx"}}
    assert "continue" in dropped and "extra" in dropped


def test_codex_sanitize_keeps_allow_only_with_updated_input():
    plain_allow, _ = ROUTER.codex_sanitize("PreToolUse", _pre("allow", "ok"))
    assert plain_allow == {}
    rewrite = _pre("allow", "ok", updatedInput={"command": "ls"})
    kept, dropped = ROUTER.codex_sanitize("PreToolUse", rewrite)
    assert kept == rewrite and dropped == []
    deny, _ = ROUTER.codex_sanitize("PreToolUse", _pre("deny", "no"))
    assert deny == _pre("deny", "no")


@pytest.mark.parametrize("event, output, expected", [
    ("Interrupt", {"systemMessage": "saved", "continue": False, "decision": "block"},
     {"systemMessage": "saved"}),
    ("SessionEnd", {"systemMessage": "bye"}, {}),
    ("PostToolUse", {"suppressOutput": True, "decision": "block", "reason": "r",
                     "hookSpecificOutput": {"hookEventName": "PostToolUse",
                                            "updatedMCPToolOutput": {}}},
     {"decision": "block", "reason": "r"}),
    ("PermissionRequest", {"hookSpecificOutput": {"hookEventName": "PermissionRequest",
                                                  "decision": {"behavior": "deny", "message": "m",
                                                               "interrupt": True}}},
     {"hookSpecificOutput": {"hookEventName": "PermissionRequest",
                             "decision": {"behavior": "deny", "message": "m"}}}),
    ("UserPromptSubmit", {"decision": "approve", "reason": "x"}, {}),
])
def test_codex_sanitize_per_event(event, output, expected):
    assert ROUTER.codex_sanitize(event, output)[0] == expected


def test_router_emits_one_json_object(tmp_path, monkeypatch, capsys):
    code, out, _ = run_main(monkeypatch, capsys, tmp_path, [
        entry("a", emit(json.dumps(_pre("allow", "fine")))),
        entry("b", emit(json.dumps(_pre("deny", "secret")))),
    ])
    assert code == 0
    assert json.loads(out)["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_plain_stdout_goes_to_stderr_where_it_is_not_context(tmp_path, monkeypatch, capsys):
    code, out, err = run_main(monkeypatch, capsys, tmp_path, [entry("a", emit("hello"))])
    assert code == 0 and out == "" and "hello" in err


def test_plain_stdout_stays_on_context_events(tmp_path, monkeypatch, capsys):
    code, out, _ = run_main(monkeypatch, capsys, tmp_path,
                            [entry("a", emit("hello"), event="UserPromptSubmit")],
                            event="UserPromptSubmit")
    assert code == 0 and out == "hello\n"


def test_broken_json_goes_to_stderr(tmp_path, monkeypatch, capsys):
    code, out, err = run_main(monkeypatch, capsys, tmp_path, [entry("a", emit('{"oops"'))])
    assert code == 0 and out == "" and '{"oops"' in err


def test_failed_sibling_does_not_hide_a_deny(tmp_path, monkeypatch, capsys):
    code, out, err = run_main(monkeypatch, capsys, tmp_path, [
        entry("broken", emit("", code=1, err="crash")),
        entry("guard", emit(json.dumps(_pre("deny", "secret")))),
    ])
    assert code == 0
    merged = json.loads(out)
    assert merged["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "broken" in merged["systemMessage"] and "crash" in err


def test_failure_without_output_still_exits_one(tmp_path, monkeypatch, capsys):
    code, out, _ = run_main(monkeypatch, capsys, tmp_path, [entry("broken", emit("", code=1))])
    assert code == 1 and out == ""


def test_stdout_of_failed_handler_is_ignored(tmp_path, monkeypatch, capsys):
    code, out, _ = run_main(monkeypatch, capsys, tmp_path,
                            [entry("broken", emit(json.dumps(_pre("deny", "x")), code=1))])
    assert code == 1 and out == ""


def test_block_keeps_exit_two_and_always_has_a_reason(tmp_path, monkeypatch, capsys):
    code, out, err = run_main(monkeypatch, capsys, tmp_path, [
        entry("quiet-guard", emit("", code=2)),
        entry("other", emit(json.dumps({"systemMessage": "x"}))),
    ])
    assert code == ROUTER.BLOCK and out == ""
    assert "quiet-guard" in err


def test_codex_output_is_sanitized_end_to_end(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path / "repo")
    code, out, err = run_main(monkeypatch, capsys, tmp_path, [
        entry("a", emit(json.dumps({"continue": False, **_pre("ask", "check")}))),
    ], host="codex", payload={"cwd": str(repo)})
    assert code == 0 and out == ""
    assert "continue" in err and "permissionDecision=ask" in err


# --- --host auto の推測 ------------------------------------------------------------

HOST_VARS = ("CLAUDE_PROJECT_DIR", "PLUGIN_ROOT", "CLAUDE_PLUGIN_ROOT", "CODEX_HOME")


@pytest.mark.parametrize("present, expected", [
    ((), "claude"),
    (("CLAUDE_PROJECT_DIR", "PLUGIN_ROOT", "CODEX_HOME"), "claude"),
    (("PLUGIN_ROOT", "CLAUDE_PLUGIN_ROOT"), "codex"),  # Codex の plugin hook は両方受け取る
    (("CLAUDE_PLUGIN_ROOT",), "claude"),
    (("CODEX_HOME",), "codex"),
])
def test_detect_host_order(monkeypatch, present, expected):
    for name in HOST_VARS:
        monkeypatch.delenv(name, raising=False)
    for name in present:
        monkeypatch.setenv(name, "/x")
    assert ROUTER.detect_host() == expected


# --- SessionEnd / Interrupt の締切 ----------------------------------------------------

def test_codex_short_events_have_a_deadline_under_three_seconds():
    budgets = ROUTER.DEADLINE_BUDGET_SECONDS
    assert set(budgets) == {("codex", "SessionEnd"), ("codex", "Interrupt")}
    assert all(0 < seconds < 3 for seconds in budgets.values())


def test_deadline_is_shared_and_late_children_are_skipped(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path / "repo")
    monkeypatch.setitem(ROUTER.DEADLINE_BUDGET_SECONDS, ("codex", "SessionEnd"), 0.6)
    started = time.monotonic()
    code, _, err = run_main(monkeypatch, capsys, tmp_path, [
        entry("slow", "sleep 5", event="SessionEnd", timeout=30),
        entry("late", emit("never"), event="SessionEnd"),
    ], event="SessionEnd", host="codex", payload={"cwd": str(repo)})
    elapsed = time.monotonic() - started
    assert code == 1
    assert "timeout slow" in err and "deadline skip late" in err
    assert elapsed < 2.5


def test_claude_session_end_has_no_shared_deadline(tmp_path, monkeypatch, capsys):
    code, _, err = run_main(monkeypatch, capsys, tmp_path, [
        entry("a", emit("", code=0), event="SessionEnd"),
        entry("b", emit("", code=0), event="SessionEnd"),
    ], event="SessionEnd")
    assert code == 0 and "deadline" not in err


def test_interrupt_entries_dispatch_on_codex(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path / "repo")
    interrupt = {"event": "Interrupt", "products": ["codex"]}
    code, out, err = run_main(monkeypatch, capsys, tmp_path, [
        entry("saver", emit(json.dumps({"systemMessage": "saved", "decision": "block"})), **interrupt),
        entry("chatty", emit("plain words"), **interrupt),
    ], event="Interrupt", host="codex", payload={"cwd": str(repo), "turn_id": "t1"})
    assert code == 0
    assert json.loads(out) == {"systemMessage": "saved"}
    assert "plain words" in err
