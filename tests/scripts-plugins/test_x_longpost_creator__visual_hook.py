"""X投稿に貼る図解サムネイル（x-hook、1.9.0）の検査が、守れていない形を実際に止めることを確かめる。

背景:
  1.9.0 で標準の4枚目に x-hook を足した。構造データの hook から build-visual-prompts.js が
  プロンプトを組み立て、lint-thumbnail-prompt.js がその本文を照らし、generate-images-codex.js が
  起動指示文を作る。規則（HB-01〜HB-11・HL-01〜HL-13・目視6項目）が効いているかは、守れていない形を
  1つずつ入れて落ちることで確かめる。全部が rc 0 の試験は「検査していない緑」と区別がつかないので、
  正常系の後に違反系を並べ、違反系では「期待した規則だけで止まった」ことまで見る。

  画像は生成しない（codex を呼ぶと課金される）。生成の段は --dry-run と、手で作った PNG を取り込む
  --from-png だけを回す。PNG は最小の実 PNG を試験の中で書き、cwebp は偽物を PATH に置く。

対象:
  build-visual-prompts.js    hook の検査（HB-01〜HB-11）・プロンプトの組み立て・--keep-hook-prompt
  lint-thumbnail-prompt.js   x-hook.prompt.txt の検査（HL-01〜HL-13）
  generate-images-codex.js   x-hook の起動指示文（--dry-run）と --from-png の取り込み
  record-thumbnail-review.js x-hook の目視6項目
  run-visual-set.js          --keep-hook-prompt の受け渡し
  deliver-visual-assets.js   手で作った PNG を、4つ目の欄が無い投稿へ置くまでの通し
"""
import copy
import json
import os
import shutil
import struct
import subprocess
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins" / "x-longpost-creator"
SCRIPTS = PLUGIN / "scripts"
SPEC_DATA = json.loads(
    (PLUGIN / "skills" / "run-x-visual-generate" / "references" / "visual-spec.json").read_text(encoding="utf-8")
)
TEMPLATE = PLUGIN / "assets" / "output-template.md"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="node が PATH に無い")

HOOK_SPEC = SPEC_DATA["kinds"]["x-hook"]
GENERATION = f'{HOOK_SPEC["generation"]["width"]}x{HOOK_SPEC["generation"]["height"]}'
DELIVERY = f'{HOOK_SPEC["delivery"]["width"]}x{HOOK_SPEC["delivery"]["height"]}'
RATIO = HOOK_SPEC["ratio"]["label"]
HOOK_LABEL = f"X投稿に貼る図解サムネイル（{RATIO}）"
OFF_WHITE = (0xF8, 0xF3, 0xE6)

PALETTE = {"background": "#F5F2EA", "text": "#111111", "accent": "#1F4FD8"}

# 全制約を満たす構造データ（test_x_longpost_creator__visual_pipeline.py の VALID_STRUCTURE と同じ形）。
# x-hook だけの回でも title と thumbnails は検査されるので、図解の欄も含めて丸ごと持つ。
VALID_STRUCTURE = {
    "title": "スキルを作る前に決めるべきこと",
    "headline": "作る前に決めておくと手戻りがなくなる三つのこと",
    "primaryType": "T1",
    "nestedType": None,
    "zones": [
        {
            "id": "z1",
            "heading": "以前の課題：決めずに作る",
            "chain": [
                {"icon": "person silhouette typing", "label": "思いつき"},
                {"icon": "scattered documents", "label": "散らばる"},
                {"icon": "signpost turning", "label": "方針が変わる"},
                {"icon": "circular arrow", "label": "作り直し"},
                {"icon": "hourglass", "label": "時間が消える"},
            ],
            "conclusion": ["途中で方針が変わる", "作り直しが増える"],
        },
        {
            "id": "z2",
            "heading": "解決策：先に境界を決める",
            "chain": [
                {"icon": "single box with border", "label": "範囲"},
                {"icon": "checklist", "label": "条件"},
                {"icon": "lock", "label": "固定"},
                {"icon": "crossed-out box", "label": "やらないこと"},
                {"icon": "lightning bolt", "label": "判断が速い"},
            ],
            "conclusion": ["やらないことが決まる", "判断が速くなる"],
        },
        {
            "id": "z3",
            "heading": "成果：機械に判定させる",
            "chain": [
                {"icon": "gear", "label": "検査"},
                {"icon": "check mark", "label": "合格"},
                {"icon": "magnifying glass", "label": "中身だけ見る"},
            ],
            "conclusion": ["数えられる物は機械へ", "人は中身だけ見る"],
        },
    ],
    "summary": [
        "先に決めることで、作り直しと迷いが減る。",
        "数えられるものは機械に任せ、人は中身を見る。",
    ],
    "thumbnails": {
        "x": {
            "main": "作る前に決めておくべき三つのこと",
            "sub": "手戻りが消える",
            "emphasis": "三つ",
            "icons": ["gear", "checklist"],
        },
        "note": {
            "main": "作る前に決めておくべき三つのこと",
            "sub": "手戻りが消える",
            "emphasis": "三つ",
            "icons": ["gear", "checklist"],
        },
        "palette": dict(PALETTE),
    },
    # 見出し16字・札7字・6字・5字で合計34字（上限36字）。真ん中が問いの札。
    "hook": {
        "layout": "gap",
        "headline": "作る前に決めないと作り直しが続く",
        "emphasis": "作り直し",
        "cards": [
            {
                "label": "思いつきで作る",
                "icon": "散らばった紙と、その上で回る矢印",
                "iconPrompt": "a few scattered sheets of paper with one circular arrow above them",
            },
            {"label": "何を決める？", "question": True},
            {
                "label": "迷わず進む",
                "icon": "全部の欄に印の付いた一枚の表",
                "iconPrompt": "a single checklist sheet with every box ticked",
            },
        ],
    },
}

# 状況 → ？ の2枚（layout question）。見出し13字・札6字・7字。
QUESTION_HOOK = {
    "layout": "question",
    "headline": "毎回ゼロから作り直している",
    "emphasis": "作り直し",
    "cards": [
        {
            "label": "毎回作り直す",
            "icon": "積み上がった下書きの紙の山",
            "iconPrompt": "a tall stack of crumpled draft sheets",
        },
        {"label": "何が足りない？", "question": True},
    ],
}


@pytest.fixture(scope="session")
def _stub_codex(tmp_path_factory) -> Path:
    """実在するだけの偽 codex。dry-run と --from-png しか通さないので起動されない。起動したら exit 97 で落とす。"""
    path = tmp_path_factory.mktemp("codex-stub") / "codex"
    path.write_text("#!/bin/sh\necho 'stub codex must not be executed' >&2\nexit 97\n", encoding="utf-8")
    path.chmod(0o755)
    return path


@pytest.fixture(autouse=True)
def _pin_codex_bin(_stub_codex, monkeypatch):
    """codex の実在確認を PATH から切り離す（visual_pipeline と同じ。CI に codex が無くても回る）。"""
    monkeypatch.setenv("XLP_CODEX_BIN", str(_stub_codex))


def _run(script: str, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [NODE, str(SCRIPTS / script), *args], capture_output=True, text=True, env=env,
    )


def _structure(hook=None, **top) -> dict:
    data = copy.deepcopy(VALID_STRUCTURE)
    if hook is not None:
        data["hook"] = copy.deepcopy(hook)
    data.update(copy.deepcopy(top))
    return data


def _write_structure(image_dir: Path, structure: dict) -> Path:
    image_dir.mkdir(parents=True, exist_ok=True)
    path = image_dir / "visual-structure.json"
    path.write_text(json.dumps(structure, ensure_ascii=False), encoding="utf-8")
    return path


def _build(image_dir: Path, structure: dict | None, *extra: str, only: str | None = "x-hook"):
    """構造データを置いて build を回す。出力は (proc, stdout の JSON か None)。"""
    if structure is not None:
        _write_structure(image_dir, structure)
    args = ["--structure", str(image_dir / "visual-structure.json"), "--out-dir", str(image_dir)]
    if only is not None:
        args += ["--only", only]
    proc = _run("build-visual-prompts.js", *args, *extra)
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        payload = None
    return proc, payload


def _composed(image_dir: Path, structure: dict | None = None) -> str:
    proc, payload = _build(image_dir, structure if structure is not None else _structure())
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert payload["promptChecks"] == {"x-hook": "composed"}
    return (image_dir / "x-hook.prompt.txt").read_text(encoding="utf-8")


def _rules(payload: dict) -> set:
    return {v["rule"] for v in payload["violations"]}


def _lint(image_dir: Path):
    proc = _run(
        "lint-thumbnail-prompt.js",
        "--image-dir", str(image_dir),
        "--structure", str(image_dir / "visual-structure.json"),
        "--only", "x-hook",
    )
    return proc, json.loads(proc.stdout) if proc.stdout.strip() else None


def _blocks(text: str) -> list:
    return text.rstrip("\n").split("\n\n")


def _make_png(path: Path, width: int, height: int, rgb: tuple = OFF_WHITE) -> None:
    """最小の実 PNG（RGB の単色）を書く。寸法と四隅の画素が検証対象になる。"""

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + bytes(rgb) * width for _ in range(height))
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def _last_json_object(stdout: str):
    start = stdout.rfind("\n{")
    if start == -1:
        start = stdout.find("{") - 1
    return json.loads(stdout[start + 1:])


# --------------------------------------------------------------------------
# build-visual-prompts.js: 組み立て
# --------------------------------------------------------------------------


def test_gap_layout_composes_five_blocks_with_quoted_text_and_meta(tmp_path):
    text = _composed(tmp_path)
    hook = VALID_STRUCTURE["hook"]

    blocks = _blocks(text)
    assert [b.split(":", 1)[0] for b in blocks] == ["STYLE", "LAYOUT", "CONTENT", "TYPOGRAPHY", "NEGATIVE"]
    for drawn in [hook["headline"], *(card["label"] for card in hook["cards"])]:
        assert f'"{drawn}"' in text
    assert f'Emphasized keyword: color only the characters 「{hook["emphasis"]}」 in {PALETTE["accent"]}' in text
    assert "Center card pictogram: one huge bold question mark in #1F4FD8, filling most of the card." in text
    assert "Left card pictogram: a few scattered sheets of paper with one circular arrow above them." in text
    assert "There are exactly two arrows." in text
    assert "no more than two arrows." in text
    assert "Do NOT add a fourth card." in text
    # 描く文字に英字が無い回は、英字を一切描かせない文を使う
    assert SPEC_DATA["hook"]["prompt"]["negative"]["latin"]["plain"] in text
    assert SPEC_DATA["hook"]["prompt"]["typography"]["latin"] not in text
    # 日本語の icon は引用符の外に入れない（英語の iconPrompt だけを使う）
    assert hook["cards"][0]["icon"] not in text

    meta = json.loads((tmp_path / "x-hook.meta.json").read_text(encoding="utf-8"))
    assert meta["generation"] == {"size": GENERATION, "ratio": RATIO}
    assert meta["deliverSize"] == DELIVERY
    assert meta["palette"] == PALETTE
    assert meta["hook"] == {"layout": "gap", "emphasis": True}
    assert meta["promptFile"] == "x-hook.prompt.txt"

    proc, payload = _lint(tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_question_layout_composes_two_cards_and_one_arrow(tmp_path):
    proc, payload = _build(tmp_path, _structure(hook=QUESTION_HOOK))

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert payload["promptChecks"] == {"x-hook": "composed"}
    assert payload["hookChecks"] == "checked"
    assert payload["composedHookPrompts"] == {"x-hook": str(tmp_path / "x-hook.prompt.txt")}
    text = (tmp_path / "x-hook.prompt.txt").read_text(encoding="utf-8")
    assert "two large rounded-rectangle cards in one row (left, right)" in text
    assert "There is exactly one arrow." in text
    assert "no more than one arrow." in text
    assert "Do NOT add a third card." in text
    assert 'Left card pictogram: a tall stack of crumpled draft sheets. Label at the bottom of the left card: "毎回作り直す"' in text
    assert (
        'Right card pictogram: one huge bold question mark in #1F4FD8, filling most of the card. '
        'Label at the bottom of the right card: "何が足りない？"'
    ) in text
    assert "Center card" not in text
    assert "two arrows" not in text

    meta = json.loads((tmp_path / "x-hook.meta.json").read_text(encoding="utf-8"))
    assert meta["hook"] == {"layout": "question", "emphasis": True}

    proc, payload = _lint(tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_layout_defaults_to_gap_when_omitted(tmp_path):
    hook = copy.deepcopy(VALID_STRUCTURE["hook"])
    del hook["layout"]
    proc, payload = _build(tmp_path, _structure(hook=hook))

    assert proc.returncode == 0, proc.stdout + proc.stderr
    text = (tmp_path / "x-hook.prompt.txt").read_text(encoding="utf-8")
    assert "There are exactly two arrows." in text
    assert json.loads((tmp_path / "x-hook.meta.json").read_text(encoding="utf-8"))["hook"]["layout"] == "gap"


def test_without_emphasis_only_the_question_mark_takes_the_accent(tmp_path):
    hook = copy.deepcopy(VALID_STRUCTURE["hook"])
    del hook["emphasis"]
    text = _composed(tmp_path, _structure(hook=hook))
    prompt = SPEC_DATA["hook"]["prompt"]

    assert prompt["accentLine"]["plain"].replace("{accent}", PALETTE["accent"]) in text
    assert prompt["typography"]["color"]["plain"].replace("{text}", PALETTE["text"]) in text
    assert "Emphasized keyword" not in text
    assert "emphasized keyword" not in text
    meta = json.loads((tmp_path / "x-hook.meta.json").read_text(encoding="utf-8"))
    assert meta["hook"] == {"layout": "gap", "emphasis": False}


def test_headline_with_ai_letters_uses_the_latin_allowance(tmp_path):
    """許す英字 AI を描く回だけ、AI を描かせる文に差し替わる（ほかの英字は今まで通り描かせない）。"""
    hook = copy.deepcopy(VALID_STRUCTURE["hook"])
    hook["headline"] = "AIに頼む前に決めないと作り直し"
    text = _composed(tmp_path, _structure(hook=hook))
    prompt = SPEC_DATA["hook"]["prompt"]

    assert prompt["typography"]["latin"] in text
    assert prompt["negative"]["latin"]["allowed"] in text
    assert prompt["negative"]["latin"]["plain"] not in text
    proc, payload = _lint(tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr


@pytest.mark.parametrize(
    "index,label",
    [(0, "AI"), (1, "AI？")],
    ids=["card-label-ai", "question-label-ai"],
)
def test_label_with_only_allowed_latin_passes_build_and_lint(tmp_path, index, label):
    """札の文字が許す英字 AI だけ（日本語を含まない）でも、build が通す札は lint の HL-09 も通す。"""
    hook = copy.deepcopy(VALID_STRUCTURE["hook"])
    hook["cards"][index]["label"] = label
    text = _composed(tmp_path, _structure(hook=hook))
    assert f'"{label}"' in text
    proc, payload = _lint(tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "HL-09" not in _rules(payload)


@pytest.mark.parametrize(
    "index,label",
    [(0, "100%"), (1, "100%？")],
    ids=["card-label-digits", "question-label-digits"],
)
def test_label_with_only_digits_and_symbols_passes_build_and_lint(tmp_path, index, label):
    """札の文字が数字と記号だけ（日本語も英字も含まない）でも、build が通す札は lint の HL-09 も通す。"""
    hook = copy.deepcopy(VALID_STRUCTURE["hook"])
    hook["cards"][index]["label"] = label
    text = _composed(tmp_path, _structure(hook=hook))
    assert f'"{label}"' in text
    proc, payload = _lint(tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "HL-09" not in _rules(payload)


RIGHT_LABEL_LINE = 'Label at the bottom of the right card: "迷わず進む"'


@pytest.mark.parametrize(
    "quoted", ["OK", "16:9", "OpenAI"], ids=["latin-only-quote", "symbol-only-quote", "ai-with-other-latin-quote"],
)
def test_quote_that_is_not_hook_text_is_not_counted_by_hl09(tmp_path, quoted):
    """CONTENT に、日本語を含まず AI 以外の英字を含む引用（"OK"・"OpenAI"）か、見出し・札に無い数字と記号だけの
    引用（"16:9"）を足しても、HL-09 の照らす側に入らない。"""
    text = _composed(tmp_path)
    (tmp_path / "x-hook.prompt.txt").write_text(
        _swap(RIGHT_LABEL_LINE, f'{RIGHT_LABEL_LINE}\nDo not draw "{quoted}" on the canvas.')(text), encoding="utf-8",
    )
    proc, payload = _lint(tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "HL-09" not in _rules(payload)


@pytest.mark.parametrize("quoted", ["AI", "AI2026"], ids=["ai-only-quote", "ai-with-digits-quote"])
def test_quote_with_allowed_latin_that_is_not_hook_text_stops_hl09(tmp_path, quoted):
    """札でない引用でも、AI のほかに英字を含まず AI を含むもの（日本語は含まない）は画像に描ける文字なので
    照らす側に入り、札が AI を含まない回は HL-09 で止まる。"""
    hook = VALID_STRUCTURE["hook"]
    assert all("AI" not in text for text in [hook["headline"], *(card["label"] for card in hook["cards"])])
    text = _composed(tmp_path)
    (tmp_path / "x-hook.prompt.txt").write_text(
        _swap(RIGHT_LABEL_LINE, f'{RIGHT_LABEL_LINE}\nDo not draw "{quoted}" on the canvas.')(text), encoding="utf-8",
    )
    proc, payload = _lint(tmp_path)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert _rules(payload) == {"HL-09"}, json.dumps(payload["violations"], ensure_ascii=False)
    detail = next(v["detail"] for v in payload["violations"] if v["rule"] == "HL-09")
    assert f'"迷わず進む","{quoted}"]' in detail, detail


def test_quote_with_japanese_that_is_not_hook_text_stops_hl09(tmp_path):
    """札でない引用でも、日本語を含むもの（"OKです"）は画像に描ける文字なので照らす側に入り、HL-09 で止まる。
    AI 以外の英字（"OK"）を含んでいても、日本語を含む引用は英字の有無を見ずに数える（"OK" だけの引用は数えない。
    test_quote_that_is_not_hook_text_is_not_counted_by_hl09）。"""
    hook = VALID_STRUCTURE["hook"]
    assert "OKです" not in [hook["headline"], *(card["label"] for card in hook["cards"])]
    text = _composed(tmp_path)
    (tmp_path / "x-hook.prompt.txt").write_text(
        _swap(RIGHT_LABEL_LINE, f'{RIGHT_LABEL_LINE}\nDo not draw "OKです" on the canvas.')(text), encoding="utf-8",
    )
    proc, payload = _lint(tmp_path)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert _rules(payload) == {"HL-09"}, json.dumps(payload["violations"], ensure_ascii=False)
    detail = next(v["detail"] for v in payload["violations"] if v["rule"] == "HL-09")
    assert '"迷わず進む","OKです"]' in detail, detail


def test_latin_only_label_is_not_counted_even_when_it_is_in_the_structure(tmp_path):
    """AI 以外の英字を含む札（"OK"）は build の HB-08 で止まる。構造データの札と引用がそろっていても、lint も
    その引用を照らす側に入れず、HL-09（札が1枚足りない）で止める。"""
    hook = copy.deepcopy(VALID_STRUCTURE["hook"])
    hook["cards"][2]["label"] = "OK"
    proc, payload = _build(tmp_path / "build", _structure(hook=hook))
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert _rules(payload) == {"HB-08"}, json.dumps(payload["violations"], ensure_ascii=False)

    text = _composed(tmp_path)
    (tmp_path / "x-hook.prompt.txt").write_text(_swap('"迷わず進む"', '"OK"')(text), encoding="utf-8")
    _write_structure(tmp_path, _structure(hook=hook))
    proc, payload = _lint(tmp_path)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert _rules(payload) == {"HL-09"}, json.dumps(payload["violations"], ensure_ascii=False)
    detail = next(v["detail"] for v in payload["violations"] if v["rule"] == "HL-09")
    assert '実際 ["作る前に決めないと作り直しが続く","思いつきで作る","何を決める？"]' in detail, detail


def test_blank_objects_are_listed_in_negative(tmp_path):
    hook = copy.deepcopy(VALID_STRUCTURE["hook"])
    hook["blankObjects"] = ["the sheets of paper", "the checklist sheet", "the arrow"]
    text = _composed(tmp_path, _structure(hook=hook))

    assert "Do NOT write any text on the sheets of paper, the checklist sheet or the arrow: they stay blank." in text
    assert SPEC_DATA["hook"]["prompt"]["negative"]["blankDefault"] not in text


def test_standard_build_without_hook_stops_with_hb10_and_writes_nothing(tmp_path):
    """hook の無い構造データで標準4枚を回すと HB-10 で止まり、meta を1枚も書かない。"""
    structure = _structure()
    del structure["hook"]
    proc, payload = _build(tmp_path, structure, only=None)

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert _rules(payload) == {"HB-10"}
    assert payload["hookChecks"] == "checked"
    assert not list(tmp_path.glob("*.meta.json"))
    assert not (tmp_path / "x-hook.prompt.txt").exists()


def test_three_kinds_without_hook_still_build(tmp_path):
    """x-hook を --only で外せば、hook の無い構造データ（1.9.0 より前の作り方）も今まで通り通る。"""
    structure = _structure()
    del structure["hook"]
    proc, payload = _build(tmp_path, structure, only="diagram,x-thumb,note-thumb")

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert payload["hookChecks"] == "skipped-not-in-only"
    assert "x-hook" not in payload["promptChecks"]
    assert sorted(Path(p).name for p in payload["written"]) == [
        "diagram.meta.json", "note-thumb.meta.json", "x-thumb.meta.json",
    ]
    assert not (tmp_path / "x-hook.meta.json").exists()


# --------------------------------------------------------------------------
# build-visual-prompts.js: hook の検査（HB-01〜HB-09）
# --------------------------------------------------------------------------

_DROP = object()


def _set_hook(**fields):
    def apply(structure):
        structure["hook"].update(fields)
    return apply


def _set_card(index, **fields):
    def apply(structure):
        card = structure["hook"]["cards"][index]
        for key, value in fields.items():
            if value is _DROP:
                card.pop(key)
            else:
                card[key] = value
    return apply


def _all(*steps):
    def apply(structure):
        for step in steps:
            step(structure)
    return apply


def _replace_hook(value):
    def apply(structure):
        structure["hook"] = value
    return apply


def _swap_first_two_cards(structure):
    cards = structure["hook"]["cards"]
    cards[0], cards[1] = cards[1], cards[0]


def _drop_last_card(structure):
    structure["hook"]["cards"].pop()


HB_CASES = [
    ("hook-is-array", "HB-01", _replace_hook([])),
    ("unknown-layout", "HB-01", _set_hook(layout="triple")),
    ("headline-7-chars", "HB-02", _set_hook(headline="作り直し" + "あ" * 3)),
    # 合計（HB-06）に当たらないよう札を2字に縮めて、見出しの字数だけで落とす
    ("headline-21-chars", "HB-02", _all(
        _set_hook(headline="作り直し" + "あ" * 17),
        _set_card(0, label="思い"), _set_card(1, label="何？"), _set_card(2, label="迷い"),
    )),
    ("two-cards-for-gap", "HB-03", _drop_last_card),
    # 9字の札。合計はちょうど36字で HB-06 には当たらない
    ("label-9-chars", "HB-03", _set_card(0, label="思いつきで作りだす")),
    ("label-1-char", "HB-03", _set_card(2, label="進")),
    ("question-card-off-slot", "HB-04", _swap_first_two_cards),
    ("question-label-without-mark", "HB-04", _set_card(1, label="何を決める")),
    ("question-card-with-icon", "HB-04", _set_card(1, icon="大きな問いの印")),
    ("slot-card-is-not-question", "HB-04", _set_card(
        1, label="決めておく", question=_DROP, icon="鍵のかかった箱", iconPrompt="a closed box with a padlock",
    )),
    ("icon-missing", "HB-05", _set_card(0, icon=_DROP)),
    ("icon-prompt-missing", "HB-05", _set_card(0, iconPrompt=_DROP)),
    ("icon-prompt-in-japanese", "HB-05", _set_card(0, iconPrompt="散らばった紙")),
    # 見出しは上限の20字ちょうど。札18字と足して38字
    ("total-38-chars", "HB-06", _set_hook(headline="作り直し" + "あ" * 16)),
    ("emphasis-not-in-headline", "HB-07", _set_hook(emphasis="手戻り")),
    ("emphasis-twice", "HB-07", _set_hook(headline="作り直しで作り直しが続く")),
    ("latin-in-headline", "HB-08", _set_hook(headline="作り直しをClaudeで減らす")),
    ("double-quote-in-label", "HB-08", _set_card(2, label='迷わず"進む"')),
    ("brackets-in-emphasis", "HB-08", _set_hook(
        headline="作る前に決めないと「作り直し」が続く", emphasis="「作り直し」",
    )),
    ("seven-blank-objects", "HB-09", _set_hook(blankObjects=["the board"] * 7)),
    ("japanese-blank-object", "HB-09", _set_hook(blankObjects=["ホワイトボード"])),
]


@pytest.mark.parametrize("rule,mutate", [(r, m) for _, r, m in HB_CASES], ids=[i for i, _, _ in HB_CASES])
def test_hook_violation_stops_build_with_only_that_rule(tmp_path, rule, mutate):
    structure = _structure()
    mutate(structure)
    proc, payload = _build(tmp_path, structure)

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert _rules(payload) == {rule}, json.dumps(payload["violations"], ensure_ascii=False)
    assert payload["promptChecks"] == {"x-hook": "skipped-structure-invalid"}
    # 違反があると、プロンプトも meta も書かない（課金の段へ進む材料を残さない）
    assert not (tmp_path / "x-hook.prompt.txt").exists()
    assert not (tmp_path / "x-hook.meta.json").exists()


# --------------------------------------------------------------------------
# build-visual-prompts.js: --keep-hook-prompt（手で書いた本文を残す口と HB-11）
# --------------------------------------------------------------------------


def test_keep_hook_prompt_keeps_handwritten_text_byte_for_byte(tmp_path):
    composed = _composed(tmp_path / "composed")
    handwritten = composed.replace("at most 65 percent", "at most 60 percent")
    assert handwritten != composed
    _write_structure(tmp_path, _structure())
    (tmp_path / "x-hook.prompt.txt").write_text(handwritten, encoding="utf-8")

    proc, payload = _build(tmp_path, None, "--keep-hook-prompt")

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert payload["promptChecks"] == {"x-hook": "kept"}
    assert "composedHookPrompts" not in payload
    assert (tmp_path / "x-hook.prompt.txt").read_text(encoding="utf-8") == handwritten
    assert (tmp_path / "x-hook.meta.json").exists()


def test_keep_hook_prompt_stops_when_a_label_is_not_quoted(tmp_path):
    composed = _composed(tmp_path / "composed")
    handwritten = composed.replace('"迷わず進む"', "迷わず進む")
    assert handwritten != composed
    _write_structure(tmp_path, _structure())
    (tmp_path / "x-hook.prompt.txt").write_text(handwritten, encoding="utf-8")

    proc, payload = _build(tmp_path, None, "--keep-hook-prompt")

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert _rules(payload) == {"HB-11"}
    assert payload["promptChecks"] == {"x-hook": "kept"}
    assert not (tmp_path / "x-hook.meta.json").exists()
    assert (tmp_path / "x-hook.prompt.txt").read_text(encoding="utf-8") == handwritten


def test_keep_hook_prompt_without_prompt_file_is_usage_error(tmp_path):
    proc, payload = _build(tmp_path, _structure(), "--keep-hook-prompt")

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "--keep-hook-prompt" in proc.stderr
    assert not (tmp_path / "x-hook.meta.json").exists()


def test_keep_hook_prompt_without_x_hook_in_only_is_usage_error(tmp_path):
    (tmp_path / "x-hook.prompt.txt").parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / "x-hook.prompt.txt").write_text("HANDWRITTEN", encoding="utf-8")
    proc, payload = _build(tmp_path, _structure(), "--keep-hook-prompt", only="diagram")

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "--keep-hook-prompt" in proc.stderr
    assert not list(tmp_path.glob("*.meta.json"))


def test_build_overwrites_handwritten_prompt_unless_kept(tmp_path):
    """--keep-hook-prompt を付けない回は、置いてある本文を構造データから組み立てた本文で置き換える。"""
    _write_structure(tmp_path, _structure())
    (tmp_path / "x-hook.prompt.txt").write_text("HANDWRITTEN", encoding="utf-8")

    proc, payload = _build(tmp_path, None)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert payload["promptChecks"] == {"x-hook": "composed"}
    text = (tmp_path / "x-hook.prompt.txt").read_text(encoding="utf-8")
    assert text.startswith("STYLE: ")
    assert "HANDWRITTEN" not in text


# --------------------------------------------------------------------------
# lint-thumbnail-prompt.js: x-hook.prompt.txt の検査（HL-01〜HL-13）
# --------------------------------------------------------------------------


def _drop_block(name):
    def apply(text):
        blocks = _blocks(text)
        kept = [b for b in blocks if not b.startswith(f"{name}:")]
        assert len(kept) == len(blocks) - 1
        return "\n\n".join(kept) + "\n"
    return apply


def _swap(old, new):
    def apply(text):
        assert text.count(old) == 1, f"{old!r} が {text.count(old)} 回"
        return text.replace(old, new)
    return apply


LINT_CASES = [
    ("drop-typography-block", "HL-01", _drop_block("TYPOGRAPHY")),
    ("background-hex-changed", "HL-02", _swap("background color #F5F2EA", "background color #F5F2EB")),
    ("diagram-style-leak", "HL-03", _swap("STYLE: A simple", "STYLE: Use a pure white background. A simple")),
    ("no-human-ban", "HL-04", _swap(
        "NEGATIVE: no emoji, no human figures, no human silhouettes, no faces, no hands, no people pictograms.",
        "NEGATIVE: no emoji, no faces, no hands.",
    )),
    ("no-number-hype-ban", "HL-05", _swap(
        "No huge numbers promising results, no circled numbers, no price figures.\n", "",
    )),
    ("no-opaque-ban", "HL-06", _swap(
        "do NOT output a transparent background and do NOT include an alpha channel; ", "",
    )),
    ("no-margin", "HL-07", _swap(
        "Keep at least 6% empty margin on all four sides; "
        "the left and right margins must be as wide as the top and bottom margins. ",
        "",
    )),
    ("wrong-ratio", "HL-08", _swap("LAYOUT: 16:9 wide canvas.", "LAYOUT: 5:2 wide canvas.")),
    ("label-differs-from-structure", "HL-09", _swap('"迷わず進む"', '"迷わず走る"')),
    # 試験のファイルに絵文字を書かないよう、符号位置で入れる
    ("emoji", "HL-10", _swap("STYLE: A simple", "STYLE: \U0001F4A1 A simple")),
    ("arrow-count-not-exact", "HL-11", _swap("There are exactly two arrows.", "There are two arrows.")),
    ("japanese-outside-quotes", "HL-13", _swap("LAYOUT: 16:9 wide canvas.", "LAYOUT: 16:9 wide canvas. 人物を描かない。")),
]


@pytest.mark.parametrize("rule,mutate", [(r, m) for _, r, m in LINT_CASES], ids=[i for i, _, _ in LINT_CASES])
def test_lint_stops_a_broken_hook_prompt_with_only_that_rule(tmp_path, rule, mutate):
    text = _composed(tmp_path)
    (tmp_path / "x-hook.prompt.txt").write_text(mutate(text), encoding="utf-8")

    proc, payload = _lint(tmp_path)

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert {v["rule"] for v in payload["violations"]} == {rule}, json.dumps(payload["violations"], ensure_ascii=False)
    assert {v["kind"] for v in payload["violations"]} == {"x-hook"}


MARGIN_SENTENCE = "Keep at least 6% empty margin on all four sides;"


def test_composed_hook_prompt_asks_wider_margin_than_the_pass_line(tmp_path):
    """build の定型文は合格線（HK-08 の 5%）より広く 6% と書き、左右を上下と同じ幅にと添える。
    5% と書いた 2026-12-29 分は左右が 5% を割り、6% と左右の一文を書いた 2026-12-28 分は割らなかった。"""
    text = _composed(tmp_path)
    layout = next(b for b in _blocks(text) if b.startswith("LAYOUT:"))

    assert layout.count(MARGIN_SENTENCE) == 1
    assert "the left and right margins must be as wide as the top and bottom margins." in layout
    assert "5% empty margin" not in layout


@pytest.mark.parametrize("written,passes", [
    ("6%", True),
    ("5%", True),       # 5% で生成済みの回の本文・手で書いた本文は通す
    ("7.5%", True),
    ("4.5%", False),
    ("4%", False),
    ("0.5%", False),
])
def test_lint_reads_the_margin_percentage_against_the_pass_line(tmp_path, written, passes):
    text = _composed(tmp_path)
    changed = _swap(MARGIN_SENTENCE, MARGIN_SENTENCE.replace("6%", written))(text)
    (tmp_path / "x-hook.prompt.txt").write_text(changed, encoding="utf-8")

    proc, payload = _lint(tmp_path)

    if passes:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert {v["rule"] for v in payload["violations"]} == {"HL-07"}
        assert any(f"書いてある値: {written}" in v["detail"] for v in payload["violations"]), json.dumps(payload["violations"], ensure_ascii=False)


def test_lint_does_not_count_a_percentage_that_is_not_a_margin(tmp_path):
    """margin の語と隣り合わない割合（"65% of the width" など）は余白の指示として数えない。"""
    text = _composed(tmp_path)
    changed = _swap(
        "Keep at least 6% empty margin on all four sides; "
        "the left and right margins must be as wide as the top and bottom margins. ",
        "The cards take 65% of the width. ",
    )(text)
    (tmp_path / "x-hook.prompt.txt").write_text(changed, encoding="utf-8")

    proc, payload = _lint(tmp_path)

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert {v["rule"] for v in payload["violations"]} == {"HL-07"}


def test_lint_rejects_support_color_in_hook_prompt(tmp_path):
    """support 色は X サムネの象徴物の背後の面だけの色。x-hook の本文に書くと HL-12 で止める（HK-04）。"""
    palette = {**PALETTE, "support": "#E8D9B0"}
    structure = _structure()
    structure["thumbnails"]["palette"] = palette
    text = _composed(tmp_path, structure)
    # 組み立てた本文は support を使わない
    assert palette["support"] not in text
    proc, payload = _lint(tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr

    broken = _swap(
        "Large empty background areas remain;",
        "One soft plane in #E8D9B0 sits behind the cards. Large empty background areas remain;",
    )(text)
    (tmp_path / "x-hook.prompt.txt").write_text(broken, encoding="utf-8")
    proc, payload = _lint(tmp_path)

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert {v["rule"] for v in payload["violations"]} == {"HL-12"}


def test_lint_reports_missing_hook_prompt(tmp_path):
    _write_structure(tmp_path, _structure())
    proc, payload = _lint(tmp_path)

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert [v["rule"] for v in payload["violations"]] == ["HL-01"]


def test_lint_hook_only_does_not_run_the_two_thumbnail_copy_check(tmp_path):
    """x-hook だけを作り直す回は、X サムネと note サムネのコピーの一致（TL-14）を照らさない。"""
    structure = _structure()
    structure["thumbnails"]["note"]["sub"] = "迷いが減る"
    _composed(tmp_path, structure)

    proc, payload = _lint(tmp_path)

    assert proc.returncode == 0, proc.stdout + proc.stderr


# --------------------------------------------------------------------------
# generate-images-codex.js: 起動指示文（--dry-run。codex は起動しない）
# --------------------------------------------------------------------------


def _dry_run(image_dir: Path):
    proc = _run(
        "generate-images-codex.js",
        "--image-dir", str(image_dir), "--only", "x-hook", "--dry-run", "--require-reference-images",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = _last_json_object(proc.stdout)
    assert [r["kind"] for r in payload["results"]] == ["x-hook"]
    return payload["results"][0]


def test_dry_run_instruction_for_hook_uses_its_own_appearance(tmp_path):
    _composed(tmp_path)
    result = _dry_run(tmp_path)
    argv = result["invocation"]["argv"]
    instruction = argv[1]

    assert instruction.startswith("Read the file ")
    assert "x-hook.prompt.txt in full." in instruction.split(" Render it", 1)[0]
    assert "a simple, high-contrast Japanese diagram thumbnail that makes people want to open the post" in instruction
    assert f'on a solid opaque background of exactly {PALETTE["background"]} (never pure white).' in instruction
    assert f'The lettering, card outlines, arrows and pictograms are {PALETTE["text"]};' in instruction
    assert f'only the emphasized keyword and the one large question mark are {PALETTE["accent"]}.' in instruction
    assert "Keep all lettering and every pictogram completely flat" in instruction
    assert f"Compose it for a final size of exactly {GENERATION} (aspect ratio {RATIO})" in instruction
    # X サムネの文（主役の象徴物・その質感）を流用していない
    assert "symbolic object" not in instruction
    assert "material texture" not in instruction
    # 見本は X サムネのもの。写してよいのは文字の太さとコントラストだけで、構図・文言・象徴物・質感・比率は写さず、
    # 色は見本から取らない（x-hook-style-canon.md §3）。X サムネの「見本の文」も流用していない
    assert any(arg.endswith("thumbnail-sample-x.png") for arg in argv)
    assert "Use them ONLY as a guide to lettering weight and contrast." in instruction
    assert (
        "Do NOT copy their composition, their text, their large pictured object, its texture or their aspect ratio"
        in instruction
    )
    assert "Do NOT take any color from them: use only the hex colors written in this instruction and in the prompt file." in instruction
    assert "their specific objects or their colors" not in instruction
    assert instruction.endswith("Output only the PNG file.")


def test_dry_run_instruction_without_emphasis_colors_only_the_question_mark(tmp_path):
    hook = copy.deepcopy(VALID_STRUCTURE["hook"])
    del hook["emphasis"]
    _composed(tmp_path, _structure(hook=hook))
    instruction = _dry_run(tmp_path)["invocation"]["argv"][1]

    assert f'only the one large question mark is {PALETTE["accent"]}.' in instruction
    assert "emphasized keyword" not in instruction


# --------------------------------------------------------------------------
# record-thumbnail-review.js: 目視6項目
# --------------------------------------------------------------------------

HOOK_CHECKS = SPEC_DATA["reviewChecks"][HOOK_SPEC["family"]]


def _flags(checks: dict, value: str = "PASS", skip=()) -> list:
    flags = []
    for flag, key in checks.items():
        if key not in skip:
            flags += [flag, value]
    return flags


def _record(image_dir: Path, flags: list, host: str = "codex"):
    proc = _run(
        "record-thumbnail-review.js", "--image-dir", str(image_dir), "--kind", "x-hook", "--host", host, *flags,
    )
    return proc, json.loads(proc.stdout) if proc.stdout.strip() else None


def test_hook_review_items_are_the_six_in_spec():
    assert list(HOOK_CHECKS.values()) == [
        "noPeople", "noInfoProduct", "textReadableCorrect", "highContrast", "questionGap", "phoneReadable",
    ]


def test_record_hook_review_needs_exactly_the_six_items(tmp_path):
    _make_png(tmp_path / "x-hook.png", HOOK_SPEC["generation"]["width"], HOOK_SPEC["generation"]["height"])

    proc, payload = _record(tmp_path, _flags(HOOK_CHECKS, skip=("questionGap",)))
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert payload["missing"] == ["questionGap"]
    assert not (tmp_path / "x-hook.review.json").exists()

    # X サムネの5項目では記録できない（「思わず開きたくなるか」は x-hook の項目ではない）
    thumb = SPEC_DATA["reviewChecks"]["thumbnail"]
    proc, payload = _record(tmp_path, _flags(thumb))
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert payload["unexpected"] == ["impact"]
    assert payload["missing"] == ["questionGap", "phoneReadable"]

    flags = _flags(HOOK_CHECKS, skip=("phoneReadable",)) + ["--phone-readable", "FAIL"]
    proc, payload = _record(tmp_path, flags)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert payload["failed"] == [{"key": "phoneReadable", "value": "FAIL"}]
    assert not (tmp_path / "x-hook.review.json").exists()

    proc, payload = _record(tmp_path, _flags(HOOK_CHECKS), host="claude-code")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    receipt = json.loads((tmp_path / "x-hook.review.json").read_text(encoding="utf-8"))
    assert receipt["kind"] == "x-hook"
    assert receipt["checks"] == {key: "PASS" for key in HOOK_CHECKS.values()}
    assert receipt["presentation"]["host"] == "claude-code"


# --------------------------------------------------------------------------
# run-visual-set.js: --keep-hook-prompt の受け渡し
# --------------------------------------------------------------------------


def _visual_set(image_dir: Path, *extra: str):
    summary_path = image_dir.parent / "summary.json"
    proc = _run("run-visual-set.js", "--image-dir", str(image_dir), *extra, "--out", str(summary_path))
    summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else None
    return proc, summary


def _stage(summary: dict, name: str) -> dict:
    [stage] = [s for s in summary["stages"] if s["name"] == name]
    return stage


def test_visual_set_hook_only_dry_run_composes_and_lints(tmp_path):
    image_dir = tmp_path / "images"
    _write_structure(image_dir, _structure())

    proc, summary = _visual_set(image_dir, "--only", "x-hook", "--dry-run")

    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
    assert [s["name"] for s in summary["stages"]] == ["build", "no-emoji", "lint", "generate", "validate"]
    assert "--keep-hook-prompt" not in _stage(summary, "build")["argv"]
    assert not _stage(summary, "lint").get("skipped")
    assert _stage(summary, "validate")["skipped"] is True
    assert (image_dir / "x-hook.prompt.txt").read_text(encoding="utf-8").startswith("STYLE: ")
    assert not (image_dir / "x-hook.png").exists()


def test_visual_set_passes_keep_hook_prompt_to_build(tmp_path):
    image_dir = tmp_path / "images"
    composed = _composed(tmp_path / "composed")
    handwritten = composed.replace("at most 65 percent", "at most 60 percent")
    _write_structure(image_dir, _structure())
    (image_dir / "x-hook.prompt.txt").write_text(handwritten, encoding="utf-8")

    proc, summary = _visual_set(image_dir, "--only", "x-hook", "--dry-run", "--keep-hook-prompt")

    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
    assert summary["keepHookPrompt"] is True
    assert "--keep-hook-prompt" in _stage(summary, "build")["argv"]
    assert (image_dir / "x-hook.prompt.txt").read_text(encoding="utf-8") == handwritten


def test_visual_set_rejects_keep_hook_prompt_without_x_hook(tmp_path):
    image_dir = tmp_path / "images"
    _write_structure(image_dir, _structure())

    proc, summary = _visual_set(image_dir, "--only", "diagram,x-thumb,note-thumb", "--keep-hook-prompt")

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert json.loads(proc.stderr)["ok"] is False
    assert "--keep-hook-prompt" in json.loads(proc.stderr)["error"]
    assert summary is None
    assert not list(image_dir.glob("*.meta.json"))


# --------------------------------------------------------------------------
# 手で作った PNG を取り込み、4つ目の欄が無い投稿へ置くまで（1.9.0 より前の投稿への差し込み）
# --------------------------------------------------------------------------

FAKE_CWEBP = """#!/bin/sh
PATH=/usr/bin:/bin
in=""
out=""
while [ $# -gt 0 ]; do
  case "$1" in
    -o) out="$2"; shift ;;
    -q) shift ;;
    -*) ;;
    *) in="$1" ;;
  esac
  shift
done
printf 'RIFF\\044\\000\\000\\000WEBPVP8 ' > "$out"
cat "$in" >> "$out"
"""
STEM = "投稿 - 2026-12-29 - 図解サムネイルの取り込み"
STAMP = 1766900000000


def _pre_190_post(post_dir: Path) -> Path:
    """4つ目の欄（X投稿に貼る図解サムネイル）を消した雛形で投稿を作る。"""
    post_dir.mkdir(parents=True)
    lines = (TEMPLATE.read_text(encoding="utf-8") + "\n# Next Action\n- [ ] 図解\n").split("\n")
    i = lines.index(HOOK_LABEL)
    assert lines[i + 1] == "" and lines[i + 2] == ""
    del lines[i:i + 3]
    post = post_dir / f"{STEM}.md"
    post.write_text("\n".join(lines), encoding="utf-8")
    assert HOOK_LABEL not in post.read_text(encoding="utf-8")
    return post


def test_manual_png_goes_from_build_to_a_pre_190_post(tmp_path):
    images = tmp_path / "work" / "images"
    vault = tmp_path / "vault"
    post = _pre_190_post(vault / "05_Project" / "X")
    visual = post.parent / "_visual"
    extra = vault / "02_Configs" / "Extra"
    extra.mkdir(parents=True)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "cwebp").write_text(FAKE_CWEBP, encoding="utf-8")
    (bin_dir / "cwebp").chmod(0o755)
    structure = str(images / "visual-structure.json")

    # 1. build と lint
    proc, payload = _build(images, _structure())
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = _run("lint-thumbnail-prompt.js", "--image-dir", str(images), "--structure", structure, "--only", "x-hook")
    assert proc.returncode == 0, proc.stdout + proc.stderr

    # 2. 手で codex に描かせた PNG を取り込む（codex は起動しない）
    manual = tmp_path / "manual.png"
    _make_png(manual, HOOK_SPEC["generation"]["width"], HOOK_SPEC["generation"]["height"])
    proc = _run("generate-images-codex.js", "--image-dir", str(images), "--only", "x-hook", "--from-png", str(manual))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    meta = json.loads((images / "x-hook.meta.json").read_text(encoding="utf-8"))
    assert meta["provenance"]["origin"] == "from-png"
    assert meta["referenceImages"]["attached"] is None
    assert (images / "x-hook.png").read_bytes() == manual.read_bytes()

    # 3. 検査と目視の記録
    proc = _run("validate-visual-assets.js", "--image-dir", str(images), "--only", "x-hook", "--strict")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc, payload = _record(images, _flags(HOOK_CHECKS), host="claude-code")
    assert proc.returncode == 0, proc.stdout + proc.stderr

    # 4. 置く（先に --dry-run で何も変えないことを見てから）
    env = {k: v for k, v in os.environ.items() if not k.startswith("XLP_")}
    env["PATH"] = str(bin_dir)
    deliver = [
        "--image-dir", str(images), "--post", str(post), "--only", "x-hook",
        "--visual-dir", str(visual), "--extra-dir", str(extra), "--stamp", str(STAMP),
    ]
    before = post.read_text(encoding="utf-8")
    proc = _run("deliver-visual-assets.js", *deliver, "--dry-run", "--out", str(tmp_path / "dry.json"), env=env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert post.read_text(encoding="utf-8") == before
    assert not visual.exists()

    proc = _run("deliver-visual-assets.js", *deliver, "--out", str(tmp_path / "deliver.json"), env=env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    summary = json.loads((tmp_path / "deliver.json").read_text(encoding="utf-8"))
    [item] = summary["items"]
    assert item["kind"] == "x-hook"
    assert item["action"] == "add-slot"
    name = f"{STEM}-{STAMP}.webp"
    lines = post.read_text(encoding="utf-8").split("\n")
    assert lines.count(HOOK_LABEL) == 1
    assert lines[lines.index(HOOK_LABEL) + 1] == f"![[{name}]]"
    head = (visual / name).read_bytes()[:12]
    assert head[:4] == b"RIFF" and head[8:12] == b"WEBP"
