"""Phase 9 (run-intake-finalize) の入力一式を tmp に並べる fixture。

fixtures/intake-final-smoke/context.json は render の bit 一致の検査に使うので書き換えない。
ここではその写しを v2 intake.json に写せる形 (図の必須規則・blocking 0・実在する成果物の一覧・
source-map どおりの件数と derived の値) へ直し、Phase 4・5・8 の成果物と並べて置く (finalize_output)。
phase 成果物の経路の入力一式 (Phase 1〜8 の JSON・summary.md・図の PNG) は write_phase_artifacts が置き、
publication_copy が render → intake.md → convert_md_to_json.py まで進める。
"""

from __future__ import annotations

import base64
import copy
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

import pytest


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = PLUGIN_ROOT / "scripts"
SMOKE_CONTEXT = PLUGIN_ROOT / "fixtures" / "intake-final-smoke" / "context.json"
HINT = "info-collector-agent"
DEFAULT = object()

_FIGURE_BODIES = [
    ("全体の流れ", ["A[X投稿] --> D[関心テーマ]", "B[論文] --> D", "C[会話URL] --> D",
                 "D --> E[縦切り]", "E --> F[思考メモ]"]),
    ("テーマ抽出", ["A[過去投稿] --> C[逆推定]", "B[講座資料] --> C", "C --> D[テーマ集合]",
                 "D --> E[週次調整]", "E --> D"]),
    ("配信の時刻", ["A[毎朝定刻] --> C[収集]", "B[依頼時] --> C", "C --> D[要約]",
                 "D --> E[思考メモ]", "E --> F[通知]"]),
    ("責務の境界", ["A[既存部品] --> B[束ね役]", "B --> C[縦切り]", "C --> D[思考メモ]",
                 "D --> E[Obsidian]", "D --> F[Discord]"]),
    ("改善の循環", ["A[思考メモ] --> B[執筆]", "B --> C[反応]", "C --> D[テーマ更新]",
                 "D --> E[次の収集]", "E --> A"]),
]

INTERVIEW: dict[str, Any] = {
    "needs_excavation": True,
    "abstract_answers": [],
    "procedure": {
        "mode": "detailed",
        "steps": [{"action": "Slackログを集める", "input": "Slackチャンネル", "output": "生ログtxt",
                   "tool": "Slack API", "frequency": "毎朝"}],
    },
    "five_axes": {"rows": [{"name": "真の課題", "content": "報告作成に時間がかかる現状"}]},
}
SUMMARY: dict[str, Any] = {
    "approval_status": "approved",
    "five_axes": {"output_target": "Obsidian", "info_source": "既存3スキル", "share_target": "自分",
                  "true_problem": "収集から出力までの代行", "knowledge_assets": ["過去X投稿"]},
}
# 成果物の一覧に載せ、tmp に実在させるファイル (Phase 9 の時点で揃っているもの)。
ARTIFACTS = [
    ("kickoff.json", "パターンA／detailed"),
    ("assumption.json", "D2 採択"),
    ("profile.json", "expertise=high／expert 語彙"),
    ("sheet.md", "5軸 filled"),
    ("interview.json", "5軸と手順の回答"),
    ("purpose.json", "true_purpose 確定、4 rounds"),
    ("options.json", "O1 / T3 / S3 採択"),
    ("visuals.json", "Mermaid 図解5枚"),
    ("summary.md", "5軸の要約"),
    ("summary.json", "Gate A 承認"),
    ("context.json", "Phase 9 の組み立て結果"),
    ("intake-final.md", "context から描いた正本"),
    ("intake.md", "intake-final.md の写し"),
    ("intake.json", "v2 契約の intake"),
]


def finalize_context() -> dict[str, Any]:
    """smoke の context を v2 へ写せる形に直した写し。"""
    context = json.loads(SMOKE_CONTEXT.read_text(encoding="utf-8"))
    context["figures"]["entries"] = [
        {"title": title, "one_liner": f"{title}を一枚で示す。",
         "mermaid": "flowchart LR\n" + "\n".join(f"    {line}" for line in body),
         "legend": "青=入力 / 黄=処理 / 緑=出力"}
        for title, body in _FIGURE_BODIES
    ]
    for question in context["open_questions"]:
        question["blocking"] = False
    context["artifacts"]["files"] = [{"path": p, "description": d} for p, d in ARTIFACTS]
    context["self_update"]["candidates_applied"] = 0
    context["self_update"]["skipped_duplicates"] = 0
    # source-map の derived の規則どおりに置く (build-intake-json.py の _check_derived が照らす)
    context["meta"]["status"] = "Gate A承認済み"
    rows = {row["name"]: row["content"] for row in context["five_axes"]["rows"]}
    context["notion_db_properties"]["真の課題"] = rows["真の課題"]
    return context


def purpose_for(context: dict[str, Any]) -> dict[str, Any]:
    p = context["purpose"]
    return {
        "techniques_used": p["techniques_used_str"].split(" → "),
        "rounds": [{"question": f"q{i}", "answer": f"a{i}", "finding": f"f{i}"} for i in range(p["rounds"])],
        "agreement_loop_detected": p["agreement_loop_detected"],
        "true_purpose": {"verb_object": p["true_purpose"], "underlying_motivation": p["underlying_motivation"]},
    }


def _write(path: Path, value: Any) -> None:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2)
    path.write_text(text, encoding="utf-8")


def run_script(script: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(script), *map(str, args)],
                          capture_output=True, text=True, check=False)


def build(out: Path) -> subprocess.CompletedProcess:
    return run_script(SCRIPTS / "build-intake-json.py", out)


# 公開写しの経路で置く Phase 5 の成果物 (purpose.json)。
PHASE_PURPOSE: dict[str, Any] = {
    "techniques_used": ["5whys"],
    "rounds": [{"question": "q", "answer": "a", "finding": "f"}],
    "agreement_loop_detected": False,
    "true_purpose": {"verb_object": "朝の報告をまとめる", "underlying_motivation": "報告に時間がかかる"},
}
_PIXEL = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/8ioAAAAASUVORK5CYII=")


def write_request(out: Path, notion_target: dict | None) -> None:
    """notion_target を持つ intake-request.json (Phase 1 より前に置く依頼の控え) を置く。"""
    _write(out / "intake-request.json", {"schema_version": "1.0.0", "status": "request-snapshot",
                                          "initial_utterance": "依頼", "notion_target": notion_target,
                                          "workflow_manifest_sha256": "0" * 64})


def write_phase_artifacts(out: Path) -> Path:
    """phase 成果物の経路の入力 (context.json を置かない) を out に並べる。"""
    legacy = json.loads(SMOKE_CONTEXT.read_text(encoding="utf-8"))
    axes = {
        key: row["content"]
        for key, row in zip(("output_target", "info_source", "share_target", "true_problem", "knowledge_assets"),
                            legacy["five_axes"]["rows"])
    }
    axes["knowledge_assets"] = [axes["knowledge_assets"]]
    interview = {
        "filled_ratio": 1, "five_axes_complete": True, "unresolved": [], "needs_excavation": False,
        "abstract_answers": [],
        "five_axes": {key: legacy["five_axes"][key] for key in ("rows", "pipeline")},
        "intent_contract": legacy["five_axes"]["intent_contract"], "pending_probes": [],
        "qa_log": [{"qid": "Q01", "axis": "output", "question_text": "出力先は", "selected_option": "",
                    "raw_answer": axes["output_target"], "normalized_answer": axes["output_target"]}],
        "procedure": INTERVIEW["procedure"],
    }
    phase_inputs = {
        "kickoff": {"pattern": "A", "depth": "standard", "skill_name_hint": "test-intake",
                    "pain_ranking": [{"task": "集計", "frequency_per_week": 5, "minutes_per_run": 30}],
                    "initial_utterance": "集計手順を整理したい", "timestamp": "2026-12-15T09:45:00+09:00",
                    "qa_log": [{"question": "対象は", "answer": "報告の集計"}]},
        "assumption": {"surface_request": "集計をまとめたい",
                       "deep_candidates": [{"id": "D1", "label": "集計の確認", "reason": "転記に時間がかかる"}],
                       "user_picked": "D1", "confirmed_deep_problem": "報告準備に時間がかかる"},
        "profile": {"dimensions": [{"dim": row["name"], "value": row["value"], "confidence": row["confidence"]}
                                   for row in legacy["profile"]["dimensions"]], "vocabulary_tier": "expert"},
        "interview": interview, "purpose": PHASE_PURPOSE,
        "options": {"selected_integrations": [{"id": "slack", "name": "Slack", "tier": "required"}], "rejected": []},
        "visuals": {"catalog_version": "1", "sections": {f"§{i}": [
            {"figure_id": f"figure-{i}", "type": "mermaid", "png_path": f"visuals/{i}.png"}
        ] for i in range(12)}},
        "summary": {"five_axes": axes, "approval_status": "approved"},
    }
    out.mkdir(parents=True, exist_ok=True)
    for name, value in phase_inputs.items():
        _write(out / f"{name}.json", copy.deepcopy(value))
    (out / "visuals").mkdir(exist_ok=True)
    for index in range(12):
        (out / "visuals" / f"{index}.png").write_bytes(_PIXEL)
    _write(out / "summary.md", "確認済み。朝の報告をまとめるために既存の入出力と手順を用いる。")
    return out


def publication_copy(out: Path) -> subprocess.CompletedProcess:
    """out の phase 成果物から render → intake.md → convert_md_to_json.py まで進め、convert の結果を返す。"""
    rendered = run_script(SCRIPTS / "render-intake-final.py", out)
    assert rendered.returncode == 0, rendered.stderr
    shutil.copyfile(out / "intake-final.md", out / "intake.md")
    return run_script(SCRIPTS / "convert_md_to_json.py", out / "intake.md", out / "intake.json")


@pytest.fixture
def finalize_output(tmp_path: Path) -> Callable[..., Path]:
    """Phase 9 の入力を output/<hint>/ に並べ、render → intake.md → (既定で) build まで進める。

    interview / purpose / summary に None を渡すとそのファイルを置かない。request を渡すと、その値を
    notion_target に持つ intake-request.json を置く (既定は置かない = Notion の指定なし)。mutate は context を
    書く前に受け取って直す関数。build=False なら intake.json を作らずに返す。
    """

    def make(*, interview: Any = DEFAULT, purpose: Any = DEFAULT, summary: Any = DEFAULT,
             mutate: Callable[[dict], None] | None = None, build_intake: bool = True,
             request: dict | None = None) -> Path:
        out = tmp_path / "output" / HINT
        out.mkdir(parents=True)
        context = finalize_context()
        if mutate is not None:
            mutate(context)
        inputs = {
            "interview.json": INTERVIEW if interview is DEFAULT else interview,
            "purpose.json": purpose_for(context) if purpose is DEFAULT else purpose,
            "summary.json": SUMMARY if summary is DEFAULT else summary,
        }
        for name, value in inputs.items():
            if value is not None:
                _write(out / name, copy.deepcopy(value))
        for name, _ in ARTIFACTS:
            if name not in inputs and name not in {"context.json", "intake-final.md", "intake.md", "intake.json"}:
                _write(out / name, "# placeholder\n" if name.endswith(".md") else {})
        if request is not None:
            write_request(out, request)
        _write(out / "context.json", context)
        rendered = run_script(SCRIPTS / "render-intake-final.py", out)
        assert rendered.returncode == 0, rendered.stderr
        shutil.copyfile(out / "intake-final.md", out / "intake.md")
        if build_intake:
            built = build(out)
            assert built.returncode == 0, built.stderr
        return out

    return make
