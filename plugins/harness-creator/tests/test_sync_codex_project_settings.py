from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sync-codex-project-settings.py"
SPEC = importlib.util.spec_from_file_location("sync_codex_project_settings", SCRIPT)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)

PROJECTOR_SCRIPT = SCRIPT.with_name("sync-plugin-platforms.py")
PROJECTOR_SPEC = importlib.util.spec_from_file_location("sync_plugin_platforms", PROJECTOR_SCRIPT)
projector = importlib.util.module_from_spec(PROJECTOR_SPEC)
PROJECTOR_SPEC.loader.exec_module(projector)


def fixture(tmp_path, *, delivery="plugin", products=None, extra=""):
    # Codex は plugin の hooks も読む (.codex-plugin/plugin.json の hooks、無ければ hooks/hooks.json)。
    # よって delivery=plugin の hook は Claude と Codex の両方へ plugin が配る。delivery=project は
    # この projector が .codex/hooks.json へ書く Codex 専用の hook。extra は [[hooks]] の末尾に足す行。
    products = products if products is not None else (
        ["claude", "codex"] if delivery == "plugin" else ["codex"]
    )
    products = json.dumps(products)
    repo = tmp_path / "repo"
    (repo / ".codex").mkdir(parents=True)
    beads = {"hooks": {"SessionStart": [{"matcher": "startup|resume|clear", "hooks": [
        {"type": "command", "command": "bd codex-hook SessionStart"}
    ]}]}}
    (repo / ".codex" / "hooks.json").write_text(json.dumps(beads, indent=2) + "\n")
    (repo / ".codex" / "config.toml").write_text("model = \"test\"\n\n[features]\nhooks = false\n")
    plugin = repo / "plugins" / "harness-creator" / ".codex-plugin"
    plugin.mkdir(parents=True)
    (plugin / "plugin.json").write_text('{"name":"harness-creator"}\n')
    discovery = repo / ".agents" / "plugins"
    discovery.mkdir(parents=True)
    (discovery / "marketplace.json").write_text(json.dumps({"plugins": [{
        "name": "harness-creator", "source": {"source": "local", "path": "./plugins/harness-creator"}
    }]}))
    contract = repo / "native-surfaces.toml"
    contract.write_text(f'''schema_version = 1
[activation]
codex_discovery = ".agents/plugins/marketplace.json"
[codex]
hooks_file = ".codex/hooks.json"
config_file = ".codex/config.toml"
features_hooks = true
[discovery]
marketplace_name = "fixture-marketplace"
plugin_name = "harness-creator"
source_path = "./plugins/harness-creator"
installation = "AVAILABLE"
authentication = "ON_INSTALL"
category = "Internal-Tooling"
distributable = false
scope = "repo-internal"
activation_requires = ["user-install", "user-enable", "user-hook-trust"]
[[hooks]]
id = "sync"
owner = "harness-creator"
event = "SessionStart"
matcher = "startup|resume|clear"
command = "python3 $CLAUDE_PLUGIN_ROOT/hooks/auto-sync.py"
delivery = "{delivery}"
products = {products}
{extra}''')
    return repo, contract


def test_plugin_delivery_preserves_beads_and_does_not_duplicate_project_hook(tmp_path):
    repo, contract = fixture(tmp_path)
    report, code = mod.run(repo, contract, "apply")
    assert code == 0 and report["delivery"] == {"sync": "plugin"}
    hooks = json.loads((repo / ".codex" / "hooks.json").read_text())
    commands = [h["command"] for groups in hooks["hooks"].values() for g in groups for h in g["hooks"]]
    assert commands == ["bd codex-hook SessionStart"]
    config = (repo / ".codex" / "config.toml").read_text()
    assert 'model = "test"' in config and "hooks = true" in config
    assert "[hooks]" not in config
    assert mod.run(repo, contract, "check")[1] == 0


def test_project_delivery_is_generated_once_and_idempotent(tmp_path):
    repo, contract = fixture(tmp_path, delivery="project")
    assert mod.run(repo, contract, "apply")[1] == 0
    assert mod.run(repo, contract, "apply")[1] == 0
    hooks = json.loads((repo / ".codex" / "hooks.json").read_text())
    commands = [h["command"] for groups in hooks["hooks"].values() for g in groups for h in g["hooks"]]
    assert commands.count(
        "python3 $CLAUDE_PLUGIN_ROOT/hooks/auto-sync.py # harness-managed:harness-creator:sync"
    ) == 1
    assert commands.count("bd codex-hook SessionStart") == 1


def test_discovery_requires_corresponding_codex_manifest(tmp_path):
    repo, contract = fixture(tmp_path)
    (repo / "plugins" / "harness-creator" / ".codex-plugin" / "plugin.json").unlink()
    try:
        mod.run(repo, contract, "check")
    except mod.ContractError as exc:
        assert "lacks Codex manifest" in str(exc)
    else:
        raise AssertionError("missing manifest accepted")


def test_missing_discovery_is_left_for_platform_projector(tmp_path):
    repo, contract = fixture(tmp_path)
    discovery = repo / ".agents" / "plugins" / "marketplace.json"
    discovery.unlink()
    report, code = mod.run(repo, contract, "apply")
    assert code == 0
    assert ".agents/plugins/marketplace.json" not in report["paths"]
    assert not discovery.exists()
    assert mod.run(repo, contract, "check")[1] == 0


def test_platform_projector_remains_only_marketplace_writer(tmp_path):
    repo, contract = fixture(tmp_path)
    for name in ("harness-creator", "zeta-plugin"):
        manifest = repo / "plugins" / name / ".claude-plugin" / "plugin.json"
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(
            json.dumps({
                "name": name,
                "version": "1.0.0",
                "description": f"{name} fixture",
                "author": {"name": "fixture"},
            }) + "\n",
            encoding="utf-8",
        )

    assert projector.run_all(
        repo=repo, mode="apply", marketplace_name="fixture-marketplace"
    )[1] == 0
    discovery = repo / ".agents" / "plugins" / "marketplace.json"
    projector_bytes = discovery.read_bytes()

    report, code = mod.run(repo, contract, "apply")

    assert code == 0
    assert ".agents/plugins/marketplace.json" not in report["paths"]
    assert discovery.read_bytes() == projector_bytes
    assert projector.run_all(
        repo=repo, mode="check", marketplace_name="fixture-marketplace"
    )[1] == 0


def test_project_delivery_update_replaces_prior_managed_generation(tmp_path):
    repo, contract = fixture(tmp_path, delivery="project")
    assert mod.run(repo, contract, "apply")[1] == 0
    text = contract.read_text().replace("auto-sync.py", "auto-sync-v2.py")
    contract.write_text(text)
    assert mod.run(repo, contract, "apply")[1] == 0
    hooks = json.loads((repo / ".codex" / "hooks.json").read_text())
    commands = [h["command"] for groups in hooks["hooks"].values() for g in groups for h in g["hooks"]]
    managed = [command for command in commands if "# harness-managed:harness-creator:sync" in command]
    assert managed == [
        "python3 $CLAUDE_PLUGIN_ROOT/hooks/auto-sync-v2.py # harness-managed:harness-creator:sync"
    ]


def test_malformed_existing_hooks_fail_closed(tmp_path):
    repo, contract = fixture(tmp_path)
    (repo / ".codex" / "hooks.json").write_text('{"hooks":{"SessionStart":{}}}\n')
    try:
        mod.run(repo, contract, "check")
    except mod.ContractError as exc:
        assert "events must map to arrays" in str(exc)
    else:
        raise AssertionError("malformed hooks accepted")


def test_multi_file_apply_failure_restores_every_preimage(tmp_path, monkeypatch):
    repo, contract = fixture(tmp_path, delivery="project")
    paths = [
        repo / ".codex" / "hooks.json",
        repo / ".codex" / "config.toml",
    ]
    before = {path: path.read_bytes() for path in paths}
    original = mod.atomic_write
    calls = 0

    def fail_second_write(path, text):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("simulated second-write failure")
        return original(path, text)

    monkeypatch.setattr(mod, "atomic_write", fail_second_write)
    with pytest.raises(mod.ContractError, match="preimages were restored"):
        mod.run(repo, contract, "apply")
    assert {path: path.read_bytes() for path in paths} == before


def test_inline_hooks_rejected_to_prevent_same_layer_double_load(tmp_path):
    repo, contract = fixture(tmp_path)
    (repo / ".codex" / "config.toml").write_text("[features]\nhooks=true\n[hooks]\n")
    try:
        mod.run(repo, contract, "check")
    except mod.ContractError as exc:
        assert "inline [hooks] is forbidden" in str(exc)
    else:
        raise AssertionError("inline hooks accepted")


def test_contract_cannot_redirect_child_writes_outside_exact_managed_paths(tmp_path):
    repo, contract = fixture(tmp_path)
    text = contract.read_text().replace(
        'hooks_file = ".codex/hooks.json"', 'hooks_file = "outside.json"'
    )
    contract.write_text(text)
    try:
        mod.run(repo, contract, "apply")
    except mod.ContractError as exc:
        assert "must be confined" in str(exc)
    else:
        raise AssertionError("redirected child write accepted")
    assert not (repo / "outside.json").exists()


def test_plugin_delivery_may_claim_codex_reach_without_project_copy(tmp_path):
    """delivery=plugin + products=codex は正しい主張 (Codex は plugin の hooks も読む)。

    Codex へは plugin の manifest が配るので、project 層 (.codex/hooks.json) には写さない。
    写すと、plugin を有効にした利用者の Codex で同じ hook が 2 回動く (複数の層の hook は合算される)。
    """
    repo, contract = fixture(tmp_path, delivery="plugin", products=["claude", "codex"],
                             extra='codex_matcher = "startup|resume"')
    report, code = mod.run(repo, contract, "apply")
    assert code == 0 and report["delivery"] == {"sync": "plugin"}
    hooks = json.loads((repo / ".codex" / "hooks.json").read_text())
    commands = [h["command"] for groups in hooks["hooks"].values() for g in groups for h in g["hooks"]]
    assert commands == ["bd codex-hook SessionStart"]


@pytest.mark.parametrize(
    "products, extra, message",
    [(["claude", "codex"], "codex_matcher = \"\"", "codex_matcher must be a non-empty string"),
     (["claude", "codex"], "codex_matcher = 3", "codex_matcher must be a non-empty string"),
     (["claude"], "codex_matcher = \"Bash\"", "codex_matcher needs codex in products")],
    ids=["空", "文字列でない", "codex に配らない"],
)
def test_codex_matcher_contract(tmp_path, products, extra, message):
    repo, contract = fixture(tmp_path, delivery="plugin", products=products, extra=extra)
    with pytest.raises(mod.ContractError, match=message):
        mod.run(repo, contract, "check")


def test_project_delivery_uses_codex_matcher(tmp_path):
    """.codex/hooks.json は Codex だけが読むので、project 配達の hook の group には codex_matcher を書く。"""
    repo, contract = fixture(tmp_path, delivery="project", extra='codex_matcher = "startup|resume"')
    assert mod.run(repo, contract, "apply")[1] == 0
    hooks = json.loads((repo / ".codex" / "hooks.json").read_text())
    managed = [g for g in hooks["hooks"]["SessionStart"]
               if any("harness-managed:harness-creator:sync" in h["command"] for h in g["hooks"])]
    assert [g["matcher"] for g in managed] == ["startup|resume"]
    assert mod.run(repo, contract, "check")[1] == 0
