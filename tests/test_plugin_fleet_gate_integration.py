from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


# 全 plugin に当てる契約の検査と、それを走らせる workflow (どちらも全 PR で走る)。
# 同じ検査を 2 つの workflow に写すと 2 度走り、どちらを直すべきかが分からなくなる。
FLEET_GATES = {
    "audit-capability-parity.py --repo-root . --all": "harness-creator-kit-ci.yml",
    'lint-plugin-composition.py "$composition"': "governance-check.yml",
}


def test_active_ci_workflows_run_full_fleet_contract_gates_once():
    workflows = ROOT / ".github" / "workflows"
    texts = {name: (workflows / name).read_text(encoding="utf-8") for name in set(FLEET_GATES.values())}
    for gate, home in FLEET_GATES.items():
        script = gate.split(" ", 1)[0]
        assert texts[home].count(gate) == 1, (home, gate)
        for name, text in texts.items():
            if name != home:
                assert script not in text, (name, script)


def test_platform_sync_ci_checks_every_product_it_can_reach():
    governance = (ROOT / ".github" / "workflows" / "governance-check.yml").read_text(
        encoding="utf-8"
    )
    sync = "plugins/harness-creator/scripts/sync-plugin-platforms.py --repo-root ."
    assert f"{sync} --all --check" in governance
    step = governance.index("build Antigravity packages for every plugin")
    body = governance[step:governance.index("continue-on-error", step)]
    first_stage = body.index(f"{sync} --all --check")
    build = body.index(f"{sync} --all --antigravity --apply")
    rebuild = body.index(f"{sync} --all --antigravity --check")
    # 1 段目の drift を --apply が書かないよう、1 段目の --check を先に通す。
    assert first_stage < build < rebuild
    # 全 plugin を組み立てる。宣言の無い plugin を exit 3 で飛ばす逃げ道は置かない。
    assert "for dir in plugins/*/; do" in body
    assert body.index('test -f "${dir}.claude-plugin/plugin.json"') < first_stage
    assert '"$rc" = 3' not in body


def test_iterative_update_requires_full_fleet_contract_gate():
    skill = (
        ROOT
        / "plugins/harness-creator/skills/run-build-skill/SKILL.md"
    ).read_text(encoding="utf-8")

    assert "antigravity-packaging.md#全プラグインの検査" in skill
    packaging = (ROOT / "plugins/harness-creator/references/antigravity-packaging.md").read_text(encoding="utf-8")
    fleet = packaging.split("### 全プラグインの検査", 1)[1]
    assert "sync-plugin-platforms.py --repo-root . --all --check" in fleet
    assert "audit-capability-parity.py --repo-root . --all" in fleet
    assert "`plugins/*/plugin-composition.yaml` の各ファイルに対する `lint-plugin-composition.py`" in fleet


def test_native_docs_keep_product_specific_hook_delivery_and_activation_terms():
    readme = (ROOT / "plugins/harness-creator/README.md").read_text(encoding="utf-8")
    contract = (
        ROOT / "plugins/harness-creator/references/native-surface-contract.md"
    ).read_text(encoding="utf-8")
    operations = (
        ROOT / "plugins/harness-creator/references/native-surface-operations.md"
    ).read_text(encoding="utf-8")

    assert "references/native-surface-operations.md" in readme
    assert "標準path `hooks/hooks.json` は製品が自動検出" in operations
    assert "hook trust review" in operations
    assert "利用者が対象を確認して決める" in readme
    assert "Claude manifestの`hooks`で同じfileを再宣言してはならない" in contract
    assert "harness-creator@harness-local" in operations
    assert "Codex local sourceは`live-source`、Git refは`git-snapshot`" in operations
    assert "Codex が plugin を cache へ copy" not in operations
