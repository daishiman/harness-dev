"""deliver-visual-assets.js が、目視の記録まで済んだ画像を上書きせずに投稿へ納品することを確かめる。

背景:
  embed-visual-paths.js は冪等で、固定名 <投稿名>-<kind>.png を上書きする。作り直した図解だけを
  Obsidian の投稿へ差し替える場面（2026-12-17 の図解の作り直し）では、前の画像を消さずに 旧/ へ移すこと・
  同じ名前を上書きしないこと・目視した画像と違うバイトを置かないことが要る。それまでボルト側の
  スキルにあった納品の手順を、プラグインの deliver-visual-assets.js へ移したので、その約束をここで固定する。

  試験はすべて一時フォルダで行う。日本語の名前の投稿を作り、NFC と NFD の両方の保存形で回す。
  cwebp は偽物（引数を記録して RIFF....WEBP の署名を書く）を PATH に置き、実物があれば1件だけ実物でも回す。

  rc の約束: 0 = 置いて読み直しも一致 / 1 = 検査で止めた（何も変えていない） / 2 = 引数・置き場・書き込みの誤り
"""
import hashlib
import json
import os
import shutil
import struct
import subprocess
import unicodedata
import zlib
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins" / "x-longpost-creator"
SCRIPTS = PLUGIN / "scripts"
DELIVER = SCRIPTS / "deliver-visual-assets.js"
SPEC_DATA = json.loads(
    (PLUGIN / "skills" / "run-x-visual-generate" / "references" / "visual-spec.json").read_text(encoding="utf-8")
)
TEMPLATE = PLUGIN / "assets" / "output-template.md"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="node が PATH に無い")

# 標準の4枚（1.9.0 で X投稿に貼る図解サムネイル x-hook を足した）。並びは deliver の stamp の振り方と同じ
KINDS = ("diagram", "x-thumb", "note-thumb", "x-hook")
assert list(KINDS) == SPEC_DATA["standardKinds"]
_NOTE = SPEC_DATA["kinds"]["note-thumb"]["delivery"]
# ラベル行は embed-visual-paths.js と同じく visual-spec.json から組む（寸法を試験に書かない）
LABELS = {
    "diagram": "図解",
    "x-thumb": f'Xサムネイル（{SPEC_DATA["kinds"]["x-thumb"]["ratio"]["label"]}）',
    "note-thumb": f'noteサムネイル（{_NOTE["width"]}×{_NOTE["height"]}px）',
    "x-hook": f'X投稿に貼る図解サムネイル（{SPEC_DATA["kinds"]["x-hook"]["ratio"]["label"]}）',
}
# 濁点（デ・ザ・ゲ）を含めて、NFC と NFD で違うバイトになる名前にする（含めないと NFD の試験が素通りする）
STEM = "投稿 - 2026-12-17 - 図解のデザインを差し替える（ゲスト回）"
assert unicodedata.normalize("NFD", STEM) != STEM
STAMP = 1765900000000
OFF_WHITE = (0xF8, 0xF3, 0xE6)

# 偽の cwebp。受け取った引数を記録し、-o の先へ RIFF....WEBP の署名と入力の中身を書く
# （入力の中身を足すので、違う画像からは違うバイトができる）。試験は PATH をこの偽物のフォルダだけに
# 絞るので、偽物の中で使う道具の PATH は自分で持つ
FAKE_CWEBP = """#!/bin/sh
PATH=/usr/bin:/bin
printf '%s\\n' "$*" >> "${0%/*}/cwebp-args.log"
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


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _draw(image_dir: Path, kind: str, level: int = 6) -> Path:
    """kind の寸法・背景を満たす最小の実 PNG を書く。level を変えると画素は同じでバイトだけ変わる。"""
    generation = SPEC_DATA["kinds"][kind]["generation"]
    width, height = generation["width"], generation["height"]
    is_thumb = SPEC_DATA["kinds"][kind]["palette"] == "thumbnail"
    color_type = 2 if is_thumb else 0
    pixel = bytes(OFF_WHITE) if is_thumb else b"\xff"

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + pixel * width for _ in range(height))
    path = image_dir / f"{kind}.png"
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, level))
        + chunk(b"IEND", b"")
    )
    return path


def _base_env() -> dict:
    return {k: v for k, v in os.environ.items() if not k.startswith("XLP_")}


def _record(image_dir: Path, kind: str) -> None:
    """目視の記録を本物の record-thumbnail-review.js で書く（項目は visual-spec.json の reviewChecks）。

    x-hook は配色こそサムネイルと同じだが目視の項目が違うので、palette でなく family で引く。
    """
    flags = []
    for flag in SPEC_DATA["reviewChecks"][SPEC_DATA["kinds"][kind]["family"]]:
        flags.extend([flag, "PASS"])
    proc = subprocess.run(
        [NODE, str(SCRIPTS / "record-thumbnail-review.js"), "--image-dir", str(image_dir), "--kind", kind, "--host", "codex", *flags],
        capture_output=True, text=True, env=_base_env(),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def _setup(tmp_path: Path, post_form: str = "NFC") -> SimpleNamespace:
    vault = tmp_path / "ボルト"
    post_dir = vault / "05_Project" / "X"
    extra = vault / "02_Configs" / "Extra"
    images = tmp_path / "work" / "images"
    bin_dir = tmp_path / "bin"
    for d in (post_dir, extra, images, bin_dir):
        d.mkdir(parents=True)
    post = post_dir / f"{unicodedata.normalize(post_form, STEM)}.md"
    post.write_text(TEMPLATE.read_text(encoding="utf-8") + "\n# Next Action\n- [ ] 図解\n", encoding="utf-8")
    for kind in KINDS:
        _draw(images, kind)
        _record(images, kind)
    fake = bin_dir / "cwebp"
    fake.write_text(FAKE_CWEBP, encoding="utf-8")
    fake.chmod(0o755)
    return SimpleNamespace(
        vault=vault, post_dir=post_dir, post=post, visual=post_dir / "_visual", extra=extra,
        images=images, bin=bin_dir, log=bin_dir / "cwebp-args.log", out=tmp_path / "deliver.json",
    )


def _env(path_dirs, **extra) -> dict:
    env = _base_env()
    env["PATH"] = os.pathsep.join(str(d) for d in path_dirs)
    env.update(extra)
    return env


def _deliver(c, *args, stamp=STAMP, post=None, env=None, drop=(), out=None):
    out = Path(out or c.out)
    if out.exists():
        out.unlink()
    base = {
        "--image-dir": str(c.images), "--post": str(post or c.post), "--visual-dir": str(c.visual),
        "--extra-dir": str(c.extra), "--out": str(out), "--stamp": str(stamp),
    }
    argv = [NODE, str(DELIVER)]
    for key, value in base.items():
        if key not in drop:
            argv += [key, value]
    proc = subprocess.run(argv + list(args), capture_output=True, text=True, env=env or _env([c.bin]))
    summary = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    return proc, summary


def _snapshot(root: Path) -> dict:
    """root の下のファイルを、名前（NFC にそろえる）→ sha256 で控える。"""
    if not root.exists():
        return {}
    return {
        unicodedata.normalize("NFC", str(p.relative_to(root))): _sha(p)
        for p in sorted(root.rglob("*")) if p.is_file()
    }


def _slot_line(post: Path, kind: str) -> str:
    lines = post.read_text(encoding="utf-8").split("\n")
    idx = [i for i, line in enumerate(lines) if line == LABELS[kind]]
    assert len(idx) == 1, f"ラベル行「{LABELS[kind]}」が {len(idx)} 回"
    return lines[idx[0] + 1]


def _is_webp(path: Path) -> bool:
    head = path.read_bytes()[:12]
    return head[:4] == b"RIFF" and head[8:12] == b"WEBP"


def _names(stamp: int, ext: str, count: int = len(KINDS)) -> list:
    return [f"{STEM}-{stamp + i}{ext}" for i in range(count)]


def _first_delivery(c) -> None:
    proc, summary = _deliver(c)
    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)


def _redraw_diagram(c) -> None:
    """図解を作り直したことにする（画素は同じでバイトだけ違う画像）。目視の記録も取り直す。"""
    before = _sha(c.images / "diagram.png")
    _draw(c.images, "diagram", level=1)
    assert _sha(c.images / "diagram.png") != before
    _record(c.images, "diagram")


# --------------------------------------------------------------------------
# 置けること
# --------------------------------------------------------------------------


def test_delivers_four_images_and_embeds_them(tmp_path):
    c = _setup(tmp_path)
    images_before = _snapshot(c.images)

    proc, summary = _deliver(c)

    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
    lines = proc.stdout.strip().splitlines()
    assert len(lines) == 1 and json.loads(lines[0]) == {"ok": True, "rc": 0, "out": str(c.out)}
    names = _names(STAMP, ".webp")
    assert sorted(unicodedata.normalize("NFC", n) for n in os.listdir(c.visual)) == sorted(names)
    for kind, name in zip(KINDS, names):
        assert _is_webp(c.visual / name)
        assert _slot_line(c.post, kind) == f"![[{name}]]"
    assert "- [ ] 図解" in c.post.read_text(encoding="utf-8")
    # 元の画像と目視の記録・添付先には触れない
    assert _snapshot(c.images) == images_before
    assert _snapshot(c.extra) == {}
    # cwebp は一時英字パスの入力と出力で回る（日本語パスを外部の道具へ渡さない）
    calls = c.log.read_text(encoding="utf-8").splitlines()
    assert len(calls) == len(KINDS) and all(ch.isascii() for call in calls for ch in call)
    assert summary["converter"]["tool"] == "cwebp"
    # 投稿の一時ファイルを残さない
    assert [n for n in os.listdir(c.post_dir) if n.endswith(".tmp")] == []


def test_resolves_places_from_vault_root_env(tmp_path):
    c = _setup(tmp_path)

    proc, summary = _deliver(c, drop=("--visual-dir", "--extra-dir"), env=_env([c.bin], XLP_VAULT_ROOT=str(c.vault)))

    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
    assert sorted(unicodedata.normalize("NFC", n) for n in os.listdir(c.visual)) == sorted(_names(STAMP, ".webp"))
    assert summary["extraDirSource"] == "XLP_VAULT_ROOT"
    assert _snapshot(c.extra) == {}


def test_places_png_as_is_when_cwebp_is_missing(tmp_path):
    c = _setup(tmp_path)
    empty = tmp_path / "empty-bin"
    empty.mkdir()

    proc, summary = _deliver(c, env=_env([empty]))

    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
    assert summary["converter"]["tool"] == "none"
    for kind, name in zip(KINDS, _names(STAMP, ".png")):
        # 目視した画像と同じバイトを置く
        assert _sha(c.visual / name) == _sha(c.images / f"{kind}.png")
        assert _slot_line(c.post, kind) == f"![[{name}]]"


@pytest.mark.skipif(shutil.which("cwebp") is None, reason="cwebp が PATH に無い")
def test_real_cwebp_writes_webp(tmp_path):
    c = _setup(tmp_path)

    proc, summary = _deliver(c, "--only", "diagram", env=_env([Path(shutil.which("cwebp")).parent]))

    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
    assert _is_webp(c.visual / f"{STEM}-{STAMP}.webp")


# --------------------------------------------------------------------------
# --replace: 前の画像を 旧/ へ移す
# --------------------------------------------------------------------------


def test_replace_moves_previous_image_to_old_dir(tmp_path):
    c = _setup(tmp_path)
    _first_delivery(c)
    old_name = f"{STEM}-{STAMP}.webp"
    old_sha = _sha(c.visual / old_name)
    thumbs_before = {kind: _slot_line(c.post, kind) for kind in ("x-thumb", "note-thumb")}
    _redraw_diagram(c)

    proc, summary = _deliver(c, "--only", "diagram", "--replace", stamp=STAMP + 100)

    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
    new_name = f"{STEM}-{STAMP + 100}.webp"
    assert _slot_line(c.post, "diagram") == f"![[{new_name}]]"
    assert _is_webp(c.visual / new_name) and _sha(c.visual / new_name) != old_sha
    assert not (c.visual / old_name).exists()
    assert _sha(c.visual / "旧" / old_name) == old_sha
    assert {kind: _slot_line(c.post, kind) for kind in ("x-thumb", "note-thumb")} == thumbs_before
    old = summary["items"][0]["old"]
    assert old["action"] == "move-to-old-dir" and old["verified"] is True


def test_replace_finds_old_image_saved_in_nfd(tmp_path):
    """前の画像が NFD の名前で保存されていても見つけて、保存されている形のまま 旧/ へ移す。"""
    c = _setup(tmp_path)
    _first_delivery(c)
    old_nfc = f"{STEM}-{STAMP}.webp"
    old_nfd = unicodedata.normalize("NFD", old_nfc)
    assert old_nfd != old_nfc
    data = (c.visual / old_nfc).read_bytes()
    (c.visual / old_nfc).unlink()
    (c.visual / old_nfd).write_bytes(data)
    _redraw_diagram(c)

    proc, summary = _deliver(c, "--only", "diagram", "--replace", stamp=STAMP + 100)

    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
    assert os.listdir(c.visual / "旧") == [old_nfd]
    assert old_nfc not in {unicodedata.normalize("NFC", n) for n in os.listdir(c.visual)}
    assert (c.visual / "旧" / old_nfd).read_bytes() == data


def test_replace_rolls_back_when_old_image_cannot_be_moved(tmp_path):
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        pytest.skip("root は書き込みの拒否を素通りする")
    c = _setup(tmp_path)
    _first_delivery(c)
    _redraw_diagram(c)
    old_dir = c.visual / "旧"
    old_dir.mkdir()
    before = _snapshot(c.vault)
    old_dir.chmod(0o555)
    try:
        proc, summary = _deliver(c, "--only", "diagram", "--replace", stamp=STAMP + 100)
    finally:
        old_dir.chmod(0o755)

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert summary["stoppedAt"] == "move-old"
    # 投稿は書く前の中身へ戻り、今回置いた画像は消え、前の画像は元の場所にある
    assert _snapshot(c.vault) == before


# --------------------------------------------------------------------------
# 上書きしない
# --------------------------------------------------------------------------


def test_second_delivery_without_replace_stops_and_changes_nothing(tmp_path):
    c = _setup(tmp_path)
    _first_delivery(c)
    before = _snapshot(c.vault)

    proc, summary = _deliver(c, stamp=STAMP + 100)

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert summary["stoppedAt"] == "slot"
    assert _snapshot(c.vault) == before


def test_replace_without_previous_embed_stops(tmp_path):
    """--replace は埋め込み済みの欄を替える指示。埋め込みの無い欄へ新しく置くことには使わない。"""
    c = _setup(tmp_path)
    before = _snapshot(c.vault)

    proc, summary = _deliver(c, "--only", "diagram", "--replace")

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert summary["stoppedAt"] == "slot"
    assert _snapshot(c.vault) == before


def test_replace_stops_when_old_dir_already_has_the_name(tmp_path):
    c = _setup(tmp_path)
    _first_delivery(c)
    old_name = f"{STEM}-{STAMP}.webp"
    (c.visual / "旧").mkdir()
    (c.visual / "旧" / old_name).write_bytes(b"older one")
    _redraw_diagram(c)
    before = _snapshot(c.vault)

    proc, summary = _deliver(c, "--only", "diagram", "--replace", stamp=STAMP + 100)

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert summary["stoppedAt"] == "old-name"
    assert _snapshot(c.vault) == before


@pytest.mark.parametrize("where", ["visual", "extra"])
def test_stops_when_the_name_already_exists(tmp_path, where):
    c = _setup(tmp_path)
    target = c.visual if where == "visual" else c.extra
    target.mkdir(parents=True, exist_ok=True)
    (target / f"{STEM}-{STAMP}.webp").write_bytes(b"keep me")
    before = _snapshot(c.vault)

    proc, summary = _deliver(c)

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert summary["stoppedAt"] == "name"
    assert _snapshot(c.vault) == before


# --------------------------------------------------------------------------
# --dry-run
# --------------------------------------------------------------------------


@pytest.mark.parametrize("replace", [False, True])
def test_dry_run_writes_nothing(tmp_path, replace):
    c = _setup(tmp_path)
    args = ["--dry-run"]
    if replace:
        _first_delivery(c)
        _redraw_diagram(c)
        args += ["--only", "diagram", "--replace"]
    before = _snapshot(c.vault)

    proc, summary = _deliver(c, *args, stamp=STAMP + 100)

    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
    assert summary["dryRun"] is True
    assert _snapshot(c.vault) == before
    if replace:
        assert summary["items"][0]["old"]["action"] == "move-to-old-dir"
        assert summary["items"][0]["new"]["name"] == f"{STEM}-{STAMP + 100}.webp"
        assert not (c.visual / "旧").exists()
    else:
        assert [item["name"] for item in summary["items"]] == _names(STAMP + 100, ".webp")
        assert not c.visual.exists()


# --------------------------------------------------------------------------
# 目視した画像と違うバイトは置かない
# --------------------------------------------------------------------------


def test_stops_when_image_changed_after_review(tmp_path):
    c = _setup(tmp_path)
    _draw(c.images, "diagram", level=1)  # 目視の記録を取り直さない
    before = _snapshot(c.vault)

    proc, summary = _deliver(c)

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert summary["stoppedAt"] == "precheck"
    assert any("diagram" in problem for problem in summary["problems"])
    assert _snapshot(c.vault) == before


RECEIPT_PROBE = """
const fs = require("fs");
const crypto = require("crypto");
const m = require(process.argv[1]);
const dir = process.argv[2];
const sha = (p) => crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
const png = dir + "/diagram.png";
const out = {};
out.same = m.receiptCheck(dir, "diagram", sha(png));
out.copyDiffers = m.receiptCheck(dir, "diagram", "0".repeat(64));
fs.appendFileSync(png, Buffer.from([0]));
out.imageChanged = m.receiptCheck(dir, "diagram", sha(png));
process.stdout.write(JSON.stringify(out));
"""


def test_receipt_check_binds_review_to_current_image_and_converted_copy(tmp_path):
    """前検査（embed-visual-paths.js）が先に捕まえる場合でも、納品側の照合が単独で効くことを確かめる。"""
    c = _setup(tmp_path)

    proc = subprocess.run([NODE, "-e", RECEIPT_PROBE, str(DELIVER), str(c.images)], capture_output=True, text=True)

    assert proc.returncode == 0, proc.stdout + proc.stderr
    result = json.loads(proc.stdout)
    assert result["same"]["ok"] is True
    assert result["copyDiffers"]["ok"] is False and "写し" in result["copyDiffers"]["reason"]
    assert result["imageChanged"]["ok"] is False and "sha256" in result["imageChanged"]["reason"]


# --------------------------------------------------------------------------
# NFD の名前の投稿
# --------------------------------------------------------------------------


@pytest.mark.parametrize("given_form", ["NFC", "NFD"])
def test_post_saved_in_nfd_is_found_and_keeps_its_name(tmp_path, given_form):
    c = _setup(tmp_path, post_form="NFD")
    stored = unicodedata.normalize("NFD", STEM) + ".md"
    assert os.listdir(c.post_dir) == [stored]
    given = c.post_dir / f"{unicodedata.normalize(given_form, STEM)}.md"

    proc, summary = _deliver(c, post=given)

    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
    # 投稿は1本のまま、保存されている NFD の名前も変えない
    assert sorted(n for n in os.listdir(c.post_dir) if n.endswith(".md")) == [stored]
    # 置く画像の名前と埋め込みは NFC にそろえる
    names = _names(STAMP, ".webp")
    assert sorted(os.listdir(c.visual)) == sorted(names)
    for kind, name in zip(KINDS, names):
        assert _slot_line(c.post_dir / stored, kind) == f"![[{name}]]"


# --------------------------------------------------------------------------
# 引数と置き場
# --------------------------------------------------------------------------


@pytest.mark.parametrize("drop", ["--extra-dir", "--visual-dir"])
def test_unresolved_place_stops_with_rc2(tmp_path, drop):
    c = _setup(tmp_path)
    before = _snapshot(c.vault)

    proc, summary = _deliver(c, drop=(drop,))

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert summary["rc"] == 2 and summary["reason"]
    assert _snapshot(c.vault) == before


@pytest.mark.parametrize(
    "extra",
    [
        ["--only", "diagram,diagram"],
        ["--only", "diagram,banner"],
        ["--quality", "101"],
        ["--replace", "--bogus"],
    ],
)
def test_bad_arguments_stop_with_rc2(tmp_path, extra):
    c = _setup(tmp_path)
    before = _snapshot(c.vault)

    proc, summary = _deliver(c, *extra)

    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert summary["rc"] == 2
    assert _snapshot(c.vault) == before


def test_bad_stamp_and_md_out_stop_with_rc2(tmp_path):
    c = _setup(tmp_path)
    proc, summary = _deliver(c, stamp="123")
    assert proc.returncode == 2 and summary["rc"] == 2

    md_out = tmp_path / "deliver.md"
    proc, summary = _deliver(c, out=md_out)
    assert proc.returncode == 2
    assert not md_out.exists()
    lines = proc.stdout.strip().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["ok"] is False
    assert not c.visual.exists()


# --------------------------------------------------------------------------
# 1.9.0 より前の投稿（X投稿に貼る図解サムネイルの欄が無い）
# --------------------------------------------------------------------------
# 1.9.0 で雛形に4つ目の欄「X投稿に貼る図解サムネイル（16:9）」を足した。それより前に作った投稿には
# この欄が無い。deliver はその投稿へも x-hook を置けて、置いた後の形は新しい雛形へ置いたときと同じになる。


def _drop_hook_slot(post: Path) -> None:
    """投稿から x-hook の欄（ラベル行と、その後の空行2つ）を消して、1.9.0 より前の雛形の形にする。"""
    lines = post.read_text(encoding="utf-8").split("\n")
    idx = [i for i, line in enumerate(lines) if line == LABELS["x-hook"]]
    assert len(idx) == 1, f"ラベル行「{LABELS['x-hook']}」が {len(idx)} 回"
    i = idx[0]
    assert lines[i + 1] == "" and lines[i + 2] == "", "雛形の x-hook の欄の後ろが空行2つでない"
    del lines[i:i + 3]
    post.write_text("\n".join(lines), encoding="utf-8")
    assert LABELS["x-hook"] not in post.read_text(encoding="utf-8")


def _item(summary: dict, kind: str) -> dict:
    found = [item for item in summary["items"] if item["kind"] == kind]
    assert len(found) == 1, f"items に {kind} が {len(found)} 件"
    return found[0]


def _lines_from_note(post: Path) -> list:
    """note の欄のラベル行から、次の見出し（# Idea Compass）までの行。"""
    lines = post.read_text(encoding="utf-8").split("\n")
    start = lines.index(LABELS["note-thumb"])
    end = lines.index("# Idea Compass", start)
    return lines[start:end + 1]


def test_pre_190_post_gets_hook_slot_and_ends_like_new_template(tmp_path):
    new = _setup(tmp_path / "new")
    old = _setup(tmp_path / "old")
    _drop_hook_slot(old.post)

    proc_new, summary_new = _deliver(new)
    proc_old, summary_old = _deliver(old)

    assert proc_new.returncode == 0, proc_new.stdout + proc_new.stderr + json.dumps(summary_new, ensure_ascii=False)
    assert proc_old.returncode == 0, proc_old.stdout + proc_old.stderr + json.dumps(summary_old, ensure_ascii=False)
    # 新しい雛形は空いた欄へ入れ、古い投稿は note の欄の後ろへ欄ごと足す
    assert _item(summary_new, "x-hook")["action"] == "replace-blank"
    assert _item(summary_old, "x-hook")["action"] == "add-slot"
    assert _item(summary_old, "x-hook")["anchorLabel"] == LABELS["note-thumb"]
    # 置いた後の投稿は、新しい雛形へ置いたものと1字も違わない
    assert old.post.read_text(encoding="utf-8") == new.post.read_text(encoding="utf-8")
    for kind, name in zip(KINDS, _names(STAMP, ".webp")):
        assert _slot_line(old.post, kind) == f"![[{name}]]"


def test_pre_190_post_takes_three_images_then_hook_later(tmp_path):
    c = _setup(tmp_path)
    _drop_hook_slot(c.post)

    # 4つ目の欄が無いまま、今までの3枚は今まで通り置ける（x-hook の欄は勝手に足さない）
    proc, summary = _deliver(c, "--only", "diagram,x-thumb,note-thumb")
    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
    assert LABELS["x-hook"] not in c.post.read_text(encoding="utf-8")

    # 後から x-hook だけを置くと、note の欄の後ろへ欄ごと足す
    proc, summary = _deliver(c, "--only", "x-hook", stamp=STAMP + 10)
    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
    assert _item(summary, "x-hook")["action"] == "add-slot"
    hook_name = f"{STEM}-{STAMP + 10}.webp"
    assert _slot_line(c.post, "x-hook") == f"![[{hook_name}]]"
    assert _lines_from_note(c.post) == [
        LABELS["note-thumb"], f"![[{STEM}-{STAMP + 2}.webp]]", "",
        LABELS["x-hook"], f"![[{hook_name}]]", "",
        "# Idea Compass",
    ]

    # 足した欄は、次からは普通の欄として --replace で差し替えられる
    _draw(c.images, "x-hook", level=1)
    _record(c.images, "x-hook")
    proc, summary = _deliver(c, "--only", "x-hook", "--replace", stamp=STAMP + 20)
    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
    assert _slot_line(c.post, "x-hook") == f"![[{STEM}-{STAMP + 20}.webp]]"
    assert (c.visual / "旧" / hook_name).exists()
    assert c.post.read_text(encoding="utf-8").count(LABELS["x-hook"]) == 1


def test_pre_190_post_hook_before_note_delivery_ends_like_new_template(tmp_path):
    """note がまだ置かれていない古い投稿へ x-hook を先に置き、後から note を置いても、雛形と同じ形になる。"""
    new = _setup(tmp_path / "new")
    old = _setup(tmp_path / "old")
    _drop_hook_slot(old.post)

    for c in (new, old):
        proc, summary = _deliver(c, "--only", "x-hook", stamp=STAMP + 3)
        assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
        proc, summary = _deliver(c, "--only", "diagram,x-thumb,note-thumb")
        assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)

    assert old.post.read_text(encoding="utf-8") == new.post.read_text(encoding="utf-8")


def test_pre_190_post_replace_hook_stops_without_changes(tmp_path):
    """欄の無い投稿に --replace は使えない（差し替える物が無い）。何も変えずに止める。"""
    c = _setup(tmp_path)
    _drop_hook_slot(c.post)
    before = _snapshot(c.vault)

    proc, summary = _deliver(c, "--only", "x-hook", "--replace")

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert summary["stoppedAt"] == "slot"
    assert any(LABELS["x-hook"] in problem for problem in summary["problems"])
    assert _snapshot(c.vault) == before


def test_hook_stops_when_note_slot_is_also_missing(tmp_path):
    """足す位置（note の欄）も無い投稿には、欄を推測で足さない。何も変えずに止める。"""
    c = _setup(tmp_path)
    _drop_hook_slot(c.post)
    c.post.write_text(
        c.post.read_text(encoding="utf-8").replace(LABELS["note-thumb"] + "\n", "", 1), encoding="utf-8",
    )
    assert LABELS["note-thumb"] not in c.post.read_text(encoding="utf-8")
    before = _snapshot(c.vault)

    proc, summary = _deliver(c, "--only", "x-hook")

    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert summary["stoppedAt"] == "precheck"
    assert [p["reason"] for p in summary["precheck"]["problems"]] == ["slot-missing"]
    assert _snapshot(c.vault) == before


def test_new_post_keeps_blank_hook_slot_when_only_three_images_are_delivered(tmp_path):
    """4つ目の欄があっても、x-hook を置かない回はその欄を空のまま残す（3枚だけの回は今まで通り）。"""
    c = _setup(tmp_path)

    proc, summary = _deliver(c, "--only", "diagram,x-thumb,note-thumb")

    assert proc.returncode == 0, proc.stdout + proc.stderr + json.dumps(summary, ensure_ascii=False)
    assert [item["kind"] for item in summary["items"]] == ["diagram", "x-thumb", "note-thumb"]
    assert _slot_line(c.post, "x-hook") == ""
    assert c.post.read_text(encoding="utf-8").count(LABELS["x-hook"]) == 1
