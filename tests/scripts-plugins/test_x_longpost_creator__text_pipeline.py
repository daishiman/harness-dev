"""X長文の A/B 表現契約と検証失敗時の出力原子性を CLI 境界で検査する。"""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins" / "x-longpost-creator"
SCRIPTS = PLUGIN / "scripts"
TEMPLATE = PLUGIN / "assets" / "output-template.md"

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="node が PATH に無い"
)

TITLE = "検証で壊れた成果物を公開しないための設計"
H2S = (
    "失敗した下書きを出力先に置かない",
    "同じ本文を二つの改行形式で保つ",
    "機械検証が合格した後だけ配置する",
)


def _run(script: str, *args: str, env=None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["node", str(SCRIPTS / script), *args],
        capture_output=True,
        text=True,
        env=env,
    )


def _short_bodies(*, drift=False, packed=False):
    sentences = ["一つ目の主張です。", "二つ目の主張です。", "三つ目の主張です。"]
    a = "\n\n".join(
        f"## {heading}\n\n{sentence}" for heading, sentence in zip(H2S, sentences)
    )
    b_sentences = list(sentences)
    if drift:
        b_sentences[-1] = "三つ目の内容を勝手に変えました。"
    if packed:
        # 1行へ2文を詰めた B (F5 の負例)。見出しは正しく保ち F5 だけを破る。
        blocks = [
            f"【{H2S[0]}】\n\n{b_sentences[0]}{b_sentences[1]}",
            f"【{H2S[1]}】",
            f"【{H2S[2]}】\n\n{b_sentences[2]}",
        ]
    else:
        blocks = [
            f"【{heading}】\n\n{sentence}"
            for heading, sentence in zip(H2S, b_sentences)
        ]
    return a, "\n\n".join(blocks)


def _vars(a_body: str, b_body: str):
    return {
        "タイトル": TITLE,
        "キャッチコピー": "壊れたファイルを公開しない",
        "投稿文_短文": "",
        "投稿文_長文A": a_body,
        "投稿文_長文B": b_body,
        # 1.6.0 で雛形に足した賛否・問いかけ短文の変数。ここで見るのは見出しと A/B なので空にする
        "投稿文_賛否": "",
        "メモ": "検証用メモ",
        "文字起こし": "",
        "IdeaCompass": "",
        "ハッシュタグ": "",
    }


def _expanded_file(tmp_path: Path, a_body: str, b_body: str) -> Path:
    output = tmp_path / f"X長文投稿-prompt作成 - 2026-08-31_{TITLE}.md"
    vars_file = tmp_path / "vars.json"
    vars_file.write_text(
        json.dumps(_vars(a_body, b_body), ensure_ascii=False), encoding="utf-8"
    )
    proc = _run(
        "expand-template.js",
        "--template", str(TEMPLATE),
        "--vars-file", str(vars_file),
        "--output", str(output),
        "--json",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return output


def _check(path: Path) -> subprocess.CompletedProcess:
    return _run(
        "validate-headings.js",
        "--file", str(path),
        "--title", TITLE,
        "--strict-h2-count",
    )


def test_normalized_a_b_content_and_one_sentence_per_line_pass(tmp_path):
    a_body, b_body = _short_bodies()
    output = _expanded_file(tmp_path, a_body, b_body)

    proc = _check(output)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    checks = {item["id"]: item for item in json.loads(proc.stdout)["checks"]}
    assert checks["F4"]["ok"] is True
    assert checks["F5"]["ok"] is True


def test_normalized_a_b_drift_is_rejected(tmp_path):
    a_body, b_body = _short_bodies(drift=True)
    output = _expanded_file(tmp_path, a_body, b_body)

    proc = _check(output)

    assert proc.returncode == 1
    failed = json.loads(proc.stdout)["failed"]
    assert any(item.startswith("F4 ") for item in failed)


def test_two_sentences_on_one_b_line_are_rejected(tmp_path):
    a_body, b_body = _short_bodies(packed=True)
    output = _expanded_file(tmp_path, a_body, b_body)

    proc = _check(output)

    assert proc.returncode == 1
    failed = json.loads(proc.stdout)["failed"]
    assert any(item.startswith("F5 ") for item in failed)


def test_b_line_without_sentence_terminator_is_accepted(tmp_path):
    # B は文脈 (文節・句読点) で改行するため 1 文が複数行にまたがるのが正しい。
    # 文末記号を持たない行を F5 が弾くと、その文脈改行そのものが違反になってしまう。
    # F5 が禁じるのは「1行へ2文以上を詰める」ことだけである。
    a_body, b_body = _short_bodies()
    a_body = a_body.replace("二つ目の主張です。", "二つ目の主張です")
    b_body = b_body.replace("二つ目の主張です。", "二つ目の主張です")
    output = _expanded_file(tmp_path, a_body, b_body)

    proc = _check(output)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    checks = {item["id"]: item for item in json.loads(proc.stdout)["checks"]}
    assert checks["F5"]["ok"] is True


def test_b_heading_without_brackets_is_rejected(tmp_path):
    # `【】` を外すと A の見出し2 との対応が機械的に取れなくなる (F6 の負例)。
    a_body, b_body = _short_bodies()
    b_body = b_body.replace(f"【{H2S[1]}】", H2S[1])
    output = _expanded_file(tmp_path, a_body, b_body)

    proc = _check(output)

    assert proc.returncode == 1
    failed = json.loads(proc.stdout)["failed"]
    assert any(item.startswith("F6 ") for item in failed)


def test_b_heading_order_mismatch_is_rejected(tmp_path):
    a_body, b_body = _short_bodies()
    b_body = b_body.replace(f"【{H2S[0]}】", "【順序を入れ替えた見出し】")
    output = _expanded_file(tmp_path, a_body, b_body)

    proc = _check(output)

    assert proc.returncode == 1
    failed = json.loads(proc.stdout)["failed"]
    assert any(item.startswith("F6 ") for item in failed)


def test_decimal_point_inside_single_b_sentence_is_not_a_boundary(tmp_path):
    sentences = ["一つ目の主張です。", "バージョン1.2でも同じ主張です。", "三つ目の主張です。"]
    a_body = "\n\n".join(
        f"## {heading}\n\n{sentence}" for heading, sentence in zip(H2S, sentences)
    )
    b_body = "\n\n".join(
        f"【{heading}】\n\n{sentence}" for heading, sentence in zip(H2S, sentences)
    )
    output = _expanded_file(tmp_path, a_body, b_body)

    proc = _check(output)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    checks = {item["id"]: item for item in json.loads(proc.stdout)["checks"]}
    assert checks["F5"]["ok"] is True


def test_failed_integrated_pipeline_keeps_existing_destination_bytes(tmp_path):
    sentence = "これは中心パイプラインの失敗原子性を確かめる文章です。"
    sections = [sentence * 22 for _ in H2S]
    a_body = "\n\n".join(
        f"## {heading}\n\n{body}" for heading, body in zip(H2S, sections)
    )
    b_lines = [sentence for _ in range(65)] + ["本文を意図的に改変しました。"]
    b_body = "\n\n".join(b_lines)

    output_dir = tmp_path / "published"
    output_dir.mkdir()
    env = os.environ.copy()
    env["XLP_OUTPUT_DIR"] = str(output_dir)
    filename_proc = _run(
        "generate-filename.js",
        "--date", "2026-08-31",
        "--title", TITLE,
        env=env,
    )
    assert filename_proc.returncode == 0, filename_proc.stdout + filename_proc.stderr
    generated = json.loads(filename_proc.stdout)
    destination = Path(generated["fullPath"])
    destination.write_bytes(b"previous verified artifact\n")
    before = destination.read_bytes()

    scratch = tmp_path / "scratch"
    scratch.mkdir()
    candidate = _expanded_file(scratch, a_body, b_body)
    assert candidate.name == generated["filename"]

    heading_check = _check(candidate)
    emoji_check = _run("check-no-emoji.js", "--file", str(candidate))
    count_check = _run(
        "count-chars.js",
        "--text", f"# {TITLE}\n\n{a_body}",
        "--min", "1800",
        "--max", "2500",
    )
    assert heading_check.returncode == 1
    assert emoji_check.returncode == 0
    assert count_check.returncode == 0, count_check.stdout + count_check.stderr

    if all(p.returncode == 0 for p in (heading_check, emoji_check, count_check)):
        candidate.replace(destination)

    assert destination.read_bytes() == before
    assert candidate.exists()


# --- 長文Bの文の切れ目（「？」「！」と括弧）と、A の本文にある `【…】` 行 ----------------
# 長文Bの文の切れ目は lib/text-rules.js の scanSentenceBreaks が1つだけ持ち、
# format-blocks.js（長文Bを作る側）と validate-headings.js の F5（測る側）が同じ切れ目を使う。
# 括弧の外の「？」「！」は文の終わり、括弧の中の「？」「！」は1文の一部、「。」は括弧の中でも文の終わり。
# F4 で B から外すのは見出しに数えた `【…】` 行だけで、A の本文にもある `【…】` 行は B に残して比べる。

B_MARK = "## Bパターン（短文改行型）"
NOTICE_LINE = "【来週の勉強会のお知らせ】"


def _sections(*bodies: str) -> str:
    """H2S の各見出し2の下に本文を1つずつ置いた長文Aの本文を返す。"""
    assert len(bodies) == len(H2S)
    return "\n\n".join(
        f"## {heading}\n\n{body}" for heading, body in zip(H2S, bodies)
    )


def _b_sections(*bodies: str) -> str:
    """H2S の各見出しを `【…】` の行にし、下に本文を1つずつ置いた長文Bの本文を返す。"""
    assert len(bodies) == len(H2S)
    return "\n\n".join(
        f"【{heading}】\n\n{body}" for heading, body in zip(H2S, bodies)
    )


def _checks_of(proc: subprocess.CompletedProcess) -> dict:
    return {item["id"]: item for item in json.loads(proc.stdout)["checks"]}


def _formatted_file(tmp_path: Path, a_body: str) -> Path:
    """長文Bを空で展開し、format-blocks.js に長文Aから長文Bを作らせたファイルを返す。"""
    output = _expanded_file(tmp_path, a_body, "")
    proc = _run("format-blocks.js", "--file", str(output))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return output


def _b_block_lines(path: Path) -> list:
    """ファイルの長文B（B_MARK の行の後の最初のフェンス）の中身を行の並びで返す。"""
    lines = path.read_text(encoding="utf-8").split("\n")
    start = lines.index(B_MARK)
    fences = [i for i in range(start + 1, len(lines)) if lines[i].startswith("```")]
    assert lines[fences[0]] == "```", "長文Bの最初のフェンスが言語付きになっている"
    return lines[fences[0] + 1:fences[1]]


def test_question_mark_outside_brackets_packing_two_sentences_on_one_b_line_is_rejected(tmp_path):
    # 括弧の外の「？」は文の終わり。「？」の後に次の文を同じ行へ続けた B は、「。」が1つしかなくても F5 の負例。
    packed = "これでいいですか？二つ目の主張です。"
    a_body = _sections("一つ目の主張です。", packed, "三つ目の主張です。")
    b_body = _b_sections("一つ目の主張です。", packed, "三つ目の主張です。")
    output = _expanded_file(tmp_path, a_body, b_body)

    proc = _check(output)

    assert proc.returncode == 1
    failed = json.loads(proc.stdout)["failed"]
    assert any(item.startswith("F5 ") for item in failed)
    checks = _checks_of(proc)
    assert checks["F4"]["ok"] is True
    assert checks["F6"]["ok"] is True
    assert packed in checks["F5"]["detail"]

    # 同じ本文を「？」の後で改行すれば通る（落ちたのは詰めたことだけが理由）。
    split_body = _b_sections(
        "一つ目の主張です。", "これでいいですか？\n二つ目の主張です。", "三つ目の主張です。"
    )
    split_dir = tmp_path / "split"
    split_dir.mkdir()
    split_proc = _check(_expanded_file(split_dir, a_body, split_body))
    assert split_proc.returncode == 0, split_proc.stdout + split_proc.stderr


def test_question_mark_inside_brackets_is_not_a_b_sentence_break(tmp_path):
    # 括弧の中の「？」は1文の一部として切れ目に数えない。
    # 2つ目は括弧の中で「？」の直後に閉じ括弧が来ない形、3つ目は括弧が前の行で開いたまま次の行へまたがる形
    # （括弧の深さを前の行から引き継がないと、2行目の「？」を括弧の外と読んで落とす）。
    quoted = "「こんな形でいいですか？」と確かめながら、\n一つずつ進めます。"
    two_questions = "「これでいいですか？それとも別の形ですか？」と聞きます。"
    spanning = "「これでいいですか？それとも、\n別の形がいいですか？迷っています」と聞きました。"
    a_body = _sections(quoted, two_questions, spanning)
    b_body = _b_sections(quoted, two_questions, spanning)
    output = _expanded_file(tmp_path, a_body, b_body)

    proc = _check(output)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    checks = _checks_of(proc)
    assert checks["F4"]["ok"] is True
    assert checks["F5"]["ok"] is True


def test_format_blocks_breaks_b_after_question_mark_outside_brackets_only(tmp_path):
    # 割りすぎ（括弧の中の「？」で割る）と割らなさすぎ（括弧の外の「？」「！」で割らない）の両方を、
    # 長文Bの行の並びの完全一致で捕まえる。「？！」は1組の文末として、並びの後ろで1回だけ割る。
    a_body = _sections(
        "これでいいですか？二つ目の主張に進みます。",
        "「こんな形でいいですか？」と確かめながら進めます。\n"
        "「これでいいですか？それとも別の形ですか？」と聞きます。",
        "本当ですか？！驚きました。",
    )
    output = _formatted_file(tmp_path, a_body)

    assert _b_block_lines(output) == [
        TITLE,
        "",
        f"【{H2S[0]}】",
        "",
        "これでいいですか？",
        "二つ目の主張に進みます。",
        "",
        f"【{H2S[1]}】",
        "",
        "「こんな形でいいですか？」と確かめながら進めます。",
        "「これでいいですか？それとも別の形ですか？」と聞きます。",
        "",
        f"【{H2S[2]}】",
        "",
        "本当ですか？！",
        "驚きました。",
    ]


def test_format_blocks_breaks_b_after_kuten_even_inside_brackets(tmp_path):
    # 「。」は括弧の中でも文の終わりとして割る（「？」「！」と扱いが違う）。
    a_body = _sections(
        "一つ目の主張です。",
        "「そうです。わかりました」と答えました。",
        "三つ目の主張です。",
    )
    output = _formatted_file(tmp_path, a_body)

    assert _b_block_lines(output) == [
        TITLE,
        "",
        f"【{H2S[0]}】",
        "",
        "一つ目の主張です。",
        "",
        f"【{H2S[1]}】",
        "",
        "「そうです。",
        "わかりました」と答えました。",
        "",
        f"【{H2S[2]}】",
        "",
        "三つ目の主張です。",
    ]


def test_format_blocks_b_passes_validation_without_hand_edits(tmp_path):
    # format-blocks.js が作った長文Bを手で直さずに F4・F5・F6 が通る
    # （作る側と測る側で、文の切れ目と `【…】` 行の数え方が同じ）。A の本文にある `【…】` 行は B にそのまま写る。
    a_body = _sections(
        "これでいいですか？二つ目の主張に進みます。",
        f"{NOTICE_LINE}\n"
        "「こんな形でいいですか？」と確かめながら進めます。\n"
        "「そうです。わかりました」と答えました。",
        "「これでいいですか？それとも別の形ですか？」と聞きます。\n"
        "本当ですか？！驚きました。",
    )
    output = _formatted_file(tmp_path, a_body)
    assert NOTICE_LINE in _b_block_lines(output)

    proc = _check(output)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    checks = _checks_of(proc)
    assert checks["F4"]["ok"] is True
    assert checks["F5"]["ok"] is True
    assert checks["F6"]["ok"] is True


def test_a_body_bracket_line_missing_from_b_is_rejected_by_f4(tmp_path):
    # A の本文にある `【…】` 行（見出しではない告知の題名）は B でも本文として比べる。B だけから抜くと F4 の負例。
    a_body = _sections(
        "一つ目の主張です。", f"{NOTICE_LINE}\n二つ目の主張です。", "三つ目の主張です。"
    )
    b_body = _b_sections("一つ目の主張です。", "二つ目の主張です。", "三つ目の主張です。")
    output = _expanded_file(tmp_path, a_body, b_body)

    proc = _check(output)

    assert proc.returncode == 1
    failed = json.loads(proc.stdout)["failed"]
    assert any(item.startswith("F4 ") for item in failed)
    checks = _checks_of(proc)
    assert checks["F6"]["ok"] is True


def test_a_body_bracket_line_kept_in_b_passes_f4_while_b_headings_are_excluded(tmp_path):
    # B の見出しの `【…】` 行は今までどおり F4 の比較から外れ、A の本文にもある `【…】` 行は B に残して一致する。
    a_body = _sections(
        "一つ目の主張です。", f"{NOTICE_LINE}\n二つ目の主張です。", "三つ目の主張です。"
    )
    b_body = _b_sections(
        "一つ目の主張です。", f"{NOTICE_LINE}\n二つ目の主張です。", "三つ目の主張です。"
    )
    output = _expanded_file(tmp_path, a_body, b_body)

    proc = _check(output)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    checks = _checks_of(proc)
    assert checks["F4"]["ok"] is True
    assert checks["F6"]["ok"] is True


# --- 長文Bを作る側も、前の A 行で開いた括弧の深さを持ち越す ------------------------------------
# format-blocks.js は A の行をまたいで括弧の深さを持ち越し、前の行から続く括弧の中の「？」「！」では B を割らない。
# 深さを持ち越す点と 0 に戻す点（空行・`【…】` だけの行）は F5 と同じで、どちらも lib/text-rules.js の stepSentenceLine が決める。
# 割りすぎた B は F5 では落ちない（割った後の行に切れ目は残らない）ので、長文Bの行の並びの完全一致で捕まえる。


def test_format_blocks_keeps_question_mark_inside_bracket_opened_on_previous_a_line(tmp_path):
    # 括弧は前の A 行で開いていて、次の A 行の「？」「！」は括弧の中（1文の一部）。2つ目は「？」、3つ目は「！」。
    a_body = _sections(
        "一つ目の主張です。",
        "「これでいいですか？それとも、\n別の形がいいですか？迷っています」と聞きました。",
        "「そうなんですね、\n本当ですか！驚きました」と返しました。",
    )
    output = _formatted_file(tmp_path, a_body)

    assert _b_block_lines(output) == [
        TITLE,
        "",
        f"【{H2S[0]}】",
        "",
        "一つ目の主張です。",
        "",
        f"【{H2S[1]}】",
        "",
        "「これでいいですか？それとも、",
        "別の形がいいですか？迷っています」と聞きました。",
        "",
        f"【{H2S[2]}】",
        "",
        "「そうなんですね、",
        "本当ですか！驚きました」と返しました。",
    ]

    proc = _check(output)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    checks = _checks_of(proc)
    assert checks["F4"]["ok"] is True
    assert checks["F5"]["ok"] is True


def test_format_blocks_resets_bracket_depth_at_blank_line(tmp_path):
    # 括弧が閉じないまま段落が終わっても、空行の後の段落は括弧の外から数える（F5 と同じ点で 0 に戻す）。
    # 空行で戻さずに持ち越すと次の段落の「？」で割らず、F5 が1行に2文と数えて落とす。
    a_body = _sections(
        "一つ目の主張です。",
        "「閉じないまま段落を終えます、\n\nこれでいいですか？二つ目の主張です。",
        "三つ目の主張です。",
    )
    output = _formatted_file(tmp_path, a_body)

    assert _b_block_lines(output) == [
        TITLE,
        "",
        f"【{H2S[0]}】",
        "",
        "一つ目の主張です。",
        "",
        f"【{H2S[1]}】",
        "",
        "「閉じないまま段落を終えます、",
        "",
        "これでいいですか？",
        "二つ目の主張です。",
        "",
        f"【{H2S[2]}】",
        "",
        "三つ目の主張です。",
    ]

    proc = _check(output)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    checks = _checks_of(proc)
    assert checks["F5"]["ok"] is True


def test_format_blocks_resets_bracket_depth_at_bracket_only_line(tmp_path):
    # `【…】` だけの行（ここでは A の本文にある告知の題名）の後も括弧の外から数える（F5 が判定せず 0 に戻す行と同じ）。
    a_body = _sections(
        "一つ目の主張です。",
        f"「閉じないまま告知へ移ります、\n{NOTICE_LINE}\nこれでいいですか？二つ目の主張です。",
        "三つ目の主張です。",
    )
    output = _formatted_file(tmp_path, a_body)

    assert _b_block_lines(output) == [
        TITLE,
        "",
        f"【{H2S[0]}】",
        "",
        "一つ目の主張です。",
        "",
        f"【{H2S[1]}】",
        "",
        "「閉じないまま告知へ移ります、",
        NOTICE_LINE,
        "これでいいですか？",
        "二つ目の主張です。",
        "",
        f"【{H2S[2]}】",
        "",
        "三つ目の主張です。",
    ]

    proc = _check(output)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    checks = _checks_of(proc)
    assert checks["F4"]["ok"] is True
    assert checks["F5"]["ok"] is True


# --- 画像の欄（1.9.0 で4つ目の「X投稿に貼る図解サムネイル（16:9）」を足した） ----------------
# 投稿ファイルの検査（validate-headings.js・verify-longpost.js・xl-check.js）は画像の欄を見ない。
# 4つ目の欄が空の新しい投稿と、4つ目の欄が無い 1.9.0 より前の投稿で、判定が1つも変わらないことを固定する。

_VISUAL_SPEC = json.loads(
    (PLUGIN / "skills" / "run-x-visual-generate" / "references" / "visual-spec.json").read_text(encoding="utf-8")
)
HOOK_LABEL = f'X投稿に貼る図解サムネイル（{_VISUAL_SPEC["kinds"]["x-hook"]["ratio"]["label"]}）'


def _drop_hook_slot(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    block = f"{HOOK_LABEL}\n\n\n"
    assert text.count(block) == 1, f"展開した投稿に「{HOOK_LABEL}」の欄がちょうど1回ない"
    path.write_text(text.replace(block, ""), encoding="utf-8")


def _post_check_env(tmp_path: Path) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("XLP_")}
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    env["XLP_OUTPUT_DIR"] = str(out_dir)
    return env


def test_post_checks_give_same_result_with_or_without_hook_slot(tmp_path):
    a_body, b_body = _short_bodies()
    new_dir, old_dir = tmp_path / "new", tmp_path / "old"
    new_dir.mkdir()
    old_dir.mkdir()
    new = _expanded_file(new_dir, a_body, b_body)
    old = _expanded_file(old_dir, a_body, b_body)
    _drop_hook_slot(old)
    assert HOOK_LABEL in new.read_text(encoding="utf-8").split("\n")
    assert HOOK_LABEL not in old.read_text(encoding="utf-8")
    env = _post_check_env(tmp_path)

    def same_text(text: str, where: Path) -> str:
        return text.replace(str(where), "<dir>")

    # validate-headings.js（--title・--strict-h2-count は仕上げの検査と同じ）
    h_new, h_old = _check(new), _check(old)
    assert h_new.returncode == 0, h_new.stdout + h_new.stderr
    assert h_old.returncode == h_new.returncode
    assert same_text(h_old.stdout, old_dir) == same_text(h_new.stdout, new_dir)

    # verify-longpost.js（この試験の本文は短いので FAIL の項目があり rc=1。同じ項目が同じ理由で落ちることを見る）
    reports = {}
    for name, post, where in (("new", new, new_dir), ("old", old, old_dir)):
        out = tmp_path / f"verify-{name}.txt"
        proc = _run("verify-longpost.js", "--file", str(post), "--title", TITLE, "--out", str(out), env=env)
        assert proc.returncode in (0, 1), proc.stdout + proc.stderr
        reports[name] = (proc.returncode, same_text(out.read_text(encoding="utf-8"), where))
    assert reports["old"] == reports["new"]

    # xl-check.js（7本をまとめて回す。まとめの判定・値の行・各検査の状態が同じ）
    results = {}
    for name, post in (("new", new), ("old", old)):
        out = tmp_path / f"xl-{name}.json"
        proc = _run("xl-check.js", "--file", str(post), "--out", str(out), env=env)
        summary = json.loads(out.read_text(encoding="utf-8"))
        assert summary["rc"] == proc.returncode
        results[name] = {
            "rc": summary["rc"],
            "failed": summary["failed"],
            "errors": summary["errors"],
            "values_line": summary["values_line"],
            "highlights": summary["highlights"],
            "checks": [(c["name"], c["status"]) for c in summary["checks"]],
        }
    assert results["old"] == results["new"]
