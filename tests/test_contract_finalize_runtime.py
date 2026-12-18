"""契約確定の完了表示と入力エラーを、外部サービスを使わず検証する。"""

import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins" / "contract-generator"
EXTERNAL_ENTRY_EXIT = 97

# 子プロセスの冒頭で外部の入口 (Keychain の security・gcloud などの外部コマンド、名前解決と
# ネットワーク接続) を塞ぐ。届いた試験は、例外を握りつぶしても終了コード 97 で落ちる。
_EXTERNAL_ENTRY_GUARD = '''
import atexit as _guard_atexit, os as _guard_os, socket as _guard_socket
import subprocess as _guard_subprocess, sys as _guard_sys


class ExternalEntryReached(BaseException):
    """試験が外部の入口に届いた。except Exception や except OSError では捕まらない。"""


_guard_hits = []


def _guard_block(*entry):
    _guard_hits.append(entry)
    raise ExternalEntryReached(entry)


@_guard_atexit.register
def _guard_report():
    if _guard_hits:
        _guard_sys.stdout.flush()
        _guard_sys.stderr.write(f"EXTERNAL_ENTRY_REACHED: {_guard_hits!r}\\n")
        _guard_sys.stderr.flush()
        _guard_os._exit(EXIT)


class _GuardPopen(_guard_subprocess.Popen):
    _child_created = False

    def __init__(self, args, *rest, **kwargs):
        _guard_block("subprocess", args)


def _guard_connect(self, address, *rest):
    if self.family in (_guard_socket.AF_INET, _guard_socket.AF_INET6):
        _guard_block("connect", address)
    return _guard_native_connect(self, address, *rest)


def _guard_getaddrinfo(host, *rest, **kwargs):
    _guard_block("getaddrinfo", host)


_guard_native_connect = _guard_socket.socket.connect
_guard_subprocess.Popen = _GuardPopen
_guard_os.system = lambda command: _guard_block("os.system", command)
_guard_socket.socket.connect = _guard_connect
_guard_socket.socket.connect_ex = _guard_connect
_guard_socket.getaddrinfo = _guard_getaddrinfo
'''.replace("EXIT", str(EXTERNAL_ENTRY_EXIT))


FIXTURE_TENANT = "fixture-tenant"


@pytest.fixture(autouse=True)
def _select_fixture_tenant(tmp_path_factory, monkeypatch):
    """tenant の選択を試験の側で固定する。

    利用者の checkout の tenant (環境変数や .notion-config.json の symlink) に依らず、差し替え忘れの
    経路が tenant の解決で止まらずに Keychain の入口まで進み、前置きに塞がれて落ちるようにする。
    """
    root = tmp_path_factory.getbasetemp() / "fixture-harness-root"
    tenant = root / "tenants" / FIXTURE_TENANT / "tenant.json"
    if not tenant.is_file():
        tenant.parent.mkdir(parents=True, exist_ok=True)
        tenant.write_text(
            f'{{"slug": "{FIXTURE_TENANT}", "keychain_prefix": "{FIXTURE_TENANT}"}}\n', encoding="utf-8"
        )
    monkeypatch.delenv("HARNESS_KEYCHAIN_PREFIX", raising=False)
    monkeypatch.setenv("HARNESS_ROOT", str(root))
    monkeypatch.setenv("HARNESS_TENANT", FIXTURE_TENANT)
    monkeypatch.setenv("HARNESS_TENANT_CONFIG", str(tenant))


@pytest.mark.skipif(sys.platform != "darwin", reason="Keychain の入口 (/usr/bin/security) は macOS だけにある")
def test_an_unpatched_slack_lookup_reaches_the_keychain_entry_and_fails():
    proc = _run_local("""
import sys
sys.path.insert(0, "lib")
import slack_notify
try:
    slack_notify.has_finalization_reply({"slack_channel": "channel"}, "12.3", "https://drive.google.com/file/d/fixture/view")
except Exception:
    pass
""")
    assert proc.returncode == EXTERNAL_ENTRY_EXIT, (proc.returncode, proc.stderr)
    assert "/usr/bin/security" in proc.stderr


def _run_local(code):
    return subprocess.run(
        [sys.executable, "-I", "-B", "-c", _EXTERNAL_ENTRY_GUARD + code],
        cwd=PLUGIN, text=True, capture_output=True,
    )


@pytest.mark.parametrize("entry", ["keychain", "gcloud", "http"])
def test_a_child_that_reaches_an_external_entry_fails_even_if_it_swallows_errors(entry):
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
try:
    if ENTRY == "keychain":
        import keychain_get_secret
        with patch.object(keychain_get_secret.sys, "platform", "darwin"):
            keychain_get_secret.get_secret("fixture", "fixture")
    elif ENTRY == "gcloud":
        import subprocess
        subprocess.run(["gcloud", "--version"], capture_output=True)
    else:
        import urllib.request
        urllib.request.urlopen("http://192.0.2.1:9/", timeout=1)
except:  # noqa: E722 - 裸の except で握りつぶしても落ちることを確かめる
    pass
print("swallowed")
""".replace("ENTRY", repr(entry)))
    assert proc.returncode == EXTERNAL_ENTRY_EXIT, (proc.returncode, proc.stderr)
    assert "EXTERNAL_ENTRY_REACHED" in proc.stderr
    assert "swallowed" in proc.stdout


def test_pdf_only_receipt_displays_completion():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import engine
with (
    patch.object(sys, "argv", ["engine", "--phase", "finalize", "--type", "individual",
                               "--row", "7", "--approval-sha256", "a" * 64]),
    patch.object(engine.config_auth, "load_config", return_value={"spreadsheet_id": "test"}),
    patch.object(engine.config_auth, "get_access_token", return_value="test"),
    patch.object(engine.docx_fill, "load_mapping", return_value={}),
    patch.object(engine.ledger, "ensure_schema", return_value={}),
    patch.object(engine, "_run_phase", return_value=[{
        "status": "completed", "row": 7, "type": "individual", "pdf_url": "https://example.invalid/pdf"
    }]),
):
    sys.exit(engine.main())
""")
    assert proc.returncode == 0, proc.stderr
    assert "row7: https://example.invalid/pdf" in proc.stdout


def test_bank_validation_does_not_expose_input():
    proc = _run_local("""
import sys
sys.path.insert(0, "lib")
from validate import validate_row
errors, warnings = validate_row({
    "振込先_口座番号": "１２３４５６７",
    "振込先_口座種類": "invalid-bank-kind",
    "振込先_口座名義（フリガナ）": "口座氏名",
}, {})
assert len(errors) == 2 and len(warnings) == 1
print(*errors, *warnings)
""")
    assert proc.returncode == 0, proc.stderr
    assert "口座番号" in proc.stdout
    for value in ("１２３４５６７", "invalid-bank-kind", "口座氏名"):
        assert value not in proc.stdout


def test_finalize_wrapper_removes_other_phase_flags():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "skills/run-contract-finalize/scripts")
import finalize
with patch.object(sys, "argv", ["finalize", "--phase=legacy", "--phase", "all", "--dry-run"]):
    with patch.object(finalize.engine, "main", side_effect=lambda: print(sys.argv[1:])):
        finalize.main()
""")
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "['--phase', 'finalize', '--dry-run']"


def test_clean_copy_preserves_template_highlight_other_than_yellow():
    proc = _run_local("""
import sys
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0, "lib")
import docx_fill
runs = [SimpleNamespace(font=SimpleNamespace(highlight_color=value)) for value in ("yellow", "cyan", None)]
with patch.object(docx_fill, "_iter_paragraphs", return_value=[SimpleNamespace(runs=runs)]):
    docx_fill.strip_highlights(object())
assert [run.font.highlight_color for run in runs] == [None, "cyan", None]
""")
    assert proc.returncode == 0, proc.stderr


def test_finalize_rejects_abbreviated_phase_before_loading_configuration():
    proc = _run_local("""
import runpy
import sys
sys.argv = ["finalize.py", "--phas=legacy"]
runpy.run_path("skills/run-contract-finalize/scripts/finalize.py", run_name="__main__")
""")
    assert proc.returncode == 2, proc.stderr
    assert "--phas=legacy" in proc.stderr


def test_finalize_rejects_unscoped_write_before_loading_configuration():
    proc = _run_local("""
import sys
sys.path.insert(0, "lib")
import engine
sys.argv = ["engine", "--phase", "finalize", "--type", "individual"]
engine.main()
""")
    assert proc.returncode == 2, proc.stderr
    assert "--row N" in proc.stderr


def test_finalize_rejects_a_different_document_version_before_external_writes():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import engine
ctx = {
    "token": "synthetic", "t_key": "individual", "title": "個人",
    "mapping": {"individual": {"output_folder_key": "individual_folder"}},
    "cfg": {"spreadsheet_id": "fixture", "individual_folder": "folder", "slack_channel": "channel"},
    "dry_run": True,
}
row = {"_row_number": 2, "契約書URL（自動記入）": "https://docs.google.com/document/d/draft/edit",
       "Slack_メッセージTS": "12.3"}
with (
    patch.object(engine.render, "draft_version", side_effect=["16", "17"]),
    patch.object(engine.render, "store_pdf") as store,
    patch.object(engine.render, "export_draft") as export,
    patch.object(engine.ledger, "bind_finalization") as bind,
):
    preview = engine._handle_finalize(ctx, row)
    assert preview["draft_version"] == "16" and len(preview["approval_sha256"]) == 64
    ctx.update(dry_run=False, approval_sha256=preview["approval_sha256"])
    result = engine._handle_finalize(ctx, row)
    assert result["status"] == "stale-preview"
    store.assert_not_called()
    export.assert_not_called()
    bind.assert_not_called()
""")
    assert proc.returncode == 0, proc.stderr


def test_finalize_reuses_saved_pdf_if_slack_sharing_needs_retry():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import engine
import slack_notify
from contextlib import nullcontext
ctx = {
    "token": "synthetic", "t_key": "individual", "title": "個人",
    "mapping": {"individual": {"output_folder_key": "individual_folder"}},
    "cfg": {"spreadsheet_id": "fixture", "individual_folder": "folder", "slack_channel": "channel"},
    "dry_run": True,
}
row = {"_row_number": 2, "契約書URL（自動記入）": "https://docs.google.com/document/d/draft/edit",
       "Slack_メッセージTS": "12.3"}
pdf = "https://drive.google.com/file/d/fixture/view"
state = None
def store_pdf(*args, **kwargs):
    global state
    assert kwargs["file_id"] == "fixture"
    state = "pending"
    raise OSError("Drive response lost")
def set_state(token, file_id, value, approval):
    global state
    assert approval == ctx["approval_sha256"]
    state = value
header = ["ステータス", "PDF_URL", "更新日時"]
row_filter = {"developerMetadataLookup": {"metadataId": 1}}
current_row = {key: value for key, value in row.items() if key != "_row_number"}
with (
    patch.object(engine.render, "draft_version", return_value="16"),
    patch.object(engine.ledger, "reserve_finalization_pdf", return_value="fixture"),
    patch.object(engine.render, "load_finalized_pdf", side_effect=lambda *args: state),
    patch.object(engine.render, "set_pdf_share_state", side_effect=set_state),
    patch.object(engine.render, "export_draft", return_value=b"docx"),
    patch.object(engine.docx_fill, "export_without_yellow"),
    patch.object(engine.render, "store_pdf", side_effect=store_pdf) as store,
    patch.object(slack_notify, "post", side_effect=[slack_notify.SlackRejected("mock Slack"), "123"]),
    patch("slack_common.slack_token", return_value="slack-fixture"),
    patch.object(engine.ledger, "bind_finalization", side_effect=lambda *args: nullcontext(row_filter)),
    patch.object(engine.ledger, "read_finalization_row", return_value=(header, current_row)),
    patch.object(engine.ledger, "writeback_finalization") as writeback,
    patch.object(engine.ledger, "clear_finalization_pdf"),
):
    preview = engine._handle_finalize(ctx, row)
    ctx.update(dry_run=False, approval_sha256=preview["approval_sha256"])
    try:
        engine._handle_finalize(ctx, row)
    except OSError as exc:
        assert str(exc) == "Drive response lost"
    else:
        raise AssertionError("Drive failure was hidden")
    try:
        engine._handle_finalize(ctx, row)
    except RuntimeError as exc:
        assert str(exc) == "mock Slack"
    else:
        raise AssertionError("Slack failure was hidden")
    writeback.assert_not_called()
    result = engine._handle_finalize(ctx, row)
    assert result["status"] == "completed"
    store.assert_called_once()
    writeback.assert_called_once()
    assert writeback.call_args.args[3] == row_filter
    assert writeback.call_args.args[4]["PDF_URL"] == pdf
    with (
        patch.object(engine.ledger, "read_finalization_row", return_value=(header, None)),
        patch.object(slack_notify, "post") as post,
    ):
        assert engine._handle_finalize(ctx, row)["status"] == "stale-preview"
        post.assert_not_called()
""")
    assert proc.returncode == 0, proc.stderr


@pytest.mark.parametrize("response_lost", [False, True])
def test_finalize_does_not_share_twice_after_sheet_write_failure(response_lost):
    proc = _run_local("""
import sys
from contextlib import nullcontext
from unittest.mock import patch
sys.path.insert(0, "lib")
import engine
import slack_notify
ctx = {"token": "fixture", "t_key": "individual", "title": "個人", "dry_run": True,
       "mapping": {"individual": {"output_folder_key": "individual_folder"}},
       "cfg": {"spreadsheet_id": "book", "individual_folder": "folder", "slack_channel": "channel"}}
row = {"_row_number": 2, "契約書URL（自動記入）": "https://docs.google.com/document/d/draft/edit",
       "Slack_メッセージTS": "12.3"}
filter_ = {"developerMetadataLookup": {"metadataId": 1}}
pdf = "https://drive.google.com/file/d/fixture/view"
header = ["ステータス", "PDF_URL", "更新日時"]
state = "pending"
source = None
responses = [OSError("slack response lost")] if REPLY_LOST else ["124.5"]
def set_state(token, file_id, value, approval):
    global state
    assert approval == ctx["approval_sha256"]
    state = value
def mark_shared(token, file_id, approval, by):
    global state, source
    assert approval == ctx["approval_sha256"]
    state, source = "sent", by
def properties(*args):
    recorded = {"contractShareSource": source} if source else {}
    return {"contractFinalization": ctx["approval_sha256"], "contractShare": state, **recorded}
with (
    patch.object(engine.render, "draft_version", return_value="16"),
    patch.object(engine.ledger, "reserve_finalization_pdf", return_value="fixture"),
    patch.object(engine.render, "load_finalized_pdf", side_effect=lambda *args, **kwargs: state),
    patch.object(engine.render, "finalized_pdf_properties", side_effect=properties),
    patch.object(engine.render, "set_pdf_share_state", side_effect=set_state),
    patch.object(engine, "_mark_pdf_shared", side_effect=mark_shared),
    patch.object(engine.ledger, "bind_finalization", return_value=nullcontext(filter_)) as bind,
    patch.object(engine.ledger, "read_finalization_row",
                 return_value=(header, {key: value for key, value in row.items() if key != "_row_number"})),
    patch.object(engine.ledger, "writeback_finalization", side_effect=[OSError("sheet"), None]),
    patch.object(engine.ledger, "clear_finalization_pdf"),
    patch.object(engine.ledger, "release_completed_finalization") as release_completed,
    patch.object(slack_notify, "post", side_effect=responses) as post,
    patch("slack_common.slack_token", return_value="slack-fixture"),
    patch.object(slack_notify, "has_finalization_reply", side_effect=[False, True]) as find,
):
    preview = engine._handle_finalize(ctx, row)
    ctx.update(dry_run=False, approval_sha256=preview["approval_sha256"])
    if REPLY_LOST:
        assert engine._handle_finalize(ctx, row)["status"] == "needs-input"
        assert state.startswith("posting")
        assert engine._handle_finalize(ctx, row)["status"] == "needs-input"
        post.assert_called_once()
    try:
        engine._handle_finalize(ctx, row)
    except OSError as exc:
        assert str(exc) == "sheet"
    completed = engine._handle_finalize(ctx, row)
    assert completed["status"] == "completed"
    # 返信で共有を確かめた実行が書き戻しで止まっても、次の完了に根拠が戻る。自動投稿の完了には根拠が無い。
    evidence = {"file_id": "fixture", "source": "slack_reply"} if REPLY_LOST else None
    assert completed.get("slack_share_confirmation") == evidence, completed
    count = bind.call_count
    assert engine._handle_finalize(ctx, {**row, "ステータス": "completed", "PDF_URL": pdf})["status"] == "completed"
    assert bind.call_count == count
    release_completed.assert_called_once_with("fixture", "book", "個人", 2, "draft", ctx["approval_sha256"])
    post.assert_called_once()
    assert find.call_count == (2 if REPLY_LOST else 0)
""".replace("REPLY_LOST", repr(response_lost)))
    assert proc.returncode == 0, proc.stderr


def test_pdf_reservation_survives_lost_response_from_sheets():
    proc = _run_local("""
import sys
from unittest.mock import Mock, patch
sys.path.insert(0, "lib")
import ledger
metadata = None
def get(url, token):
    if metadata is None or int(url.rsplit("/", 1)[1]) != metadata["metadataId"]:
        raise ledger.config_auth.GoogleAPIError("GET", 404, b"absent")
    return metadata
def persist(*args, **kwargs):
    global metadata
    if args[0].endswith(":search"):
        return {"matchedDeveloperMetadata": [{"developerMetadata": metadata}]} if metadata else {}
    metadata = kwargs["json_body"]["requests"][0]["createDeveloperMetadata"]["developerMetadata"]
    raise OSError("response lost after write")
allocate = Mock(return_value="same-id")
with patch.object(ledger.config_auth, "gapi_get", side_effect=get), patch.object(ledger.config_auth, "gapi_send", side_effect=persist):
    try:
        ledger.reserve_finalization_pdf("token", "fixture", "a" * 64, allocate)
    except OSError:
        pass
    assert ledger.reserve_finalization_pdf("token", "fixture", "a" * 64, allocate) == "same-id"
    allocate.assert_called_once()
""")
    assert proc.returncode == 0, proc.stderr


@pytest.mark.parametrize("http_status", [400, 409])
def test_pdf_reservation_rereads_google_http_conflict_and_preserves_error_details(http_status):
    proc = _run_local("""
import io
import json
import sys
from urllib.error import HTTPError
from unittest.mock import Mock, patch
sys.path.insert(0, "lib")
import ledger

status = HTTP_STATUS
approval = "a" * 64
body = b'{"error":{"message":"developer metadata ID already exists"}}'
for winner_visible in (True, False):
    saved = {}
    reads = []
    def google(request, *, timeout):
        url = request.full_url
        if url.endswith(":search"):
            return io.BytesIO(b"{}")
        if request.get_method() == "POST":
            record = json.loads(request.data)["requests"][0]["createDeveloperMetadata"]["developerMetadata"]
            saved.update(record, metadataValue=json.dumps({"approval": approval, "file_id": "winner"}))
            raise HTTPError(url, status, "already exists", {}, io.BytesIO(body))
        metadata_id = int(url.rsplit("/", 1)[1])
        reads.append(metadata_id)
        if winner_visible and saved.get("metadataId") == metadata_id:
            return io.BytesIO(json.dumps(saved).encode())
        raise HTTPError(url, 404, "absent", {}, io.BytesIO(b"absent"))

    allocate = Mock(return_value="loser")
    with patch.object(ledger.config_auth.urllib.request, "urlopen", side_effect=google):
        try:
            result = ledger.reserve_finalization_pdf("token", "book", approval, allocate)
        except ledger.config_auth.ConfigError as exc:
            assert not winner_visible and exc.code == status and exc.body == body
        else:
            assert winner_visible and result == "winner"
    assert reads[-2:] == [saved["metadataId"]] * 2
    allocate.assert_called_once()
""".replace("HTTP_STATUS", str(http_status)))
    assert proc.returncode == 0, proc.stderr


def test_finalize_finds_existing_pdf_reply_across_slack_pages_and_ignores_other_bots():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import slack_notify
cfg = {"slack_channel": "channel"}
url = "https://drive.google.com/file/d/fixture/view"
text = "提出用PDF: " + url
first = {"ok": True, "messages": [
    {"ts": "10", "bot_id": "original", "reply_count": 1},
    {"ts": "11", "bot_id": "other", "text": text},
    {"ts": "13", "bot_id": "original", "text": "旧版 https://drive.google.com/file/d/previous/view"},
], "response_metadata": {"next_cursor": "second"}}
second = {"ok": True, "messages": [
    {"ts": "12", "bot_id": "original", "text": f":page_facing_up: 別の前置き <{url}?usp=drivesdk|契約書>"},
]}
with patch.object(slack_notify, "_token", return_value="fixture"):
    with patch.object(slack_notify, "_get", side_effect=[first, second]) as get:
        assert slack_notify.has_finalization_reply(cfg, "10", url)
        assert get.call_count == 2
    with patch.object(slack_notify, "_get", side_effect=[first, {"ok": True, "messages": []}]):
        assert not slack_notify.has_finalization_reply(cfg, "10", url)
    with patch.object(slack_notify, "_get", return_value={**first, "response_metadata": {}, "has_more": True}):
        try:
            slack_notify.has_finalization_reply(cfg, "10", url)
        except RuntimeError:
            pass
        else:
            raise AssertionError("an incomplete reply list was treated as absent")
    short = {"ok": True, "messages": [{"ts": "10", "bot_id": "original", "reply_count": 1}]}
    with patch.object(slack_notify, "_get", return_value=short):
        try:
            slack_notify.has_finalization_reply(cfg, "10", url)
        except RuntimeError:
            pass
        else:
            raise AssertionError("a missing reply was treated as absent")
""")
    assert proc.returncode == 0, proc.stderr


def test_slack_post_classifies_only_rejections_as_safe_to_retry():
    proc = _run_local("""
import io
import socket
import sys
from urllib.error import HTTPError, URLError
from unittest.mock import patch
sys.path.insert(0, "lib")
import slack_notify
cfg = {"slack_channel": "channel"}
cases = [
    (HTTPError("fixture", 429, "", {}, None), None, True),
    (URLError(socket.gaierror("fixture")), None, True),
    (URLError(ConnectionRefusedError("fixture")), None, True),
    (None, b'{"ok":false,"error":"token_revoked"}', True),
    (None, b'{"ok":false,"error":"account_inactive"}', True),
    (None, b'{"ok":false,"error":"fatal_error"}', False),
    (URLError(TimeoutError("fixture")), None, False),
    (ConnectionResetError("fixture"), None, False),
]
for error, body, rejected in cases:
    with patch.object(slack_notify, "_token", return_value="fixture"), patch.object(
        slack_notify.urllib.request, "urlopen", side_effect=error, return_value=io.BytesIO(body or b"")
    ):
        try:
            slack_notify.post(cfg, "fixture", thread_ts="10")
        except (OSError, RuntimeError) as exc:
            assert isinstance(exc, slack_notify.SlackRejected) is rejected, (error, body, exc)
        else:
            raise AssertionError("rejection returned successfully")
""")
    assert proc.returncode == 0, proc.stderr


@pytest.mark.parametrize("starting_state", ["pending", "posting", "posting:1000", "legacy"])
def test_finalize_retries_an_ambiguous_post_after_explicit_confirmation(starting_state):
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import engine
from keychain_get_secret import KeychainError
import slack_notify
ctx = {"token": "fixture", "title": "個人", "cfg": {"slack_channel": "channel"}}
scope = {"spreadsheet": "book", "draft_id": "draft", "folder": "folder", "draft_version": "16", "thread_ts": "10"}
row = {"_row_number": 2}
state = START
lose_state_response = START == "pending"
def set_state(token, file_id, value, approval):
    global state, lose_state_response
    state = value
    if lose_state_response:
        lose_state_response = False
        raise OSError("Drive accepted posting but its response was lost")
def publish():
    return engine._publish_approved_draft(ctx, row, {}, scope, "a" * 64)
with (
    patch.object(engine, "_approved_ledger_header", return_value=["ステータス"]),
    patch.object(engine.render, "draft_version", return_value="16"),
    patch.object(engine.render, "load_finalized_pdf", side_effect=lambda *args: state),
    patch.object(engine.render, "find_finalized_pdf", return_value="fixture"),
    patch.object(engine.render, "set_pdf_share_state", side_effect=set_state),
    patch.object(engine.ledger, "reserve_finalization_pdf", return_value="fixture"),
    patch.object(engine.ledger, "writeback_finalization") as writeback,
    patch.object(engine.ledger, "clear_finalization_pdf") as clear,
    patch.object(slack_notify, "has_finalization_reply", return_value=False) as find,
    patch.object(slack_notify, "post", return_value="11") as post,
    patch("slack_common.slack_token", return_value="slack-fixture"),
):
    if START == "pending":
        try:
            publish()
        except OSError as exc:
            assert "response was lost" in str(exc)
        assert state == "posting"
    assert publish()["status"] == "needs-input"
    post.assert_not_called()
    with patch.object(slack_notify, "has_finalization_reply", side_effect=KeychainError("incomplete")):
        result = publish()
        assert result["status"] == "needs-input" and "返信一覧" in result["note"]
        ctx["slack_recovery"] = ("pending", "wrong-pdf")
        assert publish()["status"] == "needs-input"
        ctx["slack_recovery"] = ("pending", "fixture")
        assert publish()["status"] == "share-ready"
    ctx.pop("slack_recovery")
    post.assert_not_called()
    assert publish()["status"] == "completed"
    find.assert_called_with(ctx["cfg"], scope["thread_ts"], "https://drive.google.com/file/d/fixture/view")
    post.assert_called_once()
    writeback.assert_called_once()
    clear.assert_called_once_with("fixture", "book", "a" * 64, "fixture")
""".replace("START", repr(starting_state)))
    assert proc.returncode == 0, proc.stderr


def test_explicit_finalize_on_legacy_completed_row_reports_pdf_without_writes():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import engine
ctx = {"token": "fixture", "t_key": "individual", "title": "個人", "dry_run": False,
       "approval_sha256": "a" * 64,
       "mapping": {"individual": {"output_folder_key": "individual_folder"}},
       "cfg": {"spreadsheet_id": "book", "individual_folder": "folder", "slack_channel": "channel"}}
url = "https://drive.google.com/file/d/fixture/view?usp=drive_link"
row = {"_row_number": 2, "ステータス": "completed", "PDF_URL": url}
file = {"id": "fixture", "mimeType": "application/pdf", "parents": ["folder"]}
with (
    patch.object(engine.config_auth, "gapi_get", return_value=file),
    patch.object(engine.ledger, "bind_finalization") as bind,
    patch.object(engine.config_auth, "gapi_send") as send,
):
    for properties in (None, {}, {"contractFinalization": "a" * 64}):
        file["appProperties"] = properties
        assert engine._handle_finalize(ctx, row) == {"row": 2, "status": "completed", "pdf_url": url, "legacy": True}
    file["appProperties"] = {"contractFinalization": "b" * 64}
    assert engine._handle_finalize(ctx, row)["status"] == "stale-preview"
    ctx.update(dry_run=True, approval_sha256=None)
    assert engine._handle_finalize(ctx, row) == {"row": 2, "status": "completed", "pdf_url": url,
                                                "legacy": True, "approval_sha256": "b" * 64}
    ctx.update(dry_run=False, cleanup_completed=True)
    result = engine._handle_finalize(ctx, row)
    assert result["status"] == "needs-input" and "共有証跡" in result["note"]
    bind.assert_not_called()
    send.assert_not_called()
""")
    assert proc.returncode == 0, proc.stderr


@pytest.mark.parametrize("legacy", [False, True])
def test_completed_row_displays_stored_approval_and_checks_share_before_cleanup(tmp_path, legacy):
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import engine
url = "https://drive.google.com/file/d/fixture/view"
row = {"_row_number": 2, "ステータス": "completed", "PDF_URL": url}
stored = "b" * 64
file = {"id": "fixture", "mimeType": "application/pdf", "parents": ["folder"],
        "appProperties": {"contractFinalization": stored}}
if not LEGACY:
    file["appProperties"]["contractShare"] = "sent"
args = ["engine", "--phase", "finalize", "--type", "individual", "--row", "2", "--progress-dir", PROGRESS]
with (
    patch.object(engine.config_auth, "load_config", return_value={"spreadsheet_id": "book", "folder_key": "folder"}),
    patch.object(engine.config_auth, "get_access_token", return_value="fixture"),
    patch.object(engine.docx_fill, "load_mapping", return_value={"individual": {"output_folder_key": "folder_key"}}),
    patch.object(engine.ledger, "ensure_schema", return_value={}),
    patch.object(engine.ledger, "read_rows", return_value=([], [row])),
    patch.object(engine.config_auth, "gapi_get", return_value=file),
    patch.object(engine.ledger, "clear_finalization_pdf") as clear,
    patch.object(engine.ledger, "bind_finalization") as bind,
):
    with patch.object(sys, "argv", [*args, "--dry-run"]):
        assert engine.main() == 0
    clear.assert_not_called()
    with patch.object(sys, "argv", [*args, "--approval-sha256", "a" * 64]):
        assert engine.main() == (1 if LEGACY else 0)
    clear.assert_not_called()
    with patch.object(sys, "argv", [*args, "--cleanup-completed"]):
        assert engine.main() == (1 if LEGACY else 0)
    if LEGACY:
        clear.assert_not_called()
    else:
        clear.assert_called_once_with("fixture", "book", stored, "fixture")
    bind.assert_not_called()
""".replace("PROGRESS", repr(str(tmp_path))).replace("LEGACY", repr(legacy)))
    assert proc.returncode == 0, proc.stderr
    label = "旧版で完了 " if legacy else ""
    assert proc.stdout.count(f"row2: {label}https://drive.google.com/file/d/fixture/view") == (1 if legacy else 3)
    assert f"PDF approval_sha256={'b' * 64}" in proc.stdout
    assert ("共有証跡" if legacy else "指定した承認値と異なります") in proc.stdout


def test_ambiguous_slack_post_cannot_be_repeated_by_a_fast_clock():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import engine
import slack_notify
url = "https://drive.google.com/file/d/fixture/view"
with (
    patch("time.time", return_value=1180),
    patch.object(slack_notify, "has_finalization_reply", return_value=False),
    patch.object(slack_notify, "post") as post,
    patch.object(engine.render, "set_pdf_share_state") as save,
):
    result = engine._share_approved_pdf({}, "token", "10", "fixture", url, "a" * 64, "posting:1000")
    assert result["status"] == "needs-input"
    post.assert_not_called()
    save.assert_not_called()
""")
    assert proc.returncode == 0, proc.stderr


@pytest.mark.parametrize("starting_state", ["pending", "posting"])
def test_finalize_logs_unavailable_slack_credentials_and_allows_verified_posted_recovery(tmp_path, starting_state):
    proc = _run_local("""
import json
import sys
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, "lib")
import engine
from keychain_get_secret import KeychainError
import slack_common
import slack_notify
row = {"_row_number": 2, "ステータス": "draft", "作成指示（◯で発火）": "◯",
       "契約書URL（自動記入）": "https://docs.google.com/document/d/draft/edit", "Slack_メッセージTS": "12.3"}
cfg = {"spreadsheet_id": "book", "slack_channel": "channel", "folder_key": "folder"}
mapping = {"individual": {"output_folder_key": "folder_key"}}
preview = {"token": "fixture", "dry_run": True, "cfg": cfg, "t_key": "individual", "title": "個人", "mapping": mapping}
with (
    patch.object(engine.config_auth, "load_config", return_value=cfg),
    patch.object(engine.config_auth, "get_access_token", return_value="fixture"),
    patch.object(engine.docx_fill, "load_mapping", return_value=mapping),
    patch.object(engine.ledger, "ensure_schema", return_value={}),
    patch.object(engine.ledger, "read_rows", return_value=([], [row])),
    patch.object(engine.ledger, "bind_finalization", return_value=nullcontext({})),
    patch.object(engine.ledger, "writeback_finalization") as writeback,
    patch.object(engine.ledger, "reserve_finalization_pdf", return_value="fixture"),
    patch.object(engine.ledger, "clear_finalization_pdf"),
    patch.object(engine, "_approved_ledger_header", return_value=["ステータス"]),
    patch.object(engine.render, "draft_version", return_value="16"),
    patch.object(engine.render, "load_finalized_pdf", return_value=START),
    patch.object(engine.render, "find_finalized_pdf", return_value="fixture"),
    patch.object(engine.render, "set_pdf_share_state") as state,
    patch.object(engine, "_mark_pdf_shared") as mark,
    patch.object(slack_common, "credential_ref", return_value=("fixture", "fixture")),
    patch.object(slack_common.kc, "get_secret", side_effect=KeychainError("incomplete")),
    patch.object(slack_notify.urllib.request, "urlopen", side_effect=AssertionError("network")),
    patch.object(slack_notify, "post", wraps=slack_notify.post) as post,
):
    approval = engine._handle_finalize(preview, row)["approval_sha256"]
    args = ["engine", "--phase", "finalize", "--type", "individual", "--row", "2",
            "--approval-sha256", approval, "--progress-dir", PROGRESS]
    with patch.object(sys, "argv", args):
        assert engine.main() == 1
    recorded = (Path(PROGRESS) / "run-contract-finalize-intermediate.jsonl").read_text()
    assert ("トークンを取得できません" if START == "pending" else "返信一覧を確認できません") in recorded
    writeback.assert_not_called()
    state.assert_not_called()
    with patch.object(sys, "argv", [*args, "--confirm-slack-posted", "fixture"]):
        assert engine.main() == 0
    mark.assert_called_once_with("fixture", "fixture", approval, "manual_confirmation")
    state.assert_not_called()
    writeback.assert_called_once()
    lines = (Path(PROGRESS) / "run-contract-finalize-intermediate.jsonl").read_text().splitlines()
    assert json.loads(lines[-1])["slack_share_confirmations"] == [
        {"row": 2, "type": "個人", "file_id": "fixture", "source": "manual_confirmation"}]
    post.assert_not_called()
""".replace("PROGRESS", repr(str(tmp_path))).replace("START", repr(starting_state)))
    assert proc.returncode == 0, proc.stderr
    assert "needs-input" in proc.stdout and "完了 0/1" in proc.stdout


def test_manual_posted_confirmation_advances_a_pending_pdf_without_sending():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import engine
import slack_notify
url = "https://drive.google.com/file/d/fixture/view"
with (
    patch.object(engine.render, "set_pdf_share_state") as set_state,
    patch.object(engine, "_mark_pdf_shared") as mark,
    patch.object(slack_notify, "has_finalization_reply", return_value=False) as find,
    patch.object(slack_notify, "post") as post,
):
    result = engine._share_approved_pdf({"slack_channel": "channel"}, "drive-token", "12.3",
                                       "fixture", url, "b" * 64, "pending", "sent")
    assert result is None, result
    find.assert_called_once_with({"slack_channel": "channel"}, "12.3", url)
    mark.assert_called_once_with("drive-token", "fixture", "b" * 64, "manual_confirmation")
    set_state.assert_not_called()
    post.assert_not_called()
""")
    assert proc.returncode == 0, proc.stderr


def test_unfinished_pdf_requires_matching_approval_even_when_it_has_no_share_state():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import render
pdf = {"id": "file", "mimeType": "application/pdf", "parents": ["folder"],
       "appProperties": {"contractFinalization": "b" * 64}}
with patch.object(render.config_auth, "gapi_get", return_value=pdf):
    assert render.load_finalized_pdf("token", "file", "folder", "b" * 64) == "legacy"
    try:
        render.load_finalized_pdf("token", "file", "folder", "a" * 64)
    except ValueError:
        pass
    else:
        raise AssertionError("wrong approval attached to an unfinished PDF")
""")
    assert proc.returncode == 0, proc.stderr


def test_ambiguous_pdf_reservation_is_rejected():
    proc = _run_local("""
import json
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import ledger
approval = "a" * 64
rows = [{"developerMetadata": {"metadataId": index, "metadataKey": f"contract-finalization-pdf:{approval}",
         "metadataValue": json.dumps({"approval": approval, "file_id": f"pdf-{index}"})}} for index in (1, 2)]
with patch.object(ledger, "_pdf_metadata_at", return_value=None), patch.object(
        ledger.config_auth, "gapi_send", return_value={"matchedDeveloperMetadata": rows}):
    try:
        ledger._find_pdf_reservation("token", "book", approval)
    except ValueError:
        pass
    else:
        raise AssertionError("ambiguous PDF reservation was selected")
""")
    assert proc.returncode == 0, proc.stderr


def test_pdf_reservation_handles_collisions_and_reclaims_only_the_completed_approval():
    proc = _run_local("""
import json
import sys
from unittest.mock import Mock, patch
sys.path.insert(0, "lib")
import ledger
approval = "a" * 64
other = "a" * 7 + "b" * 57
legacy_id = int(approval[:7], 16) + (1 << 28) + 1
first_new_id = (1 << 30) + int(approval[:16], 16) % (1 << 30)
rows = {
    legacy_id: {"metadataId": legacy_id, "metadataKey": "contract-finalization-pdf",
                "metadataValue": json.dumps({"approval": other, "file_id": "old-id"})},
    first_new_id: {"metadataId": first_new_id, "metadataKey": "unrelated", "metadataValue": "data"},
}
def get(url, token):
    metadata_id = int(url.rsplit("/", 1)[1])
    if metadata_id not in rows:
        raise ledger.config_auth.GoogleAPIError("GET", 404, b"absent")
    return rows[metadata_id]
def send(url, token, json_body):
    if url.endswith(":search"):
        key = json_body["dataFilters"][0]["developerMetadataLookup"]["metadataKey"]
        return {"matchedDeveloperMetadata": [{"developerMetadata": row} for row in rows.values()
                                             if row["metadataKey"] == key]}
    request = json_body["requests"][0]
    if "createDeveloperMetadata" in request:
        row = request["createDeveloperMetadata"]["developerMetadata"]
        assert row["metadataId"] not in rows
        rows[row["metadataId"]] = row
    else:
        lookup = request["deleteDeveloperMetadata"]["dataFilter"]["developerMetadataLookup"]
        assert rows[lookup["metadataId"]]["metadataValue"] == lookup["metadataValue"]
        assert rows[lookup["metadataId"]]["metadataKey"] == lookup["metadataKey"]
        del rows[lookup["metadataId"]]
allocate = Mock(return_value="new-id")
with patch.object(ledger.config_auth, "gapi_get", side_effect=get), patch.object(ledger.config_auth, "gapi_send", side_effect=send):
    assert ledger.reserve_finalization_pdf("token", "book", other, allocate) == "old-id"
    assert ledger.reserve_finalization_pdf("token", "book", approval, allocate) == "new-id"
    assert len(rows) == 3
    # A previously occupied candidate is now free. Look up the entire approval before allocating.
    del rows[first_new_id]
    assert ledger.reserve_finalization_pdf("token", "book", approval, allocate) == "new-id"
    allocate.assert_called_once()
    ledger.clear_finalization_pdf("token", "book", approval, "different-id")
    assert len(rows) == 2
    ledger.clear_finalization_pdf("token", "book", approval, "new-id")
    assert set(rows) == {legacy_id}
""")
    assert proc.returncode == 0, proc.stderr


def test_finalization_writeback_targets_the_bound_row_after_reordering():
    proc = _run_local("""
import sys
from unittest.mock import patch
sys.path.insert(0, "lib")
import ledger
header = ["案件No", "PDF_URL", "ステータス", "更新日時"]
row_filter = {"developerMetadataLookup": {"metadataId": 12, "metadataKey": "contract-finalizing"}}
with patch.object(ledger.config_auth, "gapi_send", return_value={"totalUpdatedRows": 1}) as send:
    ledger.writeback_finalization("token", "book", header, row_filter,
                                  {"PDF_URL": "pdf", "ステータス": "completed", "更新日時": "date"})
url = send.call_args.args[0]
assert url.endswith("/values:batchUpdateByDataFilter")
assert send.call_args.kwargs["json_body"]["data"] == [
    {"dataFilter": row_filter, "values": [[None, "pdf", "completed", "date"]]}
]
""")
    assert proc.returncode == 0, proc.stderr


def test_finalize_removes_yellow_from_body_links_and_headers_only():
    proc = _run_local("""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile
sys.path.insert(0, "lib")
from docx_fill import export_without_yellow
part = ('<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:hyperlink><w:r><w:rPr><w:highlight w:val="yellow"/></w:rPr>'
        '<w:t>契約</w:t></w:r></w:hyperlink>'
        '<w:r><w:rPr><w:highlight w:val="cyan"/></w:rPr></w:r></w:p>')
with TemporaryDirectory() as directory:
    original = Path(directory) / "original.docx"
    cleaned = Path(directory) / "cleaned.docx"
    with zipfile.ZipFile(original, "w") as archive:
        archive.writestr("word/document.xml", part)
        archive.writestr("word/header1.xml", part)
        archive.writestr("word/media/image.png", b"fixture")
    export_without_yellow(original, cleaned)
    with zipfile.ZipFile(cleaned) as archive:
        for name in ("word/document.xml", "word/header1.xml"):
            xml = archive.read(name).decode()
            assert 'w:val="yellow"' not in xml
            assert 'w:val="cyan"' in xml and '契約' in xml
        assert archive.read("word/media/image.png") == b"fixture"
""")
    assert proc.returncode == 0, proc.stderr
