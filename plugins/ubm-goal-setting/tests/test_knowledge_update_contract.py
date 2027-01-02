"""更新 (mode: update)・分割 (mode: split)・グラフ同期の条件・登録行の定義が、文書とデータで食い違わないことを確かめる。

更新の手順の正本は rules の Rule C / Rule F。文書の要点は正本とずれやすいので、要の条件だけを固定する。
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = PLUGIN_ROOT / "skills/run-ubm-knowledge-sync"
RULES = (PLUGIN_ROOT / "references/agent-knowledge-extractor-rules.md").read_text(encoding="utf-8")
STEPS = (PLUGIN_ROOT / "references/agent-knowledge-extractor-steps.md").read_text(encoding="utf-8")
AGENT = (PLUGIN_ROOT / "agents/knowledge-extractor.md").read_text(encoding="utf-8")
SKILL = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
PHASES = {p["id"]: p for p in json.loads((SKILL_DIR / "workflow-manifest.json").read_text(encoding="utf-8"))["phases"]}
KNOWLEDGE = PLUGIN_ROOT / "knowledge"


def phase(prefix: str) -> dict:
    return next(p for pid, p in PHASES.items() if pid.lower().startswith(prefix))


def update_section() -> str:
    return RULES.split('### `mode: "update"`', 1)[1].split("\n### ", 1)[0]


def test_numbering_never_reuses_deleted_ids():
    numbering = RULES.split("Step C-2:", 1)[1].split("Step C-3", 1)[0]
    assert "deleted_entry_ids" in numbering and "extracted_entry_ids" in numbering


def test_update_checks_both_sides_before_deleting():
    section = update_section()
    collect, confirm = section.index("Step U-1:"), section.index("Step U-2:")
    assert collect < confirm < section.index("Step U-3:") < section.index("Step U-4:")
    assert "05_Project/UBM/" in section[collect:confirm]
    assert "source.file" in section[collect:confirm] and "extracted_entry_ids" in section[collect:confirm]
    assert "他の登録行" in section[confirm:]
    assert "duplicate_entry_ids" in section and "related" in section


def test_shrink_threshold_is_written_in_one_place():
    assert RULES.count("半分未満") == 1
    for text in (STEPS, AGENT, SKILL, json.dumps(PHASES, ensure_ascii=False)):
        assert "半分未満" not in text
        assert "要確認" in text


def test_split_mode_is_defined_wherever_mode_is_described():
    for text in (RULES, STEPS, AGENT, SKILL):
        assert "split_files" in text
        assert re.search(r'mode: "?split|mode=split', text)
    split = phase("phase3")
    assert split["fatal_exit_codes"] == [2]
    assert "mode=split" in json.dumps(split, ensure_ascii=False)


def test_graph_sync_also_runs_for_unfinished_or_mismatched_graph():
    condition = phase("phase5")["condition"]
    assert "dry_run == false" in condition
    for word in ("NEW/MODIFIED", "前回の Phase5", "一致"):
        assert word in condition
        assert word in SKILL.split("Phase5 は、次のどれかに当たる周回で動く", 1)[1].split("取り込みがゼロで動くときは", 1)[0]


def test_only_chosen_sources_reach_extraction():
    """SKILL.md の選ぶ段を、段階の定義ファイルも同じ節の名前で持つ。"""
    name = "取り込むファイルの選択"
    assert f"### {name}" in SKILL
    extract = phase("phase2")
    for key in ("condition", "input", "gate"):
        assert name in extract[key], key
    assert "取り込んだソース" in phase("phase5")["condition"]
    section = SKILL.split(f"### {name}", 1)[1].split("\n## ", 1)[0]
    assert "`entries_extracted` が1以上" in section


def test_registry_is_published_last():
    order = SKILL.split("正式保存の manifest では", 1)[1].split("登録簿を必ず最後に置く", 1)[0]
    names = ["router.json", "sync-log.jsonl", "registry.json"]
    assert [order.index(n) for n in names] == sorted(order.index(n) for n in names)


def test_output_contract_names_dependency_graph_files():
    contract = next(line for line in SKILL.splitlines() if "**出力契約**" in line)
    assert "knowledge-capability-graph.json" in contract and "knowledge-index.json" in contract


def test_sync_log_description_matches_shipped_history():
    rows = [json.loads(line) for line in (KNOWLEDGE / "sync-log.jsonl").read_text(encoding="utf-8").splitlines() if line]
    assert rows and any("idempotency_key" not in row for row in rows)
    assert "空（0エントリ）" not in SKILL
    assert "旧形式" in STEPS


# vault を通さず登録した4行だけが持つ、enum に無い source_type。新しい行で増やさない
KNOWN_SOURCE_TYPE_EXCEPTIONS = {"branch-meeting": 3, "academy-meeting": 1}
PY_TYPES = {"string": str, "integer": int, "array": list, "null": type(None)}


def test_registry_rows_match_schema():
    """jsonschema に頼らず、必須キー・型・enum・未定義キーを実データの全行で確かめる。"""
    schema = json.loads((KNOWLEDGE / "schema.json").read_text(encoding="utf-8"))["registry_entry_schema"]
    props = schema["properties"]
    assert set(schema["required"]) <= set(props)
    problems = []
    exceptions: Counter[str] = Counter()
    for row in json.loads((KNOWLEDGE / "registry.json").read_text(encoding="utf-8"))["files"]:
        name = row.get("file_path")
        problems += [f"{name}: {key} が無い" for key in schema["required"] if key not in row]
        for key, value in row.items():
            if key not in props:
                problems.append(f"{name}: {key} は定義に無い")
                continue
            kinds = props[key].get("type", [])
            kinds = [kinds] if isinstance(kinds, str) else kinds
            if kinds and not isinstance(value, tuple(PY_TYPES[k] for k in kinds)):
                problems.append(f"{name}: {key} の型が違う")
            if key == "source_type" and value in KNOWN_SOURCE_TYPE_EXCEPTIONS:
                exceptions[value] += 1
            elif "enum" in props[key] and value not in props[key]["enum"]:
                problems.append(f"{name}: {key}={value} は enum に無い")
    assert not problems, problems[:10]
    assert all(count <= KNOWN_SOURCE_TYPE_EXCEPTIONS[value] for value, count in exceptions.items()), exceptions


@pytest.mark.parametrize("name", ["knowledge-capability-graph.json", "knowledge-index.json", "youtube-registry.json"])
def test_split_check_skips_generated_files(tmp_path: Path, name: str):
    (tmp_path / name).write_text("\n" * 600, encoding="utf-8")
    r = subprocess.run([sys.executable, str(SKILL_DIR / "scripts/check-knowledge-split.py"), "--dir", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_replaced_ids_reach_the_relation_extractor():
    """置き換わった ID の対応を、書く側・渡す側・受ける側がそろって持つ。"""
    extractor = (PLUGIN_ROOT / "agents/knowledge-relation-extractor.md").read_text(encoding="utf-8")
    for name, text in (("rules", RULES), ("skill", SKILL), ("extractor", extractor)):
        assert "id_replacements" in text, name


def test_declined_source_is_reported_and_the_rest_continue():
    manifest = (SKILL_DIR / "workflow-manifest.json").read_text(encoding="utf-8")
    for name, text in (("rules", RULES), ("skill", SKILL), ("manifest", manifest)):
        assert "飛ばしたパス" in text, name


def test_note_backing_is_judged_by_meaning():
    """登録簿の _note は言い回しがばらつくので、語の一致でなく意味で裏付けかどうかを決める。"""
    rule = RULES.split("ただし _note は", 1)[1].split("U-2b", 1)[0]
    for word in ("同じ教えなので新しく足さなかった", "書き方は問わない", "同趣旨", "読み取れないときは「残す」"):
        assert word in rule, word
    rows = json.loads((KNOWLEDGE / "registry.json").read_text(encoding="utf-8"))["files"]
    assert any("同趣旨のため新規にしていない" in row.get("_note", "") for row in rows)


def test_unresolved_replacements_reach_the_final_report():
    extractor = (PLUGIN_ROOT / "agents/knowledge-relation-extractor.md").read_text(encoding="utf-8")
    assert '"unresolved_replacements": [' in extractor
    assert "unresolved_replacements" in SKILL


def test_interrupted_split_checks_unregistered_files():
    for name, text in (("rules", RULES.split("Step S-0", 1)[1].split("Step S-1", 1)[0]), ("skill", SKILL)):
        assert "`router.json` に無いカテゴリの JSON" in text or "router.json に無いカテゴリの JSON" in text, name


def test_leftover_split_is_found_in_a_later_session():
    """止まったことを誰も覚えていなくても、更新の前にファイルの状態から気づける。"""
    steps = (PLUGIN_ROOT / "references/agent-knowledge-extractor-steps.md").read_text(encoding="utf-8")
    agent = (PLUGIN_ROOT / "agents/knowledge-extractor.md").read_text(encoding="utf-8")
    assert "unregistered_files" in steps.split("## Step 1", 1)[0]
    assert "unregistered_files" in agent
    # 手順に書いた名前の決まりで探すと、今のナレッジでは1つも誤って拾わない
    categories = json.loads((KNOWLEDGE / "router.json").read_text(encoding="utf-8"))["categories"]
    routed = {name for spec in categories.values() for name in spec["files"]}
    found = {p.name for c in categories for p in [KNOWLEDGE / f"{c}.json", *KNOWLEDGE.glob(f"{c}-*.json")] if p.exists()}
    assert found == routed


def test_split_check_counts_unregistered_files_and_forbids_duplicates():
    rule = RULES.split("Step S-4", 1)[1]
    assert "router.json に無いカテゴリの JSON も含めた全ファイル" in rule
    assert "同じ ID が2か所に無い" in rule


def test_confirmed_sync_log_row_is_not_rewritten():
    steps = (PLUGIN_ROOT / "references/agent-knowledge-extractor-steps.md").read_text(encoding="utf-8")
    line = next(s for s in steps.splitlines() if "同じキーの行があるのに登録簿が未確定" in s)
    assert "そのソースの最後の行なら" in line and "書き換えも追記もせず" in line


def test_unconverged_consult_is_not_an_action_candidate():
    steps = (PLUGIN_ROOT / "references/agent-info-collector-steps.md").read_text(encoding="utf-8")
    line = next(s for s in steps.splitlines() if "`open_issues`" in s)
    assert "行動候補にせず" in line and "未解決の論点" in line
    # 手順だけに書いても、載せる欄が無ければ Phase3 へ届かない
    template = (PLUGIN_ROOT / "references/agent-info-collector-summary-template.md").read_text(encoding="utf-8")
    assert "{{consult_open_issues}}" in template
    assert "未解決の論点が無く" in next(s for s in template.splitlines() if "{{consult_next_step}}" in s)
    assert "未解決の論点" in (PLUGIN_ROOT / "agents/info-collector.md").read_text(encoding="utf-8")
