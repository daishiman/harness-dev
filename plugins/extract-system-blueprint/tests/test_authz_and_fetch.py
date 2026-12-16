from __future__ import annotations

# /// script
# name: test-extract-system-blueprint-authz-fetch
# purpose: C12 authz-classify と C09 fetch-snapshot の正式 CLI・fail-closed・offline fixture 契約を検証する
# inputs:
#   - C12/C09 modules / pytest tmp_path fixtures
# outputs:
#   - pytest assertions and coverage evidence
# contexts: [C, E]
# network: false
# write-scope: pytest tmp_path only
# dependencies: [pytest]
# ///

import email
import json
import urllib.request

import pytest


ALLOW_POLICY = {
    "offline": True,
    "robots": {
        "http_status": 200,
        "target_path_allowed": True,
        "crawl_delay_ms": 0,
        "raw_excerpt": "User-agent: *\nAllow: /",
    },
    "tos": {"decision": "allow", "basis": "fixture"},
    "related_origins": ["https://static.example.com"],
}


def test_authz_cli_allow_budget_and_scope(authz, tmp_path, write_json, capsys):
    discovered = write_json(
        tmp_path / "discovered.json",
        [
            "https://example.com/about",
            "https://static.example.com/app.js",
            "https://twitter.com/example",
            "https://ads.example.net/banner",
            "https://external.example/path?utm_source=x",
            "not-a-url",
        ],
    )
    policy = write_json(tmp_path / "policy.json", ALLOW_POLICY)
    evidence = tmp_path / "evidence.json"
    budget = tmp_path / "budget.json"
    scope = tmp_path / "scope.json"
    rc = authz.main(
        [
            "--url", "https://example.com/",
            "--evidence-out", str(evidence),
            "--budget-out", str(budget),
            "--operator-policy", str(policy),
            "--crawl-mode", "full_site",
            "--discovered-urls", str(discovered),
            "--scope-manifest-out", str(scope),
        ]
    )
    result = json.loads(capsys.readouterr().out)
    assert rc == 0 and result["decision"] == "allow"
    assert json.loads(evidence.read_text())["robots"]["status"] == "allow"
    budget_doc = json.loads(budget.read_text())
    assert budget_doc["granted"] is True
    assert budget_doc["instant_load_levers"]["max_concurrency_per_origin"] == 1
    scope_doc = json.loads(scope.read_text())
    assert {x["reason"] for x in scope_doc["excluded"]} >= {
        "external_social", "external_utm_link", "undecidable_unparseable"
    }
    assert scope_doc["resume"]["multi_run_resume"] is True


def test_authz_deny_unknown_usage_and_helpers(authz, tmp_path, write_json, capsys):
    policy = write_json(tmp_path / "deny.json", {"offline": True})
    rc = authz.main([
        "--url", "https://example.com/x", "--evidence-out", str(tmp_path / "e.json"),
        "--budget-out", str(tmp_path / "b.json"), "--operator-policy", str(policy),
    ])
    assert rc == 1
    assert json.loads(capsys.readouterr().out)["authorized"] is False
    assert authz.main(["--url", "file:///tmp/x", "--evidence-out", "x", "--budget-out", "y"]) == 2
    capsys.readouterr()

    assert authz.classify_url("https://analytics.example.net/x", "https://example.com", set()) == (
        False, "external_tracker"
    )
    assert authz.classify_url("https://a8.net/x", "https://example.com", set()) == (
        False, "external_affiliate"
    )
    assert authz.decide({"expires_at": "2000-01-01T00:00:00Z"}, {})[1] == "evidence_expired"
    assert authz.decide({"robots": {"status": "allowed", "target_path_allowed": True}, "tos": {"decision": "deny"}}, {})[1] == "tos_prohibits"
    assert authz.decide({"robots": {"status": "unknown", "target_path_allowed": None}, "tos": {}}, {"decision_override": "allow"})[0] == "allow"


def test_authz_network_evidence_status_matrix(authz, monkeypatch):
    matrix = [
        ({"http_status": 200, "text": "User-agent: *\nDisallow: /private", "error": None}, "allow"),
        ({"http_status": 403, "text": None, "error": "http 403"}, "restricted"),
        ({"http_status": 404, "text": None, "error": "http 404"}, "no_robots"),
        ({"http_status": 503, "text": None, "error": "http 503"}, "unknown"),
    ]
    for fetched, expected in matrix:
        monkeypatch.setattr(authz, "_fetch_robots", lambda _origin, value=fetched: value)
        evidence, count = authz._robots_evidence(
            "https://example.com", "https://example.com/public", {}, offline=False
        )
        assert count == 1 and evidence["status"] == expected

    cached = {"expires_at": "2099-01-01T00:00:00Z", "robots": {"status": "allow"}}
    reused, count = authz.build_authz_evidence(
        "https://example.com", "https://example.com", {"offline": True}, True, cached
    )
    assert count == 0 and reused["source"] == "reused_cached"


def test_authz_full_site_budget_override_and_resume(authz):
    evidence = {"url": "https://example.com", "policy_version": "p", "expires_at": "2099-01-01T00:00:00Z"}
    coverage = {"request_ledger": {"https://example.com": {"requests": 2, "pages": 1, "bytes": 10}}}
    budget = authz.build_budget(
        "https://example.com", "full_site",
        {"per_run_override": {"approved_by_user": True, "pages_per_run": 2, "requests_per_run": 5}},
        evidence, coverage, True,
    )
    assert budget["limits"]["pages_per_run"] == 2
    assert budget["remaining"]["requests_per_run"] == 3
    ignored = authz.build_budget(
        "https://example.com", "full_site", {"per_run_override": {"pages_per_run": 99}},
        evidence, None, True,
    )
    assert "ignored" in ignored["per_run_override_note"]


def test_full_site_resume_starts_next_run_with_fresh_per_run_limit(authz):
    origin = "https://example.com"
    coverage = {"run_index": 1, "request_ledger": {
        origin: {"requests": 200, "pages": 20, "bytes": 15_000_000},
    }}
    budget = authz.build_budget(origin, "full_site", {}, {}, coverage, True)
    assert budget["remaining"]["requests_per_run"] == 200
    assert budget["remaining"]["pages_per_run"] == 20
    assert budget["budget_reset_on_retry"] is False


def test_fetch_snapshot_formal_self_test(fetch_snapshot, capsys):
    assert fetch_snapshot.main(["--self-test"]) == 0
    assert "self-test: PASS" in capsys.readouterr().out


def test_fetch_snapshot_usage(fetch_snapshot, capsys):
    assert fetch_snapshot.main([]) == 2
    assert "usage:" in capsys.readouterr().err
    assert fetch_snapshot._parse_retry_after({"retry-after": "1"}) == 1.0
    assert fetch_snapshot._parse_sitemap(b"<urlset><url><loc>https://example.com/a</loc></url></urlset>") == [
        "https://example.com/a"
    ]


def _fetch_inputs(authz, tmp_path, write_json, url, origin):
    """fetch-snapshot 用の allow evidence/budget ファイルを組む (offline fixture)。"""
    evidence, _ = authz.build_authz_evidence(url, origin, ALLOW_POLICY, True, None)
    decision, reason = authz.decide(evidence, ALLOW_POLICY)
    evidence["decision"], evidence["decision_reason"] = decision, reason
    budget = authz.build_budget(origin, "single", ALLOW_POLICY, evidence, None, decision == "allow")
    return (
        write_json(tmp_path / "evidence.json", evidence),
        write_json(tmp_path / "budget.json", budget),
    )


def test_fetch_snapshot_cross_origin_redirect_blocked(fetch_snapshot, authz, tmp_path, write_json):
    """same_origin_redirects_only: www サブドメインへの redirect も拒否し observation_gap 記録・本文非保存。"""
    url, origin = "https://example.com/", "https://example.com"
    ev_path, bg_path = _fetch_inputs(authz, tmp_path, write_json, url, origin)
    fixtures = write_json(tmp_path / "fx.json", {
        url: {"status": 301, "headers": {"location": "https://www.example.com/"}, "body": ""},
        "https://www.example.com/": {"status": 200, "headers": {"content-type": "text/html"},
                                     "body": "<html>cross-origin body</html>"},
    })
    out_dir = tmp_path / "out"
    rc, result = fetch_snapshot.run([
        "--url", url, "--out-dir", str(out_dir), "--authz-evidence", str(ev_path),
        "--request-budget", str(bg_path), "--no-assets", "--fixture-map", str(fixtures),
    ])
    assert rc == 1 and result["snapshot_count"] == 0 and result["observation_gap_count"] == 1
    assert "cross-origin-redirect-blocked" in result["primary_failed"]
    index = json.loads((out_dir / "snapshot-index.json").read_text())
    gap = index["observation_gaps"][0]
    assert gap["reason"] == "cross-origin-redirect-blocked"
    assert gap["redirect_origin"] == "https://www.example.com"
    assert gap["body_saved"] is False
    assert not (out_dir / "bodies").exists()  # 別 origin の応答本文はディスクに残らない


def test_fetch_snapshot_records_external_sitemap_without_request(fetch_snapshot, authz, tmp_path, write_json):
    url, origin = "https://example.com/", "https://example.com"
    ev_path, bg_path = _fetch_inputs(authz, tmp_path, write_json, url, origin)
    evidence = json.loads(ev_path.read_text())
    external = "https://outside.example/sitemap.xml"
    evidence["robots"]["raw_excerpt"] = f"User-agent: *\nSitemap: {external}"
    ev_path.write_text(json.dumps(evidence))
    fixtures = write_json(tmp_path / "fx.json", {
        url: {"status": 200, "headers": {"content-type": "text/html"}, "body": "<html></html>"},
        external: {"status": 403, "headers": {}, "body": ""},
    })
    out_dir = tmp_path / "out"
    rc, _ = fetch_snapshot.run([
        "--url", url, "--out-dir", str(out_dir), "--authz-evidence", str(ev_path),
        "--request-budget", str(bg_path), "--discover-urls", "--no-assets", "--fixture-map", str(fixtures),
    ])
    ledger = json.loads((out_dir / "request-ledger.json").read_text())
    assert rc == 0 and ledger["network_requests"] == 1
    assert {"url": external, "action": "excluded", "reason": "scope-blocked"} in ledger["events"]


def test_discovery_and_scope_share_the_run_budget(fetch_snapshot, authz, tmp_path, write_json):
    origin = "https://example.com"
    url = f"{origin}/"
    first = f"{origin}/first"
    second = f"{origin}/second"
    ev_path, bg_path = _fetch_inputs(authz, tmp_path, write_json, url, origin)
    original_budget = json.loads(bg_path.read_text())
    original_budget["remaining"]["requests"] = 3
    bg_path.write_text(json.dumps(original_budget))
    fixtures = write_json(tmp_path / "fixture.json", {
        url: {"status": 200, "headers": {"content-type": "text/html"},
              "body": '<a href="/first">First</a><a href="/second">Second</a>'},
        f"{origin}/sitemap.xml": {"status": 404, "headers": {}, "body": ""},
        first: {"status": 200, "headers": {"content-type": "text/html"}, "body": "<h1>First</h1>"},
        second: {"status": 200, "headers": {"content-type": "text/html"}, "body": "<h1>Second</h1>"},
    })
    out_dir = tmp_path / "out"
    state = out_dir / "crawl-resume-state.json"
    common = ["--url", url, "--out-dir", str(out_dir), "--authz-evidence", str(ev_path),
              "--request-budget", str(bg_path), "--no-assets", "--fixture-map", str(fixtures),
              "--coverage-manifest-out", str(state)]
    rc, _ = fetch_snapshot.run([*common, "--discover-urls"])
    assert rc == 0
    discovery = json.loads(state.read_text())
    assert discovery["current_run"]["network_requests"] == 2
    scope = authz.build_scope_manifest(url, origin, "full_site", {}, None, discovery)
    assert scope["resume"]["this_run"] == [first, second]
    scope_path = write_json(tmp_path / "scope.json", scope)
    rc, _ = fetch_snapshot.run([*common, "--coverage-manifest-in", str(state),
                               "--scope-manifest-in", str(scope_path), "--continue-run"])
    assert rc == 0
    finished = json.loads(state.read_text())
    ledger = finished["current_run"]
    assert finished["run_index"] == discovery["run_index"]
    assert ledger["network_requests"] == ledger["consumed_this_run"]["requests"] == 3
    assert ledger["remaining_after"]["requests"] == 0
    assert ledger["stopped"]["reason"] == "budget-exhausted"
    assert first in finished["covered"] and second in finished["pending"]


def test_full_site_scope_leaves_room_for_the_entry_page(fetch_snapshot, authz, tmp_path, write_json):
    """入口で使った 1 page を scope の枠から引くので、初回 run は pages 上限で止まらず残りを pending に回す。"""
    origin = "https://example.com"
    url = f"{origin}/"
    policy = {**ALLOW_POLICY, "per_run_override": {"approved_by_user": True, "pages_per_run": 3}}
    evidence, _ = authz.build_authz_evidence(url, origin, policy, True, None)
    evidence["decision"], evidence["decision_reason"] = authz.decide(evidence, policy)
    budget = authz.build_budget(origin, "full_site", policy, evidence, None, evidence["decision"] == "allow")
    ev_path = write_json(tmp_path / "evidence.json", evidence)
    bg_path = write_json(tmp_path / "budget.json", budget)
    pages = [f"{origin}/p{i}" for i in range(1, 5)]
    fixtures = write_json(tmp_path / "fixture.json", {
        url: {"status": 200, "headers": {"content-type": "text/html"},
              "body": "".join(f'<a href="/p{i}">P{i}</a>' for i in range(1, 5))},
        f"{origin}/sitemap.xml": {"status": 404, "headers": {}, "body": ""},
        **{page: {"status": 200, "headers": {"content-type": "text/html"}, "body": "<h1>page</h1>"}
           for page in pages},
    })
    out_dir = tmp_path / "out"
    state = out_dir / "crawl-resume-state.json"
    common = ["--url", url, "--out-dir", str(out_dir), "--authz-evidence", str(ev_path),
              "--request-budget", str(bg_path), "--no-assets", "--fixture-map", str(fixtures),
              "--coverage-manifest-out", str(state)]
    rc, _ = fetch_snapshot.run([*common, "--discover-urls"])
    assert rc == 0
    discovery = json.loads(state.read_text())
    assert discovery["current_run"]["remaining_after"]["pages"] == 2
    scope = authz.build_scope_manifest(url, origin, "full_site", policy, None, discovery)
    assert scope["crawl_profile"]["pages_left_this_run"] == 2
    assert scope["resume"]["this_run"] == pages[:2] and scope["resume"]["pending"] == pages[2:]
    scope_path = write_json(tmp_path / "scope.json", scope)
    rc, _ = fetch_snapshot.run([*common, "--coverage-manifest-in", str(state),
                               "--scope-manifest-in", str(scope_path), "--continue-run"])
    assert rc == 0
    finished = json.loads(state.read_text())
    assert finished["current_run"]["stopped"] is None
    assert finished["current_run"]["remaining_after"]["pages"] == 0
    assert set(pages[:2]) <= set(finished["covered"]) and set(pages[2:]) <= set(finished["pending"])


def test_fetch_snapshot_same_origin_redirect_followed(fetch_snapshot, authz, tmp_path, write_json):
    """同一 origin redirect は従来どおり追従し snapshot が保存される。"""
    url, origin = "https://example.com/", "https://example.com"
    ev_path, bg_path = _fetch_inputs(authz, tmp_path, write_json, url, origin)
    fixtures = write_json(tmp_path / "fx.json", {
        url: {"status": 302, "headers": {"location": "/home"}, "body": ""},
        "https://example.com/home": {"status": 200, "headers": {"content-type": "text/html"},
                                     "body": "<html>home</html>"},
    })
    out_dir = tmp_path / "out"
    rc, result = fetch_snapshot.run([
        "--url", url, "--out-dir", str(out_dir), "--authz-evidence", str(ev_path),
        "--request-budget", str(bg_path), "--no-assets", "--fixture-map", str(fixtures),
    ])
    assert rc == 0 and result["snapshot_count"] == 1 and result["observation_gap_count"] == 0
    index = json.loads((out_dir / "snapshot-index.json").read_text())
    snap = index["snapshots"][0]
    assert snap["url"] == url and snap["final_url"] == "https://example.com/home"
    assert (out_dir / "bodies").exists()


def test_fetch_snapshot_redirect_handler_leaves_redirects_to_the_budget_loop(fetch_snapshot):
    """urllib がリクエストを予算検査の外で送らない。"""
    handler = fetch_snapshot._ExplicitRedirectHandler()
    req = urllib.request.Request("https://example.com/")
    headers = email.message_from_string("")
    for target in ("https://www.example.com/", "https://example.com/next"):
        assert handler.redirect_request(req, None, 302, "Found", headers, target) is None


def test_fetch_snapshot_charges_each_retry_and_redirect_before_request(fetch_snapshot):
    fetcher = fetch_snapshot.FixtureFetcher({
        "https://example.com/": {"status": 302, "headers": {"location": "/next"}},
        "https://example.com/next": {"status": 429, "headers": {"retry-after": "0"}, "body": "busy"},
    }, min_interval_ms=0, backoff={}, honor_retry_after=True, max_retries=2, max_body_bytes=100)
    budget = fetch_snapshot.Budget({
        "granted": True, "remaining": {"requests": 2, "bytes": 100, "pages": 1},
    }, None)
    fetcher.budget = budget
    with pytest.raises(fetch_snapshot.StopFetching) as exc:
        fetcher.fetch("https://example.com/")
    assert exc.value.reason == "budget-exhausted"
    assert [attempt["status"] for attempt in fetcher.attempts] == [302, 429]
    assert fetcher.attempts[-1]["retry_after_ms"] == 0
    assert budget.consumed == {"requests": 2, "bytes": 4, "pages": 0}
