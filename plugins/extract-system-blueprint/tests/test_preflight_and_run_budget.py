from __future__ import annotations

# /// script
# name: test-extract-system-blueprint-preflight-run-budget
# purpose: C12 の run_start_ledger 起点の per-run 残量・TTL 内の robots 証跡の再利用 (GET 0 回)・
#          送った preflight の request_ledger への 1 回だけの計上 (C12/C09)・1 run の preflight 上限と、
#          C09・C12 が最初のリクエストの前に最小間隔を待つことを検証する
# inputs:
#   - C12/C09 modules / pytest tmp_path fixtures / monkeypatch した robots 応答
# outputs:
#   - pytest assertions
# contexts: [C, E]
# network: false
# write-scope: pytest tmp_path only
# dependencies: [pytest]
# ///

import json
import urllib.error

import pytest


ORIGIN = "https://example.com"
NETWORK_POLICY = {"tos": {"decision": "allow", "basis": "fixture"}}
ROBOTS_TXT = "User-agent: *\nDisallow: /private\n"


def _stub_robots(monkeypatch, authz, text=ROBOTS_TXT):
    """robots の GET を数える偽物に差し替える (network なし)。"""
    calls: list[str] = []

    def fake(origin):
        calls.append(origin)
        return {"http_status": 200, "text": text, "bytes": len(text.encode("utf-8")), "error": None}

    monkeypatch.setattr(authz, "_fetch_robots", fake)
    return calls


def _c12(authz, tmp_path, url, *extra):
    return authz.run([
        "--url", url,
        "--evidence-out", str(tmp_path / "authz" / "authz.json"),
        "--budget-out", str(tmp_path / "authz" / "budget.json"),
        "--operator-policy", str(tmp_path / "policy.json"),
        *extra,
    ])


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_full_site_per_run_remaining_counts_from_run_start(authz):
    """full_site の *_per_run は 累計 − run_start_ledger に掛かり、resume の 2 run 目が 0 から始まらない。"""
    evidence = {"url": ORIGIN + "/", "origin": ORIGIN, "policy_version": "p", "expires_at": "2099-01-01T00:00:00Z"}
    per_run = authz.FULL_SITE_PER_RUN
    ledger = {"requests": per_run["requests_per_run"], "pages": per_run["pages_per_run"], "bytes": 1000}
    coverage = {"request_ledger": {ORIGIN: dict(ledger)}, "run_start_ledger": {ORIGIN: dict(ledger)}}

    fresh = authz.build_budget(ORIGIN, "full_site", {}, evidence, coverage, True)
    assert fresh["remaining"] == {
        "requests_per_run": per_run["requests_per_run"],
        "pages_per_run": per_run["pages_per_run"],
        "bytes_per_run": per_run["bytes_per_run"],
    }
    assert fresh["run_start_ledger"] == ledger

    coverage["request_ledger"][ORIGIN].update(requests=ledger["requests"] + 5, pages=ledger["pages"] + 3)
    spent = authz.build_budget(ORIGIN, "full_site", {}, evidence, coverage, True)
    assert spent["remaining"]["requests_per_run"] == per_run["requests_per_run"] - 5
    assert spent["remaining"]["pages_per_run"] == per_run["pages_per_run"] - 3

    # run_start_ledger が無ければ累計の全部を今 run とみなす (起点を忘れても残量は増えない)。
    no_start = authz.build_budget(ORIGIN, "full_site", {}, evidence, {"request_ledger": {ORIGIN: dict(ledger)}}, True)
    assert no_start["remaining"]["pages_per_run"] == 0
    # single は origin の累計上限のまま (run_start_ledger を見ない)。
    single = authz.build_budget(ORIGIN, "single", {}, evidence, coverage, True)
    assert single["remaining"]["pages"] == 0


def test_start_run_pins_baseline_and_charges_fresh_preflight(authz, tmp_path, write_json, monkeypatch):
    """--start-run は今の累計を run_start_ledger に固定し、robots を取り直して preflight を累計へ足す。"""
    calls = _stub_robots(monkeypatch, authz)
    write_json(tmp_path / "policy.json", NETWORK_POLICY)
    prior = {"requests": 200, "pages": 20, "bytes": 5000}
    cached = {"origin": ORIGIN, "url": ORIGIN + "/", "expires_at": "2099-01-01T00:00:00Z",
              "robots": {"source": "network", "status": "allow", "target_path_allowed": True}}
    cov = write_json(tmp_path / "site-coverage.json", {"request_ledger": {ORIGIN: dict(prior)}, "evidence": cached})

    rc, result = _c12(authz, tmp_path, ORIGIN + "/", "--crawl-mode", "full_site",
                      "--coverage-manifest-in", str(cov), "--start-run")
    assert rc == 0 and len(calls) == 1  # 前 run の証跡が TTL 内でも run の冒頭は取り直す
    coverage = _read(cov)
    assert coverage["run_start_ledger"] == {ORIGIN: prior}
    entry = coverage["request_ledger"][ORIGIN]
    assert entry["requests"] == 201 and entry["preflight_requests"] == 1
    assert entry["bytes"] == 5000 + len(ROBOTS_TXT.encode("utf-8"))
    assert entry["preflight_ids"] == [coverage["evidence"]["preflight_id"]]
    budget = _read(tmp_path / "authz" / "budget.json")
    assert budget["remaining"]["requests_per_run"] == authz.FULL_SITE_PER_RUN["requests_per_run"] - 1
    assert budget["remaining"]["pages_per_run"] == authz.FULL_SITE_PER_RUN["pages_per_run"]
    assert result["coverage_manifest_updated"] == str(cov)

    with pytest.raises(authz.UsageError, match="--start-run"):
        _c12(authz, tmp_path, ORIGIN + "/", "--start-run")


def test_robots_reused_within_ttl_without_get(authz, tmp_path, write_json, monkeypatch):
    """同じ origin・TTL 内の証跡があれば robots を GET せず、別 path は保存した robots.txt で判定し直す。"""
    calls = _stub_robots(monkeypatch, authz)
    write_json(tmp_path / "policy.json", NETWORK_POLICY)
    rc, _ = _c12(authz, tmp_path, ORIGIN + "/")
    assert rc == 0 and len(calls) == 1
    first = _read(tmp_path / "authz" / "authz.json")
    assert first["preflight_requests_used"] == 1 and first["preflight_id"]

    cov = write_json(tmp_path / "site-coverage.json", {
        "request_ledger": {ORIGIN: authz.charge_preflight({"requests": 1, "pages": 1, "bytes": 10}, first, ORIGIN)},
        "evidence": first,
    })
    before = cov.read_text(encoding="utf-8")

    rc, result = _c12(authz, tmp_path, ORIGIN + "/about", "--coverage-manifest-in", str(cov))
    reused = _read(tmp_path / "authz" / "authz.json")
    assert rc == 0 and len(calls) == 1 and result["preflight_requests_used"] == 0
    assert reused["source"] == "reused_cached" and reused["preflight_id"] is None
    assert reused["expires_at"] == first["expires_at"]  # 再利用で TTL を延ばさない
    assert reused["reused_from_url"] == ORIGIN + "/"
    assert cov.read_text(encoding="utf-8") == before  # 計上するものが無ければ書き戻さない
    budget = _read(tmp_path / "authz" / "budget.json")
    assert budget["remaining"]["requests"] == authz.SINGLE_RUNTIME["max_requests_per_origin"] - 2

    rc, result = _c12(authz, tmp_path, ORIGIN + "/private/x", "--coverage-manifest-in", str(cov))
    assert rc == 1 and result["reason"] == "robots_disallow" and len(calls) == 1

    expired = dict(first, expires_at="2000-01-01T00:00:00Z")
    write_json(cov, {"request_ledger": {ORIGIN: {"requests": 1}}, "evidence": expired})
    rc, _ = _c12(authz, tmp_path, ORIGIN + "/about", "--coverage-manifest-in", str(cov))
    assert rc == 0 and len(calls) == 2  # TTL 切れは取り直す


def test_preflight_cap_per_run_returns_unknown(authz, tmp_path, write_json, monkeypatch):
    """今 run の preflight が上限に達し、再利用できる証跡も無ければ GET せず unknown にする。"""
    calls = _stub_robots(monkeypatch, authz)
    write_json(tmp_path / "policy.json", NETWORK_POLICY)
    cap = authz.PREFLIGHT_MAX_REQUESTS
    cov = write_json(tmp_path / "site-coverage.json", {
        "request_ledger": {ORIGIN: {"requests": 9, "preflight_requests": cap + 1}},
        "run_start_ledger": {ORIGIN: {"requests": 3, "preflight_requests": 1}},
    })
    rc, result = _c12(authz, tmp_path, ORIGIN + "/", "--coverage-manifest-in", str(cov))
    assert rc == 1 and result["decision"] == "unknown" and result["reason"] == "preflight_cap_reached"
    assert calls == []

    # run の起点からまだ上限に届いていなければ GET する。
    write_json(cov, {"request_ledger": {ORIGIN: {"requests": 9, "preflight_requests": cap + 1}},
                     "run_start_ledger": {ORIGIN: {"requests": 3, "preflight_requests": cap}}})
    rc, _ = _c12(authz, tmp_path, ORIGIN + "/", "--coverage-manifest-in", str(cov))
    assert rc == 0 and len(calls) == 1

    # preflight も 1 request なので、single の累計上限を使い切った resume は robots を取りに行かない。
    spent = authz.SINGLE_RUNTIME["max_requests_per_origin"]
    write_json(cov, {"request_ledger": {ORIGIN: {"requests": spent}}})
    rc, result = _c12(authz, tmp_path, ORIGIN + "/", "--coverage-manifest-in", str(cov), "--start-run")
    assert rc == 1 and result["reason"] == "preflight_cap_reached" and len(calls) == 1
    assert _read(tmp_path / "authz" / "authz.json")["robots"]["error"] == "request budget exhausted before preflight"


def test_charge_preflight_counts_each_preflight_once(authz):
    evidence = {"origin": ORIGIN, "preflight_id": "abc", "preflight_requests_used": 1, "preflight_bytes": 30}
    once = authz.charge_preflight({"requests": 3, "bytes": 100, "pages": 1}, evidence, ORIGIN)
    assert once == {"requests": 4, "bytes": 130, "pages": 1, "preflight_requests": 1, "preflight_ids": ["abc"]}
    assert authz.charge_preflight(once, evidence, ORIGIN) == once
    assert authz.charge_preflight({"total_bytes": 5}, evidence, ORIGIN)["total_bytes"] == 35
    for skipped in (dict(evidence, origin="https://other.example"), dict(evidence, preflight_id=None),
                    dict(evidence, preflight_requests_used=0)):
        assert authz.charge_preflight({"requests": 3}, skipped, ORIGIN) == {"requests": 3}


def _network_like_inputs(authz, tmp_path, write_json, url, preflight_id="pf-1", preflight_bytes=40):
    """offline stub の allow 証跡に、network で送った preflight の印 (preflight_id) を付ける。"""
    policy = {"offline": True, "robots": {"http_status": 200, "target_path_allowed": True},
              "tos": {"decision": "allow", "basis": "fixture"}}
    evidence, _ = authz.build_authz_evidence(url, ORIGIN, policy, True, None)
    evidence.update(preflight_id=preflight_id, preflight_requests_used=1, preflight_bytes=preflight_bytes)
    dec, rea = authz.decide(evidence, policy)
    evidence.update(decision=dec, decision_reason=rea)
    budget = authz.build_budget(ORIGIN, "single", policy, evidence, None, dec == "allow")
    assert budget["remaining"]["requests"] == authz.SINGLE_RUNTIME["max_requests_per_origin"] - 1
    return (str(write_json(tmp_path / "authz.json", evidence)), str(write_json(tmp_path / "budget.json", budget)),
            evidence)


def test_fetch_snapshot_charges_preflight_once_and_keeps_run_start(fetch_snapshot, authz, tmp_path, write_json):
    url = ORIGIN + "/"
    ev, bud, _evidence = _network_like_inputs(authz, tmp_path, write_json, url)
    fixtures = write_json(tmp_path / "fx.json", {
        url: {"status": 200, "headers": {"content-type": "text/html"}, "body": "<html>home</html>"},
        ORIGIN + "/about": {"status": 200, "headers": {"content-type": "text/html"}, "body": "<html>about</html>"},
    })
    cov = tmp_path / "site-coverage.json"
    rc, _ = fetch_snapshot.run([
        "--url", url, "--out-dir", str(tmp_path / "p1"), "--authz-evidence", ev, "--request-budget", bud,
        "--no-assets", "--fixture-map", str(fixtures), "--coverage-manifest-out", str(cov),
    ])
    assert rc == 0
    ledger1 = _read(tmp_path / "p1" / "request-ledger.json")
    entry1 = _read(cov)["request_ledger"][ORIGIN]
    assert ledger1["preflight_charged"] == {"requests": 1, "bytes": 40}
    assert entry1["requests"] == ledger1["consumed_this_run"]["requests"] + 1
    assert entry1["bytes"] == ledger1["consumed_this_run"]["bytes"] + 40
    assert entry1["preflight_ids"] == ["pf-1"] and entry1["preflight_requests"] == 1

    coverage = _read(cov)
    coverage["run_start_ledger"] = {ORIGIN: {"requests": 0}}
    coverage["run_started_at"] = "2026-12-16T00:00:00Z"
    write_json(cov, coverage)
    rc, _ = fetch_snapshot.run([
        "--url", ORIGIN + "/about", "--out-dir", str(tmp_path / "p2"), "--authz-evidence", ev,
        "--request-budget", bud, "--no-assets", "--fixture-map", str(fixtures),
        "--coverage-manifest-in", str(cov), "--coverage-manifest-out", str(cov),
    ])
    assert rc == 0
    ledger2 = _read(tmp_path / "p2" / "request-ledger.json")
    after = _read(cov)
    assert ledger2["preflight_charged"] == {"requests": 0, "bytes": 0}  # 同じ preflight は二重に数えない
    assert after["request_ledger"][ORIGIN]["requests"] == entry1["requests"] + ledger2["consumed_this_run"]["requests"]
    assert after["request_ledger"][ORIGIN]["preflight_ids"] == ["pf-1"]
    assert after["run_start_ledger"] == {ORIGIN: {"requests": 0}}
    assert after["run_started_at"] == "2026-12-16T00:00:00Z"


def test_fetcher_waits_min_interval_before_first_request(fetch_snapshot):
    """C09 は最初のリクエストの前にも最小間隔を満額待つ (C12 の robots preflight の待ちと揃える)。"""
    waits: list[float] = []

    class Recording(fetch_snapshot.Fetcher):
        def _sleep(self, seconds):
            waits.append(seconds)

        def _do_request(self, url):
            self.network_requests += 1
            self._last_monotonic = fetch_snapshot.time.monotonic()
            return fetch_snapshot.FetchResult(200, {}, [], b"ok", False, url)

    fetcher = Recording(min_interval_ms=2000, backoff=dict(fetch_snapshot.DEFAULT_BACKOFF),
                        honor_retry_after=True, max_retries=1, max_body_bytes=1024)
    fetcher.fetch(ORIGIN + "/")
    assert waits and waits[0] == pytest.approx(2.0)
    fetcher.fetch(ORIGIN + "/about")
    assert len(waits) == 2 and 0 < waits[1] <= 2.0


def test_c12_robots_get_waits_min_interval_first(authz, monkeypatch):
    """C12 の robots preflight も送る前に最小間隔を待つ。"""
    order: list[str] = []
    monkeypatch.setattr(authz, "_SLEEP", lambda seconds: order.append(f"sleep:{seconds}"))

    class Refusing:
        def open(self, *_args, **_kwargs):
            order.append("get")
            raise urllib.error.URLError("offline test")

    monkeypatch.setattr(authz.urllib.request, "build_opener", lambda *_handlers: Refusing())
    fetched = authz._fetch_robots(ORIGIN)
    assert order == [f"sleep:{authz.INSTANT_LOAD_LEVERS['min_interval_ms'] / 1000.0}", "get"]
    assert fetched["http_status"] is None and fetched["bytes"] == 0


def test_r1_fetch_phase_declares_every_fetch_script_both_ways():
    """R1-fetch の連鎖が呼ぶ C12/C09/C15 が phase→resource と resource→phase の両方で結ばれている。"""
    from pathlib import Path

    skill = Path(__file__).resolve().parents[1] / "skills" / "run-extract-blueprint"
    manifest = json.loads((skill / "workflow-manifest.json").read_text(encoding="utf-8"))
    phases = {phase["id"]: set(phase["resourceIds"]) for phase in manifest["phases"]}
    resources = {res["id"]: res for res in manifest["resources"]}
    for phase_id, resource_ids in phases.items():
        for resource_id in resource_ids:
            assert phase_id in resources[resource_id]["phaseIds"], (phase_id, resource_id)
    for resource_id, res in resources.items():
        for phase_id in res["phaseIds"]:
            assert resource_id in phases[phase_id], (resource_id, phase_id)
        assert (skill / res["path"]).resolve().is_file(), res["path"]
    r1_scripts = {Path(resources[rid]["path"]).name for rid in phases["R1-fetch"] if resources[rid]["kind"] == "script"}
    assert r1_scripts == {"authz-classify.py", "fetch-snapshot.py", "browser-render.py"}
