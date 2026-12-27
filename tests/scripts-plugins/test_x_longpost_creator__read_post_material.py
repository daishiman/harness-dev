"""x-longpost-creator の scripts/read-post-material.js が、毎朝の分析の材料を読む側の決まりどおりに読むかを確かめる。

背景:
  毎朝の分析は post-material.json（schema: post-material/1）を置き、本人がそのパスを
  run-x-longpost-create へ渡した回だけ、次に書く長文1本の材料として読む。
  読む側の決まりは「schema 違いは読まない」「auto_post が false でなければ読まない」
  「古ければ示してから使う」「完了でない媒体の中身は使わない」「材料として示すだけ」
  「youtube の欄は X では読まない」の6つで、取り決めの正本は分析側にある。
  ここでは、その取り決めが求める試験4通り（正しい形・schema 違い・auto_post が true・
  媒体が止まった日）に、古い日・作る回より後の日・学びの ID・ファイルの形（BOM・フォルダ）・
  引数の誤り・--out の置き先を足して確かめる。

回し方:
  - post-material.json は tmp_path に架空の値で作る（実名・実際の投稿文は使わない）
  - env から XLP_ で始まる変数を外す（本人の出力先・ボルトを読まないため）
  - cwd を tmp_path にする
  - 日付は --date で明示し、今日の日付に依存させない
"""
from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins" / "x-longpost-creator"
SCRIPTS = PLUGIN / "scripts"
SCRIPT = SCRIPTS / "read-post-material.js"
NODE = shutil.which("node")
TIMEOUT_SEC = 60

pytestmark = pytest.mark.skipif(NODE is None, reason="node が PATH に無い")

DAY = "2031-04-10"

# 架空の値だけで作った正しい形。youtube の欄は X の入口では読まないので、
# 出力に混ざらないことを確かめるための目印の語を入れておく。
YOUTUBE_MARK = "架空の動画の目印ことば"
VALID: dict = {
    "schema": "post-material/1",
    "day": DAY,
    "generated_at": "2031-04-10T07:30:00+09:00",
    "auto_post": False,
    "morning_html_sha256": "0" * 64,
    "x": {
        "state": "完了",
        "report_html": "架空/レポート.html",
        "report_sha256": "1" * 64,
        "idea": {
            "id": "X-03",
            "title": "架空の題名 朝の段取りを一つ減らした話",
            "first_line": "架空の書き出しの一文です。",
            "aim": "架空のねらい",
            "draft": "架空の下書きの本文です。",
            "source": "架空/レポート.html・X-03",
            "learning_ids": [],
        },
        "unavailable": None,
    },
    "youtube": {
        "state": "完了",
        "report_html": None,
        "report_sha256": None,
        "next": {"id": "本編3", "title": YOUTUBE_MARK},
        "thumbnail_evidence": {
            "data_end": DAY,
            "used": 8,
            "candidates": 3,
            "rules": {"min_n": 5, "p_diff": 0.01, "p_check": 0.05},
            "rows": [{
                "code": "架空の項目",
                "n_with": 6, "n_without": 6,
                "ctr_median_with": 4.1, "ctr_median_without": 3.2,
                "p": 0.03,
                "verdict": "次の回で確かめる候補",
            }],
            "next_check": {"code": "架空の項目", "with": "架空の満たす側", "without": "架空の満たさない側"},
            "limits": ["架空の言えないこと"],
        },
        # report_html を null にした理由。X の unavailable と取り違えないよう目印の語を入れる
        "unavailable": f"{YOUTUBE_MARK} レポートの場所が分からない",
    },
}


def _env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if not k.startswith("XLP_")}


def _run(tmp_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [NODE, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        env=_env(),
        cwd=str(tmp_path),
        timeout=TIMEOUT_SEC,
    )


def _write(tmp_path: Path, data: object, name: str = "post-material.json") -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _read(tmp_path: Path, data: object, date: str = DAY, *extra: str) -> tuple[int, dict]:
    path = _write(tmp_path, data)
    proc = _run(tmp_path, "--file", str(path), "--date", date, *extra)
    assert proc.stdout.strip(), f"stdout が空です。stderr: {proc.stderr}"
    return proc.returncode, json.loads(proc.stdout)


def _catalog_ids() -> list[str]:
    proc = subprocess.run(
        [NODE, "-e", "process.stdout.write(JSON.stringify(require(process.argv[1]).CATALOG.map((e) => e.id)))",
         str(SCRIPTS / "reach-learnings.js")],
        capture_output=True,
        text=True,
        env=_env(),
        timeout=TIMEOUT_SEC,
    )
    assert proc.returncode == 0, proc.stderr
    ids = json.loads(proc.stdout)
    assert ids, "reach-learnings.js の CATALOG が空です"
    return ids


# --- 取り決めが求める4通り -------------------------------------------------


def test_正しい形は材料を返し_youtube_の欄は読まない(tmp_path: Path) -> None:
    """正しい形なら rc 0 で idea を返し、youtube の中身は出力に混ぜない（決まり5・6）。"""
    rc, out = _read(tmp_path, VALID)
    assert rc == 0, out
    assert out["ok"] is True
    assert out["reason"] is None
    assert out["schema"] == "post-material/1"
    assert out["day"] == DAY and out["date"] == DAY
    assert out["age_days"] == 0 and out["stale"] is False
    assert out["x_state"] == "完了"
    assert out["unavailable"] is None
    assert out["idea"] == {
        "id": "X-03",
        "title": "架空の題名 朝の段取りを一つ減らした話",
        "first_line": "架空の書き出しの一文です。",
        "aim": "架空のねらい",
        "draft": "架空の下書きの本文です。",
        "source": "架空/レポート.html・X-03",
    }
    assert out["learning_ids"] == {"known": [], "unknown": []}
    # 材料として示すだけで、文字起こし・検査の決まりを上書きしないことを本人へ示す文が付く
    assert any("文字起こし" in line and "xl-check.js" in line for line in out["notice"])
    assert any("reach-learnings.js brief" in line for line in out["notice"])
    assert "youtube" not in out
    assert YOUTUBE_MARK not in json.dumps(out, ensure_ascii=False)


def _drop_rules(data: dict) -> None:
    del data["youtube"]["thumbnail_evidence"]["rules"]


def _rules_not_number(data: dict) -> None:
    data["youtube"]["thumbnail_evidence"]["rules"]["min_n"] = "五"


def _evidence_not_object(data: dict) -> None:
    data["youtube"]["thumbnail_evidence"] = "架空の崩れた値"


@pytest.mark.parametrize(
    "mutate",
    [
        pytest.param(_drop_rules, id="rules-が無い"),
        pytest.param(_rules_not_number, id="rules-が数でない"),
        pytest.param(_evidence_not_object, id="thumbnail_evidence-がオブジェクトでない"),
    ],
)
def test_YouTube_の境目が崩れていても_X_の材料は読める(tmp_path: Path, mutate) -> None:
    """thumbnail_evidence（rules を含む）は YouTube 側の欄で、X の入口は読まない（決まり6）。

    rules が無い・数でないときに thumbnail_evidence を使わないのは YouTube の入口の決まり。
    X の入口がここで止まると、YouTube 側の欄の崩れで X の材料まで使えなくなる。
    """
    data = copy.deepcopy(VALID)
    mutate(data)
    rc, out = _read(tmp_path, data)
    assert rc == 0, out
    assert out["ok"] is True
    assert out["idea"]["id"] == "X-03"
    assert out["unavailable"] is None
    assert "youtube" not in out
    dumped = json.dumps(out, ensure_ascii=False)
    assert "thumbnail_evidence" not in dumped
    assert YOUTUBE_MARK not in dumped


def _drop_youtube(data: dict) -> None:
    del data["youtube"]


def _youtube_null(data: dict) -> None:
    data["youtube"] = None


def _youtube_string(data: dict) -> None:
    data["youtube"] = "架空の崩れた値"


@pytest.mark.parametrize(
    "mutate",
    [
        pytest.param(_drop_youtube, id="youtube-の鍵が無い"),
        pytest.param(_youtube_null, id="youtube-が-null"),
        pytest.param(_youtube_string, id="youtube-が文字列"),
    ],
)
def test_youtube_の欄が無くても崩れていても_X_の材料は読める(tmp_path: Path, mutate) -> None:
    """youtube の欄は、在るかどうかも確かめない（post-material-entry.md §2）。

    youtube を必ず置くのは書く側の決まりで、X の入口がそれを確かめて止まると、
    YouTube 側の崩れで X の材料まで使えなくなる。
    """
    data = copy.deepcopy(VALID)
    mutate(data)
    rc, out = _read(tmp_path, data)
    assert rc == 0, out
    assert out["ok"] is True
    assert out["reason"] is None
    assert out["idea"]["id"] == "X-03"
    assert out["unavailable"] is None
    assert "youtube" not in out
    assert "架空の崩れた値" not in json.dumps(out, ensure_ascii=False)


@pytest.mark.parametrize(
    "data",
    [
        pytest.param({**VALID, "schema": "post-material/2"}, id="次の版"),
        pytest.param({k: v for k, v in VALID.items() if k != "schema"}, id="schema-が無い"),
        # schema を持たず date・平らな x で書く形（取り決めより前の書き方）も推測で読まない
        pytest.param(
            {"date": DAY, "auto_post": False, "x": {"for_skill": "x-longpost-creator", "title": "架空の題名"}},
            id="取り決めより前の形",
        ),
        pytest.param([VALID], id="トップが配列"),
    ],
)
def test_schema_違いは読まずに止める(tmp_path: Path, data: object) -> None:
    """schema が post-material/1 でなければ rc 2 で止め、中身を返さない（決まり1）。"""
    rc, out = _read(tmp_path, data)
    assert rc == 2, out
    assert out["ok"] is False
    assert out["reason"] == "schema-mismatch"
    assert "idea" not in out
    assert "架空の題名" not in json.dumps(out, ensure_ascii=False)


@pytest.mark.parametrize(
    "auto_post",
    [pytest.param(True, id="true"), pytest.param("false", id="文字列の-false"), pytest.param(None, id="null")],
)
def test_auto_post_が_false_でなければ読まずに止める(tmp_path: Path, auto_post: object) -> None:
    """auto_post が真偽値の false でなければ rc 2 で止め、中身を返さない（決まり2）。"""
    rc, out = _read(tmp_path, {**VALID, "auto_post": auto_post})
    assert rc == 2, out
    assert out["reason"] == "auto-post-not-false"
    assert "idea" not in out


def test_auto_post_が無ければ読まずに止める(tmp_path: Path) -> None:
    """auto_post の欄そのものが無い形も、false ではないので止める（決まり2）。"""
    data = {k: v for k, v in VALID.items() if k != "auto_post"}
    rc, out = _read(tmp_path, data)
    assert rc == 2, out
    assert out["reason"] == "auto-post-not-false"


@pytest.mark.parametrize("state", ["停止", "取得待ち", "要判断", "未実行"])
def test_媒体が止まった日は中身を使わず理由だけを返す(tmp_path: Path, state: str) -> None:
    """x.state が完了でなければ rc 1 で、unavailable だけを返す（決まり4）。youtube が完了でも同じ。"""
    data = copy.deepcopy(VALID)
    data["x"] = {
        "state": state,
        "report_html": None,
        "report_sha256": None,
        "idea": None,
        "unavailable": f"X は{state}",
    }
    rc, out = _read(tmp_path, data)
    assert rc == 1, out
    assert out["ok"] is False
    assert out["reason"] == "x-not-complete"
    assert out["x_state"] == state
    assert out["unavailable"] == f"X は{state}"
    assert out["idea"] is None


def test_完了でない日に_idea_が残っていても使わない(tmp_path: Path) -> None:
    """state が完了でないのに idea が書かれていても、中身は返さない（決まり4）。"""
    data = copy.deepcopy(VALID)
    data["x"]["state"] = "要判断"
    data["x"]["unavailable"] = None
    rc, out = _read(tmp_path, data)
    assert rc == 1, out
    assert out["idea"] is None
    assert out["unavailable"] == "X の state は「要判断」です"
    assert "架空の題名" not in json.dumps(out, ensure_ascii=False)


@pytest.mark.parametrize(
    "state,mutate",
    [
        pytest.param("停止", lambda idea: idea.pop("learning_ids"), id="停止で-learning_ids-が無い"),
        pytest.param("要判断", lambda idea: idea.update(title=""), id="要判断で題名が空"),
    ],
)
def test_完了でない日は_idea_の形が崩れていても止めずに理由を返す(tmp_path: Path, state: str, mutate) -> None:
    """完了でない日は idea を使わないので、その中の形の崩れでは bad-shape（rc 2）にせず rc 1 で返す（決まり4）。

    使わない欄の崩れで止めると、媒体が止まった理由（unavailable）が本人に届かない。
    """
    data = copy.deepcopy(VALID)
    data["x"]["state"] = state
    data["x"]["unavailable"] = f"架空の理由 X は{state}"
    mutate(data["x"]["idea"])
    rc, out = _read(tmp_path, data)
    assert rc == 1, out
    assert out["reason"] == "x-not-complete"
    assert out["x_state"] == state
    assert out["unavailable"] == f"架空の理由 X は{state}"
    assert out["idea"] is None
    assert out["learning_ids"] == {"known": [], "unknown": []}
    assert "架空の題名" not in json.dumps(out, ensure_ascii=False)


def test_完了の日に分析側が書いた理由は材料と一緒に示す(tmp_path: Path) -> None:
    """完了で idea があっても、report_html を null にした理由が unavailable にあれば捨てずに返す。"""
    data = copy.deepcopy(VALID)
    data["x"]["report_html"] = None
    data["x"]["report_sha256"] = None
    data["x"]["unavailable"] = "架空の理由 レポートの場所が分からない"
    rc, out = _read(tmp_path, data)
    assert rc == 0, out
    assert out["ok"] is True
    assert out["idea"]["id"] == "X-03"
    assert out["unavailable"] == "架空の理由 レポートの場所が分からない"


def test_完了でも_idea_が無ければ材料なし(tmp_path: Path) -> None:
    """state が完了で idea が null なら rc 1（使う材料が無い）。"""
    data = copy.deepcopy(VALID)
    data["x"]["idea"] = None
    rc, out = _read(tmp_path, data)
    assert rc == 1, out
    assert out["reason"] == "no-idea"
    assert out["idea"] is None
    assert out["unavailable"]


# --- 古い日（決まり3） ------------------------------------------------------


def test_既定の3日までは古いと示さない(tmp_path: Path) -> None:
    """day が作る回の日付の3日前までは stale にしない。"""
    rc, out = _read(tmp_path, VALID, "2031-04-13")
    assert rc == 0, out
    assert out["age_days"] == 3
    assert out["stale"] is False
    assert not any("古いことを本人に示して" in line for line in out["notice"])


def test_3日より前なら古いと示すが止めない(tmp_path: Path) -> None:
    """day が作る回の日付より4日以上前なら stale を立てて示すが、材料は返す（決まり3）。"""
    rc, out = _read(tmp_path, VALID, "2031-04-14")
    assert rc == 0, out
    assert out["age_days"] == 4
    assert out["stale"] is True
    assert out["idea"]["id"] == "X-03"
    assert any("古いことを本人に示して" in line for line in out["notice"])


def test_古さの幅は引数で変えられる(tmp_path: Path) -> None:
    """--max-age-days 0 なら1日前でも stale になる。"""
    rc, out = _read(tmp_path, VALID, "2031-04-11", "--max-age-days", "0")
    assert rc == 0, out
    assert out["max_age_days"] == 0
    assert out["stale"] is True


def test_分析日が作る回の日付より後なら示すが止めない(tmp_path: Path) -> None:
    """day が --date より後なら future を立てて notice で示すが、材料は返す。

    取り決めの外で本スキルの側が足した確かめ（日付の取り違えを本人に示すため）。同じ日なら future は false。
    """
    rc, out = _read(tmp_path, VALID, "2031-04-08")
    assert rc == 0, out
    assert out["age_days"] == -2
    assert out["future"] is True
    assert out["stale"] is False
    assert out["idea"]["id"] == "X-03"
    assert any("2 日後です" in line and "取り違え" in line for line in out["notice"])

    rc, out = _read(tmp_path, VALID, DAY)
    assert rc == 0, out
    assert out["future"] is False
    assert not any("日後です" in line for line in out["notice"])


# --- 学びは ID だけ ---------------------------------------------------------


def test_learning_ids_はカタログで分けるだけで中身を返さない(tmp_path: Path) -> None:
    """カタログにある ID は known、無い ID・形の違う ID は unknown に分け、学びの中身は出さない。"""
    catalog = _catalog_ids()
    known_id = catalog[0]
    missing_id = next(f"Z-Z-{n:02d}" for n in range(100) if f"Z-Z-{n:02d}" not in catalog)
    data = copy.deepcopy(VALID)
    data["x"]["idea"]["learning_ids"] = [known_id, missing_id, "書き出しの学び"]
    rc, out = _read(tmp_path, data)
    assert rc == 0, out
    assert out["learning_ids"] == {"known": [known_id], "unknown": [missing_id, "書き出しの学び"]}
    assert any(missing_id in line for line in out["notice"])
    # 学びの中身（rule・label など）を写していない: 出力の learning_ids は ID の文字列だけ
    for ids in out["learning_ids"].values():
        assert all(isinstance(i, str) for i in ids)


# --- 形の違い・引数の誤り --------------------------------------------------


@pytest.mark.parametrize(
    "mutate,needle",
    [
        pytest.param(lambda d: d.pop("x"), "x の欄がありません", id="x-が無い"),
        pytest.param(lambda d: d["x"].update(state="済み"), "x.state", id="知らない-state"),
        pytest.param(lambda d: d["x"]["idea"].pop("learning_ids"), "learning_ids", id="learning_ids-が無い"),
        pytest.param(lambda d: d["x"]["idea"].update(title=""), "x.idea.title", id="題名が空"),
        pytest.param(lambda d: d.update(day="2031/04/10"), "day", id="day-の形"),
    ],
)
def test_形が違えば読まずに止める(tmp_path: Path, mutate, needle: str) -> None:
    """取り決めの形と違えば rc 2（bad-shape）で止める。"""
    data = copy.deepcopy(VALID)
    mutate(data)
    rc, out = _read(tmp_path, data)
    assert rc == 2, out
    assert out["reason"] == "bad-shape"
    assert needle in out["detail"]


def test_ファイルが無いか_JSON_でないときは止める(tmp_path: Path) -> None:
    """渡されたパスに無い・JSON として読めないときは rc 2。"""
    proc = _run(tmp_path, "--file", str(tmp_path / "無い.json"), "--date", DAY)
    assert proc.returncode == 2
    assert json.loads(proc.stdout)["reason"] == "file-not-found"

    broken = tmp_path / "broken.json"
    broken.write_text("{ 閉じていない", encoding="utf-8")
    proc = _run(tmp_path, "--file", str(broken), "--date", DAY)
    assert proc.returncode == 2
    assert json.loads(proc.stdout)["reason"] == "invalid-json"


def test_file_がフォルダなら読まずに止める(tmp_path: Path) -> None:
    """--file にフォルダを渡したら、読む前に rc 2（not-a-file）で止める（JSON の誤りと取り違えない）。"""
    folder = tmp_path / "post-material.json"
    folder.mkdir()
    proc = _run(tmp_path, "--file", str(folder), "--date", DAY)
    assert proc.returncode == 2, proc.stderr
    assert json.loads(proc.stdout)["reason"] == "not-a-file"


def test_先頭に_BOM_があっても読む(tmp_path: Path) -> None:
    """BOM 付きの UTF-8 で保存されたファイルも、BOM を外して読む（invalid-json にしない）。"""
    path = tmp_path / "post-material.json"
    path.write_text("\ufeff" + json.dumps(VALID, ensure_ascii=False, indent=2), encoding="utf-8")
    proc = _run(tmp_path, "--file", str(path), "--date", DAY)
    assert proc.returncode == 0, proc.stdout
    out = json.loads(proc.stdout)
    assert out["ok"] is True
    assert out["idea"]["id"] == "X-03"


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--date", DAY], id="file-が無い"),
        pytest.param(["--file", "x.json"], id="date-が無い"),
        pytest.param(["--file", "x.json", "--date", "2031-02-30"], id="実在しない日付"),
        pytest.param(["--file", "x.json", "--date", DAY, "--max-age-days", "-1"], id="幅が負"),
        pytest.param(["--file", "x.json", "--date"], id="値が無い"),
        pytest.param(["--file", "x.json", "--date", DAY, "--auto"], id="知らない引数"),
    ],
)
def test_引数の誤りは_rc_2(tmp_path: Path, args: list[str]) -> None:
    """引数の誤りは rc 2 で、理由を stderr の JSON に出す。"""
    proc = _run(tmp_path, *args)
    assert proc.returncode == 2, proc.stdout
    assert json.loads(proc.stderr)["reason"] == "bad-args"


def test_out_に同じ結果を書く(tmp_path: Path) -> None:
    """--out を付けると stdout と同じ JSON をファイルにも書く（stdout を信用しにくい環境で読むため）。"""
    path = _write(tmp_path, VALID)
    out_path = tmp_path / "result.json"
    proc = _run(tmp_path, "--file", str(path), "--date", DAY, "--out", str(out_path))
    assert proc.returncode == 0, proc.stderr
    assert json.loads(out_path.read_text(encoding="utf-8")) == json.loads(proc.stdout)


def test_out_が_json_でなければ書かずに止める(tmp_path: Path) -> None:
    """--out の拡張子が .json でなければ、引数の誤り（rc 2・bad-args）として何も書かない。"""
    path = _write(tmp_path, VALID)
    out_path = tmp_path / "result.md"
    proc = _run(tmp_path, "--file", str(path), "--date", DAY, "--out", str(out_path))
    assert proc.returncode == 2, proc.stdout
    assert json.loads(proc.stderr)["reason"] == "bad-args"
    assert not out_path.exists()


def test_out_が_file_と同じパスなら入力を上書きせずに止める(tmp_path: Path) -> None:
    """--out が --file と同じパスなら、引数の誤り（rc 2・bad-args）として止め、入力のバイト列を変えない。

    相対パスでも、解決した先が同じなら止める（cwd は tmp_path）。
    フォルダへのリンクを挟んで同じファイルを指す書き方でも止める（macOS の /tmp と /private/tmp の形）。
    リンクを作れない環境では、その書き方だけ確かめない。
    """
    path = _write(tmp_path, VALID)
    before = path.read_bytes()
    out_args = [str(path), path.name]
    link = tmp_path / "link"
    try:
        link.symlink_to(tmp_path, target_is_directory=True)
    except OSError:
        pass
    else:
        out_args.append(str(link / path.name))
    for out_arg in out_args:
        proc = _run(tmp_path, "--file", str(path), "--date", DAY, "--out", out_arg)
        assert proc.returncode == 2, proc.stdout
        err = json.loads(proc.stderr)
        assert err["reason"] == "bad-args"
        assert "--file" in err["detail"]
        assert path.read_bytes() == before


def test_out_の置き先のフォルダが無ければ作って書く(tmp_path: Path) -> None:
    """--out の親フォルダが無くても、作ってから書く（想定外の rc 3 にしない）。"""
    path = _write(tmp_path, VALID)
    out_path = tmp_path / "無いフォルダ" / "下" / "result.json"
    proc = _run(tmp_path, "--file", str(path), "--date", DAY, "--out", str(out_path))
    assert proc.returncode == 0, proc.stderr
    assert json.loads(out_path.read_text(encoding="utf-8")) == json.loads(proc.stdout)
