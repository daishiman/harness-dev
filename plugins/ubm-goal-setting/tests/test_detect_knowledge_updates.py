"""detect-knowledge-updates.py (C02) の差分検知テスト。

registry.json との MD5 照合による NEW/MODIFIED 検知・--all 強制・--since の追加再処理条件・
source_type 分類・registry キー再構成 (05_Project/UBM 相対)・利用者の記録の除外
(EXCLUDED_SUBDIRS) を検証する。
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
import subprocess
import sys
import unicodedata
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
DETECT = PLUGIN_ROOT / "skills/run-ubm-knowledge-sync/scripts/detect-knowledge-updates.py"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(DETECT), *args],
        capture_output=True, text=True,
    )


def md5(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def make_vault(tmp_path: Path) -> Path:
    """<tmp>/vault/05_Project/UBM/ 配下に .md を配置し UBM ディレクトリを返す。"""
    ubm = tmp_path / "vault" / "05_Project" / "UBM"
    (ubm / "YouTube").mkdir(parents=True)
    (ubm / "合宿").mkdir(parents=True)
    (ubm / "YouTube" / "2025-05-25 - test.md").write_text("content A", encoding="utf-8")
    (ubm / "合宿" / "2026-02-07 - camp.md").write_text("content B", encoding="utf-8")
    return ubm


def write_registry(tmp_path: Path, entries: list[dict]) -> Path:
    reg = tmp_path / "registry.json"
    reg.write_text(json.dumps({"total_processed": len(entries), "files": entries}), encoding="utf-8")
    return reg


def test_new_when_unregistered(tmp_path: Path):
    ubm = make_vault(tmp_path)
    # YouTube のみ登録済み(hash一致) → 合宿は NEW
    reg = write_registry(tmp_path, [
        {"file_path": "05_Project/UBM/YouTube/2025-05-25 - test.md", "file_hash": md5("content A")},
    ])
    r = run("--registry", str(reg), "--sources", str(ubm))
    assert r.returncode == 0
    assert "NEW|camp|" in r.stdout
    assert "05_Project/UBM/合宿/2026-02-07 - camp.md" in r.stdout
    # 登録済み一致は検知されない
    assert "NEW|youtube|" not in r.stdout
    assert "MODIFIED|youtube|" not in r.stdout


def test_modified_when_hash_differs(tmp_path: Path):
    ubm = make_vault(tmp_path)
    # YouTube を古いhashで登録 → 内容変更ありとして MODIFIED
    reg = write_registry(tmp_path, [
        {"file_path": "05_Project/UBM/YouTube/2025-05-25 - test.md", "file_hash": "stale0000"},
        {"file_path": "05_Project/UBM/合宿/2026-02-07 - camp.md", "file_hash": md5("content B")},
    ])
    r = run("--registry", str(reg), "--sources", str(ubm))
    assert r.returncode == 0
    assert "MODIFIED|youtube|" in r.stdout


def test_all_forces_new(tmp_path: Path):
    ubm = make_vault(tmp_path)
    reg = write_registry(tmp_path, [
        {"file_path": "05_Project/UBM/YouTube/2025-05-25 - test.md", "file_hash": md5("content A")},
        {"file_path": "05_Project/UBM/合宿/2026-02-07 - camp.md", "file_hash": md5("content B")},
    ])
    r = run("--registry", str(reg), "--sources", str(ubm), "--all")
    assert r.returncode == 0
    assert r.stdout.count("NEW|") == 2  # 登録済みでも全件 NEW


def test_no_change_when_all_match(tmp_path: Path):
    ubm = make_vault(tmp_path)
    reg = write_registry(tmp_path, [
        {"file_path": "05_Project/UBM/YouTube/2025-05-25 - test.md", "file_hash": md5("content A")},
        {"file_path": "05_Project/UBM/合宿/2026-02-07 - camp.md", "file_hash": md5("content B")},
    ])
    r = run("--registry", str(reg), "--sources", str(ubm))
    assert r.returncode == 0
    assert "更新はありません" in r.stdout
    assert "NEW|" not in r.stdout
    assert "MODIFIED|" not in r.stdout


def test_source_type_classification(tmp_path: Path):
    ubm = make_vault(tmp_path)
    reg = write_registry(tmp_path, [])
    r = run("--registry", str(reg), "--sources", str(ubm), "--all")
    # YouTube → youtube, 合宿 → camp
    assert "NEW|youtube|" in r.stdout
    assert "NEW|camp|" in r.stdout


def test_user_records_are_excluded_at_detection(tmp_path: Path):
    """目標設定/ と 挑戦宣言/ の下の .md は検知の段階で除き、他は検知する。"""
    ubm = make_vault(tmp_path)
    (ubm / "目標設定").mkdir()
    (ubm / "挑戦宣言" / "過去").mkdir(parents=True)
    (ubm / "目標設定" / "UBM - 1-週報 - 2026-01-05〜2026-01-11.md").write_text("goal", encoding="utf-8")
    (ubm / "挑戦宣言" / "UBM - 挑戦宣言 - 2026-10-01.md").write_text("declare", encoding="utf-8")
    (ubm / "挑戦宣言" / "過去" / "UBM - 挑戦宣言 - 2026-09-01.md").write_text("old", encoding="utf-8")
    (ubm / "UBM - 成果報告会.md").write_text("event", encoding="utf-8")
    reg = write_registry(tmp_path, [])
    for extra in ((), ("--all",)):
        r = run("--registry", str(reg), "--sources", str(ubm), *extra)
        assert r.returncode == 0
        assert "05_Project/UBM/目標設定/" not in r.stdout
        assert "05_Project/UBM/挑戦宣言/" not in r.stdout
        assert "05_Project/UBM/YouTube/2025-05-25 - test.md" in r.stdout
        assert "05_Project/UBM/合宿/2026-02-07 - camp.md" in r.stdout
        assert "05_Project/UBM/UBM - 成果報告会.md" in r.stdout
        assert r.stdout.count("NEW|") == 3
        assert "スキャン: 3 件" in r.stdout
        assert "除外: 3 件" in r.stdout


def test_missing_sources_returns_empty_success(tmp_path: Path):
    reg = write_registry(tmp_path, [])
    r = run("--registry", str(reg), "--sources", str(tmp_path / "nope"))
    assert r.returncode == 0
    assert "未接続" in r.stdout
    assert "スキャン: 0 件" in r.stdout
    assert "除外: 0 件" in r.stdout
    assert "処理対象合計: 0 件" in r.stdout


def test_missing_registry_is_input_error(tmp_path: Path):
    ubm = make_vault(tmp_path)
    r = run("--registry", str(tmp_path / "nope.json"), "--sources", str(ubm))
    assert r.returncode == 1


def test_missing_args_usage():
    r = run()
    assert r.returncode == 2


def test_since_reprocesses_only_matching_hash_strictly_after_date(tmp_path: Path):
    ubm = make_vault(tmp_path)
    youtube = ubm / "YouTube" / "2025-05-25 - test.md"
    camp = ubm / "合宿" / "2026-02-07 - camp.md"
    for file, day in [(youtube, "2026-10-08"), (camp, "2026-10-09")]:
        stamp = datetime.strptime(day, "%Y-%m-%d").timestamp()
        os.utime(file, (stamp, stamp))
    reg = write_registry(tmp_path, [
        {"file_path": "05_Project/UBM/YouTube/2025-05-25 - test.md", "file_hash": md5("content A")},
        {"file_path": "05_Project/UBM/合宿/2026-02-07 - camp.md", "file_hash": md5("content B")},
    ])
    result = run("--registry", str(reg), "--sources", str(ubm), "--since", "2026-10-08")
    assert result.returncode == 0
    assert "MODIFIED|camp|" in result.stdout
    assert "MODIFIED|youtube|" not in result.stdout


def test_since_does_not_drop_older_unregistered_or_changed_sources(tmp_path: Path):
    ubm = make_vault(tmp_path)
    stamp = datetime(2020, 1, 1).timestamp()
    for file in ubm.rglob("*.md"):
        os.utime(file, (stamp, stamp))
    reg = write_registry(tmp_path, [
        {"file_path": "05_Project/UBM/YouTube/2025-05-25 - test.md", "file_hash": "stale"},
    ])
    result = run("--registry", str(reg), "--sources", str(ubm), "--since", "2026-10-08")
    assert result.returncode == 0
    assert "MODIFIED|youtube|" in result.stdout
    assert "NEW|camp|" in result.stdout


def test_invalid_since_is_input_error_even_when_vault_disconnected(tmp_path: Path):
    reg = write_registry(tmp_path, [])
    for invalid in ["2026-02-30", "2026-2-01", "not-a-date"]:
        result = run("--registry", str(reg), "--sources", str(tmp_path / "missing"), "--since", invalid)
        assert result.returncode == 1
        assert "--since" in result.stderr


def test_all_user_record_output_directories_are_excluded(tmp_path: Path):
    import importlib.util
    import re
    spec = importlib.util.spec_from_file_location("detect_exclusions", DETECT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # A new vault writer outside this pair cannot silently become a knowledge source.
    output_roots = set()
    for skill in (PLUGIN_ROOT / "skills").glob("run-ubm-*/SKILL.md"):
        text = skill.read_text(encoding="utf-8")
        output_roots.update(re.findall(r"(?:保存先|出力契約)[^\n]*05_Project/UBM/([^/`]+?)/", text))
    assert output_roots
    assert output_roots <= set(module.EXCLUDED_SUBDIRS)
    # Daily lives outside --sources and therefore needs no extra detector exclusion.
    assert "Daily" not in module.EXCLUDED_SUBDIRS


# --- 壊れた registry・--help・`.md` という名前のディレクトリ ---


@pytest.mark.parametrize("content", [
    "{broken",
    "[]",
    json.dumps({"files": {"a": "b"}}),
    json.dumps({"files": ["05_Project/UBM/YouTube/2025-05-25 - test.md"]}),
    json.dumps({"files": [{"file_path": "05_Project/UBM/YouTube/2025-05-25 - test.md", "file_hash": 12345}]}),
    json.dumps({"files": [{"file_path": 3, "file_hash": "x"}]}),
    b"\xff\xfe{",
])
def test_broken_registry_is_input_error_without_traceback(tmp_path: Path, content):
    ubm = make_vault(tmp_path)
    reg = tmp_path / "registry.json"
    if isinstance(content, bytes):
        reg.write_bytes(content)
    else:
        reg.write_text(content, encoding="utf-8")
    result = run("--registry", str(reg), "--sources", str(ubm))
    assert result.returncode == 1, result.stdout + result.stderr
    assert "Traceback" not in result.stderr
    assert "registry" in result.stderr
    assert "NEW|" not in result.stdout


def test_null_file_hash_entry_is_accepted(tmp_path: Path):
    # 直接貼付のソースは file_hash が null。形の検査で落とさない。
    ubm = make_vault(tmp_path)
    reg = write_registry(tmp_path, [
        {"file_path": "05_Project/UBM/貼付/x.md", "file_hash": None, "_note": "file_hash なし"},
    ])
    result = run("--registry", str(reg), "--sources", str(ubm))
    assert result.returncode == 0, result.stderr


def test_help_exits_0():
    result = run("--help")
    assert result.returncode == 0
    assert "--registry" in result.stdout


def test_directory_named_md_is_not_a_source(tmp_path: Path):
    ubm = make_vault(tmp_path)
    (ubm / "YouTube" / "folder.md").mkdir()
    reg = write_registry(tmp_path, [])
    result = run("--registry", str(reg), "--sources", str(ubm))
    assert result.returncode == 0, result.stderr
    assert "Traceback" not in result.stderr
    assert "folder.md" not in result.stdout
    assert "スキャン: 2 件" in result.stdout


def test_generated_workspaces_do_not_become_teaching_sources(tmp_path: Path):
    ubm = make_vault(tmp_path)
    for name in ("HTML表示改善", "ナレッジ同期"):
        target = ubm / name / "plugin-copy" / "skills"
        target.mkdir(parents=True)
        (target / "generated.md").write_text("生成した検証資料", encoding="utf-8")
    (ubm / "教材").mkdir()
    (ubm / "教材" / "北原さんの助言.md").write_text("共有された原文", encoding="utf-8")
    reg = write_registry(tmp_path, [])
    for extra in ((), ("--all",)):
        result = run("--registry", str(reg), "--sources", str(ubm), *extra)
        assert result.returncode == 0
        rows = [line for line in result.stdout.splitlines() if line.startswith("NEW|")]
        assert len(rows) == 3
        assert all("/HTML表示改善/" not in line and "/ナレッジ同期/" not in line for line in rows)
        assert any("/教材/北原さんの助言.md" in line for line in rows)
        assert any(line.startswith("NEW|teaching-material|") and "/UBM/教材/" in line for line in rows)
        assert "除外: 2 件" in result.stdout


def test_personal_records_and_digests_are_excluded_but_lessons_are_kept(tmp_path: Path):
    """利用者の記録・二次まとめ・検証記録は除き、助言の原本の置き場は除かない。"""
    ubm = make_vault(tmp_path)
    excluded = ("提出用月報", "引き継ぎ", "北原さんへの報告", "フォーマット", "北原さんマインド", "実行記録", "検証")
    kept = ("アカデミー", "LINE", "兵庫支部会", "教材", "動画教材", "月報フィードバック")
    for name in excluded + kept:
        (ubm / name / "sub").mkdir(parents=True)
        (ubm / name / "sub" / "note.md").write_text(name, encoding="utf-8")
    reg = write_registry(tmp_path, [])
    for extra in ((), ("--all",)):
        result = run("--registry", str(reg), "--sources", str(ubm), *extra)
        assert result.returncode == 0
        rows = [line for line in result.stdout.splitlines() if line.startswith("NEW|")]
        for name in excluded:
            assert not any(f"/UBM/{name}/" in line for line in rows), name
        for name in kept:
            assert any(f"/UBM/{name}/" in line for line in rows), name
        assert f"除外: {len(excluded)} 件" in result.stdout


def test_monthly_feedback_under_video_lessons_keeps_its_own_type(tmp_path: Path):
    """実物の置き場は 動画教材/月報フィードバック/。教材の種別に吸われない。"""
    ubm = make_vault(tmp_path)
    feedback = ubm / "動画教材" / "月報フィードバック"
    feedback.mkdir(parents=True)
    (feedback / "2026-01-09 - note.md").write_text("指摘", encoding="utf-8")
    (ubm / "動画教材" / "lesson.md").write_text("教材", encoding="utf-8")
    result = run("--registry", str(write_registry(tmp_path, [])), "--sources", str(ubm))
    assert result.returncode == 0
    types = {line.rsplit("/", 1)[1]: line.split("|")[1] for line in result.stdout.splitlines() if line.startswith("NEW|")}
    assert types["2026-01-09 - note.md"] == "monthly-feedback"
    assert types["lesson.md"] == "teaching-material"


def missing_lines(stdout: str) -> list[str]:
    return [line for line in stdout.splitlines() if line.startswith("MISSING|")]


GONE = "05_Project/UBM/YouTube/gone.md"


def test_missing_registered_source_is_reported_but_not_a_target(tmp_path: Path):
    ubm = make_vault(tmp_path)
    reg = write_registry(tmp_path, [
        {"file_path": "05_Project/UBM/YouTube/2025-05-25 - test.md", "file_hash": md5("content A")},
        {"file_path": "05_Project/UBM/合宿/2026-02-07 - camp.md", "file_hash": md5("content B")},
        {"file_path": GONE, "file_hash": "deadbeef"},
    ])
    before = reg.read_bytes()
    r = run("--registry", str(reg), "--sources", str(ubm))
    assert r.returncode == 0
    assert missing_lines(r.stdout) == [f"MISSING|{GONE}"]
    assert "処理対象合計: 0 件" in r.stdout
    assert "更新はありません" in r.stdout
    assert "NEW|" not in r.stdout and "MODIFIED|" not in r.stdout
    assert reg.read_bytes() == before


def test_missing_ignores_sources_that_never_lived_in_the_vault(tmp_path: Path):
    """同梱ソース・直接貼り付け (hash null)・除外先に実在するファイルは、消えたとは言わない。"""
    ubm = make_vault(tmp_path)
    (ubm / "目標設定").mkdir()
    (ubm / "目標設定" / "kept.md").write_text("mine", encoding="utf-8")
    reg = write_registry(tmp_path, [
        {"file_path": "knowledge/sources/bundled.md", "file_hash": "deadbeef"},
        {"file_path": "05_Project/UBM/pasted.md", "file_hash": None},
        {"file_path": "05_Project/UBM/目標設定/kept.md", "file_hash": md5("mine")},
    ])
    r = run("--registry", str(reg), "--sources", str(ubm))
    assert r.returncode == 0
    assert missing_lines(r.stdout) == []


def test_missing_compares_unicode_normalized_paths(tmp_path: Path):
    ubm = make_vault(tmp_path)
    (ubm / "YouTube" / unicodedata.normalize("NFD", "ガイド.md")).write_text("g", encoding="utf-8")
    reg = write_registry(tmp_path, [
        {"file_path": unicodedata.normalize("NFC", "05_Project/UBM/YouTube/ガイド.md"), "file_hash": md5("g")},
    ])
    r = run("--registry", str(reg), "--sources", str(ubm))
    assert r.returncode == 0
    assert missing_lines(r.stdout) == []


def test_all_reports_missing_and_still_runs_without_usable_registry(tmp_path: Path):
    ubm = make_vault(tmp_path)
    reg = write_registry(tmp_path, [{"file_path": GONE, "file_hash": "deadbeef"}])
    r = run("--registry", str(reg), "--sources", str(ubm), "--all")
    assert r.returncode == 0
    assert missing_lines(r.stdout) == [f"MISSING|{GONE}"]
    assert "処理対象合計: 2 件" in r.stdout

    reg.write_text("{broken", encoding="utf-8")
    for path in (reg, tmp_path / "none.json"):
        r = run("--registry", str(path), "--sources", str(ubm), "--all")
        assert r.returncode == 0
        assert "処理対象合計: 2 件" in r.stdout
        assert missing_lines(r.stdout) == []
        assert "MISSING は調べていません" in r.stderr


def test_disconnected_vault_does_not_report_everything_missing(tmp_path: Path):
    reg = write_registry(tmp_path, [{"file_path": GONE, "file_hash": "deadbeef"}])
    r = run("--registry", str(reg), "--sources", str(tmp_path / "vault/05_Project/UBM"))
    assert r.returncode == 0
    assert missing_lines(r.stdout) == []
