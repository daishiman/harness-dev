from __future__ import annotations

# /// script
# name: test-extract-system-blueprint-browser-render
# purpose: browser-render (MCP 非依存 headless Chrome のオフライン再描画) の認可 fail-closed・graceful 縮退
#          (browser-unavailable と cause の分け方・snapshot-unavailable)・偽バイナリでの dump-dom/screenshot 経路・
#          snapshot digest 照合・ledger 記録 (失敗した試みを含む)・対象へ通信させない起動 argv・
#          --result-out の書き出しを検証する
# inputs:
#   - browser-render module / authz fixtures / 偽ブラウザ shell / snapshot-index fixture
# outputs:
#   - pytest assertions
# contexts: [C, E]
# network: false
# write-scope: pytest tmp_path only
# dependencies: [pytest]
# ///

import argparse
import hashlib
import json

import pytest


def test_browser_render_self_test(browser_render, capsys):
    assert browser_render.main(["--self-test"]) == 0
    assert "self-test: PASS" in capsys.readouterr().out


def _authz(authz, tmp_path, write_json, allow=True):
    url, origin = "https://example.com/", "https://example.com"
    policy = {"robots": {"http_status": 200, "target_path_allowed": allow}}
    evidence, _ = authz.build_authz_evidence(url, origin, policy, offline=True, cached_evidence=None)
    dec, rea = authz.decide(evidence, policy)
    evidence.update(decision=dec, decision_reason=rea)
    budget = authz.build_budget(origin, "single", policy, evidence, None, dec == "allow")
    ev = write_json(tmp_path / "authz.json", evidence)
    bud = write_json(tmp_path / "budget.json", budget)
    return url, str(ev), str(bud)


def _snapshot(tmp_path, write_json, url="https://example.com/"):
    body = tmp_path / "body.html"
    body.write_text("<html><body>fixture</body></html>", encoding="utf-8")
    return write_json(tmp_path / "snapshot-index.json", {"snapshots": [{
        "url": url, "http_status": 200, "body_path": str(body),
        "body_sha256": hashlib.sha256(body.read_bytes()).hexdigest(),
    }]})


def _fake_chrome(tmp_path):
    fake = tmp_path / "fake-chrome.sh"
    fake.write_text(
        "#!/usr/bin/env bash\n"
        "shot=\"\"\n"
        "for a in \"$@\"; do case \"$a\" in --screenshot=*) shot=\"${a#--screenshot=}\";; esac; done\n"
        "if [ -n \"$shot\" ]; then printf 'PNG' > \"$shot\"; else printf '<html>rendered</html>'; fi\n",
        encoding="utf-8",
    )
    fake.chmod(0o755)
    return str(fake)


def _ns(tmp_path, url, ev, bud, browser_bin, *, snapshot_index=None, screenshot=False, timeout=30,
        request_ledger=None, viewport="1280x900"):
    return argparse.Namespace(
        url=url, out_dir=str(tmp_path / "out"), authz_evidence=ev, request_budget=bud,
        screenshot=screenshot, viewport=viewport, timeout=timeout, browser_bin=browser_bin,
        request_ledger=request_ledger, snapshot_index=None if snapshot_index is None else str(snapshot_index),
    )


def test_browser_unavailable_is_graceful_exit3(browser_render, authz, tmp_path, write_json, capsys):
    """ブラウザバイナリ不在は exit 3 (browser-unavailable) で graceful に縮退する。"""
    url, ev, bud = _authz(authz, tmp_path, write_json)
    ns = _ns(tmp_path, url, ev, bud, str(tmp_path / "definitely-not-a-browser"),
             snapshot_index=_snapshot(tmp_path, write_json))
    assert browser_render.render(ns) == 3
    assert json.loads(capsys.readouterr().out)["status"] == "browser-unavailable"


def test_render_with_fake_browser_captures_dom_and_screenshot(browser_render, authz, tmp_path, write_json, capsys):
    url, ev, bud = _authz(authz, tmp_path, write_json)
    index = _snapshot(tmp_path, write_json, url)
    ns = _ns(tmp_path, url, ev, bud, _fake_chrome(tmp_path), snapshot_index=index, screenshot=True,
             viewport="1024x768", request_ledger=str(tmp_path / "ledger.json"))
    assert browser_render.render(ns) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "ok"
    assert (tmp_path / "out" / out["rendered_dom_path"]).is_file()
    assert (tmp_path / "out" / out["screenshot_path"]).is_file()
    assert "browser_render" in json.loads((tmp_path / "ledger.json").read_text())
    other = "https://example.com/other"
    snapshots = json.loads(index.read_text())
    snapshots["snapshots"].append({**snapshots["snapshots"][0], "url": other})
    index.write_text(json.dumps(snapshots))
    ns.url = other
    assert browser_render.render(ns) == 0
    next_page = json.loads(capsys.readouterr().out)
    assert next_page["screenshot_path"] != out["screenshot_path"]
    assert next_page["rendered_dom_path"] != out["rendered_dom_path"]


def test_offline_snapshot_rejects_changed_body(browser_render, tmp_path, write_json):
    body = tmp_path / "body.html"
    body.write_text("changed", encoding="utf-8")
    index = write_json(tmp_path / "snapshot-index.json", {"snapshots": [
        {"url": "https://example.com/", "http_status": 200, "body_path": str(body), "body_sha256": "a" * 64}
    ]})
    with pytest.raises(ValueError, match="digest"):
        browser_render._snapshot_body(index, "https://example.com/")


def test_render_denied_evidence_fail_closed(browser_render, authz, tmp_path, write_json):
    url, ev, bud = _authz(authz, tmp_path, write_json, allow=False)
    ns = _ns(tmp_path, url, ev, bud, _fake_chrome(tmp_path), snapshot_index=_snapshot(tmp_path, write_json))
    with pytest.raises(browser_render.AuthzDenied):
        browser_render.render(ns)


def test_resolve_browser_bin_prefers_explicit(browser_render, tmp_path, monkeypatch):
    fake = _fake_chrome(tmp_path)
    monkeypatch.setattr(browser_render.shutil, "which", lambda name: fake if name == "google-chrome" else None)
    monkeypatch.delenv("ESB_BROWSER_BIN", raising=False)
    assert browser_render.resolve_browser_bin(None) == fake
    assert browser_render.resolve_browser_bin(fake) == fake
    assert browser_render.resolve_browser_bin(str(tmp_path / "nope")) is None


def test_snapshot_browser_argv_blocks_network_and_opens_file_uri(browser_render, monkeypatch):
    """起動 argv に名前解決の全停止・到達しない proxy を必ず入れ、開くのは一時 file:// だけにする
    (Chrome は CI に無いので argv を見る)。sandbox は外さない。"""
    seen = []

    def fake_run(cmd, **kwargs):
        seen.append(cmd)
        return browser_render.subprocess.CompletedProcess(cmd, 0, "<html></html>", "")

    monkeypatch.setattr(browser_render.subprocess, "run", fake_run)
    browser_render._run_snapshot_browser("/bin/chrome", ["--dump-dom"], b"<html></html>", 7)
    (cmd,) = seen
    assert cmd[0] == "/bin/chrome" and cmd[-1].startswith("file://")
    assert "--host-resolver-rules=MAP * ~NOTFOUND" in cmd
    assert "--proxy-server=http://127.0.0.1:9" in cmd
    assert "--no-sandbox" not in cmd
    assert any(arg.startswith("--user-data-dir=") for arg in cmd)


def _failing_ns(tmp_path, url, ev, bud, browser_bin, index):
    return _ns(tmp_path, url, ev, bud, browser_bin, snapshot_index=index, screenshot=True, timeout=5,
               request_ledger=str(tmp_path / "ledger.json"))


def test_dump_dom_nonzero_exit_is_browser_unavailable_launch_failed(browser_render, authz, tmp_path, write_json,
                                                                   capsys):
    """dump-dom が非 0 で終わるのは認可の問題ではないので exit 3 (cause=launch-failed)。試みは ledger に残す。"""
    url, ev, bud = _authz(authz, tmp_path, write_json)
    broken = tmp_path / "broken-chrome.sh"
    broken.write_text("#!/usr/bin/env bash\necho 'no display' >&2\nexit 21\n", encoding="utf-8")
    broken.chmod(0o755)
    index = _snapshot(tmp_path, write_json, url)
    assert browser_render.render(_failing_ns(tmp_path, url, ev, bud, str(broken), index)) == 3
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "browser-unavailable" and out["cause"] == "launch-failed"
    assert out["rendered_dom_path"] is None and "exit 21" in out["notes"][0]
    (entry,) = json.loads((tmp_path / "ledger.json").read_text())["browser_render"]
    assert entry["status"] == "browser-unavailable" and entry["cause"] == "launch-failed"
    assert entry["rendered"] is False and entry["screenshot"] is False and entry["screenshot_requested"] is True
    assert entry["mode"] == "snapshot-offline" and entry["screenshot_sha256"] is None


def test_dump_dom_timeout_is_browser_unavailable_timeout(browser_render, authz, tmp_path, write_json, monkeypatch,
                                                        capsys):
    def slow(cmd, **kwargs):
        raise browser_render.subprocess.TimeoutExpired(cmd, kwargs["timeout"])

    monkeypatch.setattr(browser_render.subprocess, "run", slow)
    url, ev, bud = _authz(authz, tmp_path, write_json)
    index = _snapshot(tmp_path, write_json, url)
    assert browser_render.render(_failing_ns(tmp_path, url, ev, bud, _fake_chrome(tmp_path), index)) == 3
    assert json.loads(capsys.readouterr().out)["cause"] == "timeout"
    assert json.loads((tmp_path / "ledger.json").read_text())["browser_render"][0]["cause"] == "timeout"


def test_binary_not_found_is_recorded_in_ledger(browser_render, authz, tmp_path, write_json, capsys):
    url, ev, bud = _authz(authz, tmp_path, write_json)
    ns = _ns(tmp_path, url, ev, bud, str(tmp_path / "nope"), snapshot_index=_snapshot(tmp_path, write_json),
             request_ledger=str(tmp_path / "ledger.json"))
    assert browser_render.render(ns) == 3
    assert json.loads(capsys.readouterr().out)["cause"] == "binary-not-found"
    (entry,) = json.loads((tmp_path / "ledger.json").read_text())["browser_render"]
    assert entry["cause"] == "binary-not-found" and entry["rendered"] is False


def test_missing_snapshot_is_snapshot_unavailable_exit3(browser_render, authz, tmp_path, write_json, capsys):
    """描画に使える snapshot が無ければブラウザを起動せず exit 3 (reason=snapshot-unavailable)。"""
    url, ev, bud = _authz(authz, tmp_path, write_json)
    index = _snapshot(tmp_path, write_json, "https://example.com/elsewhere")
    ns = _ns(tmp_path, url, ev, bud, _fake_chrome(tmp_path), snapshot_index=index,
             request_ledger=str(tmp_path / "ledger.json"))
    assert browser_render.render(ns) == 3
    out = json.loads(capsys.readouterr().out)
    assert out["reason"] == "snapshot-unavailable" and out["rendered_dom_path"] is None
    (entry,) = json.loads((tmp_path / "ledger.json").read_text())["browser_render"]
    assert entry["reason"] == "snapshot-unavailable" and entry["snapshot_sha256"] is None


def test_result_out_and_ledger_follow_exit_code(browser_render, authz, tmp_path, write_json, capsys):
    """結果ファイルは exit 0/1/2/3 で書く。台帳に追記するのは描画の試み (0/3)。"""
    url, ev, bud = _authz(authz, tmp_path, write_json)
    index = _snapshot(tmp_path, write_json, url)
    ledger = tmp_path / "ledger.json"
    ledger_args = ["--request-ledger", str(ledger)]
    base = ["--url", url, "--authz-evidence", ev, "--request-budget", bud, "--snapshot-index", str(index),
            *ledger_args]

    ok = tmp_path / "render" / "home" / "render-result.json"
    assert browser_render.main([*base, "--out-dir", str(ok.parent), "--browser-bin", _fake_chrome(tmp_path),
                                "--result-out", str(ok)]) == 0
    doc = json.loads(ok.read_text())
    assert doc["exit_code"] == 0 and doc["error"] is None and doc["result"]["status"] == "ok"
    assert (ok.parent / doc["result"]["rendered_dom_path"]).is_file()

    gone = tmp_path / "render" / "pricing" / "render-result.json"
    assert browser_render.main([*base, "--out-dir", str(gone.parent), "--browser-bin", str(tmp_path / "nope"),
                                "--result-out", str(gone)]) == 3
    doc = json.loads(gone.read_text())
    assert doc["exit_code"] == 3 and doc["result"]["cause"] == "binary-not-found"

    before = ledger.read_bytes()
    assert [row["status"] for row in json.loads(before)["browser_render"]] == ["ok", "browser-unavailable"]

    (tmp_path / "deny").mkdir()
    _, deny_ev, deny_bud = _authz(authz, tmp_path / "deny", write_json, allow=False)
    denied = tmp_path / "render" / "login" / "render-result.json"
    assert browser_render.main(["--url", url, "--authz-evidence", deny_ev, "--request-budget", deny_bud,
                                "--snapshot-index", str(index), "--out-dir", str(denied.parent),
                                "--browser-bin", _fake_chrome(tmp_path), "--result-out", str(denied),
                                *ledger_args]) == 1
    doc = json.loads(denied.read_text())
    assert doc["exit_code"] == 1 and doc["result"] is None and doc["error"].startswith("BLOCK fetch-authz:")
    assert not (denied.parent / "rendered").exists()
    assert ledger.read_bytes() == before

    invalid = tmp_path / "render" / "invalid" / "render-result.json"
    assert browser_render.main([*base, "--out-dir", str(invalid.parent), "--screenshot", "--viewport", "bad",
                                "--result-out", str(invalid)]) == 2
    doc = json.loads(invalid.read_text())
    assert doc["exit_code"] == 2 and doc["result"] is None and doc["error"]
    assert ledger.read_bytes() == before
    capsys.readouterr()
