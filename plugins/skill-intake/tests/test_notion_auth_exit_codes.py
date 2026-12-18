"""Notion の各 CLI が資格情報の設定不備と取得失敗を区別することを検証する。"""

import io
import json
import runpy
import sys
import urllib.error

import pytest

from conftest import SCRIPTS


DB_ID = "1" * 32


@pytest.mark.parametrize("script", [
    "create_notion_database.py",
    "validate-notion-ready.py",
    "verify_notion_schema.py",
    "publish_notion_page.py",
])
@pytest.mark.parametrize("failure", ["tenant-config", "keychain"])
def test_notion_cli_auth_failure(script, failure, tmp_path, monkeypatch, capsys):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    monkeypatch.chdir(tmp_path)
    for name in ("INTAKE_ALLOW_ENV_TOKEN", "INTAKE_KEYCHAIN_SERVICE", "INTAKE_KEYCHAIN_ACCOUNT",
                 "INTAKE_NOTION_DATABASE_ID", "HARNESS_KEYCHAIN_PREFIX"):
        monkeypatch.delenv(name, raising=False)

    import notion_http
    import tenant_runtime

    def forbid_external_call(*args, **kwargs):
        pytest.fail("設定・認証の検査に失敗した後は外部に接続しない")

    monkeypatch.setattr(notion_http.urllib.request, "urlopen", forbid_external_call)
    config = {"databases": {"hearing-sheet": {"db_id": DB_ID}}}
    monkeypatch.setattr(notion_http.notion_config, "load_config", lambda *args: config)
    monkeypatch.setattr(notion_http.notion_config.subprocess, "check_output", forbid_external_call)
    if failure == "tenant-config":
        monkeypatch.setattr(tenant_runtime, "load_tenant", lambda: {"slug": "fixture"})
        expected = 2
        message = "keychain_prefix"
    else:
        def missing_token():
            raise notion_http.KeychainError("テスト用の Keychain トークン未登録")

        monkeypatch.setattr(notion_http.notion_config, "get_token", lambda cfg: None)
        monkeypatch.setattr(notion_http, "get_secret", missing_token)
        expected = 44
        message = "Notion の token を取得できない"

    main = runpy.run_path(str(SCRIPTS / script))["main"]
    if script == "create_notion_database.py":
        result = main(["--mode=sync", "--database-id", DB_ID])
    else:
        args = []
        if script == "validate-notion-ready.py":
            monkeypatch.setattr("shutil.which", lambda name: "/fixture/mmdc")
            args = ["--check-api"]
        if script == "publish_notion_page.py":
            (tmp_path / "intake.json").write_text(json.dumps({"notion_db_properties": {"名前": "試験"}}))
            (tmp_path / "blocks.json").write_text(json.dumps({"children": [{"type": "paragraph"}]}))
            args = ["--intake", "intake.json", "--blocks", "blocks.json", "--allow-create"]
        monkeypatch.setattr(sys, "argv", [script, *args])
        result = main()

    assert result == expected
    stderr = capsys.readouterr().err
    assert message in stderr
    if failure == "tenant-config":
        assert "利用テナントの設定を確認" in stderr


@pytest.mark.parametrize("failure", ["missing", "malformed"])
def test_notion_ready_cannot_load_explicit_config(failure, tmp_path, monkeypatch, capsys):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    config_path = tmp_path / ".notion-config.json"
    monkeypatch.setenv("NOTION_CONFIG_PATH", str(config_path))
    monkeypatch.setattr("shutil.which", lambda name: "/fixture/mmdc")
    if failure == "malformed":
        config_path.write_text("{", encoding="utf-8")

    import notion_http

    def unexpected(*args, **kwargs):
        pytest.fail("設定読み込みに失敗した場合は資格情報の取得や通信を行わない")

    monkeypatch.setattr(notion_http, "resolve_token", unexpected)
    monkeypatch.setattr(notion_http.urllib.request, "urlopen", unexpected)
    script = "validate-notion-ready.py"
    monkeypatch.setattr(sys, "argv", [script, "--check-api"])
    assert runpy.run_path(str(SCRIPTS / script))["main"]() == 2
    captured = capsys.readouterr()
    assert not captured.out
    assert "config error:" in captured.err
    assert ("file does not exist" if failure == "missing" else "Expecting property name") in captured.err


@pytest.mark.parametrize("failure", ["missing-config", "malformed-config", "connection"])
def test_verify_notion_schema_reports_config_and_connection_errors(failure, tmp_path, monkeypatch, capsys):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("INTAKE_NOTION_DATABASE_ID", DB_ID)
    monkeypatch.delenv("INTAKE_ALLOW_ENV_TOKEN", raising=False)
    config_path = tmp_path / ".notion-config.json"
    monkeypatch.setenv("NOTION_CONFIG_PATH", str(config_path))
    script = "verify_notion_schema.py"
    monkeypatch.setattr(sys, "argv", [script])

    import notion_http

    def deny_io(*args, **kwargs):
        pytest.fail("設定ファイルを読めない場合はトークン取得や通信に進まない")

    if failure == "connection":
        monkeypatch.setenv("INTAKE_ALLOW_ENV_TOKEN", "1")
        monkeypatch.setenv("NOTION_TOKEN", "fixture")

        def connection_failure(request):
            assert request.full_url.endswith(f"/databases/{DB_ID}")
            raise urllib.error.URLError("fixture: offline")

        monkeypatch.setattr(notion_http.urllib.request, "urlopen", connection_failure)
        expected = 1
        message = "fixture: offline"
    else:
        if failure == "malformed-config":
            config_path.write_text("{", encoding="utf-8")
        monkeypatch.setattr(notion_http.notion_config, "get_token", deny_io)
        monkeypatch.setattr(notion_http, "get_secret", deny_io)
        monkeypatch.setattr(notion_http.urllib.request, "urlopen", deny_io)
        expected = 2
        message = "Notion の設定ファイルを読み込めない"

    assert runpy.run_path(str(SCRIPTS / script))["main"]() == expected
    stderr = capsys.readouterr().err
    assert message in stderr and "Traceback" not in stderr


@pytest.mark.parametrize("args", [
    ["--mode=create"],
    ["--mode=create", "--parent-page", "2" * 32],
    ["--mode=sync", "--database-id", DB_ID],
], ids=["create-config-parent", "create-explicit-parent", "sync"])
@pytest.mark.parametrize("config", ["{", "[]"], ids=["malformed-json", "non-object"])
def test_notion_db_dry_run_rejects_invalid_config(args, config, tmp_path, monkeypatch, capsys):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    config_path = tmp_path / ".notion-config.json"
    config_path.write_text(config, encoding="utf-8")
    monkeypatch.setenv("NOTION_CONFIG_PATH", str(config_path))
    monkeypatch.delenv("INTAKE_ALLOW_ENV_TOKEN", raising=False)
    monkeypatch.delenv("INTAKE_NOTION_PARENT_PAGE_ID", raising=False)

    import notion_http

    def deny_io(*args, **kwargs):
        pytest.fail("壊れた設定でトークンを取得したり通信したりしない")

    monkeypatch.setattr(notion_http, "get_secret", deny_io)
    monkeypatch.setattr(notion_http.urllib.request, "urlopen", deny_io)
    main = runpy.run_path(str(SCRIPTS / "create_notion_database.py"))["main"]
    assert main([*args, "--dry-run"]) == 2
    captured = capsys.readouterr()
    assert not captured.out
    assert "Notion の設定ファイルを読み込めない" in captured.err
    assert "Traceback" not in captured.err


def test_verify_notion_schema_reports_non_utf8_response_as_communication_failure(
    tmp_path, monkeypatch, capsys,
):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("INTAKE_NOTION_DATABASE_ID", DB_ID)
    monkeypatch.setenv("INTAKE_ALLOW_ENV_TOKEN", "1")
    monkeypatch.setenv("NOTION_TOKEN", "fixture")
    script = "verify_notion_schema.py"
    monkeypatch.setattr(sys, "argv", [script])

    import notion_http

    def non_utf8_response(request):
        assert request.full_url.endswith(f"/databases/{DB_ID}")
        response = io.BytesIO(b"broken\xff\n\x1b" + b"." * 100 + b"long-tail")
        response.status = 200
        return response

    monkeypatch.setattr(notion_http.urllib.request, "urlopen", non_utf8_response)
    assert runpy.run_path(str(SCRIPTS / script))["main"]() == 1
    stderr = capsys.readouterr().err
    assert "UTF-8" in stderr
    assert r"broken\xff\n\x1b" in stderr
    assert "long-tail" not in stderr and "Traceback" not in stderr
