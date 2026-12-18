#!/usr/bin/env python3
# /// script
# name: browser-render
# purpose: C09 が取得した HTML を digest で照合し、ローカル headless Chrome/Chromium (subprocess・MCP 非依存) で
#          オフライン再描画して JS 実行後 DOM・viewport screenshot を取得する。認可は C12 の decide() を
#          import 共有して二重に fail-closed する。呼ぶのは R1-fetch の C1 (鍵画面ごと) で、結果は
#          --result-out の JSON に残る。C03 は R2 でその JSON を読むだけで、本 script を起動しない。
#          対象 origin へは通信しない (名前解決と proxy を塞いだ file:// 再描画)。外部資源に依存する観測は欠測とする。
#          再描画できないときは exit 3 を返す: status=browser-unavailable と cause (binary-not-found /
#          launch-failed / timeout)、または reason=snapshot-unavailable (描画に使える snapshot が一件に確定しない・
#          digest 不一致)。C03 は該当観測を observation_gap として記録して静的 HTTP 観測へ縮退する (graceful)。
#          --request-ledger の browser_render[] には認可と引数検査を通過した試み (exit 0/3) を 1 件ずつ追記する。
#          exit 1/2 は台帳に追記しない。
# inputs:
#   - argv: --url URL --out-dir DIR --authz-evidence FILE --request-budget FILE
#           --snapshot-index FILE [--screenshot] [--viewport WxH] [--timeout SEC] [--browser-bin PATH]
#           [--request-ledger FILE] [--result-out FILE] [--self-test]
#   - env: ESB_BROWSER_BIN (明示バイナリパス。--browser-bin より優先度低)
# outputs:
#   - stdout: JSON {url, status, reason, cause, browser_bin, source_mode, rendered_dom_path, screenshot_path,
#             elapsed_ms, notes} (exit 0 と exit 3 のとき。cause は browser-unavailable のときだけ値を持つ)
#   - --result-out: 引数のパース後に JSON {url, exit_code, result, error} を書く。result は stdout と同じ
#                   JSON (exit 1/2 では null)、error は stderr と同じ文 (exit 0/3 では null)
#   - stderr: deny|unknown / usage の violation
#   - exit: 0=OK / 1=認可外 だけ / 2=usage / 3=再描画できない (browser-unavailable+cause または
#           snapshot-unavailable。graceful 縮退シグナル)
# contexts: [C, E]
# network: false
# write-scope: --out-dir 配下、--request-ledger・--result-out で指定した PLAN 成果物ファイルのみ
# dependencies: []
# requires-python: ">=3.10"
# ///
"""browser-render — MCP を使わずローカル headless Chrome/Chromium でレンダリング情報を取得する。

browser-runtime MCP を廃した後の rendered-observation 取得経路。ローカルにインストール済みの
Chrome/Chromium バイナリを CLI (subprocess) で叩くだけで、MCP サーバーへは一切接続しない。
描画するのは C09 が許可範囲で取得した本文 (``--snapshot-index`` の digest と一致するもの) だけで、
一時ディレクトリへ書いた HTML を file:// で開き、名前解決と proxy を塞いで対象へ通信させない。
呼び出しは R1-fetch の C1 が鍵画面ごとに ``Bash(python3 -I browser-render.py --url ... --snapshot-index ...
--result-out ...)`` で行い、URL は C08 fetch-authz hook の認可境界内に入る (hook が Bash コマンドの URL を
捕捉して AuthzEvidence を検査する)。本 script 自身も C12 の ``decide()`` を import 共有して二重に fail-closed する。

再描画できない環境 (CI・最小コンテナ等のバイナリ不在、起動失敗、timeout) や、描画に使える snapshot が
無いときは exit 3 を返す。C03 は R2 で --result-out の JSON を読み、該当観測を observation_gap として
記録して静的 HTTP 観測のみで続行する。これによりブラウザの有無に関わらず plugin は動作し、
ある時だけ rendered fact が増える (progressive enhancement)。
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

_SCRIPT_DIR = Path(__file__).resolve().parent
_AUTHZ_PATH = _SCRIPT_DIR / "authz-classify.py"

# 解決を試みる Chrome/Chromium バイナリ名 (優先順)。Playwright を使う場合も
# `playwright install` 済みの chromium 実体はこれらの which で拾えることが多い。
_BROWSER_CANDIDATES = (
    "chromium",
    "chromium-browser",
    "google-chrome",
    "google-chrome-stable",
    "chrome",
    "chrome-headless-shell",
)

# remote font 由来の headless ハング (30s+) を避ける共通フラグ。
_COMMON_FLAGS = (
    "--headless=new",
    "--disable-gpu",
    "--disable-remote-fonts",
    "--hide-scrollbars",
)

# file:// 再描画で対象へも第三者へも通信させない起動フラグ。名前解決を全部 NOTFOUND にし、
# proxy も到達しない番地へ向ける (proxy 経由では resolver rules が効かないため)。
_OFFLINE_FLAGS = (
    "--disable-background-networking",
    "--disable-quic",
    "--disable-extensions",
    "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
    "--host-resolver-rules=MAP * ~NOTFOUND",
    "--proxy-server=http://127.0.0.1:9",
    "--proxy-bypass-list=<-loopback>",
)


def _load_authz_module():
    try:
        spec = importlib.util.spec_from_file_location("esb_authz_classify", _AUTHZ_PATH)
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for attr in ("decide", "_origin_of"):
            if not hasattr(module, attr):
                return None
        return module
    except Exception:  # noqa: BLE001 — 読込失敗は理由不問で共有不能とみなす
        return None


_AUTHZ = _load_authz_module()


class UsageError(Exception):
    pass


class AuthzDenied(Exception):
    pass


def resolve_browser_bin(explicit: str | None) -> str | None:
    """明示したバイナリが無ければ起動を中止し、省略時だけ既定候補を探索する。"""
    candidate = explicit or os.environ.get("ESB_BROWSER_BIN")
    if candidate:
        path = Path(candidate)
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
        return shutil.which(candidate)
    for name in _BROWSER_CANDIDATES:
        found = shutil.which(name)
        if found:
            return found
    return None


def _parse_viewport(value: str) -> tuple[int, int]:
    try:
        w, h = value.lower().split("x", 1)
        return max(320, int(w)), max(240, int(h))
    except (ValueError, AttributeError) as exc:
        raise UsageError(f"--viewport は WxH 形式 (例 1280x900): {value!r}") from exc


def _load_json(path: str, flag: str) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise UsageError(f"{flag} を読めない/JSON でない: {exc}") from exc


def _authorize(url: str, evidence_path: str, budget_path: str) -> None:
    """C12 の decide() で AuthzEvidence を再評価し allow 以外は fail-closed で止める。"""
    if _AUTHZ is None:
        raise AuthzDenied(f"authz module (C12) 読込不能 → fail-closed: {_AUTHZ_PATH}")
    evidence = _load_json(evidence_path, "--authz-evidence")
    budget = _load_json(budget_path, "--request-budget")
    decision, reason = _AUTHZ.decide(evidence, {})
    if decision != "allow":
        raise AuthzDenied(f"AuthzEvidence が allow でない ({decision}): {reason}")
    if budget.get("granted") is not True:
        raise AuthzDenied("request budget が granted=true でない")
    origin = _AUTHZ._origin_of(url)
    if not origin or budget.get("origin") != origin or evidence.get("origin") != origin:
        raise AuthzDenied("URL と対象 origin の認可が一致しません")


def _run_browser(bin_path: str, extra: list[str], url: str, timeout: int) -> subprocess.CompletedProcess:
    return subprocess.run(
        [bin_path, *_COMMON_FLAGS, "--virtual-time-budget=4000", *extra, url],
        capture_output=True, text=True, timeout=timeout,
    )


def _snapshot_body(path: Path, url: str) -> tuple[bytes, str]:
    index = json.loads(path.read_text(encoding="utf-8"))
    entries = [row for row in index["snapshots"] if row.get("url") == url]
    if len(entries) != 1 or entries[0].get("truncated") or entries[0].get("http_status") != 200:
        raise ValueError("描画に使えるスナップショットが一件に確定しません")
    row = entries[0]
    source = Path(row["body_path"]).resolve()
    if not source.is_relative_to(path.parent.resolve()):
        raise ValueError("スナップショット本体が取得ディレクトリにありません")
    data = source.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != row["body_sha256"]:
        raise ValueError("取得時のスナップショット digest と一致しません")
    return data, digest


def _run_snapshot_browser(bin_path, extra, html, timeout):
    with tempfile.TemporaryDirectory(prefix="blueprint-offline-") as directory:
        source = Path(directory) / "snapshot.html"
        source.write_bytes(html)
        return _run_browser(
            bin_path, [*extra, *_OFFLINE_FLAGS, f"--user-data-dir={Path(directory) / 'profile'}"],
            source.as_uri(), timeout,
        )


def _append_ledger(path: str | None, entry: dict) -> None:
    """--request-ledger の browser_render[] へ 1 起動分を追記する (再試行で非リセット)。"""
    if not path:
        return
    ledger_path = Path(path)
    try:
        ledger = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.is_file() else {}
    except (OSError, json.JSONDecodeError):
        ledger = {}
    ledger.setdefault("browser_render", []).append(entry)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")


def _payload(url: str, bin_path: str | None, reason: str | None, cause: str | None, dom_rel: str | None,
             shot_rel: str | None, elapsed_ms: int, notes: list[str]) -> dict:
    return {
        "url": url,
        "status": "ok" if reason is None else "browser-unavailable",
        "reason": reason,
        "cause": cause,
        "browser_bin": bin_path,
        "source_mode": "snapshot-offline",
        "rendered_dom_path": dom_rel,
        "screenshot_path": shot_rel,
        "elapsed_ms": elapsed_ms,
        "notes": notes,
    }


def _render(args) -> tuple[int, dict]:
    """再描画して (exit code, stdout payload) を返す。認可外は AuthzDenied、usage は UsageError。

    再描画できなかった理由は exit 3 に分けて返す。ブラウザ側は reason=browser-unavailable と
    cause: binary-not-found (バイナリ不在)・launch-failed (dump-dom の起動失敗や非 0 終了)・timeout
    (dump-dom が --timeout 内に終わらない)。描画に使える snapshot が無いときは reason=snapshot-unavailable
    (cause なし)。DOM を取れた後の screenshot 失敗は notes に残して exit 0 のままにする。
    """
    if not args.url or not args.out_dir or not args.authz_evidence or not args.request_budget:
        raise UsageError("--url --out-dir --authz-evidence --request-budget は必須")
    if _AUTHZ is not None and _AUTHZ._origin_of(args.url) is None:
        raise UsageError(f"URL の origin を解決できない: {args.url}")

    _authorize(args.url, args.authz_evidence, args.request_budget)
    if args.screenshot:
        w, h = _parse_viewport(args.viewport)

    def gap(reason: str, cause: str | None, bin_path: str | None, note: str,
            snapshot_sha256: str | None = None) -> tuple[int, dict]:
        _append_ledger(args.request_ledger, {
            "url": args.url, "status": "browser-unavailable", "reason": reason, "cause": cause,
            "rendered": False, "screenshot": False, "screenshot_requested": bool(args.screenshot),
            "elapsed_ms": 0, "mode": "snapshot-offline",
            "snapshot_sha256": snapshot_sha256, "screenshot_sha256": None})
        return 3, _payload(args.url, bin_path, reason, cause, None, None, 0, [note])

    bin_path = resolve_browser_bin(args.browser_bin)
    if bin_path is None:
        return gap("browser-unavailable", "binary-not-found", None,
                   "ローカルに Chrome/Chromium バイナリが見つからない (--browser-bin・ESB_BROWSER_BIN・既定候補)")

    try:
        if not getattr(args, "snapshot_index", None):
            raise ValueError("C09 のスナップショット索引がありません")
        html, snapshot_sha256 = _snapshot_body(Path(args.snapshot_index), args.url)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return gap("snapshot-unavailable", None, bin_path, str(exc))

    out_dir = Path(args.out_dir)
    (out_dir / "rendered").mkdir(parents=True, exist_ok=True)
    host = urlsplit(args.url).hostname or "page"
    page_key = hashlib.sha256(args.url.encode("utf-8")).hexdigest()[:24]
    slug = f"{host.replace('.', '_')}-{page_key}"

    notes: list[str] = []
    cause: str | None = None
    dom_rel: str | None = None
    shot_rel: str | None = None
    shot_digest: str | None = None
    started = time.monotonic()

    # (1) JS 実行後 DOM を dump-dom で取得。
    try:
        dom = _run_snapshot_browser(bin_path, ["--dump-dom"], html, args.timeout)
    except subprocess.TimeoutExpired:
        cause = "timeout"
        notes.append(f"dump-dom が {args.timeout}s 以内に終わらない")
    except OSError as exc:
        cause = "launch-failed"
        notes.append(f"dump-dom を起動できない: {exc}")
    else:
        if dom.returncode != 0:
            cause = "launch-failed"
            notes.append(f"dump-dom が exit {dom.returncode} で終わった: {dom.stderr.strip()[:400]}")
        else:
            dom_rel = f"rendered/{slug}.rendered.html"
            (out_dir / dom_rel).write_text(dom.stdout, encoding="utf-8")

    # (2) screenshot (任意)。DOM を取れたときだけ撮る。失敗は notes に残して exit 0 のまま。
    if args.screenshot and dom_rel is not None:
        shot_path = out_dir / f"rendered/{slug}.screenshot.png"
        shot_path.unlink(missing_ok=True)
        try:
            shot = _run_snapshot_browser(
                bin_path, [f"--screenshot={shot_path}", f"--window-size={w},{h}"], html, args.timeout,
            )
        except subprocess.TimeoutExpired:
            notes.append(f"screenshot が {args.timeout}s 以内に終わらない (DOM は取得済み)")
        except OSError as exc:
            notes.append(f"screenshot を起動できない (DOM は取得済み): {exc}")
        else:
            if shot.returncode == 0 and shot_path.is_file():
                shot_rel = f"rendered/{slug}.screenshot.png"
                shot_digest = hashlib.sha256(shot_path.read_bytes()).hexdigest()
            else:
                notes.append(f"screenshot 取得に失敗 (exit {shot.returncode}・DOM は取得済み): "
                             f"{shot.stderr.strip()[:400]}")

    elapsed_ms = int((time.monotonic() - started) * 1000)
    reason = None if cause is None else "browser-unavailable"
    # リモート通信を伴わない再描画を、C09 が許可範囲で取得した本文に結び付ける (失敗した試みも残す)。
    _append_ledger(args.request_ledger, {
        "url": args.url, "status": "ok" if reason is None else "browser-unavailable", "reason": reason,
        "cause": cause, "rendered": dom_rel is not None, "screenshot": shot_rel is not None,
        "screenshot_requested": bool(args.screenshot), "elapsed_ms": elapsed_ms, "mode": "snapshot-offline", "snapshot_sha256": snapshot_sha256,
        "screenshot_sha256": shot_digest})
    return (0 if reason is None else 3), _payload(args.url, bin_path, reason, cause, dom_rel, shot_rel,
                                                  elapsed_ms, notes)


def render(args) -> int:
    """再描画して stdout へ payload を書き、exit code を返す (AuthzDenied と UsageError は呼び出し側へ上げる)。"""
    code, payload = _render(args)
    sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return code


def _write_result(path: str, url: str | None, code: int, payload: dict | None, error: str | None) -> None:
    """--result-out へ結果を書く。C03 は R2 でこの file だけを読み、本 script を起動しない。"""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"url": url, "exit_code": code, "result": payload, "error": error},
                              ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _self_test() -> int:
    """実ブラウザ非依存の自己テスト: バイナリ解決・graceful 縮退・snapshot 照合・認可 fail-closed・偽バイナリ経路。"""
    failures: list[str] = []
    checked: list[str] = []

    def check(label: str, ok: bool) -> None:
        checked.append(label)
        if not ok:
            failures.append(label)

    if _AUTHZ is None:
        sys.stderr.write(f"self-test: authz module (C12) を読み込めない: {_AUTHZ_PATH}\n")
        return 1

    _self_test_cases(check)

    total = len(checked)
    sys.stdout.write(
        f"self-test: {'PASS' if not failures else 'FAIL'} ({total - len(failures)}/{total} ケース緑)\n"
    )
    for line in failures:
        sys.stdout.write(f"  - {line}\n")
    return 0 if not failures else 1


def _self_test_cases(check) -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        url = "https://example.com/"
        origin = "https://example.com"
        policy = {"robots": {"http_status": 200, "target_path_allowed": True}}
        evidence, _ = _AUTHZ.build_authz_evidence(url, origin, policy, offline=True, cached_evidence=None)
        dec, rea = _AUTHZ.decide(evidence, policy)
        evidence.update(decision=dec, decision_reason=rea)
        budget = _AUTHZ.build_budget(origin, "single", policy, evidence, None, dec == "allow")
        ev_path = tmp / "authz.json"
        bud_path = tmp / "budget.json"
        ev_path.write_text(json.dumps(evidence), encoding="utf-8")
        bud_path.write_text(json.dumps(budget), encoding="utf-8")
        body = tmp / "body.html"
        body.write_text("<html><body>fixture</body></html>", encoding="utf-8")
        snapshot = tmp / "snapshot-index.json"
        snapshot.write_text(json.dumps({"snapshots": [{
            "url": url, "http_status": 200, "body_path": str(body),
            "body_sha256": hashlib.sha256(body.read_bytes()).hexdigest(),
        }]}), encoding="utf-8")
        ledger_path = tmp / "ledger.json"

        # (1) バイナリ不在 → browser-unavailable (exit 3) で graceful 縮退
        ns = argparse.Namespace(
            url=url, out_dir=str(tmp / "out"), authz_evidence=str(ev_path),
            request_budget=str(bud_path), screenshot=False, viewport="1280x900",
            timeout=30, browser_bin=str(tmp / "no-such-bin"), request_ledger=None,
            snapshot_index=str(snapshot),
        )
        rc, payload = _render(ns)
        check("バイナリ不在 → exit 3 (browser-unavailable, cause=binary-not-found)",
              rc == 3 and payload["cause"] == "binary-not-found")

        # (2) 偽ブラウザバイナリで dump-dom + screenshot 経路が成立する
        fake = tmp / "fake-chrome.sh"
        argv_log = tmp / "argv.txt"
        fake.write_text(
            "#!/usr/bin/env bash\n"
            f"printf '%s\\n' \"$@\" > '{argv_log}'\n"
            "shot=\"\"\n"
            "for a in \"$@\"; do case \"$a\" in --screenshot=*) shot=\"${a#--screenshot=}\";; esac; done\n"
            "if [ -n \"$shot\" ]; then printf 'PNG' > \"$shot\"; else printf '<html><body>rendered</body></html>'; fi\n",
            encoding="utf-8",
        )
        fake.chmod(0o755)
        ns2 = argparse.Namespace(**{**vars(ns), "out_dir": str(tmp / "out2"), "screenshot": True,
                                    "browser_bin": str(fake), "request_ledger": str(ledger_path)})
        rc2 = render(ns2)
        check("偽ブラウザで dump-dom+screenshot → exit 0", rc2 == 0)
        check("rendered DOM が保存される", len(list((tmp / "out2" / "rendered").glob("*.rendered.html"))) == 1)
        check("screenshot が保存される", len(list((tmp / "out2" / "rendered").glob("*.screenshot.png"))) == 1)
        entry = json.loads(ledger_path.read_text())["browser_render"][-1]
        check("ledger に snapshot digest 付きの browser_render が記録される",
              entry["mode"] == "snapshot-offline" and entry["snapshot_sha256"] == hashlib.sha256(body.read_bytes()).hexdigest())
        argv = argv_log.read_text(encoding="utf-8").splitlines()
        check("名前解決と proxy を塞いだ file:// 再描画で起動する",
              "--host-resolver-rules=MAP * ~NOTFOUND" in argv and "--proxy-server=http://127.0.0.1:9" in argv
              and argv[-1].startswith("file://") and "--no-sandbox" not in argv)

        # (3) deny な evidence → AuthzDenied で fail-closed (decide() が実際に deny 評価する policy で作る)
        deny_policy = {"robots": {"http_status": 200, "target_path_allowed": False}}
        deny_ev, _ = _AUTHZ.build_authz_evidence(url, origin, deny_policy, offline=True, cached_evidence=None)
        d_dec, d_rea = _AUTHZ.decide(deny_ev, deny_policy)
        deny_ev.update(decision=d_dec, decision_reason=d_rea)
        (tmp / "deny.json").write_text(json.dumps(deny_ev), encoding="utf-8")
        ns3 = argparse.Namespace(**{**vars(ns2), "out_dir": str(tmp / "out3"), "screenshot": False,
                                    "authz_evidence": str(tmp / "deny.json"), "request_ledger": None})
        denied = False
        try:
            render(ns3)
        except AuthzDenied:
            denied = True
        check("deny evidence → AuthzDenied (fail-closed)", denied)

        # (4) dump-dom が非 0 で終わる → exit 3 (cause=launch-failed)・ledger に失敗の試みを追記
        broken = tmp / "broken-chrome.sh"
        broken.write_text("#!/usr/bin/env bash\necho 'crash' >&2\nexit 1\n", encoding="utf-8")
        broken.chmod(0o755)
        ns4 = argparse.Namespace(**{**vars(ns2), "out_dir": str(tmp / "out4"), "screenshot": False,
                                    "browser_bin": str(broken)})
        rc4, payload4 = _render(ns4)
        last = json.loads(ledger_path.read_text())["browser_render"][-1]
        check("dump-dom 非 0 → exit 3 (cause=launch-failed)・ledger に失敗の試みを追記",
              rc4 == 3 and payload4["cause"] == "launch-failed"
              and last["cause"] == "launch-failed" and last["rendered"] is False)

        # (5) snapshot が無い URL → exit 3 (reason=snapshot-unavailable)・ledger に追記
        ns5 = argparse.Namespace(**{**vars(ns2), "url": "https://example.com/missing",
                                    "out_dir": str(tmp / "out5"), "screenshot": False})
        rc5, payload5 = _render(ns5)
        last = json.loads(ledger_path.read_text())["browser_render"][-1]
        check("snapshot 不在 → exit 3 (reason=snapshot-unavailable)・ledger に追記",
              rc5 == 3 and payload5["reason"] == "snapshot-unavailable" and payload5["cause"] is None
              and last["reason"] == "snapshot-unavailable")


def _parse_args(argv):
    ap = argparse.ArgumentParser(
        description="MCP 非依存の headless Chrome/Chromium オフライン再描画 (JS 後 DOM + screenshot)",
    )
    ap.add_argument("--url")
    ap.add_argument("--out-dir")
    ap.add_argument("--authz-evidence")
    ap.add_argument("--request-budget")
    ap.add_argument("--screenshot", action="store_true")
    ap.add_argument("--viewport", default="1280x900")
    ap.add_argument("--timeout", type=int, default=30)
    ap.add_argument("--browser-bin", default=None, help="指定した実行ファイルが使えなければ exit 3")
    ap.add_argument("--request-ledger", default=None)
    ap.add_argument("--snapshot-index", default=None, help="C09 が発行した snapshot-index.json")
    ap.add_argument("--result-out", default=None,
                    help="引数のパース後に結果 JSON {url, exit_code, result, error} を書く file。C03 は R2 でこれを読む")
    ap.add_argument("--self-test", action="store_true")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(list(sys.argv[1:] if argv is None else argv))
    if args.self_test:
        return _self_test()
    payload: dict | None = None
    error: str | None = None
    try:
        code, payload = _render(args)
    except UsageError as exc:
        code, error = 2, str(exc)
    except AuthzDenied as exc:
        code, error = 1, f"BLOCK fetch-authz: {exc}"
    if payload is not None:
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    if error is not None:
        sys.stderr.write(error + "\n")
    if args.result_out:
        _write_result(args.result_out, args.url, code, payload, error)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
