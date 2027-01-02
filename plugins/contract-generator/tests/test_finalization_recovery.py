"""Slack の照合結果と、本文を読めなかった Google HTTP 応答の回帰検証。"""
import _socket
import ctypes
import http.client
import importlib
import inspect
import io
import json
import multiprocessing
import os
import socket
import subprocess
import sys
import threading
from pathlib import Path
from unittest.mock import Mock
from urllib.error import HTTPError

import pytest


LIB = Path(__file__).resolve().parents[1] / "lib"


@pytest.fixture
def contract_lib(monkeypatch):
    monkeypatch.syspath_prepend(str(LIB))


# 試験の世界の閉じ方。外へ出る操作 (network と子の process と native code の呼び出し) を、関数の差し替えでは
# なく interpreter の監査の event (sys.addaudithook) で止める。関数の差し替えは差し替えた層しか塞がず、その下の
# 層 (_socket、os.system、ctypes、_posixsubprocess) を呼ぶと素通りした。監査の event は、どの層から呼んでも
# interpreter の中の 1 か所で出る。
#
# Python 3.11 の監査の event の一覧 ("Audit events table") のうち、外へ出るもの。高い層の event
# (http.client.connect、urllib.Request、smtplib.connect、webbrowser.open など) は、どれもこの下の名前解決・
# 接続・子の process の event を通るので並べない。
OUTWARD_EVENTS = frozenset({
    # network: 名前解決、接続、送信、受ける口を開く
    "socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr", "socket.getnameinfo",
    "socket.connect", "socket.sendto", "socket.sendmsg", "socket.bind",
    # 子の process (os.spawn*、os.popen、pty.fork も、このどれかを通る)
    "subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork", "os.forkpty",
    "os.startfile", "_winapi.CreateProcess",
    # native code: 読み込みと関数の取り出し
    "ctypes.dlopen", "ctypes.dlsym", "ctypes.dlsym/handle", "ctypes.call_function",
    "sqlite3.enable_load_extension", "sqlite3.load_extension",
})
# 監査の event を出さずに外へ出る入口を持つ native の module (3.11 で確かめた)。
#   _posixsubprocess: fork_exec が子の process を起こす。multiprocessing の spawn と resource tracker が使う。
#   _ctypes: 取り出し済みの関数 (CFuncPtr) を呼んでも event は出ない (ctypes.call_function は内部の関数だけが出す)。
# 読み込まれていなければ、seal の中の読み込みを import の event で止める。読み込み済みなら、呼び出し口を
# 止める代わりに替える (_OutwardSeal.eventless_entries)。
EVENTLESS_MODULES = ("_posixsubprocess", "_ctypes")


class _OutwardSeal:
    """外へ出る操作を監査の event で止める。hook は process から外せないので 1 度だけ入れ、flag で効かせる。

    flag は process 全体の 1 つの値にする。contextvar は試験が起こした thread に引き継がれない
    (threading.Thread も ThreadPoolExecutor も context を写さない) ので、thread から外へ出る経路が開く。
    flag を下ろしている間 (この file の外の試験) は、hook も代わりの入口も何もしない。
    """

    def __init__(self):
        self.active = False
        self.reached = []
        sys.addaudithook(self._audit)

    def stop(self, name):
        self.reached.append(name)
        raise AssertionError(f"試験が {name} に届いた (偽物を通らない外部への呼び出し)")

    def _audit(self, event, args):
        if not self.active:
            return
        if event in OUTWARD_EVENTS:
            self.stop(event)
        if event == "import" and args[0] in EVENTLESS_MODULES:
            self.stop(f"import {args[0]}")

    def guarded(self, name, original):
        """event の無い入口の代わり。seal の間は引数を見る前に止め、外では元の入口をそのまま呼ぶ。"""
        def call(*args, **kwargs):
            if self.active:
                self.stop(name)
            return original(*args, **kwargs)
        return call

    def eventless_entries(self):
        """読み込み済みの event の無い入口を、(持ち主, 属性の名前, 代わり) の一覧で返す。

        - _posixsubprocess の関数は、module の属性と、読み込み済みの module が持つ別名の両方を替える
          (3.11 の subprocess は ``from _posixsubprocess import fork_exec as _fork_exec`` で別名を持つ)。
        - ctypes の関数は、今ある関数の型 (CFuncPtr の subclass) すべての ``__call__`` を替える。
          seal の前に取り出しておいた関数も、これで止まる。
        """
        entries = []
        posix = sys.modules.get("_posixsubprocess")
        if posix is not None:
            originals = {id(value): (name, value) for name, value in vars(posix).items()
                         if not name.startswith("_") and callable(value)}
            stand_ins = {key: self.guarded(f"_posixsubprocess.{name}", value)
                         for key, (name, value) in originals.items()}
            for module in list(sys.modules.values()):
                namespace = getattr(module, "__dict__", None)
                if not isinstance(namespace, dict):
                    continue
                for name, value in list(namespace.items()):
                    if id(value) in originals and originals[id(value)][1] is value:
                        entries.append((module, name, stand_ins[id(value)]))
        base = getattr(sys.modules.get("_ctypes"), "CFuncPtr", None)
        pending, seen = list(base.__subclasses__()) if base is not None else [], set()
        while pending:
            kind = pending.pop()
            if id(kind) in seen:
                continue
            seen.add(id(kind))
            pending.extend(kind.__subclasses__())
            entries.append((kind, "__call__", self.guarded("_ctypes.CFuncPtr.__call__", kind.__call__)))
        return entries


_SEAL = _OutwardSeal()
# seal の前に取り出しておいた native の関数 (event を出さない経路の試験に使う。取り出すだけで呼ばない)。
_LIBC_SYSTEM = ctypes.CDLL(None).system


@pytest.fixture(autouse=True)
def no_transport(monkeypatch):
    """どの試験も外へ出ない。偽物を通らない呼び出しが外へ出ようとしたら、監査の event でその場で止める。

    止めた呼び出しは返す一覧に残る。試験の中で止めた例外が握りつぶされても、試験が確かめずに一覧に残した
    呼び出しは、試験の終わりに落とす。
    """
    for owner, name, stand_in in _SEAL.eventless_entries():
        monkeypatch.setattr(owner, name, stand_in)
    _SEAL.reached = reached = []
    _SEAL.active = True
    try:
        yield reached
    finally:
        _SEAL.active = False
    assert reached == [], f"止めた外部への呼び出しを試験が確かめていない: {reached}"


@pytest.mark.parametrize("observed", ["found", "missing", "unavailable"])
def test_pending_pdf_checks_slack_before_recording_confirmation(contract_lib, monkeypatch, tmp_path, observed):
    import engine
    import goal_seek_log
    import slack_notify

    config = {"slack_channel": "fixture"}
    url = "https://drive.google.com/file/d/fixture/view"
    calls = Mock()
    if observed == "unavailable":
        calls.find.side_effect = OSError("fixture Slack read failure")
    else:
        calls.find.return_value = observed == "found"
    monkeypatch.setattr(slack_notify, "has_finalization_reply", calls.find)
    monkeypatch.setattr(slack_notify, "post", calls.post)
    monkeypatch.setattr(engine, "_mark_pdf_shared", calls.save)
    monkeypatch.setattr(engine.render, "set_pdf_share_state", calls.state)
    monkeypatch.setattr(engine.render, "find_finalized_pdf", lambda *args: "fixture")
    monkeypatch.setattr(engine.render, "load_finalized_pdf", lambda *args: "pending")
    monkeypatch.setattr(engine.render, "draft_version", lambda *args: "16")
    monkeypatch.setattr(engine, "_approved_ledger_header", lambda *args: ["ステータス"])
    monkeypatch.setattr(engine.ledger, "writeback_finalization", Mock())
    monkeypatch.setattr(engine.ledger, "clear_finalization_pdf", Mock())

    ctx = {"cfg": config, "token": "token", "slack_recovery": ("sent", "fixture")}
    scope = {"spreadsheet": "book", "draft_id": "draft", "draft_version": "16", "folder": "folder", "thread_ts": "10"}
    report = engine._publish_approved_draft(ctx, {"_row_number": 2}, {}, scope, "a" * 64)
    source = "slack_reply" if observed == "found" else "manual_confirmation"
    assert report["status"] == "completed"
    assert [call[0] for call in calls.mock_calls] == ["find", "save"]
    calls.find.assert_called_once_with(config, "10", url)
    calls.save.assert_called_once_with("token", "fixture", "a" * 64, source)

    goal_seek_log.record_iteration("run-contract-finalize", [{**report, "type": "個人"}], tmp_path, False)
    entry = json.loads((tmp_path / "run-contract-finalize-intermediate.jsonl").read_text(encoding="utf-8"))
    assert entry["slack_share_confirmations"] == [{"row": 2, "type": "個人", "file_id": "fixture", "source": source}]


def _recorded_confirmations(goal_seek_log, report, progress_dir):
    goal_seek_log.record_iteration("run-contract-finalize", [{**report, "type": "個人"}], progress_dir, False)
    lines = (progress_dir / "run-contract-finalize-intermediate.jsonl").read_text(encoding="utf-8").splitlines()
    return json.loads(lines[-1]).get("slack_share_confirmations", [])


@pytest.mark.parametrize("observed", ["found", "missing"])
def test_a_ledger_change_after_sharing_keeps_the_share_evidence(contract_lib, monkeypatch, tmp_path, observed):
    """共有を確かめた後で台帳の行が変わっても、確かめた根拠は結果と記録の両方に残る。"""
    import engine
    import goal_seek_log
    import slack_common
    import slack_notify

    calls = Mock()
    calls.find.return_value = observed == "found"
    monkeypatch.setattr(slack_notify, "has_finalization_reply", calls.find)
    monkeypatch.setattr(slack_common, "slack_token", calls.token)
    monkeypatch.setattr(slack_notify, "post", calls.post)
    monkeypatch.setattr(engine, "_mark_pdf_shared", calls.save)
    monkeypatch.setattr(engine.render, "find_finalized_pdf", lambda *args: "fixture")
    monkeypatch.setattr(engine.render, "load_finalized_pdf", lambda *args: "pending")
    monkeypatch.setattr(engine.render, "draft_version", lambda *args: "16")
    # 共有の前の 2 回の照合は通り、共有の後の照合で行が変わったことにする。
    monkeypatch.setattr(engine, "_approved_ledger_header", Mock(side_effect=[["ステータス"], ["ステータス"], None]))
    monkeypatch.setattr(engine.ledger, "writeback_finalization", calls.writeback)
    monkeypatch.setattr(engine.ledger, "clear_finalization_pdf", calls.clear)

    ctx = {"cfg": {"slack_channel": "fixture"}, "token": "token", "slack_recovery": ("sent", "fixture")}
    scope = {"spreadsheet": "book", "draft_id": "draft", "draft_version": "16", "folder": "folder", "thread_ts": "10"}
    report = engine._publish_approved_draft(ctx, {"_row_number": 2}, {}, scope, "a" * 64)

    source = "slack_reply" if observed == "found" else "manual_confirmation"
    evidence = {"file_id": "fixture", "source": source}
    assert report == {"row": 2, "status": "stale-preview", "note": "共有後に台帳の対象行が変わりました",
                      "slack_share_confirmation": evidence}
    calls.save.assert_called_once_with("token", "fixture", "a" * 64, source)
    calls.writeback.assert_not_called()
    calls.clear.assert_not_called()
    calls.post.assert_not_called()
    calls.token.assert_not_called()
    assert _recorded_confirmations(goal_seek_log, report, tmp_path) == [{"row": 2, "type": "個人", **evidence}]


class _FakeDrive:
    """1 つの確定 PDF だけを持つ Drive。PATCH は送った鍵だけを上書きする (Drive の appProperties と同じ)。"""

    def __init__(self, render, approval, properties):
        self.render = render
        self.file = {"id": "fixture", "mimeType": render.PDF_MIME, "parents": ["folder"], "trashed": False,
                     "appProperties": {"contractFinalization": approval, **properties}}
        self.patches = []

    def get(self, url, token, params=None, raw=False):
        assert not raw
        if url == self.render.DRIVE:
            found = f"value='{self.file['appProperties']['contractFinalization']}'" in params["q"]
            return {"files": [{"id": "fixture"}] if found else []}
        assert url == f"{self.render.DRIVE}/fixture"
        return json.loads(json.dumps(self.file))

    def send(self, url, token, method="POST", json_body=None, raw_body=None, content_type=None):
        assert (url, method) == (f"{self.render.DRIVE}/fixture?supportsAllDrives=true", "PATCH")
        self.patches.append(json_body["appProperties"])
        self.file["appProperties"].update(json_body["appProperties"])
        return {}


@pytest.mark.parametrize("observed", ["found", "missing"])
def test_share_evidence_survives_a_failure_after_the_pdf_is_marked_sent(contract_lib, monkeypatch, tmp_path, observed):
    """sent の後で台帳の書き戻しが失敗しても、次の実行の完了の記録に共有を確かめた根拠が載る。"""
    import config_auth
    import engine
    import goal_seek_log
    import slack_common
    import slack_notify

    approval = "a" * 64
    drive = _FakeDrive(engine.render, approval, {"contractShare": "pending"})
    calls = Mock()
    calls.find.return_value = observed == "found"
    calls.writeback.side_effect = [OSError("fixture ledger write failure"), None]
    monkeypatch.setattr(config_auth, "gapi_get", drive.get)
    monkeypatch.setattr(config_auth, "gapi_send", drive.send)
    monkeypatch.setattr(slack_notify, "has_finalization_reply", calls.find)
    monkeypatch.setattr(slack_notify, "post", calls.post)
    monkeypatch.setattr(slack_common, "slack_token", calls.token)
    monkeypatch.setattr(engine.render, "draft_version", lambda *args: "16")
    monkeypatch.setattr(engine, "_approved_ledger_header", lambda *args: ["ステータス"])
    monkeypatch.setattr(engine.ledger, "reserve_finalization_pdf", lambda token, book, sha, choose: choose())
    monkeypatch.setattr(engine.ledger, "writeback_finalization", calls.writeback)
    monkeypatch.setattr(engine.ledger, "clear_finalization_pdf", calls.clear)
    scope = {"spreadsheet": "book", "draft_id": "draft", "draft_version": "16", "folder": "folder", "thread_ts": "10"}

    # 1 回目: 共有を確かめて sent にした後で書き戻しが失敗し、結果は返らない (記録もされない)。
    first = {"cfg": {"slack_channel": "fixture"}, "token": "token", "slack_recovery": ("sent", "fixture")}
    with pytest.raises(OSError, match="fixture ledger write failure"):
        engine._publish_approved_draft(first, {"_row_number": 2}, {}, scope, approval)
    source = "slack_reply" if observed == "found" else "manual_confirmation"
    assert drive.patches == [{"contractFinalization": approval, "contractShare": "sent",
                              engine.SHARE_SOURCE_KEY: source}]

    # 2 回目: 確認の指定なしで再実行すると sent から完了し、PDF に残した根拠が結果と記録に戻る。
    second = {"cfg": {"slack_channel": "fixture"}, "token": "token"}
    report = engine._publish_approved_draft(second, {"_row_number": 2}, {}, scope, approval)
    evidence = {"file_id": "fixture", "source": source}
    assert report == {"row": 2, "status": "completed", "pdf_url": "https://drive.google.com/file/d/fixture/view",
                      "slack_share_confirmation": evidence}
    calls.find.assert_called_once()
    calls.post.assert_not_called()
    calls.token.assert_not_called()
    assert len(drive.patches) == 1
    calls.clear.assert_called_once_with("token", "book", approval, "fixture")
    assert _recorded_confirmations(goal_seek_log, report, tmp_path) == [{"row": 2, "type": "個人", **evidence}]


@pytest.mark.parametrize("properties", [
    {"contractShare": "sent"},
    {"contractShare": "sent", "contractShareSource": "fixture-unknown-source"},
], ids=["automatic-post", "unknown-source"])
def test_a_sent_pdf_without_a_known_source_reports_no_share_evidence(contract_lib, monkeypatch, tmp_path, properties):
    """自動投稿で sent にした PDF や、知らない根拠の PDF からは、確かめた根拠を作らない。"""
    import config_auth
    import engine
    import goal_seek_log
    import slack_common
    import slack_notify

    approval = "a" * 64
    drive = _FakeDrive(engine.render, approval, properties)
    calls = Mock()
    monkeypatch.setattr(config_auth, "gapi_get", drive.get)
    monkeypatch.setattr(config_auth, "gapi_send", drive.send)
    monkeypatch.setattr(slack_notify, "has_finalization_reply", calls.find)
    monkeypatch.setattr(slack_notify, "post", calls.post)
    monkeypatch.setattr(slack_common, "slack_token", calls.token)
    monkeypatch.setattr(engine.render, "draft_version", lambda *args: "16")
    monkeypatch.setattr(engine, "_approved_ledger_header", lambda *args: ["ステータス"])
    monkeypatch.setattr(engine.ledger, "reserve_finalization_pdf", lambda token, book, sha, choose: choose())
    monkeypatch.setattr(engine.ledger, "writeback_finalization", calls.writeback)
    monkeypatch.setattr(engine.ledger, "clear_finalization_pdf", calls.clear)
    scope = {"spreadsheet": "book", "draft_id": "draft", "draft_version": "16", "folder": "folder", "thread_ts": "10"}

    ctx = {"cfg": {"slack_channel": "fixture"}, "token": "token"}
    report = engine._publish_approved_draft(ctx, {"_row_number": 2}, {}, scope, approval)
    assert report == {"row": 2, "status": "completed", "pdf_url": "https://drive.google.com/file/d/fixture/view"}
    calls.find.assert_not_called()
    calls.post.assert_not_called()
    calls.token.assert_not_called()
    assert drive.patches == []
    assert _recorded_confirmations(goal_seek_log, report, tmp_path) == []


# 共有の後に外部へ出る操作は engine.AfterSharing に集めてある。試験は一覧を境界から取り (コードを読んで
# 推し量らない)、境界の外から外部の module に触れる呼び出しを、外部の module の公開関数をすべて差し替えて捕まえる。
ADAPTER_MODULES = ("ledger", "render", "config_auth", "slack_notify", "slack_common", "slack_poll",
                   "keychain_get_secret")


def _boundary_operations():
    """失敗を注入する操作の一覧。engine の境界 (AfterSharing.OPERATIONS) から取る。"""
    sys.path.insert(0, str(LIB))
    try:
        import engine
    finally:
        sys.path.remove(str(LIB))
    return engine.AfterSharing.OPERATIONS


AFTER_SHARING = _boundary_operations()


def _adapter_functions():
    """外部の module が自分で定義した公開関数を、差し替える前の姿で返す。"""
    found = {}
    for module_name in ADAPTER_MODULES:
        module = importlib.import_module(module_name)
        for name, value in vars(module).items():
            if not name.startswith("_") and inspect.isfunction(value) and value.__module__ == module_name:
                found[(module, name)] = value
    return found

RERUN_CALLS = {
    "completed": {
        "render.finalized_pdf_properties", "ledger.clear_finalization_pdf", "ledger.release_completed_finalization",
        "ledger.release_finalization", "ledger.finalization_metadata_id", "config_auth.gapi_get", "config_auth.gapi_send",
    },
    "draft": {
        "render.draft_version", "ledger.idempotency_key", "ledger.bind_finalization", "ledger.finalization_metadata_id",
        "ledger.reserve_finalization_pdf", "ledger.read_finalization_row", "render.find_finalized_pdf",
        "render.load_finalized_pdf", "render.finalized_pdf_properties", "config_auth.gapi_get", "config_auth.gapi_send",
    },
}


class _SharingGuard:
    """共有の後の外部への呼び出しを、AfterSharing のどの操作の中で起きたかと一緒に記録する。

    外部の module の公開関数をすべて差し替え、engine の中の別名 (``from x import y as z``) も差し替える。
    helper を重ねた呼び出しは差し替えた関数に、属性に入れた関数のように差し替えが届かない呼び出しも本体が
    外部の module の関数か通信の口に必ず届くので、そこで捕まる。境界の外からの呼び出しは outside に残して止める。
    """

    def __init__(self, shared):
        self.shared = shared
        self.rerun = None
        self.rerun_calls = []
        self.running = []       # 走っている AfterSharing の操作
        self.operations = []    # 共有の後に走った AfterSharing の操作
        self.calls = []         # 共有の後の外部への呼び出し (どの操作の中か, 呼んだ関数)
        self.outside = []       # 境界の外から外部の module に触れた呼び出し

    def watching(self):
        return self.shared()

    def adapter(self, label, current):
        def call(*args, **kwargs):
            if self.watching():
                if self.running:
                    self.calls.append((self.running[-1], label))
                elif self.rerun is not None and label in RERUN_CALLS[self.rerun]:
                    self.rerun_calls.append(label)
                else:
                    self.outside.append(label)
                    raise AssertionError(f"共有の後に AfterSharing の外から {label} を呼んだ")
            return current(*args, **kwargs)
        return call

    def operation(self, name, method, failing, when):
        def call(boundary, *args, **kwargs):
            watched = self.watching()
            if watched:
                self.operations.append(name)
            fails = watched and self.rerun is None and name == failing
            if fails and when == "before":
                raise OSError(f"fixture failure in {name}")
            self.running.append(name)
            try:
                result = method(boundary, *args, **kwargs)
            finally:
                self.running.pop()
            if fails:  # 外部では終わったが、その応答を受け取れなかった
                raise OSError(f"fixture failure in {name}")
            return result
        return call


class _Ledger:
    """1 行だけの台帳。書き戻しは行を completed にし、予約の掃除は記録して成功を返す。"""

    HEADER = ["ステータス", "PDF_URL", "更新日時"]

    def __init__(self, row):
        self.row = dict(row)
        self.cleared = []
        self.lock = None
        self.releases = []
        self.release_failure = None

    def read(self, token, book, title, row_filter):
        return list(self.HEADER), {key: value for key, value in self.row.items() if key != "_row_number"}

    def writeback(self, token, book, header, row_filter, updates):
        self.row.update(updates)

    def clear(self, token, book, approval, file_id):
        self.cleared.append(file_id)
        return True

    def get(self, url, token, **kwargs):
        import config_auth
        import ledger

        if url == f"{ledger.SHEETS_API}/book":
            return {"sheets": [{"properties": {"title": "個人", "sheetId": 4}}]}
        assert url == f"{ledger.SHEETS_API}/book/developerMetadata/{ledger.finalization_metadata_id('draft')}"
        if self.lock is None:
            raise config_auth.GoogleAPIError("GET", 404, b"fixture: no lock")
        return self.lock

    def send(self, url, token, *, json_body):
        import ledger

        assert url == f"{ledger.SHEETS_API}/book:batchUpdate"
        request, = json_body["requests"]
        if "createDeveloperMetadata" in request:
            assert self.lock is None
            self.lock = request["createDeveloperMetadata"]["developerMetadata"]
        else:
            lookup = request["deleteDeveloperMetadata"]["dataFilter"]["developerMetadataLookup"]
            self.releases.append(lookup)
            failure, self.release_failure = self.release_failure, None
            if failure == "before":
                raise OSError("fixture failure in release_lock")
            if self.lock and all(self.lock.get(k) == v for k, v in lookup.items()):
                self.lock = None
            if failure == "after":
                raise OSError("fixture failure in release_lock")
        return {}



def _finalize_world(engine, monkeypatch, observed, failing=None, when="before"):
    """確定の 1 回目を、PDF を sent にした後の境界の操作 `failing` で止める (`when` は外部の処理の前か後か)。

    止める操作が無ければ最後まで進む。外部の module の公開関数は、偽物も含めてすべて guard を通す。
    """
    import config_auth
    import slack_common
    import slack_notify

    pristine = _adapter_functions()
    ctx = {"token": "token", "t_key": "individual", "title": "個人", "dry_run": True,
           "mapping": {"individual": {"output_folder_key": "individual_folder"}},
           "cfg": {"spreadsheet_id": "book", "individual_folder": "folder", "slack_channel": "channel"}}
    ledger = _Ledger({"_row_number": 2, "契約書URL（自動記入）": "https://docs.google.com/document/d/draft/edit",
                      "Slack_メッセージTS": "12.3"})
    monkeypatch.setattr(engine.render, "draft_version", lambda *args: "16")
    approval = engine._handle_finalize(ctx, ledger.row)["approval_sha256"]
    drive = _FakeDrive(engine.render, approval, {"contractShare": "pending"})
    calls = Mock()
    calls.find.return_value = observed == "found"
    def get(url, token, **kwargs):
        return (ledger.get if url.startswith(engine.ledger.SHEETS_API) else drive.get)(url, token, **kwargs)

    def send(url, token, **kwargs):
        return (ledger.send if url.startswith(engine.ledger.SHEETS_API) else drive.send)(url, token, **kwargs)

    monkeypatch.setattr(config_auth, "gapi_get", get)
    monkeypatch.setattr(config_auth, "gapi_send", send)
    monkeypatch.setattr(slack_notify, "has_finalization_reply", calls.find)
    monkeypatch.setattr(slack_notify, "post", calls.post)
    monkeypatch.setattr(slack_common, "slack_token", calls.token)
    monkeypatch.setattr(engine.ledger, "reserve_finalization_pdf", lambda token, book, sha, choose: choose())
    monkeypatch.setattr(engine.ledger, "read_finalization_row", ledger.read)
    monkeypatch.setattr(engine.ledger, "writeback_finalization", ledger.writeback)
    monkeypatch.setattr(engine.ledger, "clear_finalization_pdf", ledger.clear)

    guard = _SharingGuard(lambda: drive.file["appProperties"].get("contractShare") == "sent")
    if failing == "release_lock":
        ledger.release_failure = when
        failing = None
    guarded = {}
    for (module, name), original in pristine.items():
        guarded[original] = guard.adapter(f"{module.__name__}.{name}", getattr(module, name))
        monkeypatch.setattr(module, name, guarded[original])
    for name, value in list(vars(engine).items()):
        if inspect.isfunction(value) and value in guarded:  # engine の中の別名 (from x import y as z)
            monkeypatch.setattr(engine, name, guarded[value])
    for name in AFTER_SHARING:
        monkeypatch.setattr(engine.AfterSharing, name,
                            guard.operation(name, getattr(engine.AfterSharing, name), failing, when))

    ctx.update(dry_run=False, approval_sha256=approval, slack_recovery=("sent", "fixture"))
    return ctx, ledger, drive, calls, guard


def test_the_boundary_lists_every_operation_it_defines(contract_lib):
    """AfterSharing のメソッドと OPERATIONS が一致する (一覧に無い操作を境界に足せない)。"""
    import engine

    defined = [name for name, value in vars(engine.AfterSharing).items()
               if not name.startswith("_") and inspect.isfunction(value)]
    assert len(set(AFTER_SHARING)) == len(AFTER_SHARING)
    assert sorted(defined) == sorted(AFTER_SHARING)


@pytest.mark.parametrize("observed", ["found", "missing"])
def test_after_sharing_the_run_reaches_out_only_through_the_boundary(contract_lib, monkeypatch, no_transport,
                                                                       observed):
    """sent の後に走る外部への操作は境界の一覧のとおりで、各操作は外部を 1 回だけ呼び、境界の外からは呼ばない。

    境界の偽の通信は監査の event を起こさないので、試験の世界を閉じたまま最後まで通る。
    """
    import engine

    assert _SEAL.active
    ctx, ledger, drive, calls, guard = _finalize_world(engine, monkeypatch, observed)
    report = engine._handle_finalize(ctx, ledger.row)
    assert report["status"] == "completed"
    assert guard.outside == [] and no_transport == []
    assert guard.operations == list(AFTER_SHARING)
    assert list(dict.fromkeys(operation for operation, _ in guard.calls)) == guard.operations, guard.calls
    assert ("release_lock", "config_auth.gapi_send") in guard.calls
    assert ledger.lock is None and len(ledger.releases) == 1


@pytest.mark.parametrize("observed", ["found", "missing"])
@pytest.mark.parametrize("when", ["before", "after"], ids=["fails", "response-lost"])
@pytest.mark.parametrize("failing", AFTER_SHARING)
def test_share_evidence_returns_whichever_operation_fails_after_sent(contract_lib, monkeypatch, tmp_path, no_transport,
                                                                     failing, when, observed):
    """sent の後の境界のどの操作で止まっても (外部の処理の前でも、応答を受け取れなかったときでも)、
    次の実行の completed の結果と JSONL に共有を確かめた根拠が入る。"""
    import engine
    import goal_seek_log

    ctx, ledger, drive, calls, guard = _finalize_world(engine, monkeypatch, observed, failing, when)
    with pytest.raises(OSError, match=f"fixture failure in {failing}"):
        engine._handle_finalize(ctx, ledger.row)
    assert drive.file["appProperties"]["contractShare"] == "sent"
    assert guard.outside == [] and no_transport == []
    assert (ledger.lock is not None) == (failing == "release_lock" and when == "before")

    # 台帳が completed になった後で止まったなら、次の実行は確定済みの行の経路に入る。
    completed_path = Mock(wraps=engine._completed_finalization)
    monkeypatch.setattr(engine, "_completed_finalization", completed_path)
    ledger_completed = ledger.row.get("ステータス") == "completed"
    guard.rerun = "completed" if ledger_completed else "draft"
    operation_count = len(guard.operations)
    rerun = {key: value for key, value in ctx.items() if key != "slack_recovery"}
    report = engine._handle_finalize(rerun, dict(ledger.row))

    source = "slack_reply" if observed == "found" else "manual_confirmation"
    evidence = {"file_id": "fixture", "source": source}
    assert report["status"] == "completed", report
    assert report.get("slack_share_confirmation") == evidence, report
    assert completed_path.called == ledger_completed
    assert guard.outside == [] and no_transport == []
    assert guard.rerun_calls and set(guard.rerun_calls) <= RERUN_CALLS[guard.rerun]
    if ledger_completed:
        assert guard.operations[operation_count:] == []
        assert "ledger.release_completed_finalization" in guard.rerun_calls
    else:
        assert guard.operations[operation_count:] == list(AFTER_SHARING)
    assert ledger.lock is None
    assert ledger.row["ステータス"] == "completed" and ledger.cleared
    calls.find.assert_called_once()
    calls.post.assert_not_called()
    calls.token.assert_not_called()
    assert _recorded_confirmations(goal_seek_log, report, tmp_path) == [{"row": 2, "type": "個人", **evidence}]


# 偽物を通らずに外へ出る呼び出しと、それを止める所 (監査の event の名前。event の無い経路は代わりの入口の名前)。
# 初めの 3 つは L5j で足した変異。次の 4 つは関数の差し替えを素通りした経路 (xr-L5j 所見 5 の escape.py)。
# 最後の 2 つは event を出さない入口を、seal の前から持っている参照で呼ぶ経路。
OUTWARD_CALLS = {
    "https": (lambda: http.client.HTTPSConnection("fixture.invalid").connect(), "socket.getaddrinfo"),
    "socket": (lambda: socket.create_connection(("fixture.invalid", 443)), "socket.getaddrinfo"),
    "spawn": (lambda: os.posix_spawn("/usr/bin/true", ["true"], {}), "os.posix_spawn"),
    "_socket-connect": (lambda: _socket.socket(socket.AF_UNIX).connect("fixture.sock"), "socket.connect"),
    "os-system": (lambda: os.system("/usr/bin/true"), "os.system"),
    "ctypes-libc-system": (lambda: ctypes.CDLL(None).system(b"/usr/bin/true"), "ctypes.dlopen"),
    "multiprocessing-spawn": (lambda: multiprocessing.get_context("spawn").Process(target=print).start(),
                              "_posixsubprocess.fork_exec"),
    "fork-exec-alias": (lambda: subprocess._fork_exec(), "_posixsubprocess.fork_exec"),
    "ctypes-function-taken-before": (lambda: _LIBC_SYSTEM(b"/usr/bin/true"), "_ctypes.CFuncPtr.__call__"),
}


@pytest.mark.parametrize("transport", OUTWARD_CALLS)
def test_lower_transport_detects_a_call_injected_after_sharing(contract_lib, monkeypatch, tmp_path, no_transport,
                                                               transport):
    """既存 adapter を通らない呼出しを、どの層から呼んでも、通信と子の process と native code の入口で捕まえる。"""
    import engine

    monkeypatch.chdir(tmp_path)  # AF_UNIX の接続先は、試験の一時 dir の中の存在しない名前にする
    ctx, ledger, _, _, guard = _finalize_world(engine, monkeypatch, "found")
    publish = engine._publish_approved_draft
    outward, expected = OUTWARD_CALLS[transport]

    def mutation(*args):
        result = publish(*args)
        outward()
        return result

    monkeypatch.setattr(engine, "_publish_approved_draft", mutation)
    with pytest.raises(AssertionError, match="偽物を通らない外部への呼び出し"):
        engine._handle_finalize(ctx, ledger.row)
    assert no_transport == [expected]
    assert guard.outside == []
    no_transport.clear()  # 止めたことを確かめた


def test_the_seal_holds_in_a_thread_the_test_starts(no_transport):
    """flag は process 全体の 1 つの値なので、試験が起こした thread から外へ出ても止まる。"""
    caught = []

    def outward():
        try:
            os.system("/usr/bin/true")
        except AssertionError as error:
            caught.append(str(error))

    worker = threading.Thread(target=outward)
    worker.start()
    worker.join()
    assert no_transport == ["os.system"] and len(caught) == 1
    no_transport.clear()


@pytest.mark.parametrize("module", EVENTLESS_MODULES)
def test_an_eventless_module_is_not_loaded_inside_the_seal(monkeypatch, no_transport, module):
    """event を出さない入口を持つ module は、seal の中で import 文から読み込めない (import の event で止める)。

    multiprocessing.util の ``import _posixsubprocess`` と同じ形で読む。import の event は import 文の経路と、
    拡張 module を初めて読むときに出る。一度読んだ _ctypes を外して importlib から読み直すと event は出ないが、
    関数の型と dlopen は同じ物なので、型の ``__call__`` の代わりと ctypes.dlopen の event で閉じたままになる。
    """
    monkeypatch.delitem(sys.modules, module)
    with pytest.raises(AssertionError, match="偽物を通らない外部への呼び出し"):
        __import__(module)
    assert no_transport == [f"import {module}"]
    no_transport.clear()


def test_completed_rerun_rejects_an_unlisted_adapter(contract_lib, monkeypatch, no_transport):
    import engine

    ctx, ledger, _, _, guard = _finalize_world(engine, monkeypatch, "found")
    assert engine._handle_finalize(ctx, ledger.row)["status"] == "completed"
    guard.rerun = "completed"
    completed = engine._completed_finalization

    def mutation(ctx, row, folder):
        engine.ledger.read_finalization_row("token", "book", "個人", {})
        return completed(ctx, row, folder)

    monkeypatch.setattr(engine, "_completed_finalization", mutation)
    with pytest.raises(AssertionError, match="AfterSharing の外"):
        engine._handle_finalize(ctx, ledger.row)
    assert guard.outside == ["ledger.read_finalization_row"] and no_transport == []


@pytest.mark.parametrize("case", ["display", "other-approval", "reservation-left", "cleanup", "automatic-post"])
def test_every_completed_row_result_carries_the_recorded_share_evidence(contract_lib, monkeypatch, case):
    """確定済みの行の経路は、sent を見て返すどの結果にも PDF に残した根拠を載せる。自動投稿の PDF には載せない。"""
    import config_auth
    import engine

    approval = "a" * 64
    source = {} if case == "automatic-post" else {engine.SHARE_SOURCE_KEY: "manual_confirmation"}
    drive = _FakeDrive(engine.render, approval, {"contractShare": "sent", **source})
    monkeypatch.setattr(config_auth, "gapi_get", drive.get)
    clear = Mock(return_value=case != "reservation-left")
    monkeypatch.setattr(engine.ledger, "clear_finalization_pdf", clear)
    ctx = {"token": "token", "cfg": {"spreadsheet_id": "book"}, "dry_run": case == "display",
           "approval_sha256": "b" * 64 if case == "other-approval" else approval,
           "cleanup_completed": case == "cleanup"}
    row = {"_row_number": 2, "ステータス": "completed", "PDF_URL": "https://drive.google.com/file/d/fixture/view"}

    report = engine._completed_finalization(ctx, row, "folder")
    assert report["status"] == "completed", report
    expected = {} if case == "automatic-post" else {
        "slack_share_confirmation": {"file_id": "fixture", "source": "manual_confirmation"}}
    assert {key: report[key] for key in ("slack_share_confirmation",) if key in report} == expected
    assert drive.patches == []


@pytest.mark.parametrize("failure", [TimeoutError("timeout"), http.client.IncompleteRead(b"partial")])
def test_missing_pdf_metadata_keeps_http_404_when_body_read_fails(contract_lib, monkeypatch, failure):
    import config_auth
    import ledger

    class UnreadableBody(io.BytesIO):
        def read(self, *args):
            raise failure

    body = UnreadableBody()
    error = HTTPError("https://fixture.invalid", 404, "not found", None, body)
    monkeypatch.setattr(config_auth.urllib.request, "urlopen", Mock(side_effect=error))
    assert ledger._pdf_metadata_at("token", "book", 42) is None
    assert body.closed


def test_stale_preview_keeps_goal_seek_open(contract_lib, tmp_path):
    """プレビューが古くなった行は未完として残し、全対象完了と記録しない。"""
    goal_seek_log = importlib.import_module("goal_seek_log")
    note = "確認後に下書きが変わりました。プレビューをやり直してください"
    goal_seek_log.record_iteration(
        "run-contract-finalize",
        [{"row": 2, "type": "individual", "status": "stale-preview", "note": note}],
        tmp_path, False,
    )
    progress = json.loads((tmp_path / "run-contract-finalize-progress.json").read_text(encoding="utf-8"))
    entry = json.loads((tmp_path / "run-contract-finalize-intermediate.jsonl").read_text(encoding="utf-8"))
    assert progress["remaining"] == 1
    assert note in entry["merged_directive_for_next"]
    assert "stale-preview=1" in entry["current_goal_snapshot"]
    assert entry["drift_signal"] != "aligned"


def _record_statuses(progress_dir, *statuses):
    goal_seek_log = importlib.import_module("goal_seek_log")
    goal_seek_log.record_iteration(
        "run-contract-finalize",
        [{"row": n, "type": "individual", "status": status} for n, status in enumerate(statuses, 2)],
        progress_dir, False,
    )
    progress = json.loads((progress_dir / "run-contract-finalize-progress.json").read_text(encoding="utf-8"))
    lines = (progress_dir / "run-contract-finalize-intermediate.jsonl").read_text(encoding="utf-8").splitlines()
    return progress, json.loads(lines[-1])


@pytest.mark.parametrize(("status", "directive"), [
    ("waiting", "承認待ち"),
    ("no-ts", "下書き通知が先"),
    ("approved", "承認済み。利用者の明示指示で確定"),
    ("future-status", "未完了の状態 future-status を確認"),
])
def test_unfinished_poll_status_is_not_recorded_as_done(contract_lib, tmp_path, status, directive):
    """PDF を確定していない行は、未知の状態も含めて残りに数える。"""
    progress, entry = _record_statuses(tmp_path, "completed", status)
    assert progress["remaining"] == 1
    assert f"individual row3 {directive}" in entry["merged_directive_for_next"]
    assert "全対象完了" not in entry["merged_directive_for_next"]
    assert entry["drift_signal"] == "compressing"


def test_waiting_for_approval_is_not_stagnation(contract_lib, tmp_path):
    """承認を待つだけの周回が続いても、停滞として原因調査を促さない。"""
    _record_statuses(tmp_path, "waiting")
    _, waiting = _record_statuses(tmp_path, "waiting")
    assert waiting["drift_signal"] == "compressing"
    _, first_invalid = _record_statuses(tmp_path, "invalid")
    assert first_invalid["drift_signal"] == "compressing"
    _, second_invalid = _record_statuses(tmp_path, "invalid", "waiting")
    assert second_invalid["drift_signal"] == "stagnant"
    assert "承認待ち" in second_invalid["merged_directive_for_next"]


def test_only_finished_rows_are_recorded_as_done(contract_lib, tmp_path):
    progress, done = _record_statuses(tmp_path, "completed", "draft")
    assert (progress["remaining"], done["drift_signal"]) == (0, "aligned")
    assert "全対象完了" in done["merged_directive_for_next"]
    _, empty = _record_statuses(tmp_path)
    assert "対象行なし" in empty["merged_directive_for_next"]
    assert "全対象完了" not in empty["merged_directive_for_next"]
