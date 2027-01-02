#!/usr/bin/env python3
# /// script
# name: test-build-fetched-references
# version: 0.1.0
# purpose: run-system-spec-doc-fetch の R3 assembler (build-fetched-references.py) の記録形状ユニットと、IN1 受入 (plugin-root validate-source-citation.py が fixture fetched-references を全件対応/公式host一致で exit0・負例で検出) を検証する pytest。
# inputs:
#   - argv: pytest 経由 (直接 argv は取らない)
# outputs:
#   - stdout: pytest 結果
#   - exit: 0=all pass / 1=failure
# contexts: [E, C]
# network: false
# write-scope: none (tmp_path のみ)
# dependencies: []
# requires-python: ">=3.9"
# ///
"""build-fetched-references.py (R3) と validate-source-citation.py (IN1) の検証。

ハイフン名モジュールを importlib で in-process ロードし、関数と main() CLI 経路の
双方を直接呼ぶ (coverage が CLI 分岐も計測できる)。validate-source-citation.py は
plugin-root の共有 script を read-only で呼び出す (本 skill 配下は改変しない)。
"""
from __future__ import annotations

import importlib.util
import hashlib
import json
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parent.parent
PLUGIN_ROOT = SKILL_DIR.parent.parent  # plugins/system-spec-harness
FIXTURES = Path(__file__).resolve().parent


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bfr = _load("bfr", SKILL_DIR / "scripts" / "build-fetched-references.py")
vsc = _load("vsc", PLUGIN_ROOT / "scripts" / "validate-source-citation.py")


# --------------------------------------------------------------------------- #
# record 素材 fixtures                                                          #
# --------------------------------------------------------------------------- #
def _react_rec() -> dict:
    return {
        "target_id": "react",
        "retrieved_at": "2026-07-11T00:00:00Z",
        "source_url": "https://react.dev/reference/react",
        "official_publisher": "Meta",
        "official_host": "react.dev",
        "version": "19.0",
        "latest_checked_at": "2026-07-11T00:00:00Z",
        "evidence_ref": "evidence/react.txt",
        "evidence_sha256": "a" * 64,
        "summary": "React reference",
    }


def _postgres_rec() -> dict:
    return {
        "target_id": "postgres",
        "retrieved_at": "2026-07-11T00:05:00Z",
        "source_url": "https://www.postgresql.org/docs/",
        "official_publisher": "PGDG",
        "last_updated": "2026-05-01",
        "latest_checked_at": "2026-07-11T00:05:00Z",
        "evidence_ref": "evidence/postgres.txt",
        "evidence_sha256": "b" * 64,
        "summary": "PostgreSQL docs",
    }


# --------------------------------------------------------------------------- #
# build_record: 正例 / 各負例                                                   #
# --------------------------------------------------------------------------- #
def test_build_record_version_path():
    out = bfr.build_record(_react_rec())
    assert out["target_id"] == "react"
    assert out["official_host"] == "react.dev"
    assert out["version"] == "19.0"
    # 出力キー順が契約順で欠落フィールドを含まない (last_updated は無い)
    assert "last_updated" not in out
    assert list(out.keys())[0] == "target_id"


def test_build_record_last_updated_path_derives_host():
    # official_host 未指定でも source_url から導出される
    rec = _postgres_rec()
    out = bfr.build_record(rec)
    assert out["official_host"] == "postgresql.org"
    assert out["last_updated"] == "2026-05-01"
    assert "version" not in out


def test_build_record_not_dict():
    with pytest.raises(bfr.RecordError, match="オブジェクト"):
        bfr.build_record("x")


def test_build_record_missing_target_id():
    rec = _react_rec()
    del rec["target_id"]
    with pytest.raises(bfr.RecordError, match="target_id"):
        bfr.build_record(rec)


@pytest.mark.parametrize(
    "field", ["source_url", "official_publisher", "retrieved_at", "latest_checked_at", "evidence_ref", "evidence_sha256", "summary"]
)
def test_build_record_missing_required_field(field):
    rec = _react_rec()
    del rec[field]
    with pytest.raises(bfr.RecordError, match=field):
        bfr.build_record(rec)


def test_build_record_no_version_no_last_updated():
    rec = _react_rec()
    rec.pop("version", None)
    rec.pop("last_updated", None)
    with pytest.raises(bfr.RecordError, match="last_updated"):
        bfr.build_record(rec)


def test_build_record_rejects_non_sha256_evidence_digest():
    rec = _react_rec()
    rec["evidence_sha256"] = "not-a-digest"
    with pytest.raises(bfr.RecordError, match="evidence_sha256"):
        bfr.build_record(rec)


def test_build_record_unparseable_url():
    rec = _react_rec()
    rec["source_url"] = "notaurl"
    with pytest.raises(bfr.RecordError, match="host を解決できない"):
        bfr.build_record(rec)


def test_build_record_host_mismatch():
    rec = _react_rec()
    rec["source_url"] = "https://random-blog.example/react"
    with pytest.raises(bfr.RecordError, match="不一致"):
        bfr.build_record(rec)


def test_host_helpers():
    assert bfr.host_of("https://www.React.dev/x") == "react.dev"
    assert bfr.host_of("") == ""
    assert bfr.norm_host("") == ""


# --------------------------------------------------------------------------- #
# prose_version_drift: 散文の版表記が version から取り残されるのを塞ぐ           #
# --------------------------------------------------------------------------- #
def _pnpm_rec(summary: str) -> dict:
    return {
        "target_id": "pnpm",
        "retrieved_at": "2026-08-16T00:00:00Z",
        "source_url": "https://pnpm.io/",
        "official_publisher": "pnpm",
        "version": "11.22.0",
        "latest_checked_at": "2026-08-16T00:00:00Z",
        "evidence_ref": "evidence/pnpm.json",
        "evidence_sha256": "c" * 64,
        "summary": summary,
    }


def test_prose_version_drift_detects_stale_head():
    # 実際に起きた欠陥: version は更新されたが summary 先頭が旧版を現在形で主張し続けた。
    rec = _pnpm_rec("現行安定版は 11.16.0。\n\n鮮度再照合 (2026-08-16): latest=11.22.0")
    assert "11.16.0" in bfr.prose_version_drift(rec)
    with pytest.raises(bfr.RecordError, match="食い違う"):
        bfr.build_record(rec)


def test_prose_version_drift_detects_stale_head_across_major_upgrade():
    rec = _pnpm_rec("現行安定版は 11.22.0。")
    rec["version"] = "12.0.0"
    assert "11.22.0" in bfr.prose_version_drift(rec)


@pytest.mark.parametrize(
    "summary",
    ["現行安定版は11.16.0。", "最新安定版は 11.16.0。", "最新安定版は11.16.0。", "版は11.16.0 のまま"],
)
def test_prose_version_drift_detects_unspaced_and_latest_stable(summary):
    # 日本語の直後に空白なしで続く版と「最新安定版」の主張も、取り残しとして拾う。
    assert "11.16.0" in bfr.prose_version_drift(_pnpm_rec(summary))


def test_prose_version_drift_ignores_dates_and_hash_fragments():
    rec = _pnpm_rec("2026-08-16T02:49:50Z に照合。sha abc11.16.0def、tag build-11.16.0")
    assert bfr.prose_version_drift(rec) is None


def test_prose_version_drift_allows_current_head():
    rec = _pnpm_rec("現行安定版は 11.22.0。\n\n[以下は履歴] 2026-07 の照合では 11.16.0 だった")
    assert bfr.prose_version_drift(rec) is None
    assert bfr.build_record(rec)["version"] == "11.22.0"


def test_prose_version_drift_ignores_history_region():
    # 履歴・訂正・再照合の段落に旧版が残るのは正しい記録なので違反にしない。
    rec = _pnpm_rec("現行安定版は 11.22.0。\n[訂正] 旧 summary は 11.16.0 と書いていた")
    assert bfr.prose_version_drift(rec) is None


def test_prose_version_drift_allows_series_notation():
    # version=7.0.2 に対する散文の「現行メジャーは 7.0」は取り残しではない。
    rec = _pnpm_rec("現行メジャーは 11.22 系")
    assert bfr.prose_version_drift(rec) is None


def test_prose_version_drift_accepts_v_prefix():
    rec = _pnpm_rec("最新パッチは v11.22.0")
    assert bfr.prose_version_drift(rec) is None


def test_prose_version_drift_ignores_other_products_versions():
    # 依存要件や対応ブラウザの版 (別 major) を自製品の版と取り違えない。
    rec = _pnpm_rec("Node.js 20 以上と TypeScript 5.5 以降、Safari 16.4 以降を要求する")
    assert bfr.prose_version_drift(rec) is None


def test_prose_version_drift_skips_non_semver_version():
    # 日付運用の record (version 無し / last_updated のみ) は対象外。
    rec = _postgres_rec()
    assert bfr.prose_version_drift(rec) is None


def test_version_compatible_prefix_rule():
    assert bfr._version_compatible("7.0.2", "7.0")
    assert bfr._version_compatible("7.0", "7.0.2")
    assert not bfr._version_compatible("7.0.2", "7.1")


# --------------------------------------------------------------------------- #
# assemble: 全件 / 重複 / 非配列                                                #
# --------------------------------------------------------------------------- #
def test_assemble_ok_preserves_order():
    result = bfr.assemble([_react_rec(), _postgres_rec()])
    ids = [r["target_id"] for r in result["references"]]
    assert ids == ["react", "postgres"]


def test_assemble_duplicate_target():
    with pytest.raises(bfr.RecordError, match="重複"):
        bfr.assemble([_react_rec(), _react_rec()])


def test_assemble_not_list():
    with pytest.raises(bfr.RecordError, match="配列でない"):
        bfr.assemble({"react": 1})


def test_missing_targets_detects_gap():
    result = bfr.assemble([_react_rec()])
    targets = {"targets": [{"target_id": "react"}, {"target_id": "postgres"}]}
    assert bfr.missing_targets(targets, result) == ["postgres"]
    # 文字列配列の targets も対応
    assert bfr.missing_targets({"targets": ["react"]}, result) == []


# --------------------------------------------------------------------------- #
# main() CLI 分岐                                                               #
# --------------------------------------------------------------------------- #
def _write(tmp_path: Path, name: str, obj) -> str:
    p = tmp_path / name
    p.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    return str(p)


def _attach_evidence(tmp_path: Path, records: list[dict]) -> None:
    evidence_dir = tmp_path / "evidence"
    evidence_dir.mkdir(exist_ok=True)
    for record in records:
        path = evidence_dir / f"{record['target_id']}.txt"
        # 版番号を証跡本文へ含める。実取得の証跡なら記録した version が本文に現れるのが
        # 正常形で、含まない fixture は「値がどこから来たか不明な記録」を正例として
        # 固定してしまう (C13 F7)。
        version = record.get("version")
        suffix = f" version {version}" if version else ""
        content = f"WebFetch evidence for {record['target_id']}{suffix}\n".encode()
        path.write_bytes(content)
        record["evidence_ref"] = str(path.relative_to(tmp_path))
        record["evidence_sha256"] = hashlib.sha256(content).hexdigest()


def test_main_assemble_stdout_ok(tmp_path, capsys):
    recs = _write(tmp_path, "recs.json", [_react_rec(), _postgres_rec()])
    assert bfr.main(["assemble", "--records", recs]) == 0
    out = json.loads(capsys.readouterr().out)
    assert len(out["references"]) == 2


def test_main_assemble_records_wrapper_and_out_file(tmp_path):
    recs = _write(tmp_path, "recs.json", {"records": [_react_rec()]})
    out = tmp_path / "fetched-references.json"
    assert bfr.main(["assemble", "--records", recs, "--out", str(out)]) == 0
    written = json.loads(out.read_text(encoding="utf-8"))
    assert written["references"][0]["target_id"] == "react"


def test_main_assemble_with_targets_ok(tmp_path):
    recs = _write(tmp_path, "recs.json", [_react_rec(), _postgres_rec()])
    tgt = _write(tmp_path, "t.json", {"targets": [{"target_id": "react"}, {"target_id": "postgres"}]})
    assert bfr.main(["assemble", "--records", recs, "--targets", tgt]) == 0


def test_main_assemble_targets_missing_returns_1(tmp_path):
    recs = _write(tmp_path, "recs.json", [_react_rec()])
    tgt = _write(tmp_path, "t.json", {"targets": [{"target_id": "react"}, {"target_id": "postgres"}]})
    assert bfr.main(["assemble", "--records", recs, "--targets", tgt]) == 1


def test_main_assemble_record_error_returns_1(tmp_path):
    bad = _react_rec()
    del bad["summary"]
    recs = _write(tmp_path, "recs.json", [bad])
    assert bfr.main(["assemble", "--records", recs]) == 1


def test_main_missing_file_returns_2(tmp_path):
    assert bfr.main(["assemble", "--records", str(tmp_path / "nope.json")]) == 2


def test_main_bad_json_returns_2(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert bfr.main(["assemble", "--records", str(bad)]) == 2


# --------------------------------------------------------------------------- #
# IN1 受入: 組み立て結果が validate-source-citation.py を通る (end-to-end)      #
# --------------------------------------------------------------------------- #
def test_in1_assembled_output_passes_source_citation(tmp_path):
    records = [_react_rec(), _postgres_rec()]
    _attach_evidence(tmp_path, records)
    result = bfr.assemble(records)
    refs = _write(tmp_path, "fetched-references.json", result)
    tgt = _write(tmp_path, "t.json", {"targets": [{"target_id": "react"}, {"target_id": "postgres"}]})
    assert vsc.main(["--targets", tgt, "--references", refs, "--repo-root", str(tmp_path)]) == 0


# --------------------------------------------------------------------------- #
# IN1 受入: fixture ファイルに対する validate-source-citation.py の正例/負例    #
# --------------------------------------------------------------------------- #
def test_in1_fixture_valid_exit0():
    targets = str(FIXTURES / "fixture-targets.json")
    refs = str(FIXTURES / "fixture-references-valid.json")
    assert vsc.main(["--targets", targets, "--references", refs, "--repo-root", str(SKILL_DIR)]) == 0


def _fixture_findings(name: str) -> list[str]:
    targets = json.loads((FIXTURES / "fixture-targets.json").read_text(encoding="utf-8"))
    refs = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
    return vsc.validate(targets, refs, repo_root=SKILL_DIR)


# 負例は正例から 1 か所だけ変えたものにし、落ちる理由が意図した 1 つだけであることを確かめる。
# 別の理由 (digest 不一致・retrieved_at の一括一致) でも落ちると、意図した検査が壊れても緑のままになる。
def test_in1_fixture_missing_target_fails_only_on_missing():
    findings = _fixture_findings("fixture-references-missing.json")
    assert len(findings) == 1, findings
    assert "参照欠落" in findings[0] and "postgres" in findings[0]


def test_in1_fixture_host_mismatch_fails_only_on_host():
    findings = _fixture_findings("fixture-references-host-mismatch.json")
    assert len(findings) == 1, findings
    assert "official_host" in findings[0] and "react" in findings[0]


def test_in1_fixture_negative_cli_exit1(capsys):
    targets = str(FIXTURES / "fixture-targets.json")
    for name in ("fixture-references-missing.json", "fixture-references-host-mismatch.json"):
        refs = str(FIXTURES / name)
        assert vsc.main(["--targets", targets, "--references", refs, "--repo-root", str(SKILL_DIR)]) == 1
    assert "FAIL: 1 件" in capsys.readouterr().err


# --------------------------------------------------------------------------- #
# version_derived_from: 版番号が本文に出ないページを派生元の版で記録する経路     #
# --------------------------------------------------------------------------- #
def _derived_pair(tmp_path: Path) -> list[dict]:
    """react (版が本文にある) と、react の版で記録する react-howto (本文に版が無い) の 2 件。"""
    origin = _react_rec()
    howto = _react_rec()
    howto.update(
        target_id="react-howto",
        retrieved_at="2026-07-11T00:01:00Z",
        source_url="https://react.dev/learn",
        summary="React の how-to。版番号は本文に無いので react の版で記録する",
        version_derived_from="react",
    )
    _attach_evidence(tmp_path, [origin])
    evidence = tmp_path / "evidence" / "react-howto.txt"
    content = b"WebFetch evidence for react-howto (no version string on this page)\n"
    evidence.write_bytes(content)
    howto["evidence_ref"] = str(evidence.relative_to(tmp_path))
    howto["evidence_sha256"] = hashlib.sha256(content).hexdigest()
    return [origin, howto]


def test_build_record_keeps_version_derived_from(tmp_path):
    _, howto = _derived_pair(tmp_path)
    assert bfr.build_record(howto)["version_derived_from"] == "react"
    assert "version_derived_from" not in bfr.build_record(_react_rec())


def test_in1_assemble_then_validate_with_version_derived_from(tmp_path):
    # assemble が派生元の欄を落とすと、続く validate は F7 (版番号が証跡に現れない) で落ちる。
    refs = _write(tmp_path, "fetched-references.json", bfr.assemble(_derived_pair(tmp_path)))
    tgt = _write(tmp_path, "t.json", {"targets": ["react", "react-howto"]})
    assert vsc.main(["--targets", tgt, "--references", refs, "--repo-root", str(tmp_path)]) == 0


def test_in1_without_version_derived_from_fails_f7(tmp_path):
    records = _derived_pair(tmp_path)
    del records[1]["version_derived_from"]
    refs = _write(tmp_path, "fetched-references.json", bfr.assemble(records))
    tgt = _write(tmp_path, "t.json", {"targets": ["react", "react-howto"]})
    assert vsc.main(["--targets", tgt, "--references", refs, "--repo-root", str(tmp_path)]) == 1


def test_c02_contract_owns_seed_outside_candidate_qualification():
    skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    identify = (SKILL_DIR / "prompts" / "R1-identify.md").read_text(encoding="utf-8")
    fetch = (SKILL_DIR / "prompts" / "R2-fetch.md").read_text(encoding="utf-8")
    record = (SKILL_DIR / "prompts" / "R3-record.md").read_text(encoding="utf-8")
    assert "Knowledge qualification担当" in skill
    assert "knowledge_candidates[].status=discovered" in identify
    assert "official_or_primary:true" in fetch
    assert "set-knowledge-candidate" in record
    assert "二次ブログだけではqualifiedにしない" in fetch

