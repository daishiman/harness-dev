"""run-x-visual-generate の4スクリプトが「守ったつもり」を実際に止めることを確かめる。

背景:
  図解とサムネイルの版面規範 (字数・ゾーン数・禁止語・比率) は、LLM が守ったと
  申告するだけでは担保されない。守れていない構造データのまま画像生成へ進むと、
  版面が崩れたうえに課金だけが発生する。本テストは 4 スクリプトが違反を実際に
  exit 1 で止めることを、違反を1つずつ注入して確かめる。

  検出力の確認を主眼に置く。全ケースが exit 0 を返すテストは「検査していない緑」と
  区別がつかないため、正常系1件に対して違反系を複数並べ、それぞれが落ちることを見る。

対象:
  build-visual-prompts.js   構造データの制約検証と meta 生成
  validate-visual-assets.js 生成 PNG の署名・比率・寸法・背景の不透明性の検証
  embed-visual-paths.js     投稿ファイルへの差し込み (冪等・誤爆回避)
  generate-images-codex.js  codex 呼び出しの組み立て (--dry-run と偽 codex のみ。課金しない)
  run-visual-set.js         1投稿4枚の手順 (build→no-emoji→lint→generate→validate) の束ね
"""
import copy
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "plugins" / "x-longpost-creator" / "scripts"
# 背景色の期待値は kind ごとに違う（図解は純白・サムネイルは純白でない地）。
# テスト側でも visual-spec.json を唯一の出所にして、規範と二重管理しない。
SPEC_DATA = json.loads(
    (
        ROOT / "plugins" / "x-longpost-creator" / "skills" / "run-x-visual-generate"
        / "references" / "visual-spec.json"
    ).read_text(encoding="utf-8")
)
TEMPLATE = ROOT / "plugins" / "x-longpost-creator" / "assets" / "output-template.md"

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="node が PATH に無い"
)

# 標準の4枚 (1.9.0 で X投稿に貼る図解サムネイル x-hook を足した)。正本は visual-spec.json の standardKinds。
KINDS = ("diagram", "x-thumb", "note-thumb", "x-hook")


def _review_checks(kind: str) -> dict:
    """kind の目視項目 (フラグ名 -> receipt のキー)。正本は visual-spec.json の reviewChecks。

    x-hook は配色こそサムネイルと同じだが目視の項目が違うので、palette でなく family で引く。
    """
    return SPEC_DATA["reviewChecks"][SPEC_DATA["kinds"][kind]["family"]]


def _review_keys(kind: str) -> list:
    return list(_review_checks(kind).values())


def _review_flags(kind: str) -> list:
    flags = []
    for flag in _review_checks(kind):
        flags.extend([flag, "PASS"])
    return flags

# 全制約を満たす構造データ。各テストはこれを1点だけ壊して違反を注入する。
VALID_STRUCTURE = {
    "title": "スキルを作る前に決めるべきこと",
    "headline": "作る前に決めておくと手戻りがなくなる三つのこと",
    "primaryType": "T1",
    "nestedType": None,
    # 情報量は見本 diagram-sample-cycle.png の基準 (2026-12-16): 見出しは「ラベル：中身」、
    # 各ゾーンの組は 3〜5、図全体で 10〜16。5・5・3 の 13 組にしてあるのは、contrast で
    # 先頭2枠に切っても 10、4枠に足しても 16 に収まるようにするため。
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
    # 図の下の結論の文は必須 (VA-C12)。1〜2行・合計 40〜70 字。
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
        # 2サイズは同じコピー・同じ象徴物で、配置だけを変える (TS-12)。違うと TL-14 で止まる。
        "note": {
            "main": "作る前に決めておくべき三つのこと",
            "sub": "手戻りが消える",
            "emphasis": "三つ",
            "icons": ["gear", "checklist"],
        },
        # 配色は投稿ごとに選ぶ (1.5.0)。役割とコントラストだけを build が検査する。
        "palette": {
            "background": "#F5F2EA",
            "text": "#111111",
            "accent": "#1F4FD8",
        },
    },
    # X投稿に貼る図解サムネイル (1.9.0)。札は 前 → ？ → 後 の3枚で、真ん中が問いの札。
    # 問いでない札は日本語の icon と、同じ絵の英語の描画の指示 iconPrompt を持つ。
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


@pytest.fixture(scope="session")
def _stub_codex(tmp_path_factory) -> Path:
    """実在するだけの偽 codex を 1 つ用意する。

    dry-run しか通さないテスト向けなので中身は起動されない。万一起動したら
    「無課金のはずの経路が実際に走った」ことが分かるよう専用 exit code で落とす。
    """
    path = tmp_path_factory.mktemp("codex-stub") / "codex"
    path.write_text(
        "#!/bin/sh\necho 'stub codex must not be executed' >&2\nexit 97\n",
        encoding="utf-8",
    )
    path.chmod(0o755)
    return path


@pytest.fixture(autouse=True)
def _pin_codex_bin(_stub_codex, monkeypatch):
    """codex の実在確認を PATH から切り離す。

    generate-images-codex.js は --dry-run でも起動前に codex の実在を確かめる
    (課金経路へ入る前に落とす設計)。この確認は PATH 依存なので、codex を持つ
    開発機では通り、持たない CI ランナーでは検証本体へ到達する前に全滅していた。
    実在を固定して、テストが見たい「組み立てた指示の中身」だけを残す。
    codex 不在そのものを検証するテストは os.environ のコピー後に自分で
    XLP_CODEX_BIN を上書きするため、こちらの値には影響されない。
    """
    monkeypatch.setenv("XLP_CODEX_BIN", str(_stub_codex))


def _run(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["node", str(SCRIPTS / script), *args],
        capture_output=True,
        text=True,
    )


def _run_with_env(script: str, *args: str, env: dict) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["node", str(SCRIPTS / script), *args],
        capture_output=True,
        text=True,
        env=env,
    )


def _write_structure(tmp_path: Path, structure: dict) -> Path:
    path = tmp_path / "visual-structure.json"
    path.write_text(json.dumps(structure, ensure_ascii=False), encoding="utf-8")
    return path


OFF_WHITE = (0xF8, 0xF3, 0xE6)
PURE_WHITE = (0xFF, 0xFF, 0xFF)


def _make_png(
    path: Path,
    width: int,
    height: int,
    color_type: int | None = None,
    background: tuple | None = None,
) -> None:
    """最小の実 PNG を書く。IHDR の寸法・color type と四隅の画素が検証対象になる。

    color_type / background を省略すると、ファイル名の kind に対応する正常な背景を書く
    （図解は純白のグレースケール、サムネイル2種は純白でない淡色の RGB）。こうしておくと
    「背景以外を試すテスト」が背景の都合で落ちない。

    color_type=4 を渡すとアルファチャンネル付きになり、透過背景の事故を再現できる。
    background に色を渡すと、その色で塗った RGB 画像になり、背景色の事故を再現できる。
    """

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    if color_type is None and background is None:
        kind = path.stem
        is_thumb = SPEC_DATA["kinds"].get(kind, {}).get("palette") == "thumbnail"
        background = OFF_WHITE if is_thumb else None
        color_type = 2 if is_thumb else 0
    elif background is not None and color_type is None:
        color_type = 2

    if color_type == 2:
        pixel = bytes(background or PURE_WHITE)
    else:
        pixel = b"\xff" * {0: 1, 4: 2}[color_type]

    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    raw = b"".join(b"\x00" + pixel * width for _ in range(height))
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


# --------------------------------------------------------------------------
# build-visual-prompts.js
# --------------------------------------------------------------------------


def test_valid_structure_standard_writes_meta_for_all_three_kinds(tmp_path):
    """標準系 (1.5.0): 図解とサムネイル2種の3つの meta を書く。--only なしで3枚が既定。"""
    structure = _write_structure(tmp_path, VALID_STRUCTURE)
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(structure),
        "--out-dir", str(tmp_path),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert list(KINDS) == SPEC_DATA["standardKinds"]
    for kind in KINDS:
        meta = json.loads((tmp_path / f"{kind}.meta.json").read_text(encoding="utf-8"))
        assert meta["kind"] == kind
        # 生成していない出自を記録しない (generate-images-codex.js が実生成後に上書きする)
        assert meta["source"] is None
        assert meta["promptFile"] == f"{kind}.prompt.txt"
    diagram = json.loads((tmp_path / "diagram.meta.json").read_text(encoding="utf-8"))
    # layout を省いた構造データは three-panel に落ち、落ちたことが meta に残る
    assert diagram["layout"] == SPEC_DATA["diagram"]["defaultLayout"] == "three-panel"
    assert diagram["layoutDefaulted"] is True
    for kind in ("x-thumb", "note-thumb"):
        meta = json.loads((tmp_path / f"{kind}.meta.json").read_text(encoding="utf-8"))
        assert meta["palette"] == VALID_STRUCTURE["thumbnails"]["palette"]


def test_only_still_limits_build_to_requested_kinds(tmp_path):
    """--only で一部の kind だけ作り直す経路は残す。"""
    structure = _write_structure(tmp_path, VALID_STRUCTURE)
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(structure),
        "--out-dir", str(tmp_path),
        "--only", "diagram",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert (tmp_path / "diagram.meta.json").exists()
    assert not (tmp_path / "x-thumb.meta.json").exists()
    assert not (tmp_path / "note-thumb.meta.json").exists()


def _with_layout(layout: str, zone_count: int, nested=None):
    structure = copy.deepcopy(VALID_STRUCTURE)
    structure["layout"] = layout
    structure["nestedType"] = nested
    zones = structure["zones"]
    while len(zones) < zone_count:
        extra = copy.deepcopy(zones[-1])
        extra["id"] = f"z{len(zones) + 1}"
        extra["heading"] = "見直し：もう一度確かめる"
        zones.append(extra)
    structure["zones"] = zones[:zone_count]
    return structure


@pytest.mark.parametrize(
    "layout, zone_count, primary",
    [
        pytest.param("three-panel", 3, "T1", id="three-panel-3"),
        pytest.param("steps", 4, "T4", id="steps-4"),
        pytest.param("cycle", 4, "T2", id="cycle-4"),
        pytest.param("contrast", 2, "T3", id="contrast-2"),
    ],
)
def test_layout_accepts_zone_counts_declared_in_visual_spec(tmp_path, layout, zone_count, primary):
    """三分割の固定を緩めた (1.5.0): 版面は本文の構造に合わせて4種から選べる。"""
    structure = _with_layout(layout, zone_count)
    structure["primaryType"] = primary
    spec_layout = SPEC_DATA["diagram"]["layouts"][layout]
    assert spec_layout["zones"]["min"] <= zone_count <= spec_layout["zones"]["max"]
    assert primary in spec_layout["fits"]
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, structure)),
        "--out-dir", str(tmp_path),
        "--only", "diagram",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    meta = json.loads((tmp_path / "diagram.meta.json").read_text(encoding="utf-8"))
    assert meta["layout"] == layout
    assert meta["layoutDefaulted"] is False


@pytest.mark.parametrize(
    "layout, zone_count",
    [
        pytest.param("three-panel", 4, id="three-panel-needs-exactly-3"),
        pytest.param("contrast", 4, id="contrast-over-3"),
        pytest.param("cycle", 2, id="cycle-under-3"),
        pytest.param("radial", 3, id="unknown-layout"),
    ],
)
def test_layout_rejects_zone_counts_outside_visual_spec(tmp_path, layout, zone_count):
    structure = _with_layout(layout, zone_count)
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, structure)),
        "--out-dir", str(tmp_path),
    )
    assert proc.returncode == 1, proc.stdout
    assert "VA-C02" in {v["rule"] for v in json.loads(proc.stdout)["violations"]}
    assert not list(tmp_path.glob("*.meta.json"))


def _set_palette(**roles):
    def fn(s):
        palette = s["thumbnails"]["palette"]
        for role, value in roles.items():
            if value is None:
                palette.pop(role, None)
            else:
                palette[role] = value
    return fn


@pytest.mark.parametrize(
    "mutator, expected_rule",
    [
        pytest.param(_set_palette(background=None), "TP-C08", id="background-missing"),
        pytest.param(_set_palette(accent="blue"), "TP-C08", id="accent-not-hex"),
        pytest.param(_set_palette(glow="#00FF00"), "TP-C08", id="unknown-role"),
        pytest.param(_set_palette(background="#FFFFFF"), "TP-C08", id="pure-white-background"),
        pytest.param(_set_palette(background="#FCFCFC"), "TP-C08", id="near-white-background"),
        pytest.param(_set_palette(text="#BBBBBB"), "TP-C09", id="text-contrast-under-4_5"),
        pytest.param(_set_palette(accent="#E8E2D0"), "TP-C09", id="accent-contrast-under-3"),
    ],
)
def test_thumbnail_palette_violations_are_rejected(tmp_path, mutator, expected_rule):
    """配色は投稿ごとに選べるが、役割・純白不可・コントラストは生成前に止める。"""
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, _mutate(mutator))),
        "--out-dir", str(tmp_path),
    )
    assert proc.returncode == 1, proc.stdout
    assert expected_rule in {v["rule"] for v in json.loads(proc.stdout)["violations"]}


def test_dark_palette_with_support_color_is_accepted(tmp_path):
    """暗い地・高彩度のアクセント・面1枚の support は許す (1.5.0 で緩めた)。"""
    structure = _mutate(_set_palette(
        background="#14213D", text="#F6EBD9", accent="#F2C230", support="#C8352E",
    ))
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, structure)),
        "--out-dir", str(tmp_path),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_palette_is_required_even_when_only_thumbnails_are_built(tmp_path):
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, _mutate(lambda s: s["thumbnails"].pop("palette")))),
        "--out-dir", str(tmp_path),
        "--only", "x-thumb,note-thumb",
    )
    assert proc.returncode == 1
    assert "TP-C08" in {v["rule"] for v in json.loads(proc.stdout)["violations"]}


def test_emphasis_must_be_part_of_main_or_sub(tmp_path):
    def fn(s):
        s["thumbnails"]["x"]["emphasis"] = "本文に無い語"
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, _mutate(fn))),
        "--out-dir", str(tmp_path),
    )
    assert proc.returncode == 1
    assert "TP-C10" in {v["rule"] for v in json.loads(proc.stdout)["violations"]}


def _mutate(fn):
    structure = copy.deepcopy(VALID_STRUCTURE)
    fn(structure)
    return structure


def _set_zone_count(s):
    s["zones"] = s["zones"][:2]


def _set_long_label(s):
    # 上限は visual-spec.json の diagram.text.labelMax (12 字)。15 字で落とす
    s["zones"][0]["chain"][0]["label"] = "十三文字を確実に超える長い札だ"


def _set_forbidden_word(s):
    s["zones"][1]["conclusion"][0] = "僕がやらないことを決める"


def _set_emoji(s):
    s["zones"][2]["heading"] = "成果：機械に判定させる\U0001f680"


def _set_title_emoji(s):
    s["title"] = "スキル設計\U0001f680"


def _set_title_forbidden_word(s):
    s["title"] = "私がスキルを設計する"


def _set_unapproved_symbol(s):
    s["metadata"] = {"badge": "未許可記号☆"}


def _set_bad_type(s):
    s["primaryType"] = "T9"


def _set_nested_same_as_primary(s):
    s["nestedType"] = s["primaryType"]


def _set_short_headline(s):
    # 下限は visual-spec.json の diagram.text.headlineMin (2026-12-16 に 20 字)。19 字で落とす
    s["headline"] = "作る前に決めておくと手戻りがなくなる話"


def _set_long_conclusion(s):
    # 上限は visual-spec.json の diagram.text.conclusionLineMax (24 字)。29 字で落とす
    s["zones"][0]["conclusion"][1] = "二十四字を明確に超えてしまう長さの結論文をここへ置いておく"


def _set_too_many_icons(s):
    s["thumbnails"]["x"]["icons"] = ["a", "b", "c", "d"]


@pytest.mark.parametrize(
    "mutator, expected_rule",
    [
        pytest.param(_set_zone_count, "VA-C02", id="zones-not-three"),
        pytest.param(_set_long_label, "VA-C04", id="label-over-12-chars"),
        pytest.param(_set_forbidden_word, "VA-C05", id="forbidden-word-boku"),
        pytest.param(_set_emoji, "VA-C06", id="emoji-in-heading"),
        pytest.param(_set_title_emoji, "VA-C06", id="emoji-in-title"),
        pytest.param(_set_title_forbidden_word, "VA-C05", id="forbidden-word-in-title"),
        pytest.param(_set_unapproved_symbol, "VA-C08", id="unapproved-symbol-in-extra-field"),
        pytest.param(_set_bad_type, "VA-C03", id="unknown-structure-type"),
        pytest.param(_set_nested_same_as_primary, "VA-C03", id="nested-equals-primary"),
        pytest.param(_set_short_headline, "VA-C04", id="headline-too-short"),
        pytest.param(_set_long_conclusion, "VA-C04", id="conclusion-over-24-chars"),
        pytest.param(_set_too_many_icons, "TP-C04", id="thumbnail-icons-over-3"),
    ],
)
def test_each_violation_is_rejected(tmp_path, mutator, expected_rule):
    """違反を1点だけ注入したら exit 1 で止まり、該当する rule ID が報告される。"""
    structure = _write_structure(tmp_path, _mutate(mutator))
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(structure),
        "--out-dir", str(tmp_path),
    )
    assert proc.returncode == 1, f"違反が素通りした: {proc.stdout}"
    payload = json.loads(proc.stdout)
    assert payload["ok"] is False
    rules = {v["rule"] for v in payload["violations"]}
    assert expected_rule in rules, f"expected {expected_rule}, got {rules}"
    # 違反時は meta を書かない (壊れた構造から生成へ進ませないため)
    assert not (tmp_path / "diagram.meta.json").exists()


def test_missing_arguments_exit_2(tmp_path):
    """引数不足は 1 (制約違反) ではなく 2 (呼び出し側の誤り) で区別する。"""
    proc = _run("build-visual-prompts.js", "--out-dir", str(tmp_path))
    assert proc.returncode == 2


# --------------------------------------------------------------------------
# 図解の情報量 (2026-12-16 の差し戻し「図解がシンプルすぎます」)
# 正本は visual-spec.json の diagram.text。境界の値はここに書かず spec から読む。
# --------------------------------------------------------------------------

DIAGRAM_TEXT = SPEC_DATA["diagram"]["text"]
# 字数だけを合わせる詰め物。禁止語 (僕・私・コメント・キャッチコピー) と英字を含まない。
_FILLER = "さきにきめるとてもどりがへりはんだんがはやくなる"


def _jp(n: int) -> str:
    return (_FILLER * (n // len(_FILLER) + 1))[:n]


def _set_heading_without_separator(s):
    s["zones"][0]["heading"] = "以前の課題決めずに作る"


def _set_heading_with_two_separators(s):
    s["zones"][0]["heading"] = "以前：課題：決めずに作る"


def _set_heading_with_empty_label(s):
    s["zones"][0]["heading"] = "：以前の課題を決めずに作る"


def _set_label_one_char(s):
    s["zones"][0]["chain"][0]["label"] = "札"


def _set_label_empty(s):
    s["zones"][0]["chain"][0]["label"] = ""


def _set_zone_with_two_pairs(s):
    # z3 を 3 組から 2 組へ。合計は 12 で範囲内なので、ゾーン単位の下限だけが落ちる
    s["zones"][2]["chain"] = s["zones"][2]["chain"][:2]


def _set_zone_with_six_pairs(s):
    # z3 を 3 組から 6 組へ。合計は 16 で範囲内なので、ゾーン単位の上限だけが落ちる
    s["zones"][2]["chain"] = s["zones"][2]["chain"] + copy.deepcopy(s["zones"][2]["chain"])


def _set_total_nine_pairs(s):
    # 各ゾーン 3 組 (ゾーン単位は範囲内) で、図全体が 9 組
    for zone in s["zones"]:
        zone["chain"] = zone["chain"][:3]


def _set_summary_missing(s):
    s.pop("summary")


def _set_summary_39_chars(s):
    s["summary"] = [_jp(20), _jp(19)]


def _set_summary_71_chars(s):
    s["summary"] = [_jp(36), _jp(35)]


def _set_summary_three_lines(s):
    s["summary"] = [_jp(15), _jp(15), _jp(15)]


def _set_summary_line_over_40(s):
    s["summary"] = [_jp(41)]


def _set_long_headline(s):
    s["headline"] = _jp(33)


@pytest.mark.parametrize(
    "mutator, expected_rule, expected_field",
    [
        pytest.param(_set_heading_without_separator, "VA-C13", "zones[0].heading", id="heading-without-colon"),
        pytest.param(_set_heading_with_two_separators, "VA-C13", "zones[0].heading", id="heading-with-two-colons"),
        pytest.param(_set_heading_with_empty_label, "VA-C13", "zones[0].heading", id="heading-with-empty-label"),
        pytest.param(_set_label_one_char, "VA-C04", "zones[0].chain[0].label", id="label-1-char"),
        pytest.param(_set_label_empty, "VA-C04", "zones[0].chain[0].label", id="label-empty"),
        pytest.param(_set_zone_with_two_pairs, "VA-C12", "zones[2].chain", id="zone-with-2-pairs"),
        pytest.param(_set_zone_with_six_pairs, "VA-C12", "zones[2].chain", id="zone-with-6-pairs"),
        pytest.param(_set_total_nine_pairs, "VA-C12", "zones", id="total-9-pairs"),
        pytest.param(_set_summary_missing, "VA-C12", "summary", id="summary-missing"),
        pytest.param(_set_summary_39_chars, "VA-C04", "summary", id="summary-39-chars"),
        pytest.param(_set_summary_71_chars, "VA-C04", "summary", id="summary-71-chars"),
        pytest.param(_set_summary_three_lines, "schema", "summary", id="summary-3-lines"),
        pytest.param(_set_summary_line_over_40, "VA-C04", "summary[0]", id="summary-line-over-40"),
        pytest.param(_set_short_headline, "VA-C04", "headline", id="headline-19-chars"),
        pytest.param(_set_long_headline, "VA-C04", "headline", id="headline-33-chars"),
    ],
)
def test_diagram_density_violation_is_rejected(tmp_path, mutator, expected_rule, expected_field):
    """情報量の基準を1点だけ外したら exit 1 で止まり、欄と rule ID が報告される。"""
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, _mutate(mutator))),
        "--out-dir", str(tmp_path),
    )
    assert proc.returncode == 1, f"違反が素通りした: {proc.stdout}"
    payload = json.loads(proc.stdout)
    hits = {(v["rule"], v["field"]) for v in payload["violations"]}
    assert (expected_rule, expected_field) in hits, hits
    # 1点だけ壊したので、ほかの欄は巻き込まれていない
    assert {field for _, field in hits} == {expected_field}, hits
    assert payload["diagramChecks"] == "checked"
    assert "density" in payload
    assert not list(tmp_path.glob("*.meta.json"))


def test_diagram_total_pairs_over_16_is_rejected(tmp_path):
    """図全体の組は 16 まで。4枠の版面で各ゾーンを範囲内に保ったまま 17 組にすると落ちる。"""
    structure = _with_layout("steps", 4)
    structure["primaryType"] = "T4"
    structure["zones"][2]["chain"].append({"icon": "flag", "label": "仕上げ"})
    assert [len(z["chain"]) for z in structure["zones"]] == [5, 5, 4, 3]
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, structure)),
        "--out-dir", str(tmp_path),
        "--only", "diagram",
    )
    assert proc.returncode == 1, proc.stdout
    payload = json.loads(proc.stdout)
    assert {(v["rule"], v["field"]) for v in payload["violations"]} == {("VA-C12", "zones")}
    assert payload["density"]["chainTotal"] == 17


def _set_headline_chars(n):
    def fn(s):
        s["headline"] = _jp(n)
    return fn


def _set_summary_chars(*lengths):
    def fn(s):
        s["summary"] = [_jp(n) for n in lengths]
    return fn


def _set_total_ten_pairs(s):
    # 4・3・3 の 10 組 (下限ちょうど)
    s["zones"][0]["chain"] = s["zones"][0]["chain"][:4]
    s["zones"][1]["chain"] = s["zones"][1]["chain"][:3]


@pytest.mark.parametrize(
    "mutator",
    [
        pytest.param(_set_headline_chars(DIAGRAM_TEXT["headlineMin"]), id="headline-20-chars"),
        pytest.param(_set_headline_chars(DIAGRAM_TEXT["headlineMax"]), id="headline-32-chars"),
        pytest.param(_set_summary_chars(20, 20), id="summary-40-chars"),
        pytest.param(_set_summary_chars(35, 35), id="summary-70-chars"),
        pytest.param(_set_summary_chars(DIAGRAM_TEXT["summaryLineMax"]), id="summary-one-line-40"),
        pytest.param(_set_total_ten_pairs, id="total-10-pairs"),
        pytest.param(lambda s: s["zones"][0]["chain"][0].update(label=_jp(2)), id="label-2-chars"),
        pytest.param(lambda s: s["zones"][0]["chain"][0].update(label=_jp(12)), id="label-12-chars"),
    ],
)
def test_diagram_density_boundaries_are_accepted(tmp_path, mutator):
    """通る側: 基準の端の値 (20・32 字、合計 40・70 字、10 組、ラベル 2・12 字) は止めない。"""
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, _mutate(mutator))),
        "--out-dir", str(tmp_path),
        "--only", "diagram",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["diagramChecks"] == "checked"


def test_diagram_total_pairs_16_is_accepted(tmp_path):
    """通る側: 4枠で 5・5・3・3 の 16 組 (上限ちょうど)。"""
    structure = _with_layout("steps", 4)
    structure["primaryType"] = "T4"
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, structure)),
        "--out-dir", str(tmp_path),
        "--only", "diagram",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["density"]["chainTotal"] == DIAGRAM_TEXT["totalChainMax"]


def test_diagram_density_is_reported_from_structure(tmp_path):
    """合否の根拠になった量を出力に写す。文字の塊は下限だけを合否に使い（VA-C16）、上限は目安。"""
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, VALID_STRUCTURE)),
        "--out-dir", str(tmp_path),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    density = json.loads(proc.stdout)["density"]
    assert density == {
        "headlineChars": 23,
        "zones": 3,
        "chainPerZone": [5, 5, 3],
        "chainTotal": 13,
        # iconRow（ゾーンの下の小さな絵記号の列）は置いていないので 0。pairs は chain と iconRow の和で、
        # 組み立てる STYLE の「約 N 組」になる値。
        "iconRowTotal": 0,
        "pairs": 13,
        "summaryLines": 2,
        "summaryChars": 42,
        # 見出し1 + ゾーン見出し3 + ラベル13 + 補足6 + 結論2
        "textBlocks": 25,
        "textBlocksMin": DIAGRAM_TEXT["textBlocksMin"],
        "textBlocksGuideMax": DIAGRAM_TEXT["textBlocksGuideMax"],
    }


def test_text_blocks_above_guide_max_do_not_fail(tmp_path):
    """文字の塊が目安の上限 (textBlocksGuideMax) を超えても、ほかの基準が範囲内なら止めない。"""
    def fn(s):
        s["zones"][2]["chain"].append({"icon": "flag", "label": "仕上げ"})
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, _mutate(fn))),
        "--out-dir", str(tmp_path),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    density = json.loads(proc.stdout)["density"]
    assert density["textBlocks"] > DIAGRAM_TEXT["textBlocksGuideMax"]


def _contrast_with_text_blocks_just_below_min():
    """VA-C16 だけが止める構造: contrast の2ゾーン・5組ずつ・補足の文なし・summary 1行。

    見出し1 + ゾーン見出し2 + ラベル10 + summary 1 = 14。組の数・見出しの形・summary の行数と字数は
    どれも範囲内なので、ほかの規則は出ない（ほかの下限を全部通る構造で VA-C16 だけが止める形）。
    """
    structure = _with_layout("contrast", 2)
    structure["primaryType"] = "T3"
    for zone in structure["zones"]:
        zone.pop("conclusion", None)
    structure["summary"] = [_jp(DIAGRAM_TEXT["summaryTotalMin"])]
    return structure


def test_text_blocks_below_min_is_rejected(tmp_path):
    """下限ちょうど1つ下 (textBlocksMin - 1) は VA-C16 で止まり、ほかの規則は出ない。"""
    structure = _contrast_with_text_blocks_just_below_min()
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, structure)),
        "--out-dir", str(tmp_path),
        "--only", "diagram",
    )
    assert proc.returncode == 1, proc.stdout + proc.stderr
    out = json.loads(proc.stdout)
    assert [(v["field"], v["rule"]) for v in out["violations"]] == [("textBlocks", "VA-C16")], out["violations"]
    assert out["density"]["textBlocks"] == DIAGRAM_TEXT["textBlocksMin"] - 1
    assert not (tmp_path / "diagram.meta.json").exists()


def test_text_blocks_at_min_is_accepted(tmp_path):
    """下限ちょうど (textBlocksMin) は通る。上の構造に補足の文を1つ足しただけの差。"""
    structure = _contrast_with_text_blocks_just_below_min()
    structure["zones"][0]["conclusion"] = ["途中で方針が変わる"]
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, structure)),
        "--out-dir", str(tmp_path),
        "--only", "diagram",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["density"]["textBlocks"] == DIAGRAM_TEXT["textBlocksMin"]


def test_only_thumbnails_skips_diagram_density_checks(tmp_path):
    """サムネイルだけを作り直す回は、描かない図解の欄で止めない。同じ構造で図解を含めれば止まる。"""
    def fn(s):
        s.pop("summary")
        for zone in s["zones"]:
            zone["chain"] = zone["chain"][:2]
        s["zones"][0]["heading"] = "見出しに区切りが無い"
        s["headline"] = "短い"
    structure = _write_structure(tmp_path, _mutate(fn))

    proc = _run(
        "build-visual-prompts.js", "--structure", str(structure),
        "--out-dir", str(tmp_path), "--only", "note-thumb",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["diagramChecks"] == "skipped-not-in-only"
    assert "density" not in payload
    assert payload["promptChecks"] == {}

    proc = _run(
        "build-visual-prompts.js", "--structure", str(structure),
        "--out-dir", str(tmp_path / "with-diagram"), "--only", "diagram,note-thumb",
    )
    assert proc.returncode == 1, proc.stdout
    rules = {v["rule"] for v in json.loads(proc.stdout)["violations"]}
    assert {"VA-C04", "VA-C12", "VA-C13"} <= rules, rules


def test_only_thumbnails_still_checks_title_and_cross_field_rules(tmp_path):
    """--only で外すのは図解の欄だけ。title の禁止語は --only によらず止める。"""
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, _mutate(_set_title_forbidden_word))),
        "--out-dir", str(tmp_path), "--only", "note-thumb",
    )
    assert proc.returncode == 1, proc.stdout
    assert "VA-C05" in {v["rule"] for v in json.loads(proc.stdout)["violations"]}


# --------------------------------------------------------------------------
# validate-visual-assets.js
# --------------------------------------------------------------------------


def test_correct_sizes_pass(tmp_path):
    for kind in KINDS:
        generation = SPEC_DATA["kinds"][kind]["generation"]
        _make_png(tmp_path / f"{kind}.png", generation["width"], generation["height"])
    proc = _run("validate-visual-assets.js", "--image-dir", str(tmp_path))
    assert proc.returncode == 0, proc.stdout


def test_standard_validation_is_strict_and_covers_all_three_kinds(tmp_path):
    """標準経路 (1.5.0) は図解も含めた3枚の実寸を厳密検証する。"""
    for kind in KINDS:
        generation = SPEC_DATA["kinds"][kind]["generation"]
        _make_png(tmp_path / f"{kind}.png", generation["width"], generation["height"])

    proc = _run("validate-visual-assets.js", "--image-dir", str(tmp_path))

    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["strict"] is True
    assert [result["kind"] for result in payload["results"]] == list(KINDS)

    _make_png(tmp_path / "note-thumb.png", 2560, 1340)
    proc = _run("validate-visual-assets.js", "--image-dir", str(tmp_path))
    assert proc.returncode == 1
    results = {r["kind"]: r for r in json.loads(proc.stdout)["results"]}
    assert "size-mismatch" in results["note-thumb"]["reasons"]


def test_standard_validation_fails_when_diagram_is_missing(tmp_path):
    """図解を作り忘れた回を標準経路が見逃さない (図解は optional ではなくなった)。"""
    for kind in ("x-thumb", "note-thumb"):
        generation = SPEC_DATA["kinds"][kind]["generation"]
        _make_png(tmp_path / f"{kind}.png", generation["width"], generation["height"])
    proc = _run("validate-visual-assets.js", "--image-dir", str(tmp_path))
    assert proc.returncode == 1, proc.stdout
    proc = _run(
        "validate-visual-assets.js", "--image-dir", str(tmp_path), "--only", "x-thumb,note-thumb",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_text_saved_as_png_is_detected(tmp_path):
    """生成系が説明テキストを .png として書く事故を PNG 署名で止める。"""
    (tmp_path / "diagram.png").write_text(
        "I generated a description instead of an image.", encoding="utf-8"
    )
    proc = _run(
        "validate-visual-assets.js", "--image-dir", str(tmp_path), "--only", "diagram"
    )
    assert proc.returncode == 1
    assert json.loads(proc.stdout)["results"][0]["reason"] == "not-png"


def test_wrong_ratio_fails_but_wrong_size_only_warns(tmp_path):
    """比率違いは貼り先で文字が欠けるので FAIL、寸法違いは縮小で直るので WARN。"""
    _make_png(tmp_path / "diagram.png", 256, 144)  # 16:9 のまま縮小
    proc = _run(
        "validate-visual-assets.js", "--image-dir", str(tmp_path), "--only", "diagram"
    )
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["results"][0]["warnings"]

    _make_png(tmp_path / "note-thumb.png", 256, 144)  # 1.91:1 ではない
    proc = _run(
        "validate-visual-assets.js", "--image-dir", str(tmp_path), "--only", "note-thumb"
    )
    assert proc.returncode == 1
    assert json.loads(proc.stdout)["results"][0]["reason"] == "ratio-mismatch"


def test_strict_promotes_size_mismatch_to_failure(tmp_path):
    _make_png(tmp_path / "diagram.png", 256, 144)
    proc = _run(
        "validate-visual-assets.js",
        "--image-dir", str(tmp_path),
        "--only", "diagram",
        "--strict",
    )
    assert proc.returncode == 1
    assert json.loads(proc.stdout)["results"][0]["reason"] == "size-mismatch"


def test_transparent_background_is_rejected(tmp_path):
    """VS-02 は背景を純白かつ不透明と定める。

    生成系は「白背景」を「背景を描かない」と解釈してアルファ付きで返すことがある。
    その画像は白い画面上では正常に見えるので目視をすり抜け、貼り先がダークテーマに
    なって初めて黒地に黒文字で全文が消える。比率と同格の FAIL にする。
    """
    _make_png(tmp_path / "diagram.png", 2560, 1440, color_type=4)
    proc = _run(
        "validate-visual-assets.js", "--image-dir", str(tmp_path), "--only", "diagram"
    )
    assert proc.returncode == 1, proc.stdout
    result = json.loads(proc.stdout)["results"][0]
    assert result["reason"] == "has-alpha"
    assert result["opaque"] is False
    # 寸法・比率は正しいので、透過だけが単独で失敗理由になっていること。
    assert result["reasons"] == ["has-alpha"]


def test_opaque_background_is_reported_as_such(tmp_path):
    """不透明な画像が誤って弾かれないこと（has-alpha 検査の偽陽性防止）。"""
    _make_png(tmp_path / "diagram.png", 2560, 1440)
    proc = _run(
        "validate-visual-assets.js", "--image-dir", str(tmp_path), "--only", "diagram"
    )
    assert proc.returncode == 0, proc.stdout
    assert json.loads(proc.stdout)["results"][0]["opaque"] is True


def test_validation_returns_absolute_artifact_path_for_host_preview(tmp_path):
    """検証後に同じファイルを画像ビューアで開けるよう、絶対パスを返す。"""
    image_dir = tmp_path / "relative-looking-images"
    image_dir.mkdir()
    _make_png(image_dir / "diagram.png", 2560, 1440)

    proc = _run(
        "validate-visual-assets.js",
        "--image-dir", str(image_dir),
        "--only", "diagram",
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    result = json.loads(proc.stdout)["results"][0]
    assert Path(result["path"]).is_absolute()
    assert Path(result["path"]) == (image_dir / "diagram.png").resolve()


def test_transparency_and_ratio_failures_are_reported_together(tmp_path):
    """理由を1つしか返さないと、片方だけ直して再生成しても緑にならない。"""
    _make_png(tmp_path / "note-thumb.png", 256, 144, color_type=4)  # 1.91:1 ではない
    proc = _run(
        "validate-visual-assets.js", "--image-dir", str(tmp_path), "--only", "note-thumb"
    )
    assert proc.returncode == 1
    assert json.loads(proc.stdout)["results"][0]["reasons"] == [
        "has-alpha",
        "ratio-mismatch",
    ]


# --------------------------------------------------------------------------
# embed-visual-paths.js
# --------------------------------------------------------------------------


def _prepare_post(tmp_path: Path) -> Path:
    post = tmp_path / "post.md"
    post.write_text(
        TEMPLATE.read_text(encoding="utf-8") + "\n# Next Action\n- [ ] 図解\n",
        encoding="utf-8",
    )
    for kind in KINDS:
        generation = SPEC_DATA["kinds"][kind]["generation"]
        _make_png(
            tmp_path / f"{kind}.png",
            generation["width"],
            generation["height"],
        )
    for kind in KINDS:
        image = (tmp_path / f"{kind}.png").resolve()
        (tmp_path / f"{kind}.review.json").write_text(
            json.dumps({
                "version": 1,
                "kind": kind,
                "ok": True,
                "imagePath": str(image),
                "imageSha256": hashlib.sha256(image.read_bytes()).hexdigest(),
                "presentation": {"host": "codex", "tool": "view_image"},
                "validation": {
                    "strict": True,
                    "kind": kind,
                    "actual": (
                        f'{SPEC_DATA["kinds"][kind]["generation"]["width"]}x'
                        f'{SPEC_DATA["kinds"][kind]["generation"]["height"]}'
                    ),
                    "expected": (
                        f'{SPEC_DATA["kinds"][kind]["generation"]["width"]}x'
                        f'{SPEC_DATA["kinds"][kind]["generation"]["height"]}'
                    ),
                },
                "checks": {key: "PASS" for key in _review_keys(kind)},
            }),
            encoding="utf-8",
        )
    return post


def test_embed_is_idempotent_and_does_not_touch_checkbox_line(tmp_path):
    """2回流しても内容が変わらず、`- [ ] 図解` を書き換えない (行全体一致で探すため)。"""
    post = _prepare_post(tmp_path)

    proc = _run("embed-visual-paths.js", "--file", str(post), "--image-dir", str(tmp_path))
    assert proc.returncode == 0, proc.stdout
    assert {e["action"] for e in json.loads(proc.stdout)["embedded"]} == {"inserted"}
    after_first = post.read_text(encoding="utf-8")
    assert "![[diagram.png]]" in after_first
    assert "- [ ] 図解" in after_first  # チェックボックス行は無傷

    proc = _run("embed-visual-paths.js", "--file", str(post), "--image-dir", str(tmp_path))
    assert proc.returncode == 0
    assert {e["action"] for e in json.loads(proc.stdout)["embedded"]} == {"unchanged"}
    assert post.read_text(encoding="utf-8") == after_first


def test_embed_reports_missing_image(tmp_path):
    post = _prepare_post(tmp_path)
    (tmp_path / "x-thumb.png").unlink()
    before = post.read_bytes()
    proc = _run("embed-visual-paths.js", "--file", str(post), "--image-dir", str(tmp_path))
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    problems = payload["problems"]
    assert [p["reason"] for p in problems] == ["image-missing"]
    assert payload["embedded"] == []
    assert post.read_bytes() == before


def test_embed_reports_missing_slot_without_changing_file_bytes(tmp_path):
    post = _prepare_post(tmp_path)
    post.write_text(
        post.read_text(encoding="utf-8").replace("Xサムネイル（5:2）\n", ""),
        encoding="utf-8",
    )
    before = post.read_bytes()

    proc = _run("embed-visual-paths.js", "--file", str(post), "--image-dir", str(tmp_path))

    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert [problem["reason"] for problem in payload["problems"]] == ["slot-missing"]
    assert payload["embedded"] == []
    assert post.read_bytes() == before


# 1.9.0 で雛形に足した4つ目の欄。ラベル行は embed-visual-paths.js と同じく visual-spec.json から組む
_HOOK_LABEL = f'X投稿に貼る図解サムネイル（{SPEC_DATA["kinds"]["x-hook"]["ratio"]["label"]}）'
_NOTE_DELIVERY = SPEC_DATA["kinds"]["note-thumb"]["delivery"]
_NOTE_LABEL = f'noteサムネイル（{_NOTE_DELIVERY["width"]}×{_NOTE_DELIVERY["height"]}px）'


def _as_pre_190_post(post: Path) -> None:
    """投稿から x-hook の欄（ラベル行と空行2つ）を消し、1.9.0 より前の雛形の形にする。"""
    text = post.read_text(encoding="utf-8")
    block = f"{_HOOK_LABEL}\n\n\n"
    assert text.count(block) == 1, f"雛形に「{_HOOK_LABEL}」の欄がちょうど1回ない"
    post.write_text(text.replace(block, ""), encoding="utf-8")


def test_embed_adds_hook_slot_to_pre_190_post_like_new_template(tmp_path):
    """4つ目の欄が無い古い投稿へも埋め込め、結果は新しい雛形へ埋め込んだものと同じになる。2回目は何も変えない。"""
    (tmp_path / "new").mkdir()
    (tmp_path / "old").mkdir()
    new_post = _prepare_post(tmp_path / "new")
    old_post = _prepare_post(tmp_path / "old")
    _as_pre_190_post(old_post)

    proc_new = _run("embed-visual-paths.js", "--file", str(new_post), "--image-dir", str(tmp_path / "new"))
    proc_old = _run("embed-visual-paths.js", "--file", str(old_post), "--image-dir", str(tmp_path / "old"))

    assert proc_new.returncode == 0, proc_new.stdout + proc_new.stderr
    assert proc_old.returncode == 0, proc_old.stdout + proc_old.stderr
    actions_new = {e["kind"]: e["action"] for e in json.loads(proc_new.stdout)["embedded"]}
    actions_old = {e["kind"]: e["action"] for e in json.loads(proc_old.stdout)["embedded"]}
    assert actions_new == {kind: "inserted" for kind in KINDS}
    assert actions_old == {**{kind: "inserted" for kind in KINDS}, "x-hook": "slot-added"}
    assert old_post.read_text(encoding="utf-8") == new_post.read_text(encoding="utf-8")
    lines = old_post.read_text(encoding="utf-8").split("\n")
    start = lines.index(_NOTE_LABEL)
    assert lines[start:start + 7] == [
        _NOTE_LABEL, "![[note-thumb.png]]", "",
        _HOOK_LABEL, "![[x-hook.png]]", "",
        "# Idea Compass",
    ]

    after_first = old_post.read_bytes()
    proc_again = _run("embed-visual-paths.js", "--file", str(old_post), "--image-dir", str(tmp_path / "old"))
    assert proc_again.returncode == 0, proc_again.stdout + proc_again.stderr
    assert {e["action"] for e in json.loads(proc_again.stdout)["embedded"]} == {"unchanged"}
    assert old_post.read_bytes() == after_first


def test_embed_pre_190_post_without_hook_keeps_three_slots_as_before(tmp_path):
    """古い投稿へ今までの3枚だけを埋め込む回は、4つ目の欄を勝手に足さない。"""
    post = _prepare_post(tmp_path)
    _as_pre_190_post(post)

    proc = _run(
        "embed-visual-paths.js", "--file", str(post), "--image-dir", str(tmp_path),
        "--only", "diagram,x-thumb,note-thumb",
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert [e["kind"] for e in json.loads(proc.stdout)["embedded"]] == ["diagram", "x-thumb", "note-thumb"]
    assert _HOOK_LABEL not in post.read_text(encoding="utf-8")


def test_embed_hook_without_anchor_slot_reports_slot_missing(tmp_path):
    """足す位置（note の欄）も無い投稿には欄を推測で足さない。slot-missing で止め、バイトを変えない。"""
    post = _prepare_post(tmp_path)
    _as_pre_190_post(post)
    post.write_text(post.read_text(encoding="utf-8").replace(f"{_NOTE_LABEL}\n", "", 1), encoding="utf-8")
    before = post.read_bytes()

    proc = _run("embed-visual-paths.js", "--file", str(post), "--image-dir", str(tmp_path), "--only", "x-hook")

    assert proc.returncode == 1, proc.stdout + proc.stderr
    payload = json.loads(proc.stdout)
    assert [(p["kind"], p["reason"]) for p in payload["problems"]] == [("x-hook", "slot-missing")]
    assert payload["embedded"] == []
    assert post.read_bytes() == before


def test_markdown_mode_uses_absolute_path(tmp_path):
    post = _prepare_post(tmp_path)
    proc = _run(
        "embed-visual-paths.js",
        "--file", str(post),
        "--image-dir", str(tmp_path),
        "--markdown",
    )
    assert proc.returncode == 0
    assert f"![図解]({tmp_path / 'diagram.png'})" in post.read_text(encoding="utf-8")


def test_embed_publishes_unique_assets_to_obsidian_attachment_dir(tmp_path):
    """
    実投稿と同じく、本文は一意な basename の Obsidian 埋め込みを持ち、
    画像実体は明示した添付フォルダに置く。固定名 diagram.png は投稿を跨いで共有しない。
    """
    work_dir = tmp_path / "work"
    post_dir = tmp_path / "vault" / "05_Project" / "X"
    attachment_dir = tmp_path / "vault" / "02_Configs" / "Extra"
    work_dir.mkdir()
    post_dir.mkdir(parents=True)
    attachment_dir.mkdir(parents=True)

    post = post_dir / "X長文投稿-prompt作成 - 2026-08-31_確認経路.md"
    post.write_text(TEMPLATE.read_text(encoding="utf-8"), encoding="utf-8")
    for kind in KINDS:
        generation = SPEC_DATA["kinds"][kind]["generation"]
        _make_png(
            work_dir / f"{kind}.png",
            generation["width"],
            generation["height"],
        )
    for kind in KINDS:
        review = _record_review(work_dir, kind)
        assert review.returncode == 0, review.stdout + review.stderr

    proc = _run(
        "embed-visual-paths.js",
        "--file", str(post),
        "--image-dir", str(work_dir),
        "--attachment-dir", str(attachment_dir),
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = json.loads(proc.stdout)
    body = post.read_text(encoding="utf-8")
    for kind in KINDS:
        published = attachment_dir / f"{post.stem}-{kind}.png"
        assert published.is_file()
        assert f"![[{published.name}]]" in body
        artifact = next(item for item in payload["artifacts"] if item["kind"] == kind)
        assert Path(artifact["path"]) == published.resolve()

    # 再実行は同じ一意名を更新し、本文の参照を増殖させない。
    after_first = post.read_text(encoding="utf-8")
    proc = _run(
        "embed-visual-paths.js",
        "--file", str(post),
        "--image-dir", str(work_dir),
        "--attachment-dir", str(attachment_dir),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert post.read_text(encoding="utf-8") == after_first
    assert {item["action"] for item in json.loads(proc.stdout)["embedded"]} == {"unchanged"}


def _embed_inputs_with_reviews(tmp_path: Path) -> tuple[Path, Path]:
    work_dir = tmp_path / "work"
    work_dir.mkdir()
    post = tmp_path / "post.md"
    post.write_text(TEMPLATE.read_text(encoding="utf-8"), encoding="utf-8")
    for kind in KINDS:
        generation = SPEC_DATA["kinds"][kind]["generation"]
        _make_png(work_dir / f"{kind}.png", generation["width"], generation["height"])
        review = _record_review(work_dir, kind)
        assert review.returncode == 0, review.stdout + review.stderr
    return work_dir, post


def _env_without_xlp_paths() -> dict:
    return {key: value for key, value in os.environ.items() if not key.startswith("XLP_")}


def test_embed_stops_when_empty_attachment_dir_cannot_be_resolved(tmp_path):
    """
    Step 4 は `--attachment-dir "${XLP_ATTACHMENT_DIR}"` を渡すので、未設定なら値は空になる。
    空を「指定なし」と読んで固定名の `![[diagram.png]]` を差し込み rc=0 で終えると、添付先に
    画像が無いまま納品が済んだように見える。添付先が決まらなければ 2 で止め、投稿を変えない。
    """
    work_dir, post = _embed_inputs_with_reviews(tmp_path)
    before = post.read_bytes()

    proc = _run_with_env(
        "embed-visual-paths.js",
        "--file", str(post),
        "--image-dir", str(work_dir),
        "--attachment-dir", "",
        env=_env_without_xlp_paths(),
    )

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "添付先を決められません" in proc.stderr
    assert post.read_bytes() == before


def test_embed_resolves_empty_attachment_dir_from_vault_root(tmp_path):
    """空の値は deliver-visual-assets.js と同じ順で解く。XLP_VAULT_ROOT があれば 02_Configs/Extra へ置く。"""
    work_dir, post = _embed_inputs_with_reviews(tmp_path)
    vault = tmp_path / "vault"
    attachment_dir = vault / "02_Configs" / "Extra"
    attachment_dir.mkdir(parents=True)
    env = _env_without_xlp_paths()
    env["XLP_VAULT_ROOT"] = str(vault)

    proc = _run_with_env(
        "embed-visual-paths.js",
        "--file", str(post),
        "--image-dir", str(work_dir),
        "--attachment-dir", "",
        env=env,
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    body = post.read_text(encoding="utf-8")
    for kind in KINDS:
        published = attachment_dir / f"{post.stem}-{kind}.png"
        assert published.is_file()
        assert f"![[{published.name}]]" in body


def _record_review(image_dir: Path, kind: str, flags=None) -> subprocess.CompletedProcess:
    return _run(
        "record-thumbnail-review.js",
        "--image-dir", str(image_dir),
        "--kind", kind,
        "--host", "codex",
        *(flags if flags is not None else _review_flags(kind)),
    )


def test_review_flags_in_spec_are_the_ones_users_were_told_about():
    """目視の項目 (サムネイル5・図解6) が spec から黙って消えたり入れ替わったりしないことを固定する。"""
    assert _review_keys("x-thumb") == [
        "noPeople", "noInfoProduct", "textReadableCorrect", "highContrast", "impact",
    ]
    assert _review_keys("note-thumb") == _review_keys("x-thumb")
    # informationDensity は 2026-12-16 の差し戻し「図解がシンプルすぎます」で足した6項目目。
    # 見本 diagram-sample-cycle.png と同程度の情報量かを、画像を見て判定する。
    assert _review_keys("diagram") == [
        "whiteBackground", "monochrome", "silhouettePeople", "noForbiddenText",
        "logicalStructure", "informationDensity",
    ]


def test_diagram_review_receipt_records_diagram_checks(tmp_path):
    spec = SPEC_DATA["kinds"]["diagram"]["generation"]
    image = tmp_path / "diagram.png"
    _make_png(image, spec["width"], spec["height"])

    proc = _record_review(tmp_path, "diagram")

    assert proc.returncode == 0, proc.stdout + proc.stderr
    receipt = json.loads((tmp_path / "diagram.review.json").read_text(encoding="utf-8"))
    assert receipt["kind"] == "diagram"
    assert receipt["checks"] == {key: "PASS" for key in _review_keys("diagram")}
    assert receipt["imageSha256"] == hashlib.sha256(image.read_bytes()).hexdigest()


def test_review_rejects_flags_of_the_other_kind(tmp_path):
    """図解にサムネの5項目を付けても receipt は書かれない (見るべき項目が違う)。"""
    spec = SPEC_DATA["kinds"]["diagram"]["generation"]
    _make_png(tmp_path / "diagram.png", spec["width"], spec["height"])

    proc = _record_review(tmp_path, "diagram", flags=_review_flags("x-thumb"))

    assert proc.returncode == 1, proc.stdout + proc.stderr
    payload = json.loads(proc.stdout)
    assert set(payload["unexpected"]) == set(_review_keys("x-thumb"))
    assert set(payload["missing"]) == set(_review_keys("diagram"))
    assert not (tmp_path / "diagram.review.json").exists()


def test_review_fail_on_one_check_writes_no_receipt(tmp_path):
    spec = SPEC_DATA["kinds"]["diagram"]["generation"]
    _make_png(tmp_path / "diagram.png", spec["width"], spec["height"])
    flags = _review_flags("diagram")
    flags[flags.index("--monochrome") + 1] = "FAIL"

    proc = _record_review(tmp_path, "diagram", flags=flags)

    assert proc.returncode == 1
    assert json.loads(proc.stdout)["failed"] == [{"key": "monochrome", "value": "FAIL"}]
    assert not (tmp_path / "diagram.review.json").exists()


def test_thumbnail_review_receipt_records_five_checks_and_image_hash(tmp_path):
    spec = SPEC_DATA["kinds"]["x-thumb"]["generation"]
    image = tmp_path / "x-thumb.png"
    _make_png(image, spec["width"], spec["height"])

    proc = _record_review(tmp_path, "x-thumb")

    assert proc.returncode == 0, proc.stdout + proc.stderr
    receipt_path = tmp_path / "x-thumb.review.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert receipt["ok"] is True
    assert receipt["imagePath"] == str(image.resolve())
    assert receipt["imageSha256"] == hashlib.sha256(image.read_bytes()).hexdigest()
    assert receipt["presentation"] == {"host": "codex", "tool": "view_image"}
    assert receipt["validation"] == {
        "strict": True,
        "kind": "x-thumb",
        "actual": f'{spec["width"]}x{spec["height"]}',
        "expected": f'{spec["width"]}x{spec["height"]}',
    }
    assert receipt["checks"] == {key: "PASS" for key in _review_keys("x-thumb")}


def test_thumbnail_review_rejects_wrong_dimensions_before_receipt(tmp_path):
    _make_png(tmp_path / "x-thumb.png", 16, 9)

    proc = _record_review(tmp_path, "x-thumb")

    assert proc.returncode == 1
    assert not (tmp_path / "x-thumb.review.json").exists()
    assert "strict-visual-validation-failed" in proc.stdout


def test_embed_only_thumbnails_requires_hash_matching_review_receipts(tmp_path):
    post = _prepare_post(tmp_path)
    for kind in ("x-thumb", "note-thumb"):
        (tmp_path / f"{kind}.review.json").unlink()

    missing = _run(
        "embed-visual-paths.js",
        "--file", str(post),
        "--image-dir", str(tmp_path),
        "--only", "x-thumb,note-thumb",
    )
    assert missing.returncode == 1
    assert {problem["reason"] for problem in json.loads(missing.stdout)["problems"]} == {
        "review-receipt-missing"
    }

    for kind in ("x-thumb", "note-thumb"):
        review = _record_review(tmp_path, kind)
        assert review.returncode == 0, review.stdout + review.stderr

    accepted = _run(
        "embed-visual-paths.js",
        "--file", str(post),
        "--image-dir", str(tmp_path),
        "--only", "x-thumb,note-thumb",
    )
    assert accepted.returncode == 0, accepted.stdout + accepted.stderr
    assert [item["kind"] for item in json.loads(accepted.stdout)["artifacts"]] == [
        "x-thumb", "note-thumb"
    ]
    body = post.read_text(encoding="utf-8")
    assert "![[x-thumb.png]]" in body and "![[note-thumb.png]]" in body
    assert "![[diagram.png]]" not in body

    note = tmp_path / "note-thumb.png"
    note.write_bytes(note.read_bytes() + b"stale-after-review")
    stale = _run(
        "embed-visual-paths.js",
        "--file", str(post),
        "--image-dir", str(tmp_path),
        "--only", "x-thumb,note-thumb",
    )
    assert stale.returncode == 1
    assert "review-image-hash-mismatch" in {
        problem["reason"] for problem in json.loads(stale.stdout)["problems"]
    }


def test_embed_revalidates_dimensions_even_if_receipt_hash_is_current(tmp_path):
    post = _prepare_post(tmp_path)
    bad = tmp_path / "x-thumb.png"
    _make_png(bad, 16, 9)
    receipt_path = tmp_path / "x-thumb.review.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    receipt["imageSha256"] = hashlib.sha256(bad.read_bytes()).hexdigest()
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")

    proc = _run(
        "embed-visual-paths.js",
        "--file", str(post),
        "--image-dir", str(tmp_path),
        "--only", "x-thumb,note-thumb",
    )

    assert proc.returncode == 1
    assert "strict-visual-validation-failed" in {
        problem["reason"] for problem in json.loads(proc.stdout)["problems"]
    }


# 製品と画像を開く道具の対応は lib/presentation-tools.js が正本。テストに写しを置かず、
# 表そのものを読んで、record と embed と SKILL.md の表が同じ対応を使うことを確かめる。
def _presentation_tools() -> dict:
    proc = subprocess.run(
        [
            "node", "-e",
            "process.stdout.write(JSON.stringify(require(process.argv[1]).PRESENTATION_TOOLS))",
            str(SCRIPTS / "lib" / "presentation-tools.js"),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


def test_skill_host_table_matches_presentation_tools():
    skill = (
        ROOT / "plugins" / "x-longpost-creator" / "skills" / "run-x-visual-generate" / "SKILL.md"
    ).read_text(encoding="utf-8")
    lines = skill.splitlines()
    header = next(i for i, line in enumerate(lines) if "`--host` の値" in line and line.startswith("|"))
    rows = {}
    for line in lines[header + 2:]:
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        rows[cells[1].strip("`")] = cells[2].split("`")[1]
    tools = _presentation_tools()
    assert {host: rows.get(host) for host in tools} == tools
    assert set(rows) == set(tools)


def test_receipt_from_every_listed_host_is_accepted_by_embed(tmp_path):
    for host, tool in _presentation_tools().items():
        work = tmp_path / host
        work.mkdir()
        post = _prepare_post(work)
        for kind in ("x-thumb", "note-thumb"):
            (work / f"{kind}.review.json").unlink()
            proc = _run(
                "record-thumbnail-review.js",
                "--image-dir", str(work),
                "--kind", kind,
                "--host", host,
                *_review_flags(kind),
            )
            assert proc.returncode == 0, proc.stdout + proc.stderr
            receipt = json.loads((work / f"{kind}.review.json").read_text(encoding="utf-8"))
            assert receipt["presentation"] == {"host": host, "tool": tool}

        accepted = _run(
            "embed-visual-paths.js",
            "--file", str(post),
            "--image-dir", str(work),
            "--only", "x-thumb,note-thumb",
        )
        assert accepted.returncode == 0, accepted.stdout + accepted.stderr


@pytest.mark.parametrize("host", ["gemini", "constructor", "toString", "__proto__"])
def test_record_stops_with_exit_2_for_host_without_known_image_tool(tmp_path, host):
    """表に無い製品では receipt を作らずに止まる (SKILL.md Step 2 の「止めて伝える」)。"""
    spec = SPEC_DATA["kinds"]["x-thumb"]["generation"]
    _make_png(tmp_path / "x-thumb.png", spec["width"], spec["height"])

    proc = _run(
        "record-thumbnail-review.js",
        "--image-dir", str(tmp_path),
        "--kind", "x-thumb",
        "--host", host,
        *_review_flags("x-thumb"),
    )

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert not (tmp_path / "x-thumb.review.json").exists()
    for listed in _presentation_tools():
        assert listed in proc.stderr


@pytest.mark.parametrize(
    "presentation",
    [
        {"host": "grok", "tool": "view_image"},
        {"host": "codex", "tool": "read_file"},
        {"host": "constructor", "tool": "Read"},
        {"host": "gemini", "tool": "read_file"},
    ],
)
def test_embed_rejects_receipt_whose_host_and_tool_do_not_match_the_table(tmp_path, presentation):
    post = _prepare_post(tmp_path)
    receipt_path = tmp_path / "x-thumb.review.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    receipt["presentation"] = presentation
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")

    proc = _run(
        "embed-visual-paths.js",
        "--file", str(post),
        "--image-dir", str(tmp_path),
        "--only", "x-thumb,note-thumb",
    )

    assert proc.returncode == 1
    assert {
        (problem["kind"], problem["reason"]) for problem in json.loads(proc.stdout)["problems"]
    } == {("x-thumb", "review-receipt-not-passed")}


# --------------------------------------------------------------------------
# generate-images-codex.js (--dry-run のみ。実生成は課金されるので走らせない)
# --------------------------------------------------------------------------


def _prepare_generation_inputs(tmp_path: Path) -> None:
    """生成の前提を実際の順序どおりに整える (構造検証 -> meta 生成 -> プロンプト)。

    generate-images-codex.js は meta.json を寸法の出所として要求する。テストでも
    build-visual-prompts.js を先に通すことで、この順序依存自体を検証対象に含める。
    """
    structure = _write_structure(tmp_path, VALID_STRUCTURE)
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(structure),
        "--out-dir", str(tmp_path),
        "--only", ",".join(KINDS),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    for kind in KINDS:
        (tmp_path / f"{kind}.prompt.txt").write_text("PROMPT", encoding="utf-8")


def test_generation_requires_meta_from_build_step(tmp_path):
    """meta.json 無しでは生成へ進めない (寸法の出所が無いまま課金させない)。"""
    for kind in KINDS:
        (tmp_path / f"{kind}.prompt.txt").write_text("PROMPT", encoding="utf-8")
    proc = _run("generate-images-codex.js", "--image-dir", str(tmp_path), "--dry-run")
    assert proc.returncode != 0
    assert "meta" in (proc.stdout + proc.stderr)


def test_dry_run_forbids_code_drawing_and_pins_size(tmp_path):
    """組み立てた指示が退化 (コード描画) を名指しで禁じ、種別ごとの寸法を含む。"""
    _prepare_generation_inputs(tmp_path)
    proc = _run("generate-images-codex.js", "--image-dir", str(tmp_path), "--dry-run")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    combined = proc.stdout + proc.stderr
    # 事故3 対策: 指示しないと PIL/matplotlib のコード描画へ退化する
    for banned in ("PIL", "matplotlib", "code-based drawing"):
        assert banned in combined
    # 1.5.0 から図解も標準に入るので、3枚すべての寸法が指示に載る。
    for kind in KINDS:
        generation = SPEC_DATA["kinds"][kind]["generation"]
        size = f'{generation["width"]}x{generation["height"]}'
        assert size in combined
    # shell 文字列ではなく executable + argv の契約を表示する。
    assert '"executable"' in combined
    assert '"argv"' in combined
    assert "< /dev/null" not in combined
    # 画像は1枚も作られない (課金していない)
    assert not list(tmp_path.glob("*.png"))


def test_standard_generation_targets_all_three_kinds(tmp_path):
    _prepare_generation_inputs(tmp_path)

    proc = _run("generate-images-codex.js", "--image-dir", str(tmp_path), "--dry-run")

    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = _last_json_object(proc.stdout)
    assert [result["kind"] for result in payload["results"]] == list(KINDS)
    assert "1280x670" in proc.stdout

    # --only で絞る道は残す。
    proc = _run(
        "generate-images-codex.js", "--image-dir", str(tmp_path),
        "--only", "x-thumb,note-thumb", "--dry-run",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = _last_json_object(proc.stdout)
    assert [result["kind"] for result in payload["results"]] == ["x-thumb", "note-thumb"]


def test_dry_run_requires_prompt_file(tmp_path):
    """meta が揃っていてもプロンプト本文が無ければ止まる。

    meta 不足で落ちたのを取り違えないよう、meta は先に揃えたうえで
    プロンプトだけを取り除く。
    """
    _prepare_generation_inputs(tmp_path)
    (tmp_path / "diagram.prompt.txt").unlink()
    proc = _run(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path),
        "--only", "diagram",
        "--dry-run",
    )
    assert proc.returncode != 0
    assert "prompt" in (proc.stdout + proc.stderr).lower()


def test_missing_codex_is_rejected_before_any_paid_attempt(tmp_path):
    _prepare_generation_inputs(tmp_path)
    env = os.environ.copy()
    env["XLP_CODEX_BIN"] = str(tmp_path / "missing-codex")

    proc = _run_with_env(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path),
        "--only", "diagram,x-thumb",
        env=env,
    )

    assert proc.returncode == 2, proc.stdout + proc.stderr
    combined = proc.stdout + proc.stderr
    assert "codex-not-found" in combined
    assert "[RUN" not in combined
    assert not list(tmp_path.glob("*.png"))
    for kind in KINDS:
        meta = json.loads((tmp_path / f"{kind}.meta.json").read_text(encoding="utf-8"))
        assert meta["source"] is None


def test_dry_run_can_inspect_argv_without_shell_alias(tmp_path):
    _prepare_generation_inputs(tmp_path)
    configured = tmp_path / "codex executable with spaces"
    configured.write_text("#!/bin/sh\nexit 99\n", encoding="utf-8")
    configured.chmod(0o755)
    env = os.environ.copy()
    env["XLP_CODEX_BIN"] = str(configured)

    proc = _run_with_env(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path),
        "--only", "diagram",
        "--dry-run",
        env=env,
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.dumps(str(configured)) in proc.stdout
    assert '"argv":["exec"' in proc.stdout.replace(" ", "")
    assert not list(tmp_path.glob("*.png"))


def test_dry_run_rejects_explicit_missing_codex_before_generation(tmp_path):
    _prepare_generation_inputs(tmp_path)
    env = os.environ.copy()
    env["XLP_CODEX_BIN"] = str(tmp_path / "missing-codex")

    proc = _run_with_env(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path),
        "--only", "diagram",
        "--dry-run",
        env=env,
    )

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "codex-not-found" in (proc.stdout + proc.stderr)
    assert "[DRY" not in proc.stdout
    assert not list(tmp_path.glob("*.png"))


def _codex_with_login_status(tmp_path: Path, exit_code: int) -> Path:
    """`codex login status` の終了コードだけを返す偽の codex。ほかの引数では専用 code で落ちる。"""
    path = tmp_path / f"codex-login-{exit_code}"
    path.write_text(
        "#!/bin/sh\n"
        f'if [ "$1" = "login" ] && [ "$2" = "status" ]; then exit {exit_code}; fi\n'
        "echo 'check-codex must not start generation' >&2\nexit 97\n",
        encoding="utf-8",
    )
    path.chmod(0o755)
    return path


@pytest.mark.parametrize(
    ("make_codex", "expected_code", "expected_text"),
    [
        (lambda tmp_path: tmp_path / "missing-codex", 2, "codex-not-found"),
        (lambda tmp_path: _codex_with_login_status(tmp_path, 1), 2, "codex-not-logged-in"),
        (lambda tmp_path: _codex_with_login_status(tmp_path, 0), 0, '"ok": true'),
    ],
)
def test_check_codex_reports_install_and_login_without_generating(
    tmp_path, make_codex, expected_code, expected_text
):
    env = os.environ.copy()
    env["XLP_CODEX_BIN"] = str(make_codex(tmp_path))

    proc = _run_with_env("generate-images-codex.js", "--check-codex", env=env)

    assert proc.returncode == expected_code, proc.stdout + proc.stderr
    assert expected_text in (proc.stdout + proc.stderr)
    assert "must not start generation" not in proc.stderr
    assert not list(tmp_path.glob("*.png"))


def _last_json_object(stdout: str):
    start = stdout.rfind("\n{")
    if start == -1:
        start = stdout.find("{") - 1
    return json.loads(stdout[start + 1:])


def test_fake_codex_session_image_is_recovered_to_requested_folder(tmp_path):
    """
    無課金の偽 Codex で、codex exec -> generated_images/<session-id> ->
    指定フォルダへの回収と、ホストが開く絶対パスの引き継ぎまでを通す。
    """
    image_dir = tmp_path / "requested image folder"
    codex_home = tmp_path / "isolated-codex-home"
    image_dir.mkdir()
    codex_home.mkdir()
    _prepare_generation_inputs(image_dir)

    generated = tmp_path / "fake-generated.png"
    _make_png(generated, 2560, 1440)
    fake_codex = tmp_path / "fake-codex"
    fake_codex.write_text(
        "#!/bin/sh\n"
        "session=deadbeef-0000-0000-0000-000000000001\n"
        'mkdir -p "$CODEX_HOME/generated_images/$session"\n'
        'cp -f "$XLP_FAKE_IMAGE" "$CODEX_HOME/generated_images/$session/generated.png"\n'
        'printf "session id: %s\\n" "$session"\n',
        encoding="utf-8",
    )
    fake_codex.chmod(0o755)

    env = os.environ.copy()
    env["XLP_CODEX_BIN"] = str(fake_codex)
    env["CODEX_HOME"] = str(codex_home)
    env["XLP_FAKE_IMAGE"] = str(generated)
    proc = _run_with_env(
        "generate-images-codex.js",
        "--image-dir", str(image_dir),
        "--only", "diagram",
        env=env,
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    recovered = image_dir / "diagram.png"
    assert recovered.read_bytes() == generated.read_bytes()
    payload = _last_json_object(proc.stdout)
    result = payload["results"][0]
    assert Path(result["png"]) == recovered.resolve()
    assert result["presentation"] == {
        "absolutePath": str(recovered.resolve()),
        "claudeCode": {"tool": "Read", "path": str(recovered.resolve())},
        "codex": {"tool": "view_image", "path": str(recovered.resolve())},
    }
    meta = json.loads((image_dir / "diagram.meta.json").read_text(encoding="utf-8"))
    assert meta["source"] == "codex-image2"


def test_fake_codex_records_complete_stochastic_provenance(tmp_path):
    """seed非対応でも、同じ生成条件と結果を監査できるdigest一式を残す。"""
    image_dir = tmp_path / "images"
    codex_home = tmp_path / "codex-home"
    ref_dir = tmp_path / "refs"
    image_dir.mkdir()
    codex_home.mkdir()
    _prepare_generation_inputs(image_dir)

    note_spec = SPEC_DATA["kinds"]["note-thumb"]["generation"]
    generated = tmp_path / "fake-note.png"
    _make_png(generated, note_spec["width"], note_spec["height"])
    reference = ref_dir / "note-style.png"
    env = _reference_env(
        ref_dir,
        [{"file": reference.name, "kinds": ["note-thumb"]}],
    )
    _make_png(reference, 64, 32)

    fake_codex = tmp_path / "fake-codex"
    fake_codex.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = "--version" ]; then printf "fake-codex 9.9.9\\n"; exit 0; fi\n'
        "session=deadbeef-0000-0000-0000-000000000009\n"
        'mkdir -p "$CODEX_HOME/generated_images/$session"\n'
        'cp -f "$XLP_FAKE_IMAGE" "$CODEX_HOME/generated_images/$session/generated.png"\n'
        'printf "session id: %s\\n" "$session"\n',
        encoding="utf-8",
    )
    fake_codex.chmod(0o755)
    env.update({
        "XLP_CODEX_BIN": str(fake_codex),
        "CODEX_HOME": str(codex_home),
        "XLP_FAKE_IMAGE": str(generated),
    })

    proc = _run_with_env(
        "generate-images-codex.js",
        "--image-dir", str(image_dir),
        "--only", "note-thumb",
        env=env,
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    meta = json.loads((image_dir / "note-thumb.meta.json").read_text(encoding="utf-8"))
    provenance = meta["provenance"]
    assert provenance["mode"] == "stochastic"
    assert provenance["seed"] == {"supported": False, "value": None}
    assert provenance["sessionId"] == "deadbeef-0000-0000-0000-000000000009"
    assert provenance["executor"] == {
        "path": str(fake_codex.resolve()),
        "version": "fake-codex 9.9.9",
        "versionAvailable": True,
    }
    assert provenance["sha256"]["prompt"] == hashlib.sha256(
        (image_dir / "note-thumb.prompt.txt").read_bytes()
    ).hexdigest()
    assert provenance["sha256"]["structure"] == hashlib.sha256(
        (image_dir / "visual-structure.json").read_bytes()
    ).hexdigest()
    assert provenance["sha256"]["png"] == hashlib.sha256(
        (image_dir / "note-thumb.png").read_bytes()
    ).hexdigest()
    assert provenance["sha256"]["references"] == [{
        "file": reference.name,
        "sha256": hashlib.sha256(reference.read_bytes()).hexdigest(),
    }]


# ---------------------------------------------------------------------------
# 寸法の唯一の正本 visual-spec.json から、生成用 meta と画像検証の
# 両方が同じ値を読むことを CLI の観測結果で確かめる。
# ---------------------------------------------------------------------------

SPECS_DOC = (
    ROOT / "plugins" / "x-longpost-creator" / "skills" / "run-x-visual-generate"
    / "references" / "thumbnail-specs.md"
)
VISUAL_SPEC = (
    ROOT / "plugins" / "x-longpost-creator" / "skills" / "run-x-visual-generate"
    / "references" / "visual-spec.json"
)

# thumbnail-specs.md の表の行頭ラベルと kind の対応
_DOC_LABEL_TO_KIND = {
    "図解": "diagram",
    "X サムネイル": "x-thumb",
    "note サムネイル": "note-thumb",
    "X投稿に貼る図解サムネイル": "x-hook",
}


def _parse_doc_table():
    """thumbnail-specs.md の寸法表を {kind: (ratio, deliver, generate)} で返す。"""
    rows = {}
    for line in SPECS_DOC.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 4:
            continue
        kind = _DOC_LABEL_TO_KIND.get(cells[0])
        if kind is None:
            continue
        # 「約 1.91:1」のような接頭辞を落として比率だけにする
        rows[kind] = (cells[1].replace("約", "").strip(), cells[2], cells[3])
    assert set(rows) == set(KINDS), f"{SPECS_DOC.name} の表から {len(KINDS)} 種を読めない"
    return rows


def test_meta_and_asset_validation_use_dimensions_from_single_visual_spec(tmp_path):
    spec = json.loads(VISUAL_SPEC.read_text(encoding="utf-8"))
    assert set(spec["kinds"]) == set(KINDS)

    structure = _write_structure(tmp_path, VALID_STRUCTURE)
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(structure),
        "--out-dir", str(tmp_path),
        "--only", ",".join(KINDS),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr

    for kind, expected in spec["kinds"].items():
        generation = expected["generation"]
        _make_png(tmp_path / f"{kind}.png", generation["width"], generation["height"])
        meta = json.loads((tmp_path / f"{kind}.meta.json").read_text(encoding="utf-8"))
        assert meta["generation"] == {
            "size": f'{generation["width"]}x{generation["height"]}',
            "ratio": expected["ratio"]["label"],
        }

    proc = _run("validate-visual-assets.js", "--image-dir", str(tmp_path), "--strict")
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_ratio_label_is_consistent_across_all_three_sources():
    """機械可読 spec と人間向け説明の比率表記が一致する。"""
    spec = json.loads(VISUAL_SPEC.read_text(encoding="utf-8"))
    doc = _parse_doc_table()
    for kind in KINDS:
        assert spec["kinds"][kind]["ratio"]["label"] == doc[kind][0]


def test_doc_table_matches_script_dimensions():
    """thumbnail-specs.md の説明が machine-readable spec と一致する。"""
    spec = json.loads(VISUAL_SPEC.read_text(encoding="utf-8"))
    doc = _parse_doc_table()
    for kind in KINDS:
        kind_spec = spec["kinds"][kind]
        generation = kind_spec["generation"]
        delivery = kind_spec["delivery"]
        assert doc[kind][1] == f'{delivery["width"]}x{delivery["height"]}'
        assert doc[kind][2] == f'{generation["width"]}x{generation["height"]}'


# --------------------------------------------------------------------------
# validate-visual-assets.js — 背景色 (lib/png-background.js)
#
# 背景色の規定は kind で違う。図解は純白、サムネイルは純白でない地（色は投稿ごと）。
# 規範に両方の指定が並存する以上、生成系はどちらへも転ぶ。サムネイルが純白で
# 返っても単体では正常に見えるため、目視では捕まらない事故になる。
# 1.5.0 でサムネイルの暗い地を許した（高コントラストの配色を投稿ごとに選ぶため）。
# --------------------------------------------------------------------------


def _validate_one(tmp_path: Path, kind: str) -> dict:
    proc = _run("validate-visual-assets.js", "--image-dir", str(tmp_path), "--only", kind)
    return json.loads(proc.stdout)["results"][0], proc.returncode


def _make_filtered_png(path: Path, width: int, height: int, rgb: tuple, filter_type: int) -> None:
    """指定の PNG フィルタで走査線を符号化する。フィルタ解除を通らないと色が復元できない。"""

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    row = bytes(rgb) * width
    prev = bytes(len(row))
    raw = b""
    for _ in range(height):
        if filter_type == 0:
            raw += b"\x00" + row
        elif filter_type == 2:  # Up: 前行との差分
            raw += b"\x02" + bytes((row[i] - prev[i]) & 0xFF for i in range(len(row)))
        else:
            raise ValueError(filter_type)
        prev = row
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def test_pure_white_thumbnail_background_is_rejected(tmp_path):
    """サムネイルが純白で返ると貼り先の白い UI と地続きになり画像の輪郭が消える。"""
    _make_png(tmp_path / "x-thumb.png", 2560, 1024, background=PURE_WHITE)
    result, code = _validate_one(tmp_path, "x-thumb")
    assert code == 1
    assert result["reason"] == "background-too-white"
    assert result["backgroundHex"] == "#FFFFFF"
    assert result["expectedBackground"] == SPEC_DATA["kinds"]["x-thumb"]["background"]["rule"]
    assert result["expectedBackground"] == "not-white"


def test_near_white_thumbnail_background_is_rejected(tmp_path):
    """純白に近い地 (各チャンネルが maxChannel を超える) も貼り先と地続きになる。"""
    limit = SPEC_DATA["kinds"]["x-thumb"]["background"]["maxChannel"]
    near = (limit + 1, limit + 1, limit + 1)
    _make_png(tmp_path / "x-thumb.png", 2560, 1024, background=near)
    result, code = _validate_one(tmp_path, "x-thumb")
    assert code == 1
    assert result["reason"] == "background-too-white"

    at_limit = (limit, limit, limit)
    _make_png(tmp_path / "x-thumb.png", 2560, 1024, background=at_limit)
    result, code = _validate_one(tmp_path, "x-thumb")
    assert code == 0, result


def test_off_white_diagram_background_is_rejected(tmp_path):
    """逆向きの漏れも止める。図解にサムネイルの palette が混入した場合。"""
    _make_png(tmp_path / "diagram.png", 2560, 1440, background=OFF_WHITE)
    result, code = _validate_one(tmp_path, "diagram")
    assert code == 1
    assert result["reason"] == "background-not-white"


def test_dark_thumbnail_background_is_accepted(tmp_path):
    """1.5.0 で緩めた判定: 濃紺の地に淡い文字のような暗い地を許す。

    旧版は暗い地を background-too-dark で落としていた。文字の読みやすさは
    構造データの palette のコントラスト (build の TP-C09) で課金前に見る。
    """
    _make_png(tmp_path / "note-thumb.png", 1280, 670, background=(0x14, 0x21, 0x3D))
    result, code = _validate_one(tmp_path, "note-thumb")
    assert code == 0, result
    assert result["backgroundStatus"] == "pass"
    assert result["backgroundHex"] == "#14213D"


def test_dark_diagram_background_is_still_rejected(tmp_path):
    _make_png(tmp_path / "diagram.png", 2560, 1440, background=(0x14, 0x21, 0x3D))
    result, code = _validate_one(tmp_path, "diagram")
    assert code == 1
    assert result["reason"] == "background-not-white"


def test_correct_background_passes_and_is_reported(tmp_path):
    _make_png(tmp_path / "x-thumb.png", 2560, 1024)
    result, code = _validate_one(tmp_path, "x-thumb")
    assert code == 0
    assert result["backgroundStatus"] == "pass"
    assert result["backgroundHex"] == "#F8F3E6"
    assert result["palette"] == "thumbnail"


def test_background_check_is_skipped_when_alpha_present(tmp_path):
    """透過している画像の四隅 RGB には意味がない。has-alpha だけを理由に挙げる。"""
    _make_png(tmp_path / "x-thumb.png", 2560, 1024, color_type=4)
    result, code = _validate_one(tmp_path, "x-thumb")
    assert code == 1
    assert result["reasons"] == ["has-alpha"]
    assert result["backgroundStatus"] == "unchecked"


def test_up_filtered_png_background_is_decoded(tmp_path):
    """PNG フィルタ解除の実装確認。差分符号化された走査線から元の色を復元できること。"""
    _make_filtered_png(tmp_path / "x-thumb.png", 2560, 1024, OFF_WHITE, filter_type=2)
    result, code = _validate_one(tmp_path, "x-thumb")
    assert code == 0, result
    assert result["backgroundHex"] == "#F8F3E6"


# --------------------------------------------------------------------------
# lint-thumbnail-prompt.js
#
# 画像生成は課金される。プロンプト文が規範を満たしているかを生成の「前」に
# 止める層であり、ここが緑にならない限り generate へ進まない契約になっている。
# --------------------------------------------------------------------------

THUMB_PROMPT_DOC = (
    ROOT / "plugins" / "x-longpost-creator" / "prompts" / "x-longpost-design-thumbnail-prompt.md"
)
_THUMB_TEMPLATE_HEADS = (
    ("style", "STYLE:"),
    ("support", "{palette.support}"),
    ("layout:x-thumb", "LAYOUT: 5:2"),
    ("layout:note-thumb", "LAYOUT: 1.91:1"),
    ("content", "CONTENT:"),
    ("typography", "TYPOGRAPHY:"),
    ("negative", "NEGATIVE:"),
)


def _thumb_prompt_templates() -> dict:
    """サムネイルプロンプト設計書 §6 のコードブロックを、ブロックの頭の語で引く。

    テストの「正しいプロンプト」を手で書き写すと、設計書の定型文が変わっても
    テストだけが古い文で緑のままになる。設計書のコードブロックそのものを
    VALID_STRUCTURE で埋めたものを正例にし、設計書と検査器の同期をここで見る。
    """
    text = THUMB_PROMPT_DOC.read_text(encoding="utf-8")
    found = {}
    for block in re.findall(r"```\n(.*?)\n```", text, flags=re.S):
        for key, head in _THUMB_TEMPLATE_HEADS:
            if block.startswith(head):
                assert key not in found, f"{THUMB_PROMPT_DOC.name} に {head} のブロックが2つある"
                found[key] = block
    missing = {key for key, _ in _THUMB_TEMPLATE_HEADS} - set(found)
    assert not missing, f"{THUMB_PROMPT_DOC.name} §6 から読めないブロック: {sorted(missing)}"
    return found


_THUMB_TEMPLATES = _thumb_prompt_templates()


def _fill_palette(template: str, palette: dict) -> str:
    out = template
    for role, hex_value in palette.items():
        out = out.replace("{palette.%s}" % role, hex_value)
    assert "{palette." not in out, out
    return out


def _render_style(palette: dict) -> str:
    style = _fill_palette(_THUMB_TEMPLATES["style"], palette)
    if palette.get("support"):
        style += "\n" + _fill_palette(_THUMB_TEMPLATES["support"], palette)
    return style


def _render_content(thumb: dict) -> str:
    """設計書の CONTENT ブロックを、§6 の省略規則 (sub/emphasis/icons) どおりに埋める。"""
    lines = []
    for line in _THUMB_TEMPLATES["content"].splitlines():
        if "{sub}" in line and thumb.get("sub") is None:
            continue
        if "{emphasis}" in line and not thumb.get("emphasis"):
            continue
        if "{icons[1]" in line and len(thumb["icons"]) < 2:
            continue
        line = line.replace("{main}", thumb["main"])
        line = line.replace("{sub}", thumb.get("sub") or "")
        line = line.replace("{emphasis}", thumb.get("emphasis") or "")
        line = re.sub(r"\{icons\[0\][^}]*\}", thumb["icons"][0], line)
        line = re.sub(r"\{icons\[1\][^}]*\}", ", ".join(thumb["icons"][1:]), line)
        assert "{" not in line, line
        lines.append(line)
    return "\n".join(lines)


def _replaced(text: str, old: str, new: str) -> str:
    """置換先が無いまま「壊したつもり」の正例を流さないよう、当たったことを確かめる。"""
    assert old in text, f"置換対象が見つからない: {old!r}"
    return text.replace(old, new)


_THUMB_PALETTE = VALID_STRUCTURE["thumbnails"]["palette"]
VALID_STYLE = _render_style(_THUMB_PALETTE)
VALID_LAYOUT = {kind: _THUMB_TEMPLATES[f"layout:{kind}"] for kind in ("x-thumb", "note-thumb")}
VALID_CONTENT = {
    "x-thumb": _render_content(VALID_STRUCTURE["thumbnails"]["x"]),
    "note-thumb": _render_content(VALID_STRUCTURE["thumbnails"]["note"]),
}
VALID_TYPOGRAPHY = _THUMB_TEMPLATES["typography"]
VALID_NEGATIVE = _THUMB_TEMPLATES["negative"]


def _write_hook_prompt(tmp_path: Path) -> None:
    """X投稿に貼る図解サムネイルのプロンプトを build で組み立てて置く (1.9.0)。

    lint は --only なしだと配色がサムネイルの3枚 (x-thumb・note-thumb・x-hook) を照らす。
    サムネイル2本の試験が x-hook の欠落で落ちないよう、構造データの hook から組み立てた本文を並べる。
    構造データは置いてあるものを使う (配色を変えた試験では、その配色で組み立てる)。配色を消した
    試験では組み立てが TP-C08 で止まるので、配色だけ VALID_STRUCTURE のものを借りる。
    組み立ては別のフォルダで行い、prompt.txt だけを写す (meta を置くと「設計役の入力だけ」の前提が崩れる)。
    """
    placed = tmp_path / "visual-structure.json"
    data = (
        json.loads(placed.read_text(encoding="utf-8")) if placed.exists()
        else copy.deepcopy(VALID_STRUCTURE)
    )
    data.setdefault("hook", copy.deepcopy(VALID_STRUCTURE["hook"]))
    data.setdefault("thumbnails", {}).setdefault(
        "palette", copy.deepcopy(VALID_STRUCTURE["thumbnails"]["palette"]))
    with tempfile.TemporaryDirectory() as build_dir:
        structure = _write_structure(Path(build_dir), data)
        proc = _run(
            "build-visual-prompts.js",
            "--structure", str(structure),
            "--out-dir", build_dir,
            "--only", "x-hook",
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
        shutil.copyfile(Path(build_dir) / "x-hook.prompt.txt", tmp_path / "x-hook.prompt.txt")


def _write_thumb_prompts(tmp_path: Path, **override) -> Path:
    """規範どおりの2本を書き、override で片方のブロックだけ差し替える。x-hook の本文も並べる。"""
    _write_hook_prompt(tmp_path)
    for kind in ("x-thumb", "note-thumb"):
        blocks = [
            override.get("style", VALID_STYLE),
            override.get("layout", VALID_LAYOUT[kind]),
            override.get("content", VALID_CONTENT[kind]),
            VALID_TYPOGRAPHY,
            override.get("negative", VALID_NEGATIVE),
        ]
        (tmp_path / f"{kind}.prompt.txt").write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    return tmp_path


def _lint(tmp_path: Path, *extra: str) -> tuple:
    structure = tmp_path / "visual-structure.json"
    if not structure.exists():
        structure = _write_structure(tmp_path, VALID_STRUCTURE)
    proc = _run(
        "lint-thumbnail-prompt.js",
        "--image-dir", str(tmp_path),
        "--structure", str(structure),
        *extra,
    )
    return json.loads(proc.stdout), proc.returncode


def test_canonical_thumbnail_prompts_pass(tmp_path):
    """設計書 §6 のコードブロックを構造データで埋めた文言そのままで緑になること。

    これが赤なら設計書とスクリプトが食い違っており、利用者は仕様どおり書いても
    先へ進めない。仕様と検査器の同期を守る番人にあたるケースである。
    """
    _write_thumb_prompts(tmp_path)
    out, code = _lint(tmp_path)
    assert code == 0, out
    assert out["violationCount"] == 0


def test_japanese_outside_quotes_is_rejected_as_tl13(tmp_path):
    """日本語で書いた指示は英語の語句表で照合されないので、TL-13 で止める。"""
    _write_thumb_prompts(tmp_path, negative=VALID_NEGATIVE + "\n人物を描かない。")
    out, code = _lint(tmp_path)
    assert code == 1, out
    assert "TL-13" in {violation["rule"] for violation in out["violations"]}


def test_japanese_inside_quotes_is_not_tl13(tmp_path):
    """引用符の中の日本語は画像に描く文字なので、TL-13 の対象にしない。"""
    _write_thumb_prompts(
        tmp_path, negative=VALID_NEGATIVE + '\nDo NOT render the words "限定" or "今だけ".'
    )
    out, _ = _lint(tmp_path)
    assert "TL-13" not in {violation["rule"] for violation in out["violations"]}


def test_emphasis_in_corner_brackets_from_quoted_copy_is_not_tl13(tmp_path):
    """核の語は TP-C11 で引用符の外の「」に置く。主文の一部なので TL-13 の対象にしない。"""
    _write_thumb_prompts(tmp_path)
    emphasis = VALID_STRUCTURE["thumbnails"]["x"]["emphasis"]
    prompt = (tmp_path / "x-thumb.prompt.txt").read_text(encoding="utf-8")
    # 例外の経路を本当に通っていることを先に確かめる（「」が無ければこのテストは何も試さない）。
    assert f"「{emphasis}」" in prompt
    out, _ = _lint(tmp_path)
    assert "TL-13" not in {violation["rule"] for violation in out["violations"]}


def test_corner_brackets_not_in_quoted_copy_are_still_tl13(tmp_path):
    """「」で囲んでも、引用した主文・補助句に無い日本語は地の文の指示なので TL-13 で止める。"""
    _write_thumb_prompts(tmp_path, negative=VALID_NEGATIVE + "\nAvoid 「人物を描かない」.")
    out, code = _lint(tmp_path)
    assert code == 1, out
    assert "TL-13" in {violation["rule"] for violation in out["violations"]}


def _lint_with_structure(tmp_path: Path, *extra: str) -> tuple:
    structure = _write_structure(tmp_path, VALID_STRUCTURE)
    proc = _run(
        "lint-thumbnail-prompt.js",
        "--image-dir", str(tmp_path),
        "--structure", str(structure),
        *extra,
    )
    return json.loads(proc.stdout), proc.returncode


def _write_structure_matching_thumb_prompts(tmp_path: Path) -> None:
    _write_structure(tmp_path, VALID_STRUCTURE)
    _write_thumb_prompts(tmp_path)


def test_lint_requires_structure_and_compares_main_and_sub_exactly(tmp_path):
    _write_structure_matching_thumb_prompts(tmp_path)

    missing = _run("lint-thumbnail-prompt.js", "--image-dir", str(tmp_path))
    assert missing.returncode == 2
    assert "--structure" in missing.stderr

    out, code = _lint_with_structure(tmp_path)
    assert code == 0, out

    prompt = tmp_path / "note-thumb.prompt.txt"
    prompt.write_text(
        prompt.read_text(encoding="utf-8").replace(
            VALID_STRUCTURE["thumbnails"]["note"]["main"],
            "本文には存在しない別の主文です",
        ),
        encoding="utf-8",
    )
    out, code = _lint_with_structure(tmp_path)
    assert code == 1
    assert "TL-11" in {item["rule"] for item in out["violations"]}


@pytest.mark.parametrize(
    "field, value",
    [
        pytest.param("main", "決める三つのことを先に", id="main"),
        pytest.param("sub", "迷いが消える", id="sub"),
        pytest.param("emphasis", "前に", id="emphasis"),
        pytest.param("icons", ["checklist"], id="icons"),
    ],
)
def test_lint_rejects_thumbnails_whose_copy_differs_between_sizes(tmp_path, field, value):
    """TL-14: 2サイズの主文・副文・核の語・象徴物が1つでも違えば止まる (TS-12)。

    note 版のプロンプトも、ずらした構造データに合わせて書き直しておく。こうすると
    TL-11 (プロンプトと構造データの照合) は通り、止める理由が TL-14 だけになる。
    同じ構造データなら緑であることを先に確かめ、対照にする。
    """
    _write_structure_matching_thumb_prompts(tmp_path)
    out, code = _lint_with_structure(tmp_path)
    assert code == 0, out

    drifted = copy.deepcopy(VALID_STRUCTURE)
    drifted["thumbnails"]["note"][field] = value
    structure = _write_structure(tmp_path, drifted)
    note_blocks = [
        VALID_STYLE,
        VALID_LAYOUT["note-thumb"],
        _render_content(drifted["thumbnails"]["note"]),
        VALID_TYPOGRAPHY,
        VALID_NEGATIVE,
    ]
    (tmp_path / "note-thumb.prompt.txt").write_text("\n\n".join(note_blocks) + "\n", encoding="utf-8")

    for only in ([], ["--only", "x-thumb"], ["--only", "note-thumb"]):
        proc = _run(
            "lint-thumbnail-prompt.js",
            "--image-dir", str(tmp_path),
            "--structure", str(structure),
            *only,
        )
        out = json.loads(proc.stdout)
        assert proc.returncode == 1, (only, out)
        assert {v["rule"] for v in out["violations"]} == {"TL-14"}, (only, out)
        assert any(f"thumbnails.x.{field}" in v["detail"] for v in out["violations"]), (only, out)


def test_lint_rejects_structure_missing_one_thumbnail_size(tmp_path):
    """TL-14 は片方のサイズが構造データに無い場合も止める。"""
    _write_structure_matching_thumb_prompts(tmp_path)
    broken = copy.deepcopy(VALID_STRUCTURE)
    del broken["thumbnails"]["note"]
    structure = _write_structure(tmp_path, broken)
    proc = _run(
        "lint-thumbnail-prompt.js",
        "--image-dir", str(tmp_path),
        "--structure", str(structure),
        "--only", "x-thumb",
    )
    out = json.loads(proc.stdout)
    assert proc.returncode == 1, out
    assert {v["rule"] for v in out["violations"]} == {"TL-14"}, out


@pytest.mark.parametrize("block,rule", [("style", "TL-12"), ("typography", "TL-12"), ("negative", "TL-12")])
def test_lint_requires_shared_blocks_to_be_byte_identical_for_both_thumbnails(
    tmp_path, block, rule
):
    _write_structure_matching_thumb_prompts(tmp_path)
    prompt = tmp_path / "note-thumb.prompt.txt"
    text = prompt.read_text(encoding="utf-8")
    marker = {
        "style": "STYLE:",
        "typography": "TYPOGRAPHY:",
        "negative": "NEGATIVE:",
    }[block]
    prompt.write_text(text.replace(marker, marker + " intentionally different", 1), encoding="utf-8")

    out, code = _lint_with_structure(tmp_path)

    assert code == 1
    assert rule in {item["rule"] for item in out["violations"]}


def test_thumbnail_main_text_accepts_six_characters_and_rejects_five(tmp_path):
    six = copy.deepcopy(VALID_STRUCTURE)
    six["thumbnails"]["x"]["main"] = "続ける工夫を"
    # emphasis は main か sub の部分文字列でなければ TP-C10 で落ちる。字数だけを試すため揃える。
    six["thumbnails"]["x"]["emphasis"] = "工夫"
    structure = _write_structure(tmp_path, six)
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(structure),
        "--out-dir", str(tmp_path),
        "--only", "x-thumb",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr

    five = copy.deepcopy(six)
    five["thumbnails"]["x"]["main"] = "続ける工夫"
    structure = _write_structure(tmp_path, five)
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(structure),
        "--out-dir", str(tmp_path),
        "--only", "x-thumb",
    )
    assert proc.returncode == 1
    assert [v["rule"] for v in json.loads(proc.stdout)["violations"]] == ["VA-C04"]


@pytest.mark.parametrize(
    "palette",
    [
        pytest.param(dict(VALID_STRUCTURE["thumbnails"]["palette"]), id="light-3-roles"),
        pytest.param(
            {"background": "#14213D", "text": "#F6EBD9", "accent": "#F2C230", "support": "#C8352E"},
            id="dark-with-support",
        ),
    ],
)
def test_tl02_follows_the_palette_chosen_for_each_post(tmp_path, palette):
    """TL-02 は構造データが選んだ配色の全役割を照らす (1.5.0 で固定4色から切り替えた)。

    検査する色を規範の固定値に置くと、投稿ごとに選んだ配色がすべて違反になり、
    逆に選んだ色が書かれていないプロンプトが課金前の関門を素通りする。
    選んだ配色の各色について、その1色だけを STYLE から落としたら必ず TL-02 が挙がる。
    """
    structure = copy.deepcopy(VALID_STRUCTURE)
    structure["thumbnails"]["palette"] = palette
    _write_structure(tmp_path, structure)
    style = _render_style(palette)

    _write_thumb_prompts(tmp_path, style=style)
    out, code = _lint(tmp_path)
    assert code == 0, out

    spec_palette = SPEC_DATA["palettes"]["thumbnail"]
    assert set(palette) <= set(spec_palette["requiredRoles"] + spec_palette["optionalRoles"])
    for role, hex_value in palette.items():
        _write_thumb_prompts(tmp_path, style=_replaced(style, hex_value, "an unspecified color"))
        out, code = _lint(tmp_path)
        assert code == 1, f"{role} {hex_value} を消しても緑になった: {out}"
        assert "TL-02" in {v["rule"] for v in out["violations"]}, f"{role}: {out}"


def test_tl02_rejects_structure_without_palette(tmp_path):
    structure = copy.deepcopy(VALID_STRUCTURE)
    del structure["thumbnails"]["palette"]
    _write_structure(tmp_path, structure)
    _write_thumb_prompts(tmp_path)
    out, code = _lint(tmp_path)
    assert code == 1
    assert "TL-02" in {v["rule"] for v in out["violations"]}


def _leak_diagram_style(_):
    return {"style": _replaced(VALID_STYLE, _THUMB_PALETTE["background"], "pure white background")}


def _drop_human_ban(_):
    return {"negative": _replaced(
        VALID_NEGATIVE,
        "no human figures, no human silhouettes, no faces, no hands, no people pictograms",
        "no clutter",
    )}


def _drop_symbol_group(_):
    return {"negative": _replaced(
        VALID_NEGATIVE,
        "No starburst, no explosion marks, no speed lines, no lightning bolt, no crown, no medal.",
        "",
    )}


def _drop_alpha_ban(_):
    return {"negative": _replaced(VALID_NEGATIVE, "do NOT include an alpha channel", "keep it clean")}


def _drop_margin(kind):
    return {"layout": _replaced(VALID_LAYOUT[kind], "Keep at least 5% empty margin on all four sides.", "")}


def _wrong_ratio(kind):
    label = SPEC_DATA["kinds"][kind]["ratio"]["label"]
    return {"layout": _replaced(VALID_LAYOUT[kind], f"{label} wide canvas", "4:3 wide canvas")}


def _too_many_quotes(kind):
    return {"content": VALID_CONTENT[kind] + '\nExtra: "余計な一本" and "さらに一本"'}


def _over_long_main(kind):
    main = VALID_STRUCTURE["thumbnails"]["x" if kind == "x-thumb" else "note"]["main"]
    return {"content": _replaced(
        VALID_CONTENT[kind], f'"{main}"', '"質問を足すよりも捨てていくほうがずっと早いという話"'
    )}


def _forbidden_word(kind):
    return {"content": _replaced(VALID_CONTENT[kind], "Main line", "Main line for 僕")}


@pytest.mark.parametrize(
    "mutator, expected_rule",
    [
        pytest.param(_leak_diagram_style, "TL-03", id="diagram-palette-leak"),
        pytest.param(_drop_human_ban, "TL-04", id="missing-human-ban"),
        pytest.param(_drop_symbol_group, "TL-05", id="missing-symbol-group"),
        pytest.param(_drop_alpha_ban, "TL-06", id="missing-alpha-ban"),
        pytest.param(_drop_margin, "TL-07", id="missing-margin"),
        pytest.param(_wrong_ratio, "TL-08", id="wrong-canvas-ratio"),
        pytest.param(_too_many_quotes, "TL-09", id="too-many-quoted-lines"),
        pytest.param(_over_long_main, "TL-09", id="main-line-too-long"),
        pytest.param(_forbidden_word, "TL-10", id="forbidden-word"),
    ],
)
def test_each_prompt_violation_is_rejected(tmp_path, mutator, expected_rule):
    for kind in ("x-thumb", "note-thumb"):
        override = mutator(kind)
        blocks = [
            override.get("style", VALID_STYLE),
            override.get("layout", VALID_LAYOUT[kind]),
            override.get("content", VALID_CONTENT[kind]),
            VALID_TYPOGRAPHY,
            override.get("negative", VALID_NEGATIVE),
        ]
        (tmp_path / f"{kind}.prompt.txt").write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    out, code = _lint(tmp_path)
    assert code == 1, out
    assert expected_rule in {v["rule"] for v in out["violations"]}, out


DIAGRAM_PROMPT_DOC = (
    ROOT / "plugins" / "x-longpost-creator" / "prompts" / "x-longpost-design-diagram-prompt.md"
)
# 図解の STYLE の定型文のうち、サムネイルに混ざったら図解の画風の持ち込みと分かる文の目印。
_DIAGRAM_STYLE_SIGNATURES = (
    "pure white background",
    "strictly black and white",
    "solid black filled silhouettes",
    "attached icon list",
)


def _diagram_style_sentences() -> list:
    text = DIAGRAM_PROMPT_DOC.read_text(encoding="utf-8")
    blocks = [b for b in re.findall(r"```\n(.*?)\n```", text, flags=re.S) if b.startswith("STYLE:")]
    assert len(blocks) == 1, f"{DIAGRAM_PROMPT_DOC.name} の STYLE ブロックが1つでない（{len(blocks)}）"
    flat = " ".join(blocks[0].split())
    return [s.strip() for s in re.split(r"(?<=\.)\s+", flat) if s.strip()]


@pytest.mark.parametrize("signature", _DIAGRAM_STYLE_SIGNATURES)
def test_diagram_style_block_leak_is_rejected(tmp_path, signature):
    """図解プロンプト設計書の STYLE の実物の文をサムネイルへ混ぜると TL-03 が挙がる。

    1.4.0 の検出語は "strictly black-and-white" だったが、図解の定型文は
    "Strictly black and white" で、同じ混入を見逃していた。検出語の一覧と照らすのではなく、
    設計書の STYLE ブロックから文を取り出して混ぜる。定型文を書き換えて目印の文が消えたら、
    ここで止まる（lint-thumbnail-prompt.js の DIAGRAM_LEAK_TERMS も合わせて直す）。
    改行で折り返した形のまま混ざっても当たることを、文の途中に改行を入れて確かめる。
    """
    hits = [s for s in _diagram_style_sentences() if signature in s.lower()]
    assert hits, f"{DIAGRAM_PROMPT_DOC.name} の STYLE に {signature!r} を含む文が無い"
    words = hits[0].split(" ")
    wrapped = " ".join(words[: len(words) // 2]) + "\n" + " ".join(words[len(words) // 2 :])
    for leaked in (hits[0], wrapped):
        _write_thumb_prompts(tmp_path, style=VALID_STYLE + "\n" + leaked)
        out, code = _lint(tmp_path)
        assert code == 1, (leaked, out)
        assert "TL-03" in {v["rule"] for v in out["violations"]}, (leaked, out)


def test_zone_width_percentages_do_not_mask_missing_margin(tmp_path):
    """"65% width" の部分一致で "5%" が当たり、余白指示の欠落を見逃した回帰。"""
    _write_thumb_prompts(tmp_path, layout=(
        "LAYOUT: 5:2 wide canvas. Split into a left text zone (65% width) and a right shape "
        "zone (35% width). Do not draw a border frame around the canvas."
    ))
    out, code = _lint(tmp_path, "--only", "x-thumb")
    assert code == 1
    details = [v["detail"] for v in out["violations"] if v["rule"] == "TL-07"]
    assert any("余白" in d for d in details), out


def test_missing_block_is_rejected(tmp_path):
    _write_thumb_prompts(tmp_path)
    text = (tmp_path / "x-thumb.prompt.txt").read_text(encoding="utf-8")
    (tmp_path / "x-thumb.prompt.txt").write_text(text.split("TYPOGRAPHY:")[0], encoding="utf-8")
    out, code = _lint(tmp_path, "--only", "x-thumb")
    assert code == 1
    assert "TL-01" in {v["rule"] for v in out["violations"]}


def test_missing_prompt_file_is_rejected(tmp_path):
    out, code = _lint(tmp_path, "--only", "x-thumb")
    assert code == 1
    assert out["violationCount"] == 1


def test_lint_rejects_non_thumbnail_kind(tmp_path):
    """図解は別系統の規範なので、この検査器の対象にしない。"""
    structure = _write_structure(tmp_path, VALID_STRUCTURE)
    proc = _run(
        "lint-thumbnail-prompt.js", "--image-dir", str(tmp_path),
        "--structure", str(structure), "--only", "diagram"
    )
    assert proc.returncode == 2
    assert "サムネイル種別ではありません" in proc.stderr


def test_lint_missing_arguments_exit_2(tmp_path):
    proc = _run("lint-thumbnail-prompt.js")
    assert proc.returncode == 2


# ---------------------------------------------------------------------------
# 画風の見本画像 (references/reference-images/) と kind ごとの起動指示文
# ---------------------------------------------------------------------------


def _reference_env(ref_dir: Path, images: list[dict]) -> dict:
    """見本の置き場を差し替えた環境を作る。

    既定の置き場は plugin 同梱ディレクトリなので、テストがそこへ実体を置くと
    リポジトリを汚す。XLP_REFERENCE_IMAGE_DIR で tmp へ逃がす。
    """
    ref_dir.mkdir(parents=True, exist_ok=True)
    (ref_dir / "manifest.json").write_text(
        json.dumps({"images": images}, ensure_ascii=False), encoding="utf-8"
    )
    env = dict(os.environ)
    env["XLP_REFERENCE_IMAGE_DIR"] = str(ref_dir)
    return env


def test_thumbnail_instruction_does_not_force_diagram_palette(tmp_path):
    """起動指示文が kind ごとに分岐する (共通の固定文が規範を上書きしない)。

    以前は kind によらず "pure white background" と "black-and-white" を強制して
    おり、プロンプト側がオフホワイトを正しく指定してもこの指示文が上書きしていた。
    1.5.0 からサムネイルの色は投稿ごとの palette (meta.json の写し) から組む。
    """
    _prepare_generation_inputs(tmp_path)
    thumb = _run(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path), "--only", "x-thumb", "--dry-run",
    )
    assert thumb.returncode == 0, thumb.stdout + thumb.stderr
    thumb_out = thumb.stdout
    palette = VALID_STRUCTURE["thumbnails"]["palette"]
    # 3役すべてが指示文に載る。片方だけを書くと生成系がもう片方を勝手に決める (TS-05)。
    for role in ("background", "text", "accent"):
        assert palette[role] in thumb_out, role
    assert "black-and-white" not in thumb_out
    assert "human figure" in thumb_out

    diagram = _run(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path), "--only", "diagram", "--dry-run",
    )
    assert diagram.returncode == 0, diagram.stdout + diagram.stderr
    assert SPEC_DATA["palettes"]["diagram"]["background"] in diagram.stdout
    assert "black-and-white" in diagram.stdout
    # 図解は白黒のみ (1.5.0 で赤の ✕ の例外をやめた)。
    assert "No other color at all" in diagram.stdout
    # 図解側にサムネイルの配色が漏れていない
    for hex_value in palette.values():
        assert hex_value not in diagram.stdout


def test_thumbnail_generation_fails_closed_without_palette_in_meta(tmp_path):
    """meta に palette が無い (古い build の残り) と、色を決めないまま課金させない。"""
    _prepare_generation_inputs(tmp_path)
    meta_path = tmp_path / "x-thumb.meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    del meta["palette"]
    meta_path.write_text(json.dumps(meta), encoding="utf-8")

    proc = _run(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path), "--only", "x-thumb", "--dry-run",
    )

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "palette-missing" in proc.stdout
    assert not list(tmp_path.glob("*.png"))


def test_diagram_instruction_points_at_the_icon_list_granularity(tmp_path):
    """図解の起動指示は添付のアイコンリストを粒度の正本として名指しし、写す範囲を4点に限る。

    同梱の一覧は色つきの記号・グラデーション・写実のカラー人物を含む（利用者が渡したものを
    差し替えずに正本にしている）。写す範囲を書かないと、一覧の色が白黒の図解へ写る。
    """
    _prepare_generation_inputs(tmp_path)
    ref_dir = tmp_path / "refs"
    env = _reference_env(ref_dir, [{"file": "icon-list.png", "kinds": ["diagram"]}])
    _make_png(ref_dir / "icon-list.png", 64, 64)

    proc = _run_with_env(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path), "--only", "diagram", "--dry-run",
        env=env,
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "granularity" in proc.stdout
    assert "icon list" in proc.stdout
    for point in ("line weight", "fill density", "level of simplification", "number of elements per icon"):
        assert point in proc.stdout, point
    assert "Do NOT copy their colors, gradients, realistic or colored human figures, or drawn faces" in proc.stdout
    assert "black and white only" in proc.stdout
    assert "no face drawn" in proc.stdout
    # 見本は情報量の正本でもある（VS-09）。量だけを合わせ、引用とアイコンを省かせない。
    assert "amount of information" in proc.stdout
    assert "do NOT simplify the diagram by omitting" in proc.stdout


def test_diagram_instruction_keeps_ai_as_latin_letters(tmp_path):
    """VS-06: 図解の起動指示文は、英字を禁じつつ半角の「AI」だけを例外として名指しする。

    1.9.1 より前の起動指示文は「never render Latin letters or romaji」とだけ書き、AI の例外が
    無かった。プロンプト本文（build-visual-prompts）は「except the two letters AI」と書いており、
    2か所が食い違っていた。2026-12-28 の図解では「AI」が4か所とも「エーアイ」と描かれた。
    許す英字は visual-spec.json の diagram.text.latinAllowlist と同じ「AI」だけ。
    """
    assert SPEC_DATA["diagram"]["text"]["latinAllowlist"] == ["AI"]
    _prepare_generation_inputs(tmp_path)

    proc = _run(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path), "--only", "diagram", "--dry-run",
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    instruction = json.loads(proc.stdout.splitlines()[1])["argv"][1]
    assert "All text in the image is Japanese, with one exception:" in instruction
    assert "the two capital Latin letters AI" in instruction
    assert "draw them exactly as the letters A and I" in instruction
    assert "never spell them out phonetically in kana" in instruction
    assert "render no other Latin letters or romaji" in instruction
    assert "English words in the prompt file are drawing instructions only" in instruction
    # 例外の無い一律の禁止が残っていると、例外の文と食い違う。
    assert "never render Latin letters" not in instruction


def test_shipped_icon_list_is_first_diagram_reference_and_a_real_png():
    """利用者が渡したアイコンリストが同梱され、図解の見本の先頭に宣言されている。"""
    ref_root = ROOT / "plugins" / "x-longpost-creator" / "assets" / "reference-images"
    manifest = json.loads((ref_root / "manifest.json").read_text(encoding="utf-8"))
    diagram_refs = [e["file"] for e in manifest["images"] if "diagram" in e["kinds"]]
    assert diagram_refs and diagram_refs[0] == "icon-list.png", diagram_refs
    for entry in manifest["images"]:
        head = (ref_root / entry["file"]).read_bytes()[:8]
        assert head == b"\x89PNG\r\n\x1a\n", entry["file"]


def test_reference_images_are_attached_and_copying_is_forbidden(tmp_path):
    """実体がある見本は -i で添付され、複製の禁止が指示文に載る。"""
    _prepare_generation_inputs(tmp_path)
    ref_dir = tmp_path / "refs"
    env = _reference_env(ref_dir, [{"file": "sheet.png", "kinds": ["diagram"]}])
    _make_png(ref_dir / "sheet.png", 64, 64)

    proc = _run_with_env(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path), "--only", "diagram", "--dry-run",
        env=env,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    argv = json.loads(proc.stdout.splitlines()[1])["argv"]
    # codex-cli 0.177.4 は exec の直後に指示文を置かないと受け付けない（2026-12-17 の全滅）。
    # -i の組は指示文の後に並ぶ。
    assert argv[0] == "exec"
    assert argv[1] != "-i" and not argv[1].startswith("-")
    assert argv[2:4] == ["-i", str(ref_dir / "sheet.png")]
    # 見本は粒度の参照であって複製の対象ではない
    joined = " ".join(argv)
    assert "Do NOT copy their composition" in joined
    assert "reference image(s) are attached" in joined


def test_missing_reference_is_warned_by_default_and_fails_when_required(tmp_path):
    """宣言だけあって実体が無い見本は、既定では WARN、要求時は FAIL。

    見本なしでも生成は動く (正本は文章の canon) が、宣言との差は必ず記録へ残す。
    """
    _prepare_generation_inputs(tmp_path)
    env = _reference_env(tmp_path / "refs", [{"file": "absent.png", "kinds": ["diagram"]}])

    warned = _run_with_env(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path), "--only", "diagram", "--dry-run",
        env=env,
    )
    assert warned.returncode == 0, warned.stdout + warned.stderr
    assert "absent.png" in warned.stderr
    assert "WARN" in warned.stderr

    required = _run_with_env(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path), "--only", "diagram", "--dry-run",
        "--require-reference-images",
        env=env,
    )
    assert required.returncode == 1
    assert "reference-images-missing" in required.stdout


def test_reference_manifest_rejects_unknown_kind_and_path_escape(tmp_path):
    """宣言の綴り違いとディレクトリ脱出を止める。

    kind の綴りが違うと見本が黙って1枚も渡らない状態が続き、file の相対脱出は
    任意のファイルを生成系へ送信しうる。
    """
    _prepare_generation_inputs(tmp_path)

    bad_kind = _run_with_env(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path), "--only", "diagram", "--dry-run",
        env=_reference_env(tmp_path / "r1", [{"file": "a.png", "kinds": ["diagrams"]}]),
    )
    assert bad_kind.returncode == 1
    assert "reference-manifest-invalid" in bad_kind.stdout

    escape = _run_with_env(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path), "--only", "diagram", "--dry-run",
        env=_reference_env(tmp_path / "r2", [{"file": "../secret.png", "kinds": ["diagram"]}]),
    )
    assert escape.returncode == 1
    assert "reference-manifest-invalid" in escape.stdout


def test_shipped_reference_manifest_declares_only_known_kinds():
    """同梱 manifest の kind 名が visual-spec.json と一致する (実体の有無は問わない)。"""
    manifest = json.loads(
        (
            ROOT / "plugins" / "x-longpost-creator" / "assets" / "reference-images" / "manifest.json"
        ).read_text(encoding="utf-8")
    )
    valid = set(SPEC_DATA["kinds"])
    for entry in manifest["images"]:
        assert set(entry["kinds"]) <= valid, entry
        assert "/" not in entry["file"] and ".." not in entry["file"], entry
        assert entry["role"], entry


# --------------------------------------------------------------------------
# run-visual-set.js (1投稿4枚の手順を束ねる。合否は各 CLI の終了コードそのもの)
# --------------------------------------------------------------------------

def _drawn_text_line(structure: dict) -> str:
    """図に描く文字（DP-C12 の欄）を全部引用した1行。手で書いた指示文が通るための最小の形。

    VALID_STRUCTURE が持つ欄（見出し・ゾーン見出し・組のラベル・ゾーンの結論）だけを拾う。
    bubble・callout・cycleCenter・iconRow を持つ構造データには使わない（そちらは組み立てた本文で見る）。
    """
    texts = [structure["headline"]]
    for zone in structure["zones"]:
        texts.append(zone["heading"])
        texts.extend(f'{link.get("number") or ""}{link["label"]}' for link in zone["chain"])
        texts.extend(zone.get("conclusion") or [])
    return "CONTENT: Drawn text: " + " / ".join(f'"{text}"' for text in texts) + "\n"


_DIAGRAM_PROMPT_TEXT = (
    "16:9, pure white background, black only. Three panels of black pictograms joined by thick arrows.\n"
    "LAYOUT: Bottom band: the summary sentences across the full width, below the panels.\n"
    + _drawn_text_line(VALID_STRUCTURE)
    + "CONTENT: Summary: "
    + " / ".join(f'"{line}"' for line in VALID_STRUCTURE["summary"])
    + "\n"
)
_STAGE_ORDER = ["build", "no-emoji", "lint", "generate", "validate"]


def _prepare_visual_set(image_dir: Path) -> Path:
    """設計役が置く入力 (構造データとプロンプト4本) だけを用意する。meta はまだ無い。"""
    image_dir.mkdir(parents=True, exist_ok=True)
    _write_structure(image_dir, VALID_STRUCTURE)
    _write_thumb_prompts(image_dir)
    (image_dir / "diagram.prompt.txt").write_text(_DIAGRAM_PROMPT_TEXT, encoding="utf-8")
    return image_dir


def _run_visual_set(image_dir: Path, *extra: str, env: dict | None = None) -> tuple:
    summary_path = image_dir.parent / "summary.json"
    args = ["--image-dir", str(image_dir), *extra, "--out", str(summary_path)]
    if env is None:
        proc = _run("run-visual-set.js", *args)
    else:
        proc = _run_with_env("run-visual-set.js", *args, env=env)
    summary = None
    if summary_path.exists():
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
    return proc, summary


def _stages_by_name(summary: dict) -> dict:
    return {stage["name"]: stage for stage in summary["stages"]}


def _fake_codex_by_size(tmp_path: Path) -> tuple:
    """読ませるプロンプトの名前と生成寸法で kind を見分け、kind ごとに別の session へ偽の PNG を置く偽 codex。

    図解と X投稿に貼る図解サムネイル (1.9.0) はどちらも 2560x1440 なので、寸法だけでは見分けられない。
    指示文の先頭の「Read the file <dir>/<kind>.prompt.txt in full.」も合わせて照らす。

    呼ばれた kind と、最初の -i (添付した見本の先頭) を calls.log に残す。
    図解のたびにアイコンリストが添付されているかを、codex に渡った argv で確かめるため。
    """
    fake_dir = tmp_path / "fake-images"
    fake_dir.mkdir()
    branches = []
    for index, kind in enumerate(KINDS, start=1):
        generation = SPEC_DATA["kinds"][kind]["generation"]
        _make_png(fake_dir / f"{kind}.png", generation["width"], generation["height"])
        size = f'{generation["width"]}x{generation["height"]}'
        branches.append(
            f'  *"/{kind}.prompt.txt in full."*"exactly {size} "*) kind={kind}; '
            f"session=deadbeef-0000-0000-0000-00000000000{index} ;;\n"
        )
    fake_codex = tmp_path / "fake-codex"
    fake_codex.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = "--version" ]; then printf "fake-codex 9.9.9\\n"; exit 0; fi\n'
        'case "$*" in\n'
        + "".join(branches)
        + '  *) echo "fake codex: unknown size" >&2; exit 98 ;;\n'
        "esac\n"
        'mkdir -p "$CODEX_HOME/generated_images/$session"\n'
        'cp -f "$XLP_FAKE_DIR/$kind.png" "$CODEX_HOME/generated_images/$session/generated.png"\n'
        # argv は exec <指示文> -i <見本>… の順。$2 が指示文で、最初の -i は $3。
        'if [ "$3" = "-i" ]; then first_ref="$4"; else first_ref=none; fi\n'
        'printf "%s\\t%s\\n" "$kind" "$first_ref" >> "$XLP_FAKE_DIR/calls.log"\n'
        'printf "session id: %s\\n" "$session"\n',
        encoding="utf-8",
    )
    fake_codex.chmod(0o755)
    return fake_codex, fake_dir


def test_run_visual_set_dry_run_covers_four_kinds_without_billing(tmp_path):
    """--only なしの既定は4枚 (1.9.0)。dry-run は全段を通し、画像は1枚も作らない。"""
    image_dir = _prepare_visual_set(tmp_path / "images")

    proc, summary = _run_visual_set(image_dir, "--dry-run")

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert summary is not None
    assert summary["version"] == 1
    assert (summary["ok"], summary["rc"], summary["stoppedAt"]) == (True, 0, None)
    assert (summary["dryRun"], summary["parallel"]) == (True, False)
    assert summary["kinds"] == SPEC_DATA["standardKinds"] == list(KINDS)
    assert Path(summary["imageDir"]).resolve() == image_dir.resolve()
    assert Path(summary["structurePath"]).resolve() == (image_dir / "visual-structure.json").resolve()
    assert summary["startedAt"] and summary["finishedAt"]
    assert [stage["name"] for stage in summary["stages"]] == _STAGE_ORDER
    assert all(stage["rc"] == 0 for stage in summary["stages"])

    stages = _stages_by_name(summary)
    assert [item["kind"] for item in stages["no-emoji"]["files"]] == list(KINDS)
    assert not stages["lint"].get("skipped")
    # 配色がサムネイルの3枚を lint へ回す (x-hook も入る。HL-01〜HL-13 で照らす)
    assert stages["lint"]["argv"][-2:] == ["--only", "x-thumb,note-thumb,x-hook"]
    generate_argv = stages["generate"]["argv"]
    assert stages["generate"]["parallel"] is False
    assert "--require-reference-images" in generate_argv
    assert "--dry-run" in generate_argv
    assert stages["validate"] == {"name": "validate", "rc": 0, "skipped": True, "reason": "dry-run"}

    assert [image["kind"] for image in summary["images"]] == list(KINDS)
    assert all(image["exists"] is False for image in summary["images"])
    assert not list(image_dir.glob("*.png"))

    printed = json.loads(proc.stdout)
    assert Path(printed["summary"]).resolve() == (tmp_path / "summary.json").resolve()
    assert [stage["name"] for stage in printed["stages"]] == _STAGE_ORDER
    assert printed["stages"][-1] == {"name": "validate", "rc": 0, "skipped": True}


@pytest.mark.parametrize("parallel", [False, True], ids=["sequential", "parallel"])
def test_run_visual_set_recovers_four_images_with_fake_codex(tmp_path, parallel):
    """偽 codex で build から validate --strict までを通し、4枚の事実を summary に残す。"""
    image_dir = _prepare_visual_set(tmp_path / "images")
    codex_home = tmp_path / "codex-home"
    codex_home.mkdir()
    fake_codex, fake_dir = _fake_codex_by_size(tmp_path)
    env = os.environ.copy()
    env.update({
        "XLP_CODEX_BIN": str(fake_codex),
        "CODEX_HOME": str(codex_home),
        "XLP_FAKE_DIR": str(fake_dir),
    })

    extra = ["--parallel"] if parallel else []
    proc, summary = _run_visual_set(image_dir, *extra, env=env)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert (summary["ok"], summary["rc"], summary["stoppedAt"]) == (True, 0, None)
    assert (summary["dryRun"], summary["parallel"]) == (False, parallel)
    assert [stage["name"] for stage in summary["stages"]] == _STAGE_ORDER

    stages = _stages_by_name(summary)
    generate = stages["generate"]
    assert generate["rc"] == 0
    assert generate["parallel"] is parallel
    if parallel:
        assert [run["kind"] for run in generate["runs"]] == list(KINDS)
        for run in generate["runs"]:
            assert run["rc"] == 0, run
            assert "--require-reference-images" in run["argv"]
            assert "--dry-run" not in run["argv"]
            assert run["argv"][run["argv"].index("--only") + 1] == run["kind"]
    else:
        assert "--require-reference-images" in generate["argv"]
        assert "--dry-run" not in generate["argv"]
    validate = stages["validate"]
    assert validate["rc"] == 0 and not validate.get("skipped")
    assert "--strict" in validate["argv"]

    for image in summary["images"]:
        kind = image["kind"]
        generation = SPEC_DATA["kinds"][kind]["generation"]
        recovered = image_dir / f"{kind}.png"
        assert image["exists"] is True, image
        assert image["signature"] == "png"
        assert (image["width"], image["height"]) == (generation["width"], generation["height"])
        assert image["sha256"] == hashlib.sha256(recovered.read_bytes()).hexdigest()
        assert recovered.read_bytes() == (fake_dir / f"{kind}.png").read_bytes()
        assert Path(image["absolutePath"]).resolve() == recovered.resolve()
        # codex が返した元の画像は {kind}.raw.png として残り、summary にも載る。
        raw = image["raw"]
        assert raw["exists"] is True and raw["signature"] == "png", raw
        assert Path(raw["absolutePath"]).resolve() == (image_dir / f"{kind}.raw.png").resolve()
        assert (raw["width"], raw["height"]) == (generation["width"], generation["height"])

    # 4 kind とも1回ずつ codex へ渡り、図解の添付の先頭はアイコンリストだった。
    calls = dict(
        line.split("\t") for line in (fake_dir / "calls.log").read_text(encoding="utf-8").splitlines()
    )
    assert sorted(calls) == sorted(KINDS)
    assert Path(calls["diagram"]).name == "icon-list.png"
    diagram_meta = json.loads((image_dir / "diagram.meta.json").read_text(encoding="utf-8"))
    assert diagram_meta["source"] == "codex-image2"
    assert diagram_meta["referenceImages"]["attached"][0] == "icon-list.png"


def test_run_visual_set_stops_at_generate_when_codex_fails(tmp_path):
    """codex が絵を返さなければ generate で止まり、validate へ進まず画像も残らない。

    autouse の偽 codex は起動されると exit 97 で落ちる。dry-run を付けない経路で
    「作れなかったのに緑」にならないことを見る。
    """
    image_dir = _prepare_visual_set(tmp_path / "images")

    proc, summary = _run_visual_set(image_dir, "--only", "diagram")

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert (summary["ok"], summary["rc"], summary["stoppedAt"]) == (False, 1, "generate")
    assert [stage["name"] for stage in summary["stages"]] == _STAGE_ORDER[:4]
    assert summary["stages"][-1]["rc"] != 0
    assert summary["images"] == [{
        "kind": "diagram",
        "absolutePath": str(image_dir / "diagram.png"),
        "exists": False,
        "sha256": None,
        "width": None,
        "height": None,
        "signature": None,
        "raw": {
            "absolutePath": str(image_dir / "diagram.raw.png"),
            "exists": False,
            "sha256": None,
            "width": None,
            "height": None,
            "signature": None,
        },
    }]


def test_run_visual_set_stops_at_lint_before_any_generation(tmp_path):
    """サムネのプロンプトが構造データの配色を落としていたら、generate へ進まない。"""
    image_dir = _prepare_visual_set(tmp_path / "images")
    prompt = image_dir / "x-thumb.prompt.txt"
    prompt.write_text(
        _replaced(prompt.read_text(encoding="utf-8"), _THUMB_PALETTE["background"], "a calm color"),
        encoding="utf-8",
    )

    proc, summary = _run_visual_set(image_dir, "--dry-run")

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert (summary["ok"], summary["rc"], summary["stoppedAt"]) == (False, 1, "lint")
    assert [stage["name"] for stage in summary["stages"]] == _STAGE_ORDER[:3]
    lint = summary["stages"][-1]
    assert lint["rc"] == 1
    assert "TL-02" in lint["stdoutTail"] + lint["stderrTail"]


def test_run_visual_set_stops_at_build_when_structure_is_invalid(tmp_path):
    """三分割の版面にゾーンが2つしかない構造データは build で止まる。"""
    image_dir = _prepare_visual_set(tmp_path / "images")
    _write_structure(image_dir, _mutate(_set_zone_count))

    proc, summary = _run_visual_set(image_dir, "--dry-run")

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert (summary["ok"], summary["stoppedAt"]) == (False, "build")
    assert [stage["name"] for stage in summary["stages"]] == ["build"]
    assert summary["stages"][0]["rc"] == 1


def test_run_visual_set_stops_at_no_emoji(tmp_path):
    """手で書いた図解の指示文に絵文字があれば no-emoji で止まる。

    既定では build が構造データから指示文を組み立てて上書きするので、手で書いた本文を
    残す --keep-diagram-prompt の回で確かめる。
    """
    image_dir = _prepare_visual_set(tmp_path / "images")
    (image_dir / "diagram.prompt.txt").write_text(
        _DIAGRAM_PROMPT_TEXT + "Add a rocket \U0001F680 next to the title.\n", encoding="utf-8"
    )

    proc, summary = _run_visual_set(image_dir, "--dry-run", "--keep-diagram-prompt")

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert summary["stoppedAt"] == "no-emoji"
    assert [stage["name"] for stage in summary["stages"]] == _STAGE_ORDER[:2]
    files = {item["kind"]: item["rc"] for item in summary["stages"][-1]["files"]}
    assert files["diagram"] != 0
    assert files["x-thumb"] == 0 and files["note-thumb"] == 0


def test_run_visual_set_only_diagram_skips_thumbnail_lint(tmp_path):
    """--only で絞る道は残す。サムネを含まなければ lint は理由つきで飛ばす。"""
    image_dir = _prepare_visual_set(tmp_path / "images")

    proc, summary = _run_visual_set(image_dir, "--only", "diagram", "--dry-run")

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert summary["kinds"] == ["diagram"]
    stages = _stages_by_name(summary)
    assert stages["lint"] == {"name": "lint", "rc": 0, "skipped": True, "reason": "no-thumbnail-kind"}
    assert stages["generate"]["argv"][stages["generate"]["argv"].index("--only") + 1] == "diagram"
    assert (image_dir / "diagram.meta.json").exists()
    assert not (image_dir / "x-thumb.meta.json").exists()


@pytest.mark.parametrize(
    "case",
    [
        "unknown-kind",
        "duplicate-kind",
        "empty-only",
        "unknown-arg",
        "missing-only-value",
        "missing-out",
        "missing-structure",
        "missing-dir",
    ],
)
def test_run_visual_set_rejects_bad_input_with_rc2_and_no_summary(tmp_path, case):
    image_dir = _prepare_visual_set(tmp_path / "images")
    summary_path = tmp_path / "summary.json"
    base = ["--image-dir", str(image_dir), "--dry-run"]
    out = ["--out", str(summary_path)]
    args = {
        "unknown-kind": [*base, "--only", "bogus", *out],
        "duplicate-kind": [*base, "--only", "diagram,diagram", *out],
        "empty-only": [*base, "--only", ",", *out],
        "unknown-arg": [*base, "--force", *out],
        "missing-only-value": [*base, *out, "--only"],
        "missing-out": base,
        "missing-structure": [*base, *out],
        "missing-dir": ["--image-dir", str(tmp_path / "nowhere"), "--dry-run", *out],
    }[case]
    if case == "missing-structure":
        (image_dir / "visual-structure.json").unlink()

    proc = _run("run-visual-set.js", *args)

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert not summary_path.exists()
    assert json.loads(proc.stderr)["ok"] is False
    # 引数の誤りでは段を1つも走らせない (meta も書かない)
    assert not list(image_dir.glob("*.meta.json"))


# --------------------------------------------------------------------------
# 2026-12-17 の実運転 (codex-cli 0.177.4) で generate が全滅した件の再発防止。
#   事故5: -i が指示文より前にあり、指示文まで画像パスとして読まれた
#   事故6: codex を harness の中から起動していた (cwd)
#   事故7: codex が規定と違う寸法の絵を返した (1671x941 など)
# --------------------------------------------------------------------------

# 12-17 に codex が実際に返した寸法。どれも縦横比のずれは 0.01 以内。
# x-hook (1.9.0) は 12-17 にはまだ無かったので、同じ 16:9 の図解が返した寸法を当てる。
_RAW_SIZES_20261217 = {
    "diagram": (1671, 941),
    "x-thumb": (1983, 793),
    "note-thumb": (1733, 908),
    "x-hook": (1671, 941),
}


def _fake_codex_recording(tmp_path: Path) -> tuple:
    """受け取った argv と cwd を記録し、$XLP_FAKE_IMAGE を session へ置く偽 codex。

    argv は NUL 区切りで書く (指示文が改行を含んでも1要素として読めるように)。
    cwd が git のフォルダかどうかも、起動された時点で記録する。
    """
    record_dir = tmp_path / "fake-record"
    record_dir.mkdir()
    fake_codex = tmp_path / "fake-codex-recording"
    fake_codex.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = "--version" ]; then printf "fake-codex 9.9.9\\n"; exit 0; fi\n'
        'printf "%s\\0" "$@" > "$XLP_FAKE_RECORD/argv.bin"\n'
        'pwd -P > "$XLP_FAKE_RECORD/cwd.txt"\n'
        'if [ -d .git ]; then echo yes > "$XLP_FAKE_RECORD/git.txt"; else echo no > "$XLP_FAKE_RECORD/git.txt"; fi\n'
        "session=deadbeef-0000-0000-0000-000000000017\n"
        'mkdir -p "$CODEX_HOME/generated_images/$session"\n'
        'cp -f "$XLP_FAKE_IMAGE" "$CODEX_HOME/generated_images/$session/generated.png"\n'
        'printf "session id: %s\\n" "$session"\n',
        encoding="utf-8",
    )
    fake_codex.chmod(0o755)
    return fake_codex, record_dir


def _recording_env(tmp_path: Path, fake_codex: Path, record_dir: Path, image: Path, base: dict | None = None) -> dict:
    codex_home = tmp_path / "codex-home"
    codex_home.mkdir(exist_ok=True)
    env = dict(base if base is not None else os.environ)
    env.update({
        "XLP_CODEX_BIN": str(fake_codex),
        "CODEX_HOME": str(codex_home),
        "XLP_FAKE_RECORD": str(record_dir),
        "XLP_FAKE_IMAGE": str(image),
    })
    return env


def _png_size(path: Path) -> tuple:
    head = path.read_bytes()[:24]
    assert head[:8] == b"\x89PNG\r\n\x1a\n", path
    return struct.unpack(">II", head[16:24])


def test_codex_argv_puts_instruction_first_and_runs_in_empty_git_workspace(tmp_path):
    """argv は exec <指示文> -i <見本>… の順で、codex は harness の外の空の git フォルダで動く。

    実際に codex へ渡った argv と cwd を偽 codex に記録させて見る (dry-run の表示ではなく)。
    フラグを足していないことは、argv が指示文と -i の組だけでできていることで確かめる。
    """
    image_dir = tmp_path / "images"
    image_dir.mkdir()
    _prepare_generation_inputs(image_dir)
    ref_dir = tmp_path / "refs"
    base = _reference_env(ref_dir, [
        {"file": "icon-list.png", "kinds": ["diagram"]},
        {"file": "second.png", "kinds": ["diagram"]},
    ])
    _make_png(ref_dir / "icon-list.png", 64, 64)
    _make_png(ref_dir / "second.png", 64, 64)
    generation = SPEC_DATA["kinds"]["diagram"]["generation"]
    generated = tmp_path / "diagram-generated.png"
    _make_png(generated, generation["width"], generation["height"])
    fake_codex, record_dir = _fake_codex_recording(tmp_path)
    env = _recording_env(tmp_path, fake_codex, record_dir, generated, base=base)

    proc = _run_with_env(
        "generate-images-codex.js", "--image-dir", str(image_dir), "--only", "diagram", env=env,
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    argv = (record_dir / "argv.bin").read_bytes().split(b"\0")
    assert argv[-1] == b""
    argv = [item.decode("utf-8") for item in argv[:-1]]
    assert argv[0] == "exec"
    instruction = argv[1]
    assert f'{generation["width"]}x{generation["height"]}' in instruction
    assert not instruction.startswith("-")
    assert argv[2:] == [
        "-i", str(ref_dir / "icon-list.png"),
        "-i", str(ref_dir / "second.png"),
    ]

    cwd = Path((record_dir / "cwd.txt").read_text(encoding="utf-8").strip())
    assert cwd.name == "codex-workspace"
    assert (record_dir / "git.txt").read_text(encoding="utf-8").strip() == "yes"
    for outside in (ROOT.resolve(), image_dir.resolve()):
        assert outside != cwd and outside not in cwd.parents, (outside, cwd)
    # 一時の作業フォルダは終わったら片づける。
    assert not cwd.exists()


@pytest.mark.skipif(shutil.which("sips") is None, reason="sips が無い (macOS 以外)")
@pytest.mark.parametrize("kind", list(KINDS))
def test_raw_image_off_size_is_resized_and_kept_in_japanese_folder(tmp_path, kind):
    """12-17 の生の寸法は、比率のずれが許容内なので規定の寸法へ直して通す (通る側の対照)。

    元の絵は {kind}.raw.png に残し、直した絵は validate --strict まで通る。
    画像フォルダは日本語のパスにする (sips は英字の一時パスで回すので影響を受けない)。
    """
    image_dir = tmp_path / "画像フォルダ（テスト）"
    image_dir.mkdir()
    _prepare_generation_inputs(image_dir)
    generation = SPEC_DATA["kinds"][kind]["generation"]
    raw_width, raw_height = _RAW_SIZES_20261217[kind]
    generated = tmp_path / "raw-from-codex.png"
    if SPEC_DATA["kinds"][kind]["palette"] == "thumbnail":
        _make_png(generated, raw_width, raw_height, background=OFF_WHITE)
    else:
        _make_png(generated, raw_width, raw_height)
    fake_codex, record_dir = _fake_codex_recording(tmp_path)
    env = _recording_env(tmp_path, fake_codex, record_dir, generated)

    proc = _run_with_env(
        "generate-images-codex.js", "--image-dir", str(image_dir), "--only", kind, env=env,
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    png = image_dir / f"{kind}.png"
    raw = image_dir / f"{kind}.raw.png"
    assert _png_size(png) == (generation["width"], generation["height"])
    assert _png_size(raw) == (raw_width, raw_height)
    assert raw.read_bytes() == generated.read_bytes()
    result = _last_json_object(proc.stdout)["results"][0]
    assert result["normalize"]["method"] == "sips -z"
    assert result["normalize"]["ratioDrift"] <= SPEC_DATA["ratioTolerance"]
    meta = json.loads((image_dir / f"{kind}.meta.json").read_text(encoding="utf-8"))
    assert meta["source"] == "codex-image2"
    normalize = meta["provenance"]["normalize"]
    assert normalize["method"] == "sips -z"
    assert normalize["raw"] == {
        "file": f"{kind}.raw.png",
        "width": raw_width,
        "height": raw_height,
        "sha256": hashlib.sha256(raw.read_bytes()).hexdigest(),
    }
    assert normalize["ratioTolerance"] == SPEC_DATA["ratioTolerance"]
    assert meta["provenance"]["sha256"]["png"] == hashlib.sha256(png.read_bytes()).hexdigest()

    validate = _run(
        "validate-visual-assets.js", "--image-dir", str(image_dir), "--only", kind, "--strict",
    )
    assert validate.returncode == 0, validate.stdout + validate.stderr


def test_raw_image_out_of_ratio_fails_and_writes_no_png(tmp_path):
    """比率のずれが許容を超えた絵は直さずに FAIL (外れる側の対照)。raw だけが残る。"""
    image_dir = tmp_path / "images"
    image_dir.mkdir()
    _prepare_generation_inputs(image_dir)
    generated = tmp_path / "square-from-codex.png"
    _make_png(generated, 1024, 1024, background=OFF_WHITE)
    fake_codex, record_dir = _fake_codex_recording(tmp_path)
    env = _recording_env(tmp_path, fake_codex, record_dir, generated)

    proc = _run_with_env(
        "generate-images-codex.js", "--image-dir", str(image_dir), "--only", "note-thumb", env=env,
    )

    assert proc.returncode == 1, proc.stdout + proc.stderr
    result = _last_json_object(proc.stdout)["results"][0]
    assert (result["ok"], result["reason"]) == (False, "ratio-out-of-tolerance")
    assert result["normalize"]["ratioDrift"] > SPEC_DATA["ratioTolerance"]
    assert result["normalize"]["raw"] == {"width": 1024, "height": 1024}
    assert _png_size(image_dir / "note-thumb.raw.png") == (1024, 1024)
    assert not (image_dir / "note-thumb.png").exists()
    # 作れなかった絵の出自を meta に書かない。
    meta = json.loads((image_dir / "note-thumb.meta.json").read_text(encoding="utf-8"))
    assert meta["source"] is None
    assert "provenance" not in meta


def test_raw_images_are_not_picked_up_twice_by_validate_review_or_embed(tmp_path):
    """{kind}.raw.png が並んでいても、validate --strict・review・embed は {kind}.png の4枚だけを扱う。"""
    work_dir = tmp_path / "images"
    image_dir = _prepare_visual_set(work_dir)
    fake_codex, fake_dir = _fake_codex_by_size(tmp_path)
    codex_home = tmp_path / "codex-home"
    codex_home.mkdir()
    env = os.environ.copy()
    env.update({
        "XLP_CODEX_BIN": str(fake_codex),
        "CODEX_HOME": str(codex_home),
        "XLP_FAKE_DIR": str(fake_dir),
    })
    proc, summary = _run_visual_set(image_dir, env=env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert sorted(p.name for p in image_dir.glob("*.raw.png")) == sorted(f"{kind}.raw.png" for kind in KINDS)

    validate = _run("validate-visual-assets.js", "--image-dir", str(image_dir), "--strict")
    assert validate.returncode == 0, validate.stdout + validate.stderr
    results = json.loads(validate.stdout)["results"]
    assert [result["kind"] for result in results] == list(KINDS)
    assert all(not Path(result["path"]).name.endswith(".raw.png") for result in results)

    for kind in KINDS:
        review = _record_review(image_dir, kind)
        assert review.returncode == 0, review.stdout + review.stderr
        receipt = json.loads((image_dir / f"{kind}.review.json").read_text(encoding="utf-8"))
        assert Path(receipt["imagePath"]).name == f"{kind}.png"
    assert sorted(p.name for p in image_dir.glob("*.review.json")) == sorted(f"{kind}.review.json" for kind in KINDS)

    post_dir = tmp_path / "vault" / "05_Project" / "X"
    attachment_dir = tmp_path / "vault" / "02_Configs" / "Extra"
    post_dir.mkdir(parents=True)
    attachment_dir.mkdir(parents=True)
    post = post_dir / "X長文投稿-prompt作成 - 2026-12-17_寸法.md"
    post.write_text(TEMPLATE.read_text(encoding="utf-8"), encoding="utf-8")
    embed = _run(
        "embed-visual-paths.js",
        "--file", str(post),
        "--image-dir", str(image_dir),
        "--attachment-dir", str(attachment_dir),
    )
    assert embed.returncode == 0, embed.stdout + embed.stderr
    payload = json.loads(embed.stdout)
    assert sorted(item["kind"] for item in payload["artifacts"]) == sorted(KINDS)
    assert sorted(p.name for p in attachment_dir.iterdir()) == sorted(f"{post.stem}-{kind}.png" for kind in KINDS)
    assert ".raw.png" not in post.read_text(encoding="utf-8")


def test_from_png_imports_a_hand_made_image_without_calling_codex(tmp_path):
    """--from-png は codex を呼ばずに同じ寸法直しと meta の記録にかける。

    autouse の偽 codex は起動されると exit 97 で落ちるので、呼んでいないことも分かる。
    """
    image_dir = tmp_path / "images"
    image_dir.mkdir()
    _prepare_generation_inputs(image_dir)
    generation = SPEC_DATA["kinds"]["note-thumb"]["generation"]
    hand_made = tmp_path / "hand-made.png"
    _make_png(hand_made, generation["width"], generation["height"], background=OFF_WHITE)

    proc = _run(
        "generate-images-codex.js", "--image-dir", str(image_dir),
        "--only", "note-thumb", "--from-png", str(hand_made),
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert (image_dir / "note-thumb.png").read_bytes() == hand_made.read_bytes()
    assert (image_dir / "note-thumb.raw.png").read_bytes() == hand_made.read_bytes()
    meta = json.loads((image_dir / "note-thumb.meta.json").read_text(encoding="utf-8"))
    assert meta["source"] == "codex-image2"
    assert meta["referenceImages"]["attached"] is None
    provenance = meta["provenance"]
    assert provenance["origin"] == "from-png"
    assert provenance["sessionId"] is None
    assert provenance["executor"] is None
    assert provenance["normalize"]["method"] == "copy"
    assert provenance["sha256"]["references"] is None


@pytest.mark.parametrize("case", ["no-only", "two-kinds", "not-png", "missing-value"])
def test_from_png_rejects_ambiguous_or_non_png_input_with_rc2(tmp_path, case):
    image_dir = tmp_path / "images"
    image_dir.mkdir()
    _prepare_generation_inputs(image_dir)
    generation = SPEC_DATA["kinds"]["note-thumb"]["generation"]
    hand_made = tmp_path / "hand-made.png"
    _make_png(hand_made, generation["width"], generation["height"], background=OFF_WHITE)
    text_as_png = tmp_path / "text.png"
    text_as_png.write_text("I generated a description instead of an image.", encoding="utf-8")
    base = ["--image-dir", str(image_dir)]
    args = {
        "no-only": [*base, "--from-png", str(hand_made)],
        "two-kinds": [*base, "--only", "x-thumb,note-thumb", "--from-png", str(hand_made)],
        "not-png": [*base, "--only", "note-thumb", "--from-png", str(text_as_png)],
        # 値を書き忘れた --from-png を「指定なし」と読むと codex の実生成へ進む。
        "missing-value": [*base, "--only", "note-thumb", "--from-png"],
    }[case]

    proc = _run("generate-images-codex.js", *args)

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "must not be executed" not in proc.stderr
    assert not list(image_dir.glob("*.png"))


def _set_latin_headline(s):
    s["headline"] = "Claude Codeで手戻りをなくす"


def _set_latin_label(s):
    s["zones"][0]["chain"][0]["label"] = "ＡＩ"


def _set_latin_conclusion(s):
    s["zones"][1]["conclusion"][0] = "PRで範囲を決める"


def _set_latin_label_air(s):
    # 許可リストの「AI」を含むが、それ以外の英字 R が残る
    s["zones"][0]["chain"][0]["label"] = "AIR"


def _set_latin_label_openai(s):
    s["zones"][0]["chain"][0]["label"] = "OpenAI"


def _set_latin_summary(s):
    s["summary"][1] = "数えられるものはbotに任せ、人は中身を見る。"


@pytest.mark.parametrize(
    "mutator, at",
    [
        pytest.param(_set_latin_headline, "headline", id="headline"),
        pytest.param(_set_latin_label, "zones[0].chain[0].label", id="fullwidth-ai-label"),
        pytest.param(_set_latin_conclusion, "zones[1].conclusion[0]", id="conclusion"),
        pytest.param(_set_latin_label_air, "zones[0].chain[0].label", id="ai-plus-latin"),
        pytest.param(_set_latin_label_openai, "zones[0].chain[0].label", id="ai-inside-word"),
        pytest.param(_set_latin_summary, "summary[1]", id="summary"),
    ],
)
def test_drawn_text_with_latin_letters_is_rejected(tmp_path, mutator, at):
    """VA-C11: 図に描く文字は日本語だけ (VS-06)。許すのは半角の「AI」だけで、全角の「ＡＩ」も止める。"""
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, _mutate(mutator))),
        "--out-dir", str(tmp_path),
    )
    assert proc.returncode == 1, proc.stdout + proc.stderr
    hits = [v for v in json.loads(proc.stdout)["violations"] if v["rule"] == "VA-C11"]
    assert [v["field"] for v in hits] == [at]
    assert not (tmp_path / "diagram.meta.json").exists()


def test_drawn_text_with_allowed_ai_passes(tmp_path):
    """VA-C11 の対照: 本人の図解が使う「AI」の2文字は、見出し・ラベル・結論のどこでも通る。"""
    assert SPEC_DATA["diagram"]["text"]["latinAllowlist"] == ["AI"]

    def fn(s):
        s["headline"] = "AIに任せる前に決めておくと手戻りがなくなる"
        s["zones"][1]["heading"] = "解決策：AIに境界を渡す"
        s["zones"][1]["chain"][0]["label"] = "AI"
        s["zones"][2]["conclusion"][0] = "数える作業はAIへ"
        s["summary"][1] = "数えられるものはAIに任せ、人は中身を見る。"
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, _mutate(fn))),
        "--out-dir", str(tmp_path),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_undrawn_identifiers_with_latin_letters_pass(tmp_path):
    """VA-C11 は描かない識別子 (zones[].id・chain[].icon) を見ない。英字のままで通る。"""
    structure = copy.deepcopy(VALID_STRUCTURE)
    structure["zones"][0]["id"] = "before-zone"
    structure["zones"][0]["chain"][0]["icon"] = "laptop with AI chat bubble"
    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, structure)),
        "--out-dir", str(tmp_path),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


_BOTTOM_BAND_LINE = "LAYOUT: Bottom band: one or two short sentences across the full width, below the panels.\n"
_SUMMARY_CONTENT_LINE = (
    "CONTENT: Summary: "
    + " / ".join(f'"{line}"' for line in VALID_STRUCTURE["summary"])
    + "\n"
)
_PROMPT_WITH_SUMMARY = (
    "LAYOUT: Three panels left to right.\n"
    + _BOTTOM_BAND_LINE
    + _drawn_text_line(VALID_STRUCTURE)
    + _SUMMARY_CONTENT_LINE
    + "TYPOGRAPHY: The bottom-band summary is small and clearly readable.\n"
)


def _build_with_diagram_prompt(tmp_path: Path, structure: dict, prompt: str | None):
    if prompt is not None:
        (tmp_path / "diagram.prompt.txt").write_text(prompt, encoding="utf-8")
    return _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, structure)),
        "--out-dir", str(tmp_path),
    )


def test_diagram_prompt_with_quoted_summary_and_bottom_band_passes(tmp_path):
    """DP-C09 (通る側): summary の各行を引用符つきで書き、下の帯の1文を残したプロンプトは通る。"""
    proc = _build_with_diagram_prompt(tmp_path, VALID_STRUCTURE, _PROMPT_WITH_SUMMARY)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    # --only なしは標準の4枚。X投稿に貼る図解サムネイルのプロンプトは build が組み立てる (1.9.0)
    assert json.loads(proc.stdout)["promptChecks"] == {"diagram": "checked", "x-hook": "composed"}


@pytest.mark.parametrize(
    "prompt",
    [
        pytest.param(_PROMPT_WITH_SUMMARY.replace(_SUMMARY_CONTENT_LINE, ""), id="summary-not-quoted"),
        pytest.param(_PROMPT_WITH_SUMMARY.replace(_BOTTOM_BAND_LINE, "").replace("bottom-band ", ""), id="no-bottom-band"),
        pytest.param(
            _PROMPT_WITH_SUMMARY.replace(VALID_STRUCTURE["summary"][1], "人は中身だけを見ればよい。"),
            id="summary-paraphrased",
        ),
    ],
)
def test_diagram_prompt_without_required_summary_is_rejected(tmp_path, prompt):
    """DP-C09 (落ちる側): summary は必須なので、結論の文を引用しない・下の帯を書かないプロンプトは止める。"""
    proc = _build_with_diagram_prompt(tmp_path, VALID_STRUCTURE, prompt)

    assert proc.returncode == 1, proc.stdout + proc.stderr
    rules = [v["rule"] for v in json.loads(proc.stdout)["violations"]]
    assert rules == ["DP-C09"]
    assert not (tmp_path / "diagram.meta.json").exists()


def test_diagram_prompt_check_is_reported_as_skipped_without_prompt(tmp_path):
    """プロンプトがまだ無いときは照らしていないことを出力に残す (照らして通ったのと区別する)。"""
    proc = _build_with_diagram_prompt(tmp_path, VALID_STRUCTURE, None)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["promptChecks"] == {"diagram": "skipped-no-prompt", "x-hook": "composed"}


def test_circled_numbers_outside_quotes_are_rejected(tmp_path):
    """DP-C10: steps の丸数字を引用符の外に置くと、引用した文字列以外の字として描かれるので止める。"""
    prompt = 'LAYOUT: Steps ① to ③ from left to right. Heading "以前の課題：決めずに作る".\n' + _PROMPT_WITH_SUMMARY
    proc = _build_with_diagram_prompt(tmp_path, VALID_STRUCTURE, prompt)

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert [v["rule"] for v in json.loads(proc.stdout)["violations"]] == ["DP-C10"]


def test_numbers_described_in_words_pass_the_circled_number_check(tmp_path):
    """DP-C10 の対照: 番号を言葉で指示し、丸数字を引用符の中にしか置かなければ通る。"""
    prompt = (
        "LAYOUT: Steps from left to right. Each step number is drawn as a bold black numeral "
        'inside a thin black circle. Heading "①以前の課題：決めずに作る".\n'
        + _PROMPT_WITH_SUMMARY
    )
    proc = _build_with_diagram_prompt(tmp_path, VALID_STRUCTURE, prompt)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["promptChecks"] == {"diagram": "checked", "x-hook": "composed"}


# --------------------------------------------------------------------------
# 図解の指示文の組み立て（build の --write-diagram-prompt）
# 粒度の正本は本人が「この粒度で毎回」と認めた 12-17・12-18 の作り直し（2026-12-16）。
# 構造データの見本は skill 直下の examples/、量の基準は visual-spec.json の diagram.text。
# --------------------------------------------------------------------------

DIAGRAM_SPEC = SPEC_DATA["diagram"]
DIAGRAM_PROMPT_SPEC = DIAGRAM_SPEC["prompt"]
ARRANGEMENTS = DIAGRAM_SPEC["arrangements"]
EXAMPLES_DIR = (
    ROOT / "plugins" / "x-longpost-creator" / "skills" / "run-x-visual-generate" / "examples"
)
EXAMPLE_FILES = ("visual-structure-2026-12-17.json", "visual-structure-2026-12-18.json")

# 本人が「シンプルすぎる」と差し戻した 12-17・12-18 の最初の構造データ（不合格の記録）。
# 組の数が図全体で 7 と 9 しかなく、見出しも「ラベル：中身」の形になっていない。
_THIN_THUMBNAILS = {
    "palette": {"background": "#14213D", "text": "#F6EBD9", "accent": "#F2C230"},
    "x": {"main": "考える力、減っていませんか", "sub": "発信源は自分から", "emphasis": "考える力", "icons": ["大きな電球", "小さなスタジオマイク"]},
    "note": {"main": "考える力、減っていませんか", "sub": "発信源は自分から", "emphasis": "考える力", "icons": ["大きな電球", "小さなスタジオマイク"]},
}
THIN_STRUCTURES = {
    "2026-12-17": {
        "title": "AIに任せているうちに、考えることが明らかに減った。考える力を伸ばすためにしている工夫",
        "headline": "発信源は自分から",
        "primaryType": "T3",
        "nestedType": "T2",
        "layout": "contrast",
        "zones": [
            {"id": "before", "heading": "任せきり", "chain": [
                {"icon": "話し手の黒塗り人物シルエットが吹き出しで伝える", "label": "伝える"},
                {"icon": "文字のないノートパソコンが書類を整えて出す", "label": "整える"},
                {"icon": "書類を見る目", "label": "見る"},
            ], "conclusion": ["考えることが減った"]},
            {"id": "turn", "heading": "成長したい", "chain": [
                {"icon": "話し手の黒塗り人物シルエットが上向きの階段をのぼる", "label": ""},
            ], "conclusion": ["使う所を変える"]},
            {"id": "after", "heading": "自分の言葉が先", "chain": [
                {"icon": "話し手の黒塗り人物シルエットの頭上に電球", "label": "考える"},
                {"icon": "吹き出しから文字のないノートパソコンへ向かう矢印", "label": "頼む"},
                {"icon": "話し手と相手の黒塗り人物シルエットが向かい合って話す", "label": "相談に乗る"},
            ]},
        ],
        "thumbnails": _THIN_THUMBNAILS,
    },
    "2026-12-18": {
        "title": "仕事やイベントがあって、やりたい活動ができていなかった。「学生向けにどうですか」の声かけ",
        "headline": "向こうから声がかかった",
        "primaryType": "T4",
        "nestedType": None,
        "layout": "steps",
        "zones": [
            {"id": "z1", "heading": "前からやりたかった", "chain": [
                {"icon": "話し手の人物シルエット（ノートPCの横に立つ）", "label": ""},
                {"icon": "背の高さが違う学生3人のシルエット（手前の矢印に✕）", "label": "小中高生"},
            ], "conclusion": ["仕事やイベントでできず"]},
            {"id": "z2", "heading": "毎月の勉強会", "chain": [
                {"icon": "ホワイトボードの前で話す話し手と、座って聞く数人のシルエット", "label": "会議室"},
                {"icon": "入口から見ている経営者のシルエット", "label": ""},
            ], "conclusion": ["見てくださっていた方がいた"]},
            {"id": "z3", "heading": "学生向けにどうですか", "chain": [
                {"icon": "校舎とボールに✕（部活動がなくなる）", "label": "部活動"},
                {"icon": "向かい合う2人のシルエット（左: 空の吹き出しで話しかける経営者 / 右: 手に何も持たずに聞く話し手）", "label": ""},
            ], "conclusion": ["学生に何ができるか"]},
            {"id": "z4", "heading": "週1回・2時間", "chain": [
                {"icon": "開いた本", "label": "勉強"},
                {"icon": "ゲームのコントローラー", "label": "ゲーム"},
                {"icon": "絵筆と絵", "label": "絵"},
            ]},
        ],
        "thumbnails": {
            "palette": {"background": "#F6F0E6", "text": "#1C1C1C", "accent": "#D9480F"},
            "x": {"main": "向こうから声がかかった", "sub": "前からやりたかったことに", "emphasis": "向こうから", "icons": ["中に何も書いていない大きな吹き出し（呼びかけが届く）", "小さな学校の机"]},
            "note": {"main": "向こうから声がかかった", "sub": "前からやりたかったことに", "emphasis": "向こうから", "icons": ["中に何も書いていない大きな吹き出し（呼びかけが届く）", "小さな学校の机"]},
        },
    },
}


def _example(name: str) -> dict:
    return json.loads((EXAMPLES_DIR / name).read_text(encoding="utf-8"))


def _compose(tmp_path: Path, structure: dict, *only: str):
    """構造データから diagram.prompt.txt を組み立てる回の build。"""
    return _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, structure)),
        "--out-dir", str(tmp_path),
        "--only", ",".join(only or ("diagram",)),
        "--write-diagram-prompt",
    )


def _check_existing_prompt(tmp_path: Path):
    """tmp_path の diagram.prompt.txt を、手で書いた本文と同じ物差し（compose なし）で照らす。"""
    return _run(
        "build-visual-prompts.js",
        "--structure", str(tmp_path / "visual-structure.json"),
        "--out-dir", str(tmp_path),
        "--only", "diagram",
    )


def _rules(proc) -> list:
    return [v["rule"] for v in json.loads(proc.stdout)["violations"]]


def _fill(template: str, values: dict) -> str:
    """visual-spec.json の雛形の {key} を埋める（build の fill と同じ1回置換）。"""
    return re.sub(r"\{(\w+)\}", lambda m: str(values[m.group(1)]), template)


def _q(text: str) -> str:
    return f'"{text}"'


def _zone_names(structure: dict) -> list:
    layout = structure.get("layout") or "three-panel"
    return DIAGRAM_PROMPT_SPEC["layouts"][layout]["zoneNames"][str(len(structure["zones"]))]


def _expected_sentences(structure: dict) -> dict:
    """吹き出し・囲み・並べ方・描かない物の文を、spec の雛形と構造データから作る。"""
    content = DIAGRAM_PROMPT_SPEC["content"]
    out = {"bubble": [], "callout": [], "arrangement": [], "doNotDraw": []}
    for zone, zone_name in zip(structure["zones"], _zone_names(structure)):
        arrangement = ARRANGEMENTS[zone.get("arrangement") or DIAGRAM_SPEC["defaultArrangement"]]
        arrow = ""
        if "arrows" in arrangement:
            arrow = arrangement["arrows"][zone.get("arrow") or arrangement["defaultArrow"]]
        out["arrangement"].append(
            _fill(arrangement["layout"][str(len(zone["chain"]))], {"zone": zone_name, "arrow": arrow})
        )
        for link in zone["chain"]:
            if link.get("bubble"):
                shape = link.get("bubbleShape") or DIAGRAM_SPEC["defaultBubbleShape"]
                out["bubble"].append(_fill(content["bubble"][shape], {"text": _q(link["bubble"])}).strip())
            if link.get("callout"):
                out["callout"].append(_fill(content["callout"], {"text": _q(link["callout"])}).strip())
    for item in structure.get("doNotDraw") or []:
        out["doNotDraw"].append(_fill(DIAGRAM_PROMPT_SPEC["doNotDraw"], {"item": item}))
    return out


@pytest.mark.parametrize("name", EXAMPLE_FILES)
def test_density_example_composes_a_prompt_that_passes_its_own_checks(tmp_path, name):
    """量の見本は build だけで指示文まで組み立てられ、手で書いた本文と同じ物差しでも通る。

    12-17・12-18 の作り直しは指示文を手で組んでいた（build がその形を出せなかった）。
    吹き出し・囲み・並べ方・描かない物の文が、spec の雛形どおりに本文へ入ることを見る。
    """
    structure = _example(name)

    proc = _compose(tmp_path, structure)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout)
    assert out["promptChecks"] == {"diagram": "composed"}
    assert out["composedPrompt"] == str(tmp_path / "diagram.prompt.txt")
    assert out["density"]["textBlocks"] >= DIAGRAM_TEXT["textBlocksMin"], out["density"]
    text = (tmp_path / "diagram.prompt.txt").read_text(encoding="utf-8")

    again = _check_existing_prompt(tmp_path)
    assert again.returncode == 0, again.stdout + again.stderr
    assert json.loads(again.stdout)["promptChecks"] == {"diagram": "checked"}

    blocks = text.rstrip("\n").split("\n\n")
    assert [block.split(":", 1)[0] for block in blocks] == ["STYLE", "LAYOUT", "CONTENT", "TYPOGRAPHY", "NEGATIVE"]

    # STYLE の「約 N 組・約 M 個」は build が測った量から出す（固定の数を書かない）
    density = out["density"]
    layout_prompt = DIAGRAM_PROMPT_SPEC["layouts"][structure["layout"]]
    assert blocks[0] == "\n".join(
        _fill(line, {
            "pairs": density["pairs"],
            "textBlocks": density["textBlocks"],
            "zoneCount": DIAGRAM_PROMPT_SPEC["numberWords"][str(len(structure["zones"]))],
            "zoneNounPlural": layout_prompt["zoneNounPlural"],
        })
        for line in DIAGRAM_PROMPT_SPEC["style"]
    )

    expected = _expected_sentences(structure)
    assert expected["bubble"] and expected["arrangement"] and expected["doNotDraw"], expected
    for key in ("arrangement", "bubble", "callout"):
        for sentence in expected[key]:
            assert sentence in text, (key, sentence)
    negative_lines = blocks[4].split("\n")
    for sentence in expected["doNotDraw"]:
        assert sentence in negative_lines, sentence

    # 引用の外は英語の描画の指示だけ。字として描かれる非 ASCII は引用の中にしか置かない
    outside = re.sub(r'"[^"]*"', "", text)
    stray = sorted({ch for ch in outside if ord(ch) > 127} - set(DIAGRAM_SPEC["instruction"]["allowedNonAscii"]))
    assert stray == [], stray


def test_density_examples_together_use_every_new_field():
    """2本の見本で、吹き出し2種・囲み・円環の中央の一言・小さな絵記号の列・✕の矢印・描かない物を1回は使う。

    見本に無い欄は analyze が写す手本を持たない。
    """
    used = set()
    for name in EXAMPLE_FILES:
        structure = _example(name)
        if structure.get("doNotDraw"):
            used.add("doNotDraw")
        for zone in structure["zones"]:
            used.add(f"arrangement:{zone.get('arrangement') or DIAGRAM_SPEC['defaultArrangement']}")
            for key in ("cycleCenter", "iconRow"):
                if zone.get(key):
                    used.add(key)
            if zone.get("arrow"):
                used.add(f"arrow:{zone['arrow']}")
            for link in zone["chain"]:
                if link.get("bubble"):
                    used.add(f"bubble:{link.get('bubbleShape') or DIAGRAM_SPEC['defaultBubbleShape']}")
                if link.get("callout"):
                    used.add("callout")
                if link.get("number"):
                    used.add("number")
    wanted = {
        "doNotDraw", "cycleCenter", "iconRow", "callout", "number", "arrow:crossed",
        *(f"bubble:{shape}" for shape in DIAGRAM_SPEC["bubbleShapes"]),
        *(f"arrangement:{name}" for name in ARRANGEMENTS if name != DIAGRAM_SPEC["defaultArrangement"]),
    }
    assert wanted <= used, sorted(wanted - used)


@pytest.mark.parametrize("day", sorted(THIN_STRUCTURES))
def test_thin_structure_sent_back_by_the_user_is_rejected_before_composing(tmp_path, day):
    """「シンプルすぎる」と差し戻された最初の構造データは VA-C12 と VA-C16 で止まり、指示文を書かない。

    VA-C16（文字の塊の下限）は VA-C12（組の数）と独立に、これだけでも止める。
    """
    proc = _compose(tmp_path, THIN_STRUCTURES[day])

    assert proc.returncode == 1, proc.stdout + proc.stderr
    out = json.loads(proc.stdout)
    assert "VA-C12" in _rules(proc), out["violations"]
    assert "VA-C16" in _rules(proc), out["violations"]
    assert out["promptChecks"] == {"diagram": "skipped-structure-invalid"}
    assert out["density"]["chainTotal"] < DIAGRAM_TEXT["totalChainMin"]
    assert out["density"]["textBlocks"] < DIAGRAM_TEXT["textBlocksMin"]
    assert not (tmp_path / "diagram.prompt.txt").exists()
    assert not (tmp_path / "diagram.meta.json").exists()


# ロゴは、icon の英語の指示が名指ししたサービスのものだけを黒一色の印で描いてよい
# （icon-vocabulary.md §7・diagram-style-canon.md §4）。NEGATIVE の行は改行でつながるので、
# 文は空白でつないだ形で照らす。
_LOGO_RULE = (
    "Draw a logo or brand mark only where a pictogram instruction above names that service's logo, "
    "as one plain solid black mark with no wordmark and no service name written beside it; "
    "no other logos or brand marks."
)
_KEPT_PROHIBITIONS = (
    "Do NOT render any Latin letters, romaji or English words as text, except the two letters AI "
    "where a quoted string contains them",
    "Do NOT write any text on whiteboards",
    "no emoji",
    "no color other than black and white",
)


def test_negative_allows_only_the_logo_named_by_an_icon_instruction():
    """「No logos, no brand marks.」の無条件の禁止を、名指ししたロゴだけを許す文に替えた。ほかの禁止は残る。"""
    negative = " ".join(DIAGRAM_PROMPT_SPEC["negative"])

    assert "No logos, no brand marks." not in negative
    assert _LOGO_RULE in negative
    for sentence in _KEPT_PROHIBITIONS:
        assert sentence in negative, sentence


@pytest.mark.parametrize("name", EXAMPLE_FILES)
def test_composed_negative_carries_the_conditional_logo_rule(tmp_path, name):
    """組み立てた指示文の NEGATIVE ブロックにも、条件つきのロゴの文と英字の禁止がそのまま入る。"""
    proc = _compose(tmp_path, _example(name))

    assert proc.returncode == 0, proc.stdout + proc.stderr
    blocks = (tmp_path / "diagram.prompt.txt").read_text(encoding="utf-8").rstrip("\n").split("\n\n")
    negative = blocks[4].replace("\n", " ")
    assert negative.startswith("NEGATIVE:"), negative[:40]
    assert "No logos, no brand marks." not in negative
    assert _LOGO_RULE in negative
    for sentence in _KEPT_PROHIBITIONS:
        assert sentence in negative, sentence


def _set_bubble(n, shape=None):
    def fn(s):
        s["zones"][0]["chain"][0]["bubble"] = _jp(n)
        if shape is not None:
            s["zones"][0]["chain"][0]["bubbleShape"] = shape
    return fn


def _set_callout(n):
    def fn(s):
        s["zones"][2]["chain"][0]["callout"] = _jp(n)
    return fn


def _set_zone_field(key, value):
    def fn(s):
        s["zones"][0][key] = value
    return fn


def _set_cycle_zone(chain_len, center_len=None):
    def fn(s):
        zone = s["zones"][2]
        zone["arrangement"] = "cycle"
        zone["chain"] = [copy.deepcopy(zone["chain"][i % 3]) for i in range(chain_len)]
        if center_len is not None:
            zone["cycleCenter"] = _jp(center_len)
    return fn


def _set_numbers(*numbers):
    def fn(s):
        for link, number in zip(s["zones"][0]["chain"], numbers):
            link["number"] = number
    return fn


def _set_icon_row(n):
    def fn(s):
        s["zones"][0]["iconRow"] = [{"icon": "small gear", "label": "歯車"} for _ in range(n)]
    return fn


def _set_do_not_draw(items):
    def fn(s):
        s["doNotDraw"] = items
    return fn


def _set_japanese_icon(s):
    s["zones"][0]["chain"][0]["icon"] = "歯車の絵"


_BUBBLE_MAX = DIAGRAM_TEXT["bubbleMax"]
_CALLOUT_MAX = DIAGRAM_TEXT["calloutMax"]


@pytest.mark.parametrize(
    "mutator",
    [
        pytest.param(_set_bubble(_BUBBLE_MAX), id="bubble-at-max"),
        pytest.param(_set_bubble(DIAGRAM_TEXT["bubbleMin"], "thought"), id="thought-bubble-at-min"),
        pytest.param(_set_callout(_CALLOUT_MAX), id="callout-at-max"),
        pytest.param(_set_cycle_zone(3, DIAGRAM_TEXT["cycleCenterMax"]), id="cycle-center-at-max"),
        pytest.param(_set_cycle_zone(4), id="cycle-without-center"),
        pytest.param(_set_icon_row(DIAGRAM_TEXT["iconRowMax"]), id="icon-row-at-max"),
        pytest.param(_set_do_not_draw(["any clock"] * DIAGRAM_SPEC["instruction"]["doNotDrawMax"]), id="do-not-draw-at-max"),
    ],
)
def test_new_diagram_fields_at_their_limits_compose(tmp_path, mutator):
    """上限・下限ちょうどの吹き出し・囲み・円環・絵記号の列・描かない物は組み立てまで通る。"""
    proc = _compose(tmp_path, _mutate(mutator))

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["promptChecks"] == {"diagram": "composed"}


@pytest.mark.parametrize(
    "mutator,expected_rule",
    [
        pytest.param(_set_bubble(_BUBBLE_MAX + 1), "VA-C04", id="bubble-over-max"),
        pytest.param(_set_bubble(DIAGRAM_TEXT["bubbleMin"] - 1), "VA-C04", id="bubble-under-min"),
        pytest.param(_set_callout(_CALLOUT_MAX + 1), "VA-C04", id="callout-over-max"),
        pytest.param(_set_callout(DIAGRAM_TEXT["calloutMin"] - 1), "VA-C04", id="callout-under-min"),
        pytest.param(_set_cycle_zone(3, DIAGRAM_TEXT["cycleCenterMax"] + 1), "VA-C04", id="cycle-center-over-max"),
        pytest.param(_set_zone_field("arrangement", "spiral"), "VA-C14", id="unknown-arrangement"),
        pytest.param(_set_zone_field("arrangement", "grid-2x2-z"), "VA-C14", id="grid-with-five-pairs"),
        pytest.param(_set_zone_field("cycleCenter", "円の中の一言"), "VA-C14", id="cycle-center-on-row"),
        pytest.param(_set_zone_field("arrow", "crossed"), "VA-C14", id="arrow-on-row"),
        pytest.param(_set_bubble(4, "shout"), "VA-C14", id="unknown-bubble-shape"),
        pytest.param(_set_numbers("①"), "VA-C14", id="number-on-one-pair-only"),
        pytest.param(_set_numbers("②", "①", "③", "④", "⑤"), "VA-C14", id="numbers-out-of-order"),
        pytest.param(_set_icon_row(DIAGRAM_TEXT["iconRowMax"] + 1), "VA-C14", id="icon-row-over-max"),
        pytest.param(_set_icon_row(DIAGRAM_TEXT["iconRowMin"] - 1), "VA-C14", id="icon-row-under-min"),
        pytest.param(_set_do_not_draw(["any clock"] * (DIAGRAM_SPEC["instruction"]["doNotDrawMax"] + 1)), "VA-C15", id="do-not-draw-over-max"),
        pytest.param(_set_do_not_draw(["時計"]), "VA-C15", id="do-not-draw-in-japanese"),
        pytest.param(_set_japanese_icon, "VA-C15", id="japanese-icon-when-composing"),
    ],
)
def test_new_diagram_fields_outside_their_limits_are_rejected(tmp_path, mutator, expected_rule):
    """上限・下限の外、未知の並べ方・形、置けない欄は1件だけ挙がり、指示文を書かない。"""
    proc = _compose(tmp_path, _mutate(mutator))

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert _rules(proc) == [expected_rule], json.loads(proc.stdout)["violations"]
    assert not (tmp_path / "diagram.prompt.txt").exists()


def test_bubble_shape_without_bubble_is_rejected(tmp_path):
    structure = _mutate(lambda s: s["zones"][0]["chain"][0].update(bubbleShape="thought"))

    proc = _compose(tmp_path, structure)

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert _rules(proc) == ["VA-C14"]


def test_japanese_icon_is_checked_only_when_composing(tmp_path):
    """VA-C15 の icon の検査は組み立てる回だけ。手で書く回は icon が指示文へ入らないので見ない。"""
    structure = _mutate(_set_japanese_icon)

    proc = _run(
        "build-visual-prompts.js",
        "--structure", str(_write_structure(tmp_path, structure)),
        "--out-dir", str(tmp_path),
        "--only", "diagram",
    )

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["promptChecks"] == {"diagram": "skipped-no-prompt"}


def test_dp_c12_rejects_a_prompt_missing_one_drawn_label(tmp_path):
    """DP-C12 の対照: 組み立てた本文は通り、ラベルの引用を1つ消すとそれだけが挙がる。"""
    structure = _example("visual-structure-2026-12-18.json")
    assert _compose(tmp_path, structure).returncode == 0
    prompt_path = tmp_path / "diagram.prompt.txt"
    text = prompt_path.read_text(encoding="utf-8")
    label = structure["zones"][2]["chain"][1]["label"]
    assert text.count(_q(label)) == 1, label
    prompt_path.write_text(text.replace(_q(label), ""), encoding="utf-8")

    proc = _check_existing_prompt(tmp_path)

    assert proc.returncode == 1, proc.stdout + proc.stderr
    violations = json.loads(proc.stdout)["violations"]
    assert [v["rule"] for v in violations] == ["DP-C12"]
    assert "zones[2].chain[1]" in violations[0]["detail"], violations


def test_write_diagram_prompt_without_diagram_kind_exits_2(tmp_path):
    proc = _compose(tmp_path, VALID_STRUCTURE, "note-thumb")

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert not (tmp_path / "diagram.prompt.txt").exists()


def test_run_visual_set_composes_the_diagram_prompt_by_default(tmp_path):
    """既定では build が構造データから diagram.prompt.txt を組み立てて上書きする。"""
    image_dir = _prepare_visual_set(tmp_path / "images")

    proc, summary = _run_visual_set(image_dir, "--dry-run")

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert summary["keepDiagramPrompt"] is False
    build = _stages_by_name(summary)["build"]
    assert "--write-diagram-prompt" in build["argv"], build["argv"]
    text = (image_dir / "diagram.prompt.txt").read_text(encoding="utf-8")
    assert text != _DIAGRAM_PROMPT_TEXT
    assert text.startswith(DIAGRAM_PROMPT_SPEC["style"][0])


def test_run_visual_set_keeps_a_hand_written_prompt_when_asked(tmp_path):
    """--keep-diagram-prompt の回は手で書いた本文のバイトを変えず、DP-C01〜C12 で照らすだけにする。"""
    image_dir = _prepare_visual_set(tmp_path / "images")
    before = (image_dir / "diagram.prompt.txt").read_bytes()

    proc, summary = _run_visual_set(image_dir, "--dry-run", "--keep-diagram-prompt")

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert summary["keepDiagramPrompt"] is True
    build = _stages_by_name(summary)["build"]
    assert "--write-diagram-prompt" not in build["argv"], build["argv"]
    assert (image_dir / "diagram.prompt.txt").read_bytes() == before


def test_arrangements_in_visual_spec_are_complete():
    """並べ方ごとに、位置の数・雛形・置ける欄が組の数の幅と食い違わない。"""
    chain_range = range(DIAGRAM_TEXT["chainMin"], DIAGRAM_TEXT["chainMax"] + 1)
    assert DIAGRAM_SPEC["defaultArrangement"] in ARRANGEMENTS
    for name, arrangement in ARRANGEMENTS.items():
        assert arrangement["label"], name
        assert set(arrangement["layout"]) == set(arrangement["positions"]), name
        for count, positions in arrangement["positions"].items():
            assert int(count) in chain_range, (name, count)
            assert len(positions) == int(count), (name, count)
            assert len(set(positions)) == len(positions), (name, count)
            assert "{zone}" in arrangement["layout"][count], (name, count)
        allows = set(arrangement.get("allows", []))
        assert allows <= {"cycleCenter", "arrow"}, (name, allows)
        if "arrow" in allows:
            assert arrangement["defaultArrow"] in arrangement["arrows"], name
            assert all("{arrow}" in t for t in arrangement["layout"].values()), name
        if "cycleCenter" in allows:
            assert arrangement["center"] and arrangement["noCenter"], name
    assert len(DIAGRAM_SPEC["numbers"]) >= DIAGRAM_TEXT["chainMax"]


def test_prompt_templates_in_visual_spec_cover_every_count_the_validator_allows():
    """版面・結論の行数・summary の行数・数の英語が、build の通す幅を全部持つ。"""
    prompt = DIAGRAM_PROMPT_SPEC
    for name, layout in DIAGRAM_SPEC["layouts"].items():
        counts = {str(n) for n in range(layout["zones"]["min"], layout["zones"]["max"] + 1)}
        assert set(prompt["layouts"][name]["zoneNames"]) == counts, name
        assert set(prompt["layouts"][name]["middle"]) == counts, name
        for count, names in prompt["layouts"][name]["zoneNames"].items():
            assert len(names) == int(count), (name, count)
    conclusion_lines = {str(n) for n in range(1, DIAGRAM_TEXT["conclusionMaxLines"] + 1)}
    assert set(prompt["attachments"]["conclusion"]) == conclusion_lines
    summary_lines = {str(n) for n in range(DIAGRAM_TEXT["summaryMinLines"], DIAGRAM_TEXT["summaryMaxLines"] + 1)}
    assert set(prompt["layoutCommon"]["summaryLines"]) == summary_lines
    biggest = max(
        max(layout["zones"]["max"] for layout in DIAGRAM_SPEC["layouts"].values()),
        DIAGRAM_TEXT["iconRowMax"],
    )
    assert {str(n) for n in range(1, biggest + 1)} <= set(prompt["numberWords"])
    assert set(DIAGRAM_SPEC["bubbleShapes"]) == set(prompt["content"]["bubble"])
    assert DIAGRAM_SPEC["defaultBubbleShape"] in DIAGRAM_SPEC["bubbleShapes"]


def test_design_doc_style_block_is_the_spec_style_verbatim():
    """設計文書のブロック1の枠は、spec の diagram.prompt.style を改行でつないだ写しである。

    正本は spec の1か所。文書の枠は読む人のための写しなので、片方だけ直すと
    設計役が古い STYLE で手書きする回が出る。1字ずつ照らす。
    """
    doc = (
        ROOT / "plugins" / "x-longpost-creator" / "prompts" / "x-longpost-design-diagram-prompt.md"
    ).read_text(encoding="utf-8")
    section = doc.split("### ブロック1: STYLE", 1)[1].split("### ブロック2", 1)[0]
    fenced = section.split("```\n")
    assert len(fenced) >= 3, "ブロック1に ``` の枠が無い"
    assert fenced[1].rstrip("\n") == "\n".join(DIAGRAM_PROMPT_SPEC["style"])


DENSITY_SAMPLES = ("diagram-density-sample-1217.png", "diagram-density-sample-1218.png")
# 量の見本を置く前（d6bcbeb07）に codex へ添付していた図解の見本。並びも含めて変えない。
DIAGRAM_ATTACHMENTS = ["icon-list.png", "diagram-sample-cycle.png", "diagram-sample-contrast.png"]


def test_density_samples_are_shipped_but_not_attached(tmp_path):
    """本人が認めた量の見本2枚は同梱するが、codex へ添付する見本の組み合わせは変えない。

    kinds を空にした宣言は、どの kind の添付にも入らない。新しい kind 名を書くと
    reference-manifest-invalid で生成が止まるので、空にするのが唯一の置き方である。
    """
    ref_root = ROOT / "plugins" / "x-longpost-creator" / "assets" / "reference-images"
    manifest = json.loads((ref_root / "manifest.json").read_text(encoding="utf-8"))
    by_file = {entry["file"]: entry for entry in manifest["images"]}
    for name in DENSITY_SAMPLES:
        assert name in by_file, name
        assert by_file[name]["kinds"] == [], name
        assert "量の見本" in by_file[name]["role"], name
        assert (ref_root / name).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", name

    _prepare_generation_inputs(tmp_path)
    env = dict(os.environ)
    env.pop("XLP_REFERENCE_IMAGE_DIR", None)
    proc = _run_with_env(
        "generate-images-codex.js",
        "--image-dir", str(tmp_path), "--only", "diagram", "--dry-run",
        env=env,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    argv = json.loads(proc.stdout.splitlines()[1])["argv"]
    attached = [Path(argv[i + 1]).name for i, arg in enumerate(argv) if arg == "-i"]
    assert attached == DIAGRAM_ATTACHMENTS, attached


ANALYZE_DOC = ROOT / "plugins" / "x-longpost-creator" / "prompts" / "x-longpost-analyze-visual-structure.md"


def test_analyze_doc_limits_are_the_spec_values():
    """構造化の文書が写した字数・件数は、添えた spec の鍵の値と一致する。

    文書は「数字（鍵名）」の形で写す。鍵名を手がかりに spec を引き、数字を照らす。
    鍵名を外して数字だけ書き換えると、ここで見つからずに落ちる。
    """
    doc = ANALYZE_DOC.read_text(encoding="utf-8")
    ranges = re.findall(r"(\d+)〜(\d+)字（`(\w+)Min`・`(\w+)Max`", doc)
    seen = set()
    for low, high, key_min, key_max in ranges:
        assert key_min == key_max, (key_min, key_max)
        assert (int(low), int(high)) == (
            DIAGRAM_TEXT[f"{key_min}Min"], DIAGRAM_TEXT[f"{key_max}Max"]
        ), key_min
        seen.add(key_min)
    assert {"headline", "heading", "label", "bubble", "callout", "cycleCenter"} <= seen, seen

    icon_row = re.search(r"`iconRow` は(\d+)〜(\d+)個（`iconRowMin`・`iconRowMax`）", doc)
    assert icon_row, "iconRow の件数の写しが無い"
    assert (int(icon_row[1]), int(icon_row[2])) == (DIAGRAM_TEXT["iconRowMin"], DIAGRAM_TEXT["iconRowMax"])

    # 文字の塊の下限（VA-C16 が止める）と目安の上限（止めない）
    for pattern, key in (
        (r"(\d+)個以上（`textBlocksMin`）", "textBlocksMin"),
        (r"(\d+)個（`textBlocksGuideMax`）", "textBlocksGuideMax"),
    ):
        found = re.search(pattern, doc)
        assert found, key
        assert int(found[1]) == DIAGRAM_TEXT[key], key

    instruction = DIAGRAM_SPEC["instruction"]
    for pattern, key in (
        (r"(\d+)字以内（`iconMax`）", "iconMax"),
        (r"0〜(\d+)要素（`doNotDrawMax`）", "doNotDrawMax"),
        (r"各(\d+)字以内（`doNotDrawItemMax`）", "doNotDrawItemMax"),
    ):
        found = re.search(pattern, doc)
        assert found, key
        assert int(found[1]) == instruction[key], key


CANON_DOC = (
    ROOT / "plugins" / "x-longpost-creator" / "skills" / "run-x-visual-generate"
    / "references" / "diagram-style-canon.md"
)


@pytest.mark.parametrize(
    ("doc_path", "table_head", "lists_arrows"),
    [
        (ANALYZE_DOC, "| `arrangement` | 並べ方 |", False),
        (CANON_DOC, "| arrangement | 並べ方 |", True),
    ],
    ids=["analyze", "canon"],
)
def test_doc_arrangement_table_is_the_spec_arrangements(doc_path, table_head, lists_arrows):
    """文書の並べ方の表は、spec の arrangements と名前・組の数・付けられる欄が一致する。

    列は文書ごとに違う（analyze は位置の列を持つ）が、3列目が組の数・最後の列が
    付けられる欄なのは共通である。矢印の種類を表の中に書くのは canon だけで、
    analyze は VA-C14 の行に書く。
    """
    doc = doc_path.read_text(encoding="utf-8")
    assert table_head in doc, table_head
    table = doc.split(table_head, 1)[1].split("\n\n", 1)[0]
    rows = {}
    for line in table.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        found = re.match(r"`([\w-]+)`(?:（既定）)?$", cells[0])
        if found:
            rows[found[1]] = (cells[2].split("・"), cells[-1])
    assert set(rows) == set(ARRANGEMENTS), set(rows) ^ set(ARRANGEMENTS)
    gated = {"cycleCenter", "arrow"}
    for name, (counts, allows) in rows.items():
        assert counts == sorted(ARRANGEMENTS[name]["positions"], key=int), (name, counts)
        expected = set(ARRANGEMENTS[name].get("allows", []))
        assert set(re.findall(r"`(\w+)`", allows)) & gated == expected, (name, allows)
        if not expected:
            assert allows in ("なし", "—"), (name, allows)
        if lists_arrows and "arrow" in expected:
            for arrow in ARRANGEMENTS[name]["arrows"]:
                assert f"`{arrow}`" in allows, (name, arrow)


def test_canon_attachment_table_is_the_spec_values():
    """canon の「どのゾーンにも添えられる欄」の量は spec の値と一致する。"""
    doc = CANON_DOC.read_text(encoding="utf-8")
    instruction = DIAGRAM_SPEC["instruction"]
    numbers = DIAGRAM_SPEC["numbers"]
    expected = {
        "`chain[].number`": f"{numbers[0]}〜{numbers[-1]}",
        "`chain[].bubble`": f"{DIAGRAM_TEXT['bubbleMin']}〜{DIAGRAM_TEXT['bubbleMax']}字",
        "`chain[].callout`": f"{DIAGRAM_TEXT['calloutMin']}〜{DIAGRAM_TEXT['calloutMax']}字",
        "`zones[].iconRow[]`": (
            f"{DIAGRAM_TEXT['iconRowMin']}〜{DIAGRAM_TEXT['iconRowMax']}個・"
            f"ラベル各{DIAGRAM_TEXT['labelMin']}〜{DIAGRAM_TEXT['labelMax']}字"
        ),
        "`doNotDraw[]`": f"0〜{instruction['doNotDrawMax']}要素・各{instruction['doNotDrawItemMax']}字以内",
    }
    rows = {}
    for line in doc.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) == 3:
            for field in expected:
                if cells[0].startswith(field):
                    rows[field] = cells[2]
    assert rows == expected
