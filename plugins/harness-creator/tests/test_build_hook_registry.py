"""scripts/build-hook-registry.py の試験。

Codex への写し方の規則 (matcher の訳・Codex に無い event と field の除外・timeout の上限) は validate-mcp-route.py の
codex_hook_of にあり、この script は registry の形 (entry の id・products・:codex-timeout・:codex-skill-invocation) を
足すだけ。ここでは次を確かめる。
  1. services/plugin-mcp/scripts/mcp-route-cases.json の codexHooks の表 (TS の codexHookSettings も同じ表を回す) を
     tmp の hooks.json にして流し、Codex の router が実行する handler と codex_unreachable が表と同じになる
  2. repo の hooks.json のどの handler も、Codex に届くか codex_unreachable に出るか (黙って落ちない)
  3. registry に足す形と、読めない入力で止まること
  4. native-surfaces.toml の codex_matcher が registry と hooks/codex-hooks.json の両方に同じ規則で効くこと、
     .codex/hooks.json の router の command と timeout
services/plugin-mcp が無い repo では表の試験を skip する。
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

sys.dont_write_bytecode = True

PLUGIN = Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]
SCRIPT = PLUGIN / "scripts" / "build-hook-registry.py"
TABLE = REPO / "services" / "plugin-mcp" / "scripts" / "mcp-route-cases.json"

_spec = importlib.util.spec_from_file_location("build_hook_registry", SCRIPT)
assert _spec and _spec.loader
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)

needs_service = pytest.mark.skipif(not TABLE.is_file(), reason="services/plugin-mcp が無い repo")
COMPANION = ":codex-skill-invocation"


def _rows() -> list[dict]:
    return json.loads(TABLE.read_text(encoding="utf-8"))["codexHooks"] if TABLE.is_file() else []


def _repo(tmp: Path, hooks: list[dict]) -> tuple[Path, list[str]]:
    """目録の形の hook を 1 つずつ別の group にして plugins/demo/hooks/hooks.json に書く。(repo, hook ごとの entry id)。"""
    events: dict[str, list[dict]] = {}
    ids: list[str] = []
    for hook in hooks:
        handler = {"type": "command", **{k: v for k, v in hook.items() if k not in ("event", "matcher")}}
        group = ({"matcher": hook["matcher"]} if hook["matcher"] else {}) | {"hooks": [handler]}
        groups = events.setdefault(hook["event"], [])
        ids.append(f"demo:{hook['event']}:{len(groups)}:0")
        groups.append(group)
    path = tmp / "plugins" / "demo" / "hooks" / "hooks.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"hooks": events}, ensure_ascii=False), encoding="utf-8")
    router = tmp / mod.ROUTER_REL
    router.parent.mkdir(parents=True, exist_ok=True)
    router.write_text("", encoding="utf-8")
    return tmp, ids


def _codex_view(entries: list[dict]) -> dict[str, list[tuple]]:
    """Codex の router が実行する handler を、event ごとに (matcher, command, timeout, async) で並べる (companion は除く)。"""
    view: dict[str, list[tuple]] = {}
    for e in entries:
        if "codex" in e["products"] and not e["id"].endswith(COMPANION):
            view.setdefault(e["event"], []).append((e["matcher"]["codex"], e["command"], e["timeout"], e["async"]))
    return view


def _table_view(settings: dict) -> dict[str, list[tuple]]:
    """表の settings を _codex_view と同じ形にする。router はどれにも当たる matcher を .* で持つ。
    statusMessage は router が 1 つの command なので registry に持たない。"""
    return {
        event: [
            (mod._router_matcher(g.get("matcher", "")), h["command"], h.get("timeout"), h.get("async", False))
            for g in groups
            for h in g["hooks"]
        ]
        for event, groups in settings.items()
    }


def _companion_expected(item: dict) -> bool:
    """registry は、PreToolUse の skill 起動 guard (Skill・Task だけが Codex に無い) を UserPromptSubmit の entry にする。

    matcher のほかの選択肢 (Agent など) が Codex に届いていても、Skill が届かなければ companion を作る。"""
    return (item["event"] == "PreToolUse" and item["reason"] == "tool"
            and set(item["tools"]) <= mod.SKILL_INVOCATION_TOOLS
            and (not item["projected"] or "Skill" in item["tools"]))


# --- 1. 共有の表 ------------------------------------------------------------------

@needs_service
def test_table_is_present() -> None:
    assert len(_rows()) >= 10


@needs_service
@pytest.mark.parametrize("row", _rows(), ids=lambda r: r["label"])
def test_table_codex_hooks(tmp_path: Path, row: dict) -> None:
    repo, ids = _repo(tmp_path, row["hooks"])
    entries, unreachable = mod.collect_entries(repo)
    assert _codex_view(entries) == _table_view(row["settings"])

    id_of = {(h["event"], h["matcher"], h["command"]): i for h, i in zip(row["hooks"], ids)}
    assert len(id_of) == len(ids), "表の行の hook は (event, matcher, command) で 1 つに決まること"
    expected: list[dict] = []
    companions: set[str] = set()
    for item in row["unreachable"]:
        hook_id = id_of[(item["event"], item["matcher"], item["command"])]
        if _companion_expected(item):
            companions.add(hook_id)
            continue
        expected.append({
            "id": hook_id,
            "reason": mod.UNREACHABLE_REASONS[item["reason"]],
            "tools": item.get("tools", []),
            **({"fields": item["fields"]} if "fields" in item else {}),
            "projected": item["projected"],
        })
    assert sorted(unreachable, key=lambda u: u["id"]) == sorted(expected, key=lambda u: u["id"])
    assert {e["derived_from"] for e in entries if e["id"].endswith(COMPANION)} == companions


# --- 2. repo の hooks.json -------------------------------------------------------

def test_every_repo_handler_reaches_codex_or_is_reported() -> None:
    entries, unreachable = mod.collect_entries(REPO)
    reported = {u["id"]: u for u in unreachable}
    assert len(reported) == len(unreachable)
    for e in entries:
        if "derived_from" in e:
            continue
        reached = "codex" in e["products"] or any(d.get("derived_from") == e["id"] for d in entries)
        item = reported.get(e["id"])
        assert reached or item is not None, f"{e['id']} は Codex に届かず、codex_unreachable にも出ていない"
        if item is not None:
            assert item["projected"] is reached, e["id"]


def test_registry_matcher_is_empty_only_where_the_host_does_not_run_it() -> None:
    entries, _ = mod.collect_entries(REPO)
    for e in entries:
        for host in ("claude", "codex"):
            assert bool(e["matcher"][host]) is (host in e["products"]), (e["id"], host)


# --- 3. registry の形と止まり方 ----------------------------------------------------

def test_codex_timeout_entry_keeps_the_claude_timeout(tmp_path: Path) -> None:
    repo, _ = _repo(tmp_path, [
        {"event": "SessionEnd", "matcher": "", "command": "long", "timeout": 10},
        {"event": "SessionEnd", "matcher": "", "command": "short", "timeout": 2},
    ])
    entries, unreachable = mod.collect_entries(repo)
    by_id = {e["id"]: e for e in entries}
    assert unreachable == []
    assert by_id["demo:SessionEnd:0:0"]["products"] == ["claude"]
    assert by_id["demo:SessionEnd:0:0"]["timeout"] == 10
    derived = by_id["demo:SessionEnd:0:0:codex-timeout"]
    assert (derived["products"], derived["timeout"], derived["derived_from"]) == (["codex"], 3, "demo:SessionEnd:0:0")
    assert derived["matcher"] == {"claude": "", "codex": ".*"}
    assert by_id["demo:SessionEnd:1:0"]["products"] == ["claude", "codex"]
    assert "demo:SessionEnd:1:0:codex-timeout" not in by_id


def test_matcher_tokens_are_trimmed_and_aliases_kept(tmp_path: Path) -> None:
    repo, _ = _repo(tmp_path, [{"event": "PreToolUse", "matcher": " Bash | Edit ", "command": "guard"}])
    (entry,), unreachable = mod.collect_entries(repo)
    assert entry["matcher"]["codex"] == "Bash|apply_patch|Edit"
    assert unreachable == []


def test_tool_event_without_matcher_runs_for_every_tool_on_both_hosts(tmp_path: Path) -> None:
    repo, _ = _repo(tmp_path, [{"event": "PostToolUse", "matcher": "", "command": "log"}])
    (entry,), unreachable = mod.collect_entries(repo)
    assert entry["matcher"] == {"claude": ".*", "codex": ".*"}
    assert entry["products"] == ["claude", "codex"]
    assert unreachable == []


def test_handler_with_a_field_codex_lacks_gets_no_companion(tmp_path: Path) -> None:
    """Codex で if を確かめられない guard を、UserPromptSubmit で条件なしに走らせない。"""
    repo, _ = _repo(tmp_path, [{"event": "PreToolUse", "matcher": "Skill", "command": "guard", "if": "Skill(x)"}])
    entries, unreachable = mod.collect_entries(repo)
    assert [e["id"] for e in entries] == ["demo:PreToolUse:0:0"]
    assert unreachable == [{"id": "demo:PreToolUse:0:0", "reason": "handler-field-unsupported-on-codex",
                            "tools": [], "fields": ["if"], "projected": False}]


def test_skill_guard_that_also_matches_agent_keeps_the_prompt_companion(tmp_path: Path) -> None:
    """Skill|Task|Agent の guard は、Agent の部分が Codex の spawn_agent に届いても、$skill 起動を
    UserPromptSubmit の companion で拾い続ける。Task だけが届かない guard には companion を作らない。"""
    repo, _ = _repo(tmp_path, [{"event": "PreToolUse", "matcher": "Skill|Task|Agent", "command": "guard"},
                               {"event": "PreToolUse", "matcher": "Bash|Task|Agent", "command": "ready"}])
    entries, unreachable = mod.collect_entries(repo)
    by_id = {e["id"]: e for e in entries}
    assert by_id["demo:PreToolUse:0:0"]["matcher"]["codex"] == "Agent"
    assert by_id["demo:PreToolUse:0:0" + COMPANION]["event"] == "UserPromptSubmit"
    assert "demo:PreToolUse:1:0" + COMPANION not in by_id
    assert [u["id"] for u in unreachable] == ["demo:PreToolUse:1:0"]


@pytest.mark.parametrize("doc, message", [
    ({"PreToolUse": []}, "最上位に hooks の object が要ります"),
    ({"hooks": {"PreToolUze": [{"hooks": [{"type": "command", "command": "x"}]}]}}, "event PreToolUze"),
    ({"hooks": {"Stop": [{"hooks": [{"type": "http", "url": "x"}]}]}}, "知らないキー"),
    ({"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "x", "timeout": "5"}]}]}}, "timeout は正の秒数"),
])
def test_unreadable_hooks_json_exits_3(tmp_path: Path, capsys: pytest.CaptureFixture[str], doc: dict, message: str) -> None:
    repo, _ = _repo(tmp_path, [])
    (repo / "plugins" / "demo" / "hooks" / "hooks.json").write_text(json.dumps(doc), encoding="utf-8")
    assert mod.main(["--repo-root", str(repo), "--check"]) == 3
    out = capsys.readouterr().out
    assert "demo: hooks/hooks.json の" in out and message in out


def test_broken_codex_hook_map_is_a_contract_error(tmp_path: Path) -> None:
    bad = tmp_path / "codex-hook-map.json"
    good = json.loads(mod.CODEX_HOOK_MAP_PATH.read_text(encoding="utf-8"))
    bad.write_text(json.dumps({k: v for k, v in good.items() if k != "matcherAliases"}), encoding="utf-8")
    with pytest.raises(mod.ContractError, match="matcherAliases"):
        mod.load_codex_hook_map(bad)
    with pytest.raises(mod.ContractError, match="none.json"):
        mod.load_codex_hook_map(tmp_path / "none.json")


def test_apply_then_check_is_in_sync(tmp_path: Path) -> None:
    repo, _ = _repo(tmp_path, [{"event": "PreToolUse", "matcher": "Bash", "command": "guard"}])
    assert mod.main(["--repo-root", str(repo), "--check"]) == 1
    assert mod.main(["--repo-root", str(repo), "--apply"]) == 0
    assert mod.main(["--repo-root", str(repo), "--check"]) == 0
    hooks = json.loads((repo / mod.CODEX_HOOKS_REL).read_text(encoding="utf-8"))["hooks"]
    assert hooks["PreToolUse"][0]["matcher"] == "Bash"


# --- 4. codex_matcher・hooks/codex-hooks.json・router の handler ------------------------

OBSERVE = 'python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/hooks/observe.py"'


def _surfaces(repo: Path, codex_matcher: str = "Bash|apply_patch", *, event: str = "PostToolUse",
              matcher: str = "Skill", command: str = 'python3 "$CLAUDE_PLUGIN_ROOT/hooks/observe.py"',
              products: str = '["claude", "codex"]') -> None:
    """plugins/demo/native-surfaces.toml に codex_matcher を持つ plugin 配達の hook を 1 つ書く。
    command は hooks.json と root 変数の書き方が違っても同じ hook と見る ($CLAUDE_PLUGIN_ROOT と ${PLUGIN_ROOT:-...})。"""
    (repo / "plugins" / "demo" / "native-surfaces.toml").write_text(
        "schema_version = 1\n\n[[hooks]]\n"
        f'id = "demo-observe"\nowner = "demo"\nevent = "{event}"\nmatcher = "{matcher}"\n'
        f"codex_matcher = {json.dumps(codex_matcher)}\ncommand = {json.dumps(command)}\n"
        f'delivery = "plugin"\nproducts = {products}\n',
        encoding="utf-8")


def _opt_in(repo: Path) -> None:
    (repo / "plugins" / "demo" / mod.OVERRIDES_FILE).write_text(
        json.dumps({"hooks": mod.CODEX_PLUGIN_HOOKS_REF}), encoding="utf-8")


def test_codex_matcher_replaces_only_the_codex_side(tmp_path: Path) -> None:
    repo, _ = _repo(tmp_path, [{"event": "PostToolUse", "matcher": "Skill", "command": OBSERVE, "timeout": 10}])
    _surfaces(repo)
    (entry,), unreachable = mod.collect_entries(repo)
    assert entry["matcher"] == {"claude": "Skill", "codex": "Bash|apply_patch"}
    assert entry["products"] == ["claude", "codex"]
    assert unreachable == [], "Skill が Codex に無いことは codex_matcher で解消している"


def test_codex_plugin_hooks_use_the_same_rule_as_the_registry(tmp_path: Path) -> None:
    repo, _ = _repo(tmp_path, [
        {"event": "PostToolUse", "matcher": "Skill", "command": OBSERVE, "timeout": 10, "statusMessage": "rec"},
        {"event": "PostToolUseFailure", "matcher": "Bash", "command": OBSERVE},
        {"event": "SessionEnd", "matcher": "", "command": "agg", "timeout": 10},
    ])
    _surfaces(repo)
    _opt_in(repo)
    scanned = mod.scan_plugins(repo)
    (rel, text), = mod.desired_codex_plugin_hooks(repo, scanned).items()
    assert rel == "plugins/demo/hooks/codex-hooks.json"
    doc = json.loads(text)
    assert doc["description"] == mod.CODEX_PLUGIN_HOOKS_NOTE
    assert doc["hooks"] == {
        "PostToolUse": [{"matcher": "Bash|apply_patch", "hooks": [
            {"type": "command", "command": OBSERVE, "timeout": 10, "statusMessage": "rec"}]}],
        "SessionEnd": [{"hooks": [{"type": "command", "command": "agg", "timeout": 3}]}],
    }
    # registry の Codex 側と同じ (matcher・command・timeout)。
    entries, _ = mod.collect_entries(repo, scanned)
    codex = {(e["event"], e["matcher"]["codex"], e["command"], e["timeout"]) for e in entries if "codex" in e["products"]}
    assert codex == {("PostToolUse", "Bash|apply_patch", OBSERVE, 10), ("SessionEnd", ".*", "agg", 3)}


def test_codex_plugin_hooks_are_opt_in(tmp_path: Path) -> None:
    repo, _ = _repo(tmp_path, [{"event": "PreToolUse", "matcher": "Bash", "command": "guard"}])
    (repo / "plugins" / "demo" / mod.OVERRIDES_FILE).write_text(json.dumps({"hooks": "./hooks/hooks.json"}),
                                                                 encoding="utf-8")
    assert mod.desired_codex_plugin_hooks(repo, mod.scan_plugins(repo)) == {}


def test_apply_writes_codex_plugin_hooks_and_check_sees_drift(tmp_path: Path) -> None:
    repo, _ = _repo(tmp_path, [{"event": "PostToolUse", "matcher": "Skill", "command": OBSERVE}])
    _surfaces(repo)
    _opt_in(repo)
    target = repo / "plugins" / "demo" / "hooks" / "codex-hooks.json"
    assert mod.main(["--repo-root", str(repo), "--apply"]) == 0
    assert json.loads(target.read_text(encoding="utf-8"))["hooks"]["PostToolUse"][0]["matcher"] == "Bash|apply_patch"
    assert mod.main(["--repo-root", str(repo), "--check"]) == 0
    target.write_text("{}\n", encoding="utf-8")
    report, code = mod.run(repo, "check")
    assert (code, report["paths"]) == (1, ["plugins/demo/hooks/codex-hooks.json"])


def test_codex_plugin_hooks_root_variable_is_the_one_sync_plugin_platforms_writes(tmp_path: Path) -> None:
    # sync-plugin-platforms.py --apply は manifest が指す hook file の $CLAUDE_PLUGIN_ROOT を
    # ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}} に書き直す。同じ形で書かないと、2 つの生成器が同じ file を
    # 交互に書き換えて、どちらかの --check が必ず drift になる。
    repo, _ = _repo(tmp_path, [{"event": "PostToolUse", "matcher": "Skill",
                                "command": 'python3 "$CLAUDE_PLUGIN_ROOT/hooks/observe.py"'}])
    _surfaces(repo)
    _opt_in(repo)
    (text,) = mod.desired_codex_plugin_hooks(repo, mod.scan_plugins(repo)).values()
    doc = json.loads(text)
    assert doc["hooks"]["PostToolUse"][0]["hooks"][0]["command"] == OBSERVE
    assert mod.normalize_root_variables(doc) == doc


@pytest.mark.parametrize("kwargs, message", [
    ({"codex_matcher": "Edit"}, "Codex の tool 名で書いて"),
    ({"codex_matcher": "Skill"}, "Codex の tool 名で書いて"),
    ({"codex_matcher": ""}, "空でない文字列"),
    ({"event": "PostToolUseFailure"}, "Codex に無い"),
    ({"products": '["claude"]'}, "products に codex"),
    ({"matcher": "Bash"}, "hooks/hooks.json にありません"),
])
def test_codex_matcher_contract(tmp_path: Path, capsys: pytest.CaptureFixture[str], kwargs: dict, message: str) -> None:
    repo, _ = _repo(tmp_path, [{"event": "PostToolUse", "matcher": "Skill", "command": OBSERVE}])
    _surfaces(repo, **kwargs)
    assert mod.main(["--repo-root", str(repo), "--check"]) == 3
    assert message in capsys.readouterr().out


def test_opt_in_without_hooks_json_is_a_contract_error(tmp_path: Path) -> None:
    repo, _ = _repo(tmp_path, [])
    (repo / "plugins" / "other").mkdir()
    (repo / "plugins" / "other" / mod.OVERRIDES_FILE).write_text(
        json.dumps({"hooks": mod.CODEX_PLUGIN_HOOKS_REF}), encoding="utf-8")
    with pytest.raises(mod.ContractError, match="hooks/hooks.json がありません"):
        mod.run(repo, "check")


def test_router_handler_resolves_from_git_root_and_caps_short_events(tmp_path: Path) -> None:
    repo, _ = _repo(tmp_path, [
        {"event": "PreToolUse", "matcher": "Bash", "command": "guard"},
        {"event": "SessionEnd", "matcher": "", "command": "agg", "timeout": 10},
    ])
    entries, _ = mod.collect_entries(repo)
    hooks = mod.desired_codex_hooks({"hooks": {}}, entries)["hooks"]
    (pre,) = hooks["PreToolUse"][0]["hooks"]
    assert pre == {"type": "command", "command":
                   'python3 "$(git rev-parse --show-toplevel)/plugins/harness-creator/scripts/hook-router.py" '
                   "--event PreToolUse --host codex # harness-managed:hook-router"}
    (end,) = hooks["SessionEnd"][0]["hooks"]
    assert end["timeout"] == 3 == mod.CODEX_MAP["eventTimeoutMaxSeconds"]["SessionEnd"]
    assert mod.router_handler("Interrupt")["timeout"] == 3


def test_old_router_entries_are_replaced_not_duplicated() -> None:
    """event 付きの古い印 (# harness-managed:hook-router:PreToolUse) も取り除き、foreign handler は残す。"""
    old = {"hooks": {"PreToolUse": [
        {"matcher": "Bash", "hooks": [{"type": "command", "command":
            'python3 "plugins/harness-creator/scripts/hook-router.py" --event PreToolUse --host codex '
            "# harness-managed:hook-router:PreToolUse"}]},
        {"hooks": [{"type": "command", "command": "bd prime"}]},
    ]}}
    entry = {"event": "PreToolUse", "products": ["codex"], "matcher": {"claude": "", "codex": "Bash"}}
    groups = mod.desired_codex_hooks(old, [entry])["hooks"]["PreToolUse"]
    assert [h["command"] for g in groups for h in g["hooks"]] == ["bd prime", mod.router_command("PreToolUse")]


def test_repo_codex_matchers_resolve() -> None:
    """repo の native-surfaces.toml の codex_matcher は、どれも hooks.json の handler に当たる。"""
    mod.scan_plugins(REPO)
