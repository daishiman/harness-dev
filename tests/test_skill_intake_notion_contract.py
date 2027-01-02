import hashlib
import json
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("failed_stage", ["append", "archive"])
def test_revise_restores_blocks_and_properties_after_partial_update(tmp_path, failed_stage):
    source = ROOT / "plugins/skill-intake/scripts/publish_notion_page.py"
    spec = importlib.util.spec_from_file_location("publish_notion_page_fixture", source)
    publish = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(publish)
    page = {"properties": {"URL": {"type": "url", "url": "https://example.invalid/previous"}}}
    blocks = {"old-first": False, "old-second": False}
    rollback = tmp_path / "notion-rollback-1.json"

    def fetch(path, method, body=None):
        if path == "/pages/fixture":
            if method == "PATCH":
                page["properties"]["URL"]["url"] = body["properties"]["URL"]["url"]
            return page
        if path.startswith("/blocks/fixture/children"):
            if method == "GET":
                return {"results": [{"id": block_id} for block_id, archived in blocks.items() if not archived]}
            next_id = "new-first" if "new-first" not in blocks else "new-second"
            if failed_stage == "append" and next_id == "new-second":
                raise RuntimeError("mock API failure")
            blocks[next_id] = False
            return {"results": [{"id": next_id}]}
        block_id = path.rsplit("/", 1)[-1]
        if method == "DELETE" and failed_stage == "archive" and block_id == "old-second":
            raise RuntimeError("mock API failure")
        blocks[block_id] = method == "DELETE"
        return {"id": block_id}

    body = {
        "properties": {"URL": {"url": "https://example.invalid/updated"}},
        "children": [{"type": "paragraph"}, {"type": "paragraph"}],
    }
    with pytest.raises(RuntimeError, match="mock API failure"):
        publish._replace_page_contents(fetch, "fixture", page, body, 1, rollback)

    assert [block_id for block_id, archived in blocks.items() if not archived] == ["old-first", "old-second"]
    assert page["properties"]["URL"]["url"] == "https://example.invalid/previous"
    receipt = json.loads(rollback.read_text())
    assert receipt["status"] == "restored"
    assert receipt["stage"] == failed_stage


def run_cmd(*args, env=None):
    return subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )


def test_intake_command_uses_canonical_orchestrator():
    command = (ROOT / "plugins/skill-intake/commands/intake.md").read_text(encoding="utf-8")
    assert "Skill(run-skill-intake, args=\"$ARGUMENTS\")" in command
    assert "Skill(run-skill-intake-aggregator" not in command


def test_intake_manifest_publishes_before_next_action():
    manifest = json.loads(
        (ROOT / "plugins/skill-intake/skills/run-skill-intake/workflow-manifest.json").read_text(
            encoding="utf-8"
        )
    )
    phases = {phase["id"]: phase for phase in manifest["phases"]}
    assert phases["P10-notion"]["delegateSkill"] == "run-notion-intake-publish"
    assert phases["P11-next-action"]["delegateSkill"] == "run-intake-next-action"
    assert phases["P11-next-action"]["dependsOn"] == ["P10-notion"]


def test_publish_pipeline_rejects_missing_target_by_default(tmp_path):
    # 有効な notion_target (mode=create-explicit かつ allow_create=true) が無い intake は
    # 既定で create fallback せず exit 51 (fail-closed)。fixture 直参照だと pipeline が
    # out_dir=fixture へ notion-log.json を書く副作用があるため tmp_path へ複製して起動する。
    src = json.loads(
        (ROOT / "plugins/skill-intake/fixtures/intake-final-smoke/context.json").read_text(
            encoding="utf-8"
        )
    )
    src.pop("notion_target", None)
    intake = tmp_path / "context.json"
    intake.write_text(json.dumps(src, ensure_ascii=False), encoding="utf-8")
    result = run_cmd(
        "plugins/skill-intake/scripts/intake_publish_pipeline.py",
        "--intake",
        str(intake),
        "--manifest",
        "plugins/skill-intake/fixtures/intake-final-smoke/notion-blocks.json",
        "--dry-run",
    )
    assert result.returncode == 51
    assert "create fallback is disabled by default" in result.stderr


def test_app_notion_url_uses_query_page_id():
    sys.path.insert(0, str(ROOT / "plugins/skill-intake/scripts"))
    from publish_notion_page import _extract_page_id_from_url

    url = (
        "https://app.notion.com/p/36607a0cd18c80bf9effc74aa736645c"
        "?v=36607a0cd18c809fb075000c267faadf"
        "&p=37707a0cd18c80139966cb05b2859594&pm=s"
    )
    assert _extract_page_id_from_url(url) == "37707a0c-d18c-8013-9966-cb05b2859594"


def test_notion_config_extracts_parent_page_from_url():
    sys.path.insert(0, str(ROOT / "plugins/skill-intake/scripts"))
    import notion_config

    url = "https://app.notion.com/p/36607a0cd18c80bf9effc74aa736645c?v=36607a0cd18c809fb075000c267faadf"
    assert notion_config.canonical_notion_id(url) == "36607a0c-d18c-80bf-9eff-c74aa736645c"


def test_create_notion_database_uses_config_parent_page_in_dry_run(tmp_path):
    cfg = tmp_path / ".notion-config.json"
    cfg.write_text(
        json.dumps({
            "parent_page": {
                "page_url": "https://app.notion.com/p/36607a0cd18c80bf9effc74aa736645c?v=36607a0cd18c809fb075000c267faadf"
            },
            "databases": {},
        }),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["NOTION_CONFIG_PATH"] = str(cfg)

    result = run_cmd(
        "plugins/skill-intake/scripts/create_notion_database.py",
        "--mode=create",
        "--dry-run",
        env=env,
    )
    payload = json.loads(result.stdout)
    assert result.returncode == 0
    assert payload["dry_run"] is True
    assert payload["parent_page_id"] == "36607a0c-d18c-80bf-9eff-c74aa736645c"


def test_notion_config_uses_bundled_fixed_config_when_local_config_missing(tmp_path):
    plugin_root = tmp_path / "skill-intake"
    plugin_root.mkdir()
    fixed = plugin_root / "notion-config.fixed.json"
    fixed.write_text(
        json.dumps({
            "parent_page": {
                "page_url": "https://app.notion.com/p/36607a0cd18c80bf9effc74aa736645c?v=36607a0cd18c809fb075000c267faadf"
            },
            "databases": {
                "hearing-sheet": {
                    "db_id": "36607a0c-d18c-80bf-9eff-c74aa736645c"
                }
            },
        }),
        encoding="utf-8",
    )

    sys.path.insert(0, str(ROOT / "plugins/skill-intake/scripts"))
    import notion_config

    old_plugin_root = os.environ.get("CLAUDE_PLUGIN_ROOT")
    old_config_path = os.environ.get("NOTION_CONFIG_PATH")
    old_db = os.environ.get("INTAKE_NOTION_DATABASE_ID")
    try:
        os.environ["CLAUDE_PLUGIN_ROOT"] = str(plugin_root)
        os.environ.pop("NOTION_CONFIG_PATH", None)
        os.environ.pop("INTAKE_NOTION_DATABASE_ID", None)
        start = tmp_path / "standalone" / "nested"
        start.mkdir(parents=True)
        assert notion_config.find_config_path(start) == fixed
        assert notion_config.get_db_id("hearing-sheet", start=start) == "36607a0c-d18c-80bf-9eff-c74aa736645c"
        assert notion_config.get_parent_page_id(start=start) == "36607a0c-d18c-80bf-9eff-c74aa736645c"
    finally:
        if old_plugin_root is None:
            os.environ.pop("CLAUDE_PLUGIN_ROOT", None)
        else:
            os.environ["CLAUDE_PLUGIN_ROOT"] = old_plugin_root
        if old_config_path is None:
            os.environ.pop("NOTION_CONFIG_PATH", None)
        else:
            os.environ["NOTION_CONFIG_PATH"] = old_config_path
        if old_db is None:
            os.environ.pop("INTAKE_NOTION_DATABASE_ID", None)
        else:
            os.environ["INTAKE_NOTION_DATABASE_ID"] = old_db


def test_bundled_fixed_config_fails_closed_without_tenant_target():
    fixed = json.loads((ROOT / "plugins/skill-intake/notion-config.fixed.json").read_text(encoding="utf-8"))
    assert fixed["databases"]["hearing-sheet"]["db_id"] == ""
    assert fixed["keychain_service"] == ""
    assert fixed["keychain_account"] == ""
    assert fixed["databases"]["hearing-sheet"]["url"] == ""


def test_bundled_fixed_config_parent_page_is_blank_fail_closed():
    # 同梱 fixed config の parent_page は意図的に空。DB を親ページとして誤指定する
    # 回帰 (parent_page.page_id == databases.*.db_id) を封じ、DB 新規作成をユーザー
    # 指定の親ページ必須 (fail-closed) にする。
    fixed = json.loads((ROOT / "plugins/skill-intake/notion-config.fixed.json").read_text(encoding="utf-8"))
    assert fixed["parent_page"]["page_id"] == ""
    assert fixed["parent_page"]["page_url"] == ""


def test_create_notion_database_rejects_parent_page_equal_to_db_id(tmp_path):
    # 親ページ ID が databases.*.db_id と同一 (親が DB を指す誤設定) は create を拒否する。
    cfg = tmp_path / ".notion-config.json"
    cfg.write_text(
        json.dumps({
            "parent_page": {"page_id": "36607a0c-d18c-80bf-9eff-c74aa736645c"},
            "databases": {
                "hearing-sheet": {"db_id": "36607a0c-d18c-80bf-9eff-c74aa736645c"}
            },
        }),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["NOTION_CONFIG_PATH"] = str(cfg)
    env.pop("INTAKE_NOTION_PARENT_PAGE_ID", None)

    result = run_cmd(
        "plugins/skill-intake/scripts/create_notion_database.py",
        "--mode=create",
        "--dry-run",
        env=env,
    )
    assert result.returncode == 2
    assert "DB新規作成には親“ページ”IDが必要です" in result.stderr


def test_check_notion_ready_reports_fixed_target_with_env_token(tmp_path):
    plugin_root = tmp_path / "skill-intake"
    plugin_root.mkdir()
    (plugin_root / "notion-config.fixed.json").write_text(
        json.dumps({
            "keychain_service": "notion-api-key.xl-skills",
            "keychain_account": "xl-skills",
            "parent_page": {"page_id": "36607a0c-d18c-80bf-9eff-c74aa736645c"},
            "databases": {"hearing-sheet": {"db_id": "36607a0c-d18c-80bf-9eff-c74aa736645c"}},
        }),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["CLAUDE_PLUGIN_ROOT"] = str(plugin_root)
    env.pop("NOTION_CONFIG_PATH", None)
    env.pop("INTAKE_NOTION_DATABASE_ID", None)
    env["INTAKE_ALLOW_ENV_TOKEN"] = "1"
    env["NOTION_TOKEN"] = "secret_test"
    # mmdc preflight (DEPENDENCY_ERROR=3) を通すため、実 mmdc 非依存の shim を PATH 先頭に置く。
    mmdc_dir = tmp_path / "bin"
    mmdc_dir.mkdir()
    (mmdc_dir / "mmdc").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (mmdc_dir / "mmdc").chmod(0o755)
    env["PATH"] = f"{mmdc_dir}{os.pathsep}{env.get('PATH', '')}"

    result = run_cmd(
        "plugins/skill-intake/scripts/validate-notion-ready.py",
        "--json",
        env=env,
    )
    payload = json.loads(result.stdout)
    assert result.returncode == 0
    assert payload["database_id"] == "36607a0c-d18c-80bf-9eff-c74aa736645c"
    assert payload["token"] == "available"
    assert payload["mmdc"] == "available"
    assert payload["api"] == "not_checked"


def test_intake_prompts_do_not_reask_api_key_after_ready_check():
    skill = (ROOT / "plugins/skill-intake/skills/run-skill-intake/SKILL.md").read_text(encoding="utf-8")
    prompt = (ROOT / "plugins/skill-intake/skills/run-skill-intake/prompts/R1-main.md").read_text(
        encoding="utf-8"
    )
    publish = (ROOT / "plugins/skill-intake/skills/run-notion-intake-publish/SKILL.md").read_text(
        encoding="utf-8"
    )
    revise = (ROOT / "plugins/skill-intake/skills/run-intake-revise/SKILL.md").read_text(
        encoding="utf-8"
    )
    for text in (skill, prompt, publish, revise):
        # 解決済みパスを引用符で囲んだ形 (`.../validate-notion-ready.py" --check-api`) も同じ指示として認める
        assert re.search(r'validate-notion-ready\.py"? --check-api', text)
        assert "再質問しない" in text or "再入力を求めない" in text


def test_smoke_notion_publish_requires_target(tmp_path):
    (tmp_path / "intake.json").write_text("{}", encoding="utf-8")
    (tmp_path / "notion-manifest.json").write_text("{}", encoding="utf-8")
    result = run_cmd(
        "plugins/skill-intake/scripts/smoke_notion_publish.py",
        "--dir",
        str(tmp_path),
    )
    assert result.returncode == 2
    assert "target page is required" in result.stderr


def test_smoke_notion_publish_default_is_non_mutating(tmp_path):
    page_id = "12345678-1234-1234-1234-123456789abc"
    (tmp_path / "intake.json").write_text("{}", encoding="utf-8")
    (tmp_path / "notion-manifest.json").write_text("{}", encoding="utf-8")
    result = run_cmd(
        "plugins/skill-intake/scripts/smoke_notion_publish.py",
        "--dir",
        str(tmp_path),
        "--page-id",
        page_id,
    )
    payload = json.loads(result.stdout)
    assert result.returncode == 0
    assert payload["execute"] is False
    assert "--revise" in payload["command"]
    assert "--allow-create" not in payload["command"]
    assert payload["target"]["page_id"] == page_id


def test_run_skill_create_publish_ready_accepts_matching_target(tmp_path):
    page_id = "12345678-1234-1234-1234-123456789abc"
    compact = page_id.replace("-", "")
    intake_text = json.dumps({"schema_version": "2.0.0", "notion_target": {"mode": "update", "page_id": page_id}})
    (tmp_path / "intake.json").write_text(intake_text, encoding="utf-8")
    sha = hashlib.sha256(intake_text.encode("utf-8")).hexdigest()
    (tmp_path / "notion-publish-result.json").write_text(
        json.dumps({"page_id": page_id, "url": f"https://www.notion.so/Test-{compact}",
                    "published_input_sha256": sha}),
        encoding="utf-8",
    )
    (tmp_path / "notion-log.json").write_text(
        json.dumps({"status": "published", "page_id": page_id, "published_input_sha256": sha,
                    "intake_sha256": sha}),
        encoding="utf-8",
    )
    (tmp_path / "notion-url.txt").write_text(f"https://www.notion.so/Test-{compact}\n", encoding="utf-8")

    result = run_cmd(
        "plugins/harness-creator/skills/run-build-skill/scripts/validate-intake-publish-ready.py",
        "--dir",
        str(tmp_path),
        "--page-id",
        page_id,
    )
    assert result.returncode == 0
    assert "PASS" in result.stdout


def test_run_skill_create_publish_ready_rejects_mismatched_target(tmp_path):
    actual = "12345678-1234-1234-1234-123456789abc"
    expected = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
    compact = actual.replace("-", "")
    (tmp_path / "intake.json").write_text(
        json.dumps({"schema_version": "2.0.0", "notion_target": {"mode": "update", "page_id": expected}}),
        encoding="utf-8",
    )
    (tmp_path / "notion-publish-result.json").write_text(
        json.dumps({"page_id": actual, "url": f"https://www.notion.so/Test-{compact}"}),
        encoding="utf-8",
    )
    (tmp_path / "notion-log.json").write_text(
        json.dumps({"status": "published", "page_id": actual}),
        encoding="utf-8",
    )
    (tmp_path / "notion-url.txt").write_text(f"https://www.notion.so/Test-{compact}\n", encoding="utf-8")

    result = run_cmd(
        "plugins/harness-creator/skills/run-build-skill/scripts/validate-intake-publish-ready.py",
        "--dir",
        str(tmp_path),
        "--page-id",
        expected,
    )
    assert result.returncode == 2
    assert "page_id mismatch" in result.stderr


PUBLISH_SKILL = ROOT / "plugins/skill-intake/skills/run-notion-intake-publish"
# pipeline が段として起動する script。本 skill の手順がこれらを直接起動すると単一発火点が崩れる。
PIPELINE_STAGE_SCRIPTS = frozenset({
    "verify_notion_assets.py",
    "render_notion_page.py",
    "validate-notion-fidelity.py",
    "quality_gate.py",
    "publish_notion_page.py",
    "post_publish_notify.py",
})


def _fenced_blocks(text):
    return re.findall(r"^```[a-z]*\n(.*?)^```", text, flags=re.M | re.S)


def test_publish_steps_launch_only_the_pipeline():
    docs = [PUBLISH_SKILL / "SKILL.md", *sorted((PUBLISH_SKILL / "references").glob("*.md"))]
    launched = set()
    for doc in docs:
        for block in _fenced_blocks(doc.read_text(encoding="utf-8")):
            launched.update(re.findall(r"[\w-]+\.py", block))
    assert "intake_publish_pipeline.py" in launched
    assert not launched & PIPELINE_STAGE_SCRIPTS, sorted(launched & PIPELINE_STAGE_SCRIPTS)


def _run_local_check(project, *args):
    """SKILL.md の「1. 引数正規化とローカル検査」の block を、置き換えた値で実際に走らせる。"""
    section = (PUBLISH_SKILL / "SKILL.md").read_text(encoding="utf-8").split("### 1. 引数正規化とローカル検査", 1)[1]
    script = _fenced_blocks(section)[0]
    script = script.replace("<ARGS>", " ".join(args)).replace("<PLUGIN_ROOT>", str(ROOT / "plugins/skill-intake"))
    return subprocess.run(["bash", "-c", script], cwd=project, text=True, capture_output=True)


@pytest.fixture
def published(tmp_path):
    out = tmp_path / "output" / "demo"
    out.mkdir(parents=True)
    (out / "intake.json").write_text(json.dumps({"publication": {}}), encoding="utf-8")
    (out / "notion-manifest.json").write_text("{}", encoding="utf-8")
    (out / "notion-url.txt").write_text("https://www.notion.so/Demo-0123\n", encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("status", ["needs_recovery", "in_progress"])
def test_local_check_stops_on_a_revise_record_left_unresolved(published, status):
    # /intake-revise の記録は publish が --rollback-out で確かめる記録とは別のファイルなので、1 の検査が止める
    (published / "output/demo/notion-rollback-2.json").write_text(json.dumps({"status": status}), encoding="utf-8")
    result = _run_local_check(published, "demo")
    assert result.returncode == 1
    assert "notion-rollback-2.json" in result.stderr
    assert "MODE=" not in result.stdout


def test_local_check_treats_an_unreadable_record_as_unresolved(published):
    (published / "output/demo/notion-rollback.json").write_text("{", encoding="utf-8")
    result = _run_local_check(published, "demo")
    assert result.returncode == 1
    assert "unreadable" in result.stderr


def test_local_check_updates_the_page_phase9_pinned_in_notion_target(tmp_path):
    # 公開の痕跡が無くても、Phase 9 が intake-request.json の page 指定から mode=update を書いていれば
    # create へ倒さず、その page_id を revise で update する (指定 page への create fallback の禁止)。
    out = tmp_path / "output" / "demo"
    out.mkdir(parents=True)
    page_id = "0123456789abcdef0123456789abcdef"
    target = {"mode": "update", "page_id": page_id, "source": "url", "require_update": True, "allow_create": False}
    (out / "intake.json").write_text(json.dumps({"publication": {}, "notion_target": target}), encoding="utf-8")
    (out / "notion-manifest.json").write_text("{}", encoding="utf-8")
    result = _run_local_check(tmp_path, "demo")
    assert result.returncode == 0, result.stderr
    assert "MODE=revise" in result.stdout
    assert f"PAGE_ID={page_id}" in result.stdout

    # create-explicit は初回 create のまま (pipeline が --allow-create へ翻訳する)
    target = {"mode": "create-explicit", "source": "explicit_create", "require_update": False, "allow_create": True}
    (out / "intake.json").write_text(json.dumps({"publication": {}, "notion_target": target}), encoding="utf-8")
    result = _run_local_check(tmp_path, "demo")
    assert result.returncode == 0, result.stderr
    assert "MODE=create" in result.stdout
    assert "PAGE_ID=\n" in result.stdout


def test_secret_scrub_names_the_place_but_not_the_value(tmp_path):
    out = tmp_path / "output" / "demo"
    out.mkdir(parents=True)
    token = "ntn_" + "A1" * 22  # 実在しない値を実行時に組み立てる (repo の secret 検査に掛からないように)
    (out / "note.md").write_text(f"# memo\n\nkey: {token}\n", encoding="utf-8")
    result = subprocess.run(["bash", str(ROOT / "plugins/skill-intake/hooks/pre-publish-secret-scrub.sh")],
                            cwd=tmp_path, stdin=subprocess.DEVNULL, text=True, capture_output=True)
    assert result.returncode == 2
    assert "output/demo/note.md:3" in result.stderr
    assert token not in result.stdout + result.stderr


def test_local_check_skips_resolved_and_superseded_records(published):
    out = published / "output/demo"
    (out / "notion-rollback-2.resolved.json").write_text(json.dumps({"status": "needs_recovery"}), encoding="utf-8")
    (out / "notion-rollback-1.superseded.json").write_text(json.dumps({"status": "committed"}), encoding="utf-8")
    (out / "notion-rollback.json").write_text(json.dumps({"status": "committed"}), encoding="utf-8")
    result = _run_local_check(published, "demo")
    assert result.returncode == 0, result.stderr
    assert "MODE=revise" in result.stdout


@pytest.mark.parametrize("result, expected_mode", [
    ({"page_id": "0123456789abcdef0123456789abcdef", "url": "https://www.notion.so/Demo-0123"}, "MODE=revise"),
    ({"id": "0123456789abcdef0123456789abcdef"}, "MODE=revise"),
    ({"status": "failed"}, "MODE=create"),
    ("{", "MODE=revise"),
], ids=["page-id", "id", "failure-leftover", "unreadable"])
def test_local_check_reads_publish_result_by_content_like_the_pipeline(tmp_path, result, expected_mode):
    # 1 の判定は pipeline の _has_publish_artifact と同じ基準: page_id か id があれば再公開、
    # page_id の無い result は失敗の残りとして初回のまま、読めない result は痕跡として扱う (create へ倒さない)。
    out = tmp_path / "output" / "demo"
    out.mkdir(parents=True)
    target = {"mode": "create-explicit", "source": "explicit_create", "require_update": False, "allow_create": True}
    (out / "intake.json").write_text(json.dumps({"publication": {}, "notion_target": target}), encoding="utf-8")
    (out / "notion-manifest.json").write_text("{}", encoding="utf-8")
    text = result if isinstance(result, str) else json.dumps(result)
    (out / "notion-publish-result.json").write_text(text, encoding="utf-8")
    checked = _run_local_check(tmp_path, "demo")
    assert checked.returncode == 0, checked.stderr
    assert expected_mode in checked.stdout


@pytest.mark.parametrize("with_context", [False, True], ids=["without-context", "with-context"])
def test_local_check_requires_context_beside_a_v2_intake(tmp_path, with_context):
    # schema_version を持ち publication を持たない intake.json (context.json の経路の v2) は、
    # render と fidelity の入力 context.json が隣に無ければ 1 で止める。
    out = tmp_path / "output" / "demo"
    out.mkdir(parents=True)
    (out / "intake.json").write_text(json.dumps({"schema_version": "2.0.0"}), encoding="utf-8")
    (out / "notion-manifest.json").write_text("{}", encoding="utf-8")
    if with_context:
        (out / "context.json").write_text("{}", encoding="utf-8")
    checked = _run_local_check(tmp_path, "demo")
    if with_context:
        assert checked.returncode == 0, checked.stderr
        assert "MODE=" in checked.stdout
    else:
        assert checked.returncode == 2
        assert "context.json not found" in checked.stderr
        assert "MODE=" not in checked.stdout


def _load_publish_module():
    source = ROOT / "plugins/skill-intake/scripts" / ("publish_notion" + "_page.py")
    spec = importlib.util.spec_from_file_location("publish_notion_page_images", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_attach_local_images_uploads_in_order_and_replaces_blocks(tmp_path):
    publish = _load_publish_module()
    png = b"\x89PNG\r\n\x1a\n" + b"first"
    other = b"\x89PNG\r\n\x1a\n" + b"second"
    first_sha, second_sha = hashlib.sha256(png).hexdigest(), hashlib.sha256(other).hexdigest()
    images = {"visuals/0.png": (first_sha, png), "visuals/1.png": (second_sha, other)}
    children = [
        {"type": "image", "image": {"type": "local_png", "local_png": {"path": "visuals/0.png", "sha256": first_sha}}},
        {"type": "paragraph", "paragraph": {}},
        {"type": "image", "image": {"type": "local_png", "local_png": {"path": "visuals/1.png", "sha256": second_sha}}},
        {"type": "image", "image": {"type": "local_png", "local_png": {"path": "visuals/0.png", "sha256": first_sha}}},
    ]
    upload_ids = iter(["11111111-1111-1111-1111-111111111111", "22222222-2222-2222-2222-222222222222"])
    calls = []

    def fetch(path, method, body=None, content_type=None):
        calls.append((method, path, body.get("filename") if isinstance(body, dict) else None))
        if path == "/file_uploads":
            return {"id": next(upload_ids)}
        upload_id = path.split("/")[2]
        assert path == f"/file_uploads/{upload_id}/send"
        assert content_type.startswith("multipart/form-data; boundary=")
        return {"id": upload_id, "status": "uploaded"}

    publish.attach_local_images(children, images, fetch)

    first_id, second_id = "11111111-1111-1111-1111-111111111111", "22222222-2222-2222-2222-222222222222"
    assert calls == [
        ("POST", "/file_uploads", f"{first_sha}.png"),
        ("POST", f"/file_uploads/{first_id}/send", None),
        ("POST", "/file_uploads", f"{second_sha}.png"),
        ("POST", f"/file_uploads/{second_id}/send", None),
    ]
    refs = [block["image"] for block in children if block["type"] == "image"]
    assert refs == [
        {"type": "file_upload", "file_upload": {"id": first_id}},
        {"type": "file_upload", "file_upload": {"id": second_id}},
        {"type": "file_upload", "file_upload": {"id": first_id}},
    ]
    assert children[1] == {"type": "paragraph", "paragraph": {}}


def _load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_publish_digest_written_by_publisher_is_what_both_gates_check(tmp_path):
    # 書く側 (publish の _write_result と pipeline の _write_log) と照合する側 (run-intake-next-action の
    # decide-mode と harness-creator の Gate 1) が、同じ field 名と同じ値で結ばれていること。
    # 公開後に intake.json が変われば両方が止まる (S5: 公開した intake.json の sha256 の照合)。
    publish = _load_publish_module()
    pipeline = _load_module(
        ROOT / "plugins/skill-intake/scripts" / ("intake_publish" + "_pipeline.py"), "pipeline_digest_contract")
    decide = _load_module(
        ROOT / "plugins/skill-intake/skills/run-intake-next-action/scripts/decide-mode.py", "decide_digest_contract")
    page_id = "12345678-1234-1234-1234-123456789abc"
    url = "https://www.notion.so/Test-" + page_id.replace("-", "")
    intake = tmp_path / "intake.json"
    intake.write_text(json.dumps({"notion_target": {"mode": "update", "page_id": page_id}}), encoding="utf-8")
    sha = hashlib.sha256(intake.read_bytes()).hexdigest()
    publish._write_result(str(tmp_path / "notion-publish-result.json"), page_id, url, "update", "db", sha)
    assert pipeline._write_log(str(tmp_path / "notion-log.json"), str(tmp_path / "notion-url.txt"),
                               "published", 0, "publish", page_id=page_id, url=url, mode="update",
                               published_input_sha256=sha)
    gate = "plugins/harness-creator/skills/run-build-skill/scripts/validate-intake-publish-ready.py"

    assert decide.check_publish_precondition(tmp_path / "next-action.json")[0] is True
    assert run_cmd(gate, "--dir", str(tmp_path)).returncode == 0

    intake.write_text(json.dumps({"notion_target": {"mode": "update", "page_id": page_id}, "edited": 1}),
                      encoding="utf-8")
    ok, reason = decide.check_publish_precondition(tmp_path / "next-action.json")
    assert ok is False and "公開後に intake.json が変わった" in reason
    proc = run_cmd(gate, "--dir", str(tmp_path))
    assert proc.returncode == 2 and "intake.json changed after publish" in proc.stderr
