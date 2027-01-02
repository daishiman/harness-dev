#!/usr/bin/env python3
# /// script
# name: build-plugin-release
# purpose: Detect changed plugins by content fingerprint, bump versions, regenerate the local marketplace, and drive `claude plugin update`.
# inputs:
#   - argv: --check, --install, --only, --dry-run, --project-dir, --scope, --quiet-period, --lock
#   - fs: plugins/*/**, marketplaces/local/plugin-fingerprints.json
# outputs:
#   - fs: plugins/*/.claude-plugin/plugin.json (version), plugins/*/CHANGELOG.md (節), marketplaces/local/**
#   - stdout: 変更検出 / bump / install の要約
# contexts: [A]
# network: false  (--install 時のみ claude CLI がローカル marketplace を読む。外部通信はしない)
# write-scope: plugins/*/.claude-plugin/plugin.json, plugins/*/.codex-plugin/plugin.json,
#              plugins/*/CHANGELOG.md, plugins/*/plugin-composition.yaml,
#              DERIVED_VERSION_SURFACES で宣言した installers/doc/**,
#              .agents/plugins/marketplace.json, .claude-plugin/marketplace.json,
#              marketplaces/local, config-version-lock.json, --lock で指定した lock file
# dependencies: []
# requires-python: ">=3.10"
# ///
"""harness の編集を install 済み plugin へ届けるための release 駆動 script。

解こうとしている問題
--------------------
marketplace install は **version 単位の copy** である。実測 (2026-08-11):

  ~/.claude/plugins/cache/harness-local/<name>/<version>/  に実ファイル 539 件、symlink 0 件
  installed_plugins.json に gitCommitSha が固定される

つまりキャッシュのディレクトリ名が version そのものなので、**version を据え置いたまま
中身だけ直しても Claude Code には「同じ版」に見え、取り直す理由が無い**。
「harness を直したのに挙動が変わらない」の唯一の原因はこれである。

symlink projection (実体参照ゆえ即反映) を廃止して install へ一本化した以上、
version を上げ忘れることが即「反映されない」に直結する。人間の規律に頼ると必ず
漏れるので、**内容が変わったこと自体を機械が検出して version を進める**。

三つの状態を一致させ続ける
--------------------------
    plugins/<name>/**            内容 (真の SSOT)
    plugin.json の version       内容に対する識別子
    ~/.claude/plugins/cache/**   version で引かれた copy

`plugin-fingerprints.json` は 1 番目と 2 番目の対応表である。内容の hash と、その
hash が記録されたときの version を持つ。内容 hash が変わったのに version が同じなら
「上げ忘れ」であり、`--check` が exit 1 で落とす (CI ゲート)。引数なしで実行すれば
version を進めて対応表を書き直し、ローカル marketplace まで再生成する。
記録か bump の対象に version が空 (空白だけ・文字列でないものを含む) の plugin が
あれば、`--check` でも書き込みでも何もせず exit 2 で止める。

3 番目は `claude plugin update` が担う。`--install` はそれを CLI で駆動する:

    claude plugin marketplace update harness-local   # カタログ再読込
    claude plugin update <name> --scope <s>          # 新 version を copy

`<s>` は既定では install 済み copy が実際に居る scope (installed_plugins.json が持つ
`scope`) をそのまま使う。install-local-plugins.py が `--scope user` で入れるため実態は
user だが、そこを project と決め打ちしていた頃は全件が「入っていない」で exit 1 になり、
`--install` が一度も成功しなかった。`--scope` を明示すればその scope だけに絞れる。

なぜ git commit hash を使わないのか
-----------------------------------
未 commit の作業ツリーでも成立させたいため。install が見るのは作業ツリーの実体
(`marketplaces/local/plugins -> ../../plugins` 経由) であって commit ではないので、
判定基準も作業ツリーの内容でなければ嘘になる。

fingerprint から除外するもの
----------------------------
`__pycache__` / `.pytest_cache` / `.DS_Store` / `.build` / `node_modules`。
いずれも実行の副産物で、内容が変わっても plugin の振る舞いは変わらない。ここを
含めると「pytest を回しただけで version が上がる」ノイズになる。
加えて plugin 直下の `CHANGELOG.md`。これは副産物ではなく、**採番の入力でもあり
出力でもあるため含めると不動点が存在しない**という別の理由による (詳細は
`EXCLUDED_ROOT_FILE_NAMES` のコメント)。
逆に `tests/` は **含める**。install は tests/ ごと copy しており、除外すると
「copy される内容」と fingerprint がずれて対応表としての意味が消えるためである。
"""

from __future__ import annotations

import argparse
import datetime
import fcntl
import hashlib
import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
PLUGINS_DIR = ROOT / "plugins"
LOCAL_MARKETPLACE_DIR = ROOT / "marketplaces" / "local"
FINGERPRINTS = LOCAL_MARKETPLACE_DIR / "plugin-fingerprints.json"
PUBLIC_MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
MARKETPLACE_NAME = "harness-local"

EXCLUDED_DIR_NAMES = frozenset(
    {"__pycache__", ".pytest_cache", ".build", "node_modules", ".git"}
)
EXCLUDED_FILE_NAMES = frozenset({".DS_Store"})

# plugin ツリーの中に落ちてくるが plugin の中身ではないもの。plugin ディレクトリを
# cwd にしてセッションを回すと .claude/handoff/<timestamp>.md が書かれる。これを
# 内容に数えると「作業した」だけで version が上がり、誰も待っていない版が
# 1 時間ごとに増える。ディレクトリ名だけの除外 (EXCLUDED_DIR_NAMES) では
# "handoff" という一般名を全階層で消してしまうため、相対パスの前方一致で絞る。
EXCLUDED_RELPATH_PREFIXES = (".claude/handoff/",)

# harness-creator の SessionEnd hook (hooks/aggregate-evals.py → skills/
# run-skill-rubric-governance/scripts/aggregate-evals.py) が、session を終えるたびに
# skills/run-skill-rubric-governance/proposals/<today>-rubric-update.md を upsert する。
# .claude/handoff/ とまったく同じ形で、「セッションを終えた」だけで fingerprint が動く。
# 実測 (2026-10-11 06:11): この 1 ファイルだけで harness-creator 1.4.46 が changed に
# なり --check が rc=1。退避すると rc=0 に戻った。
#
# ただしこのディレクトリは機械の置き場ではなく、**人が書いた提案も同居する**。
# 実測 (2026-10-11 06:16): 27 件中 25 件が自動生成、2 件
# (2026-08-14-pg001-reg001-text-fix.md / 2026-10-09-ja-heading-alias.md) が手書きで、
# 後者は governance-log.jsonl が rubric 1.4.0 採番の根拠として参照する監査記録である。
# ディレクトリ名やパス前方一致で丸ごと除外すると、**その監査記録を後から書き換えても
# 削除しても --check が黙って通る**ようになる。そこで除外は、生成器が自分で本文へ書く
# marker 行を持つファイルだけに絞る (パスだけでは機械と人を分けられない)。
#
# 受け入れる副作用: 自動生成ドラフトの追加・更新・削除は bump を起こさない。内容は
# eval-log の集計であって plugin の実行時の振る舞いではないので挙動は変わらないが、
# 「過去の自動ドラフトを後から書き換えた」は本検査では見えなくなる。
#
# 2026-10-12: 根本策として生成器の書き先を plugin の外
# ($CLAUDE_PROJECT_DIR/.claude/state/harness-creator/proposals/) へ移し、旧書き先の
# *-rubric-update.md は .gitignore で追跡外にした。この除外は、手元に残った旧生成物と
# 古い版の hook が書くものへの防御として残す。marker は生成器の _GENERATED_MARKER と
# 一致させる (tests/scripts-root/test_root__build_plugin_release.py が照合する)。
GENERATED_PROPOSAL_RELPATH_PREFIXES = (
    "skills/run-skill-rubric-governance/proposals/",
)
GENERATED_PROPOSAL_MARKER = "aggregate-evals.py により自動生成された"


def _is_generated_proposal(path: pathlib.Path) -> bool:
    """生成器が書く marker 行の有無で、機械生成ドラフトと手書き提案を分ける。

    読めなかったものは手書き扱い (= fingerprint に含める)。判定できないものを黙って
    除外側へ寄せると、検査が弱くなる方向へ fail-open するため。
    """
    try:
        return GENERATED_PROPOSAL_MARKER in path.read_text(
            encoding="utf-8", errors="replace"
        )
    except OSError:
        return False

# plugin 直下の CHANGELOG.md。**bump の入力でも出力でもあるため、含めると
# 不動点が存在しなくなる**。write_version() は 5 面 (.claude-plugin /
# .codex-plugin / 公開 marketplace / plugin-composition.yaml / CHANGELOG) に書き、
# _run() は status=="changed" に対して必ず next_version() を呼ぶので「bump せずに
# 台帳だけ更新する」経路が無い。CHANGELOG を内容に数えると、節を足した書き込み自体が
# fingerprint を動かして次回の「上げ忘れ」になり、解消には bump が要り、bump すると
# また節が足されて fingerprint が動く — どこにも落ち着かない。実際に
# x-longpost-creator で踏み、「版数を先に見出しへ書いてから bump を 1 回」で手で
# 抜けた。ここを除外することで、採番と同じ工程で CHANGELOG へ書き戻せる。
#
# 版数整合の検査は無力化しない。fingerprint は「配布内容が変わったか」の検知で
# あって版数整合の検査ではなく、整合は CHANGELOG と plugin.json を直接読む別の
# 検査が見ている (tests/scripts-plugins/test_plugins__changelog_version_parity.py が
# CHANGELOG を持つ plugin 全件を対象にする。対象 0 件での空振りは下限 assert で
# 潰してある)。
#
# 受け入れる副作用: **CHANGELOG だけの修正は install 済み copy へ届かなくなる**。
# fingerprint が動かないので bump されず、キャッシュは前の版の CHANGELOG を持ち
# 続ける。CHANGELOG は実行時に読まれないので挙動は変わらないが、install 済み
# plugin の CHANGELOG を最新にしたい場合は、本体の変更に相乗りさせるか手で
# plugin.json の版を上げる (status が released になり採番を尊重して記録される。
# その経路でも write_version() を通るので節は追従する)。
#
# 除外は **plugin 直下の 1 件だけ**に限る。全階層で名前一致にすると
# plugins/harness-creator/skills/ref-skill-design-rubric/references/CHANGELOG.md
# のような、skill が reference として読む実コンテンツを取りこぼす。
EXCLUDED_ROOT_FILE_NAMES = frozenset({"CHANGELOG.md"})


def is_excluded(plugin_dir: pathlib.Path, path: pathlib.Path) -> bool:
    rel = path.relative_to(plugin_dir)
    if any(part in EXCLUDED_DIR_NAMES for part in rel.parts):
        return True
    if path.name in EXCLUDED_FILE_NAMES:
        return True
    if len(rel.parts) == 1 and rel.name in EXCLUDED_ROOT_FILE_NAMES:
        return True
    relposix = rel.as_posix()
    if relposix.startswith(GENERATED_PROPOSAL_RELPATH_PREFIXES):
        return _is_generated_proposal(path)
    return relposix.startswith(EXCLUDED_RELPATH_PREFIXES)


# ── plugin 走査 ────────────────────────────────────────────────────


def iter_plugins() -> list[pathlib.Path]:
    """plugins/ 実体を起点に走査する。marketplace.json を起点にすると、
    まだ載っていない新 plugin を無音で取りこぼす。"""
    return sorted(
        d
        for d in PLUGINS_DIR.iterdir()
        if (d / ".claude-plugin" / "plugin.json").is_file()
    )


def manifest_path(plugin_dir: pathlib.Path) -> pathlib.Path:
    return plugin_dir / ".claude-plugin" / "plugin.json"


def read_version(plugin_dir: pathlib.Path) -> str:
    return json.loads(manifest_path(plugin_dir).read_text(encoding="utf-8"))["version"]


def is_blank_version(version: object) -> bool:
    """version が文字列でないか、空・空白だけなら True。

    空の version を書くと plugin.json・marketplace・CHANGELOG の節・派生面がすべて
    空の版で揃い、キャッシュ名も空になる。採番 (next_version) を通らない `new` /
    `released` の行はそのまま書き込まれるので、書き込む前にここで止める。
    """
    return not (isinstance(version, str) and version.strip())


def _blank_version_message(name: str, version: object) -> str:
    return (
        f"[build-plugin-release] {name}: version が空か文字列でない ({version!r})。"
        "plugin.json に major.minor.patch を書くこと"
    )


def write_version(plugin_dir: pathlib.Path, version: str) -> None:
    """version の値だけを原文置換する。

    json.loads → json.dumps で往復させると整形が正規化され、`"author": {"name": ...}`
    のような 1 行記法が展開されて無関係な行まで差分に乗る (実測で確認)。
    fingerprint は内容 hash なので、その巻き添え整形自体が「変更」として次回の
    bump を誘発し、bump が bump を呼ぶ。だから原文には触らず値だけ差し替える。

    空の version は書かない (exit 2)。呼び出し側の _run も事前に止めるが、
    関数を直接呼ぶ経路でも派生面へ空の版を広げない。
    """
    if is_blank_version(version):
        print(_blank_version_message(plugin_dir.name, version), file=sys.stderr)
        raise SystemExit(2)
    path = manifest_path(plugin_dir)
    text = path.read_text(encoding="utf-8")
    current = json.loads(text)["version"]
    pattern = re.compile(
        r'("version"\s*:\s*)"' + re.escape(current) + r'"'
    )
    replaced, count = pattern.subn(lambda m: f'{m.group(1)}{json.dumps(version)}', text, count=1)
    if count != 1:
        raise SystemExit(
            f"[build-plugin-release] {path} の version 行を一意に特定できない"
        )
    path.write_text(replaced, encoding="utf-8")
    sync_public_marketplace_version(plugin_dir.name, version)
    sync_codex_manifest_version(plugin_dir, version)
    sync_plugin_composition_version(plugin_dir, version)
    sync_changelog_section(plugin_dir, version)
    sync_derived_version_surfaces(plugin_dir, version)


# ── CHANGELOG 追従 ─────────────────────────────────────────────────

# plugin 直下 CHANGELOG の見出しのうち「版の節」と読めるもの。
# 読む側 (latest_changelog_version) と書く側 (sync_changelog_section) が同じ式を使う。
# 形が違うと、書いた節が読まれないという最も静かな壊れ方をする。
_CHANGELOG_VERSION_HEADING_RE = re.compile(r"^##\s*\[?v?(\d+\.\d+\.\d+[^\]\s]*)")


def latest_changelog_version(changelog_path: pathlib.Path) -> str | None:
    """CHANGELOG 先頭の版数を返す。repo 内で CHANGELOG の版数を読む口はここ 1 つ。

    見出しの書式 (`## [1.2.3] - date` / `## v1.2.3` / `## 1.2.3 — date` など) に
    依存しない。版の形をしていない見出し (`## [Unreleased]` など) は飛ばす。
    別の正規表現を立てると、その書式で書いた plugin だけが検査に当たり、当たらない
    書式へ逃げる圧力になる。
    """
    try:
        lines = changelog_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    for line in lines:
        match = _CHANGELOG_VERSION_HEADING_RE.match(line)
        if match:
            return match.group(1)
    return None


def _changelog_section_format(lines: list[str]) -> tuple[bool, str]:
    """既存の版見出しから (角括弧を使うか, 日付前のダッシュ) を読み取る。

    書式は plugin ごとに実際に割れている (2026-10-10 22:26 実測):
        `## [0.2.0] - 2026-07-11`   extract-system-blueprint / skill-intake
        `## 0.8.0 - 2026-10-10`     ubm-goal-setting
        `## 1.3.5 — 2026-10-10`     x-longpost-creator (em dash)
    どれかへ揃えさせるのではなく、その plugin の書き方を踏襲する。揃えさせると
    既存の全節を書き換えることになり、履歴の原文を機械が改変する。

    版見出しが 1 つも無い場合 (実測: prompt-creator は `## [Unreleased]` だけで
    版の節が無く、読む側は None を返す) は Keep a Changelog の表記
    `## [X.Y.Z] - YYYY-MM-DD` を既定にする。repo 内の 6 件中 2 件がこの形で最多かつ、
    読む側の正規表現が明示的に角括弧を許容している形でもある。
    """
    for line in lines:
        match = _CHANGELOG_VERSION_HEADING_RE.match(line)
        if not match:
            continue
        bracketed = line.lstrip("#").strip().startswith("[")
        dash = "—" if "—" in line else "-"
        return bracketed, dash
    return True, "-"


def _changelog_insertion_index(lines: list[str]) -> int:
    """新しい節を挿し込む行番号を決める。

    `## [Unreleased]` が先頭の h2 なら **その節の下**へ入れる。Keep a Changelog の
    通例であると同時に、読む側 (`latest_changelog_version`) が
    版の形をしていない見出しを飛ばして次へ進むことを実測で確かめてあるため
    (2026-10-10 22:26: `## [Unreleased]` の下に `## [1.0.0]` を置いた probe が
    "1.0.0" を返した)。Unreleased の上へ入れると Unreleased が未リリース分でなく
    なり、下へ入れても検査は通る。だから通例を崩す理由が無い。

    飛ばすのは **先頭の 1 つだけ**にする。prompt-creator には `## [Unreleased]` が
    2 つあり (2 つ目は 2026-05-24 の、版へ昇格しないまま残ったもの)、Unreleased を
    全部飛ばすと新しい節が古い節より下へ回って新旧の順序が壊れる。
    """
    h2 = [i for i, line in enumerate(lines) if line.startswith("## ")]
    if not h2:
        return len(lines)
    if "Unreleased" in lines[h2[0]]:
        return h2[1] if len(h2) > 1 else len(lines)
    return h2[0]


def sync_changelog_section(plugin_dir: pathlib.Path, version: str) -> None:
    """配っている版の節が CHANGELOG に在る状態を保つ。

    CHANGELOG は版数整合検査の **入力**でありながら、採番の出力ではなかった。
    その結果 bump のたびに CHANGELOG だけが 1 版遅れ、2026-10-10 22:26 の実測では
    CHANGELOG を持つ 6 plugin が 6 件とも plugin.json とズレていた。遅れを人手で
    追いかける規律に頼ると漏れるので、採番と同じ工程で節を足す。

    守りたい不変条件は **「配っている版の節が CHANGELOG にある」ことだけ**で、
    全履歴の網羅ではない。だから既存の履歴の穴 (実測: extract-system-blueprint は
    0.2.0 の次が 0.2.16) は埋めない。埋めるには存在しない 15 版ぶんの変更内容を
    創作するほかなく、それは台帳を嘘で満たす行為である。穴が開いていることは
    「その間の版について記述が無い」という正しい情報を伝えている。

    本文も同じ理由で中身を創作しない。この script が知っているのは「内容が変わった」
    ことだけで、何がどう変わったかは知らない。自動採番で作られた版であること自体を
    書き、記述が未記入であることを明示する。

    CHANGELOG を持たない plugin では何もしない。`--check` はこの経路を通らない
    (write_version を呼ばない) ので、検査に副作用は出ない。
    """
    path = plugin_dir / "CHANGELOG.md"
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    # 冪等。既に当該版の節があれば触らない。手で中身を書いた節を
    # 自動生成の placeholder で上書きしないためでもある。
    for line in lines:
        match = _CHANGELOG_VERSION_HEADING_RE.match(line)
        if match and match.group(1) == version:
            return

    bracketed, dash = _changelog_section_format(lines)
    label = f"[{version}]" if bracketed else version
    today = datetime.date.today().isoformat()
    section = [
        f"## {label} {dash} {today}",
        "",
        "- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。",
        "",
    ]

    index = _changelog_insertion_index(lines)
    updated = lines[:index] + section + lines[index:]
    path.write_text("\n".join(updated).rstrip("\n") + "\n", encoding="utf-8")


# ── 版数を埋めた派生成果物 ─────────────────────────────────────────

# 版数や実数を本文へ埋めた成果物の宣言。(plugin 名, ROOT 相対パス, 探す正規表現,
# 書き込む文面) の 4 つ組で、文面は `_plugin_facts()` の値で format される。
#
# CHANGELOG と同じ非対称がここにもある。これらは版数を **入力**にしながら bump の
# **出力**ではなかったので、bump のたびに 1 版遅れて検査が赤くなる。実測
# (2026-10-10 22:19 の bump 後): installers/doc/harness-creator-完全解剖.md が 1.4.45 のまま
# 残り tests/test_harness_creator_dissection_doc.py が落ちた。手で直しても次の bump で
# また古くなるので、採番と同じ工程で書き直す。
#
# **同じ形の成果物が増えたら、ここへ 1 行足すだけで追従する。** bump 経路の側に
# plugin 名を直書きしないのはそのためで、追従の対象が宣言として 1 箇所に並ぶ。
#
# 数え方は検査側 (tests/test_harness_creator_dissection_doc.py) と同じにする。実測
# (2026-10-10 22:40) で skills=32 / agents=8 / commands=6、検査側は
# `skills/*/SKILL.md` の存在数・`agents/*.md`・`commands/*.md` の glob 件数で数えて
# おり、`_plugin_facts()` はそれと同じ数え方を持つ。別の数え方にすると、追従した
# つもりの値で検査が落ちる。
#
# CHANGELOG と違って fingerprint の不動点問題は起きない。これらは `plugins/` の外
# (`installers/doc/` 配下) にあり、どの plugin の内容にも数えられていないため、書き換えても
# fingerprint は動かない。
DERIVED_VERSION_SURFACES: tuple[tuple[str, str, str, str], ...] = (
    (
        "harness-creator",
        "installers/doc/harness-creator-完全解剖.md",
        r"version \S+ / skills \d+ \+ agents \d+ \+ commands \d+",
        "version {version} / skills {skills} + agents {agents} + commands {commands}",
    ),
    (
        "harness-creator",
        "installers/doc/harness-creator-完全解剖.md",
        r"\d+ 個の skill 名",
        "{skills} 個の skill 名",
    ),
)


def _plugin_facts(plugin_dir: pathlib.Path, version: str) -> dict[str, object]:
    """宣言の文面へ差し込める実数。検査側と同じ数え方で数える。"""
    skills = plugin_dir / "skills"
    return {
        "version": version,
        "skills": (
            sum((d / "SKILL.md").is_file() for d in skills.iterdir())
            if skills.is_dir() else 0
        ),
        "agents": len(list((plugin_dir / "agents").glob("*.md"))),
        "commands": len(list((plugin_dir / "commands").glob("*.md"))),
    }


def sync_derived_version_surfaces(plugin_dir: pathlib.Path, version: str) -> None:
    """宣言された派生成果物の埋め込み値を実数へ書き直す。

    正規表現が 1 件も当たらなければ **握り潰さず止める**。ここを黙って通すと、
    成果物側の文面を書き換えた拍子に追従が静かに止まり、次の bump から検査だけが
    赤くなる — 追従の仕組みが在るのに効いていない、という最も分かりにくい状態に
    なる。宣言とファイルの食い違いは宣言を直すべき事象なので、その場で見える形に
    する。
    """
    facts = None
    for name, relative, pattern, template in DERIVED_VERSION_SURFACES:
        if name != plugin_dir.name:
            continue
        path = ROOT / relative
        if not path.exists():
            raise SystemExit(
                f"[build-plugin-release] 宣言された派生成果物 {relative} が無い。"
                "DERIVED_VERSION_SURFACES の宣言を直すこと"
            )
        if facts is None:
            facts = _plugin_facts(plugin_dir, version)
        text = path.read_text(encoding="utf-8")
        replaced, count = re.subn(pattern, template.format(**facts), text)
        if count == 0:
            raise SystemExit(
                f"[build-plugin-release] {relative} で {pattern!r} が 1 件も当たらない。"
                "成果物の文面か DERIVED_VERSION_SURFACES の宣言が食い違っている"
            )
        if replaced != text:
            path.write_text(replaced, encoding="utf-8")


def sync_codex_manifest_version(plugin_dir: pathlib.Path, version: str) -> None:
    """Codex manifest/versionを専用projector経由で追従させる。

    release scriptが生成済みCodex manifestを直接編集するとwriterが二重化するため、
    `.codex-plugin/plugin.json` を持つpluginだけ `sync-plugin-platforms.py` へ委譲する。
    """
    path = plugin_dir / ".codex-plugin" / "plugin.json"
    if not path.exists():
        return
    source_version = read_version(plugin_dir)
    if source_version != version:
        raise SystemExit(
            f"[build-plugin-release] projector source version mismatch: {source_version} != {version}"
        )
    projector = ROOT / "plugins" / "harness-creator" / "scripts" / "sync-plugin-platforms.py"
    repo_root = plugin_dir.parents[1]
    result = subprocess.run(
        [
            sys.executable,
            str(projector),
            "--repo-root", str(repo_root),
            "--plugin", str(plugin_dir),
            "--apply",
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(
            "[build-plugin-release] Codex projection failed\n"
            f"{result.stdout}{result.stderr}"
        )


def sync_plugin_composition_version(plugin_dir: pathlib.Path, version: str) -> None:
    """自己記述 CapabilityBundle の version を plugin manifest へ追従させる。

    bundle を持たない plugin は何もしない。version を別操作で更新すると、その更新自体が
    plugin fingerprint を変えて次回 bump を誘発するため、manifest と同じ採番操作の中で
    原文の top-level version 値だけを同期する (YAML/JSON とも整形は保つ)。
    """
    path = plugin_dir / "plugin-composition.yaml"
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    if text.lstrip().startswith(("{", "[")):
        try:
            document = json.loads(text)
            if not isinstance(document, dict) or not isinstance(document.get("version"), str):
                raise ValueError("top-level version must be a string")
            # JSON 表現でも原文を保つ。root のキーと値を順に decode し、
            # nested version や文字列内の同じ語を触らず、該当値だけ差し替える。
            decoder = json.JSONDecoder()
            offset = text.index("{") + 1
            version_spans = []
            while True:
                offset = re.compile(r"\s*").match(text, offset).end()
                if text[offset] == "}":
                    break
                key, offset = decoder.raw_decode(text, offset)
                offset = re.compile(r"\s*:\s*").match(text, offset).end()
                start = offset
                _, offset = decoder.raw_decode(text, offset)
                if key == "version":
                    version_spans.append((start, offset))
                offset = re.compile(r"\s*").match(text, offset).end()
                if text[offset] == ",":
                    offset += 1
                    continue
                break
            if len(version_spans) != 1:
                raise ValueError("top-level version must occur exactly once")
            start, end = version_spans[0]
        except (ValueError, AttributeError, IndexError) as exc:
            raise SystemExit(f"[build-plugin-release] {path} の JSON composition が不正: {exc}") from exc
        path.write_text(text[:start] + json.dumps(version) + text[end:], encoding="utf-8")
        return
    pattern = re.compile(r"(?m)^(version\s*:\s*)[^\s#]+(\s*(?:#.*)?)$")
    replaced, count = pattern.subn(
        lambda match: f"{match.group(1)}{version}{match.group(2)}", text, count=1
    )
    if count != 1:
        raise SystemExit(
            f"[build-plugin-release] {path} の top-level version 行を一意に特定できない"
        )
    path.write_text(replaced, encoding="utf-8")


def sync_public_marketplace_version(name: str, version: str) -> None:
    """公開 marketplace の version を plugin.json へ追従させる。

    ローカル marketplace (marketplaces/local) は毎回生成し直すので放っておけばよいが、
    公開側の .claude-plugin/marketplace.json は手で維持されており、version を二重に
    持っている。片方だけ動かすと lint-config-version-sync が落ちる。この対応は
    「片方だけの bump はキャッシュ更新に届かない」ことを守るためのもので、採番を
    自動化した以上こちらも自動で合わせないと、bump のたびに CI が赤くなる。

    載っていない plugin (distributable: false) は何もしない。
    ローカル marketplace 側と違って json 往復で書き戻せない (tags 配列の 1 行記法が
    展開されて無関係な差分が出る) ので、対象 plugin の object 内だけを原文置換する。
    """
    if not PUBLIC_MARKETPLACE.exists():
        return
    text = PUBLIC_MARKETPLACE.read_text(encoding="utf-8")
    anchor = text.find(f'"name": "{name}"')
    if anchor < 0:
        return
    # 次の plugin object へはみ出さないよう、探索窓を次の "name": までに限る。
    nxt = text.find('"name": "', anchor + 1)
    window_end = len(text) if nxt < 0 else nxt
    pattern = re.compile(r'("version"\s*:\s*)"[^"]*"')
    match = pattern.search(text, anchor, window_end)
    if match is None:
        raise SystemExit(
            f"[build-plugin-release] {PUBLIC_MARKETPLACE} の {name} に version が無い"
        )
    updated = text[: match.start()] + f'{match.group(1)}{json.dumps(version)}' + text[match.end() :]
    PUBLIC_MARKETPLACE.write_text(updated, encoding="utf-8")


def content_paths(plugin_dir: pathlib.Path) -> list[pathlib.Path]:
    """内容と見なすファイル一覧を git に決めさせる。

    ファイルシステムを直に走査すると .gitignore された機械ローカルの生成物まで
    数えてしまう。実際に踏んだのは playwright のブラウザ実体
    (plugins/slide-report-generator/vendor/playwright-browsers/) と .coverage で、
    手元にはあり CI のチェックアウトには無いため、手元 OK / CI DRIFT という
    再現しない食い違いになった。fingerprint は「どの machine で計算しても同じ」で
    なければ対応表として機能しない。基準を版管理下の内容へ寄せる。

    tracked (--cached) と未追跡だが ignore されていないもの (--others
    --exclude-standard) の和を取る。後者を含めるのは、まだ commit していない
    新規ファイルも install されれば copy されるからで、ここを落とすと
    「新 skill を足したのに反映されない」を検出できない。

    git 管理外では黙って全走査へ落とさない。落とすと今回と同じ「環境によって
    答えが変わる」状態が無音で復活する。
    """
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "."],
        cwd=plugin_dir,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(
            f"[build-plugin-release] {plugin_dir} で git ls-files に失敗した。"
            f"fingerprint は版管理下の内容を基準にするため git work tree が要る\n"
            f"{result.stderr.strip()}"
        )
    return sorted(
        plugin_dir / rel for rel in result.stdout.split("\0") if rel
    )


def fingerprint(plugin_dir: pathlib.Path) -> str:
    """plugin ツリー全体の内容 hash。パスも hash に混ぜることで、内容が同じ
    ファイルの rename も変更として検出する。"""
    digest = hashlib.sha256()
    for path in content_paths(plugin_dir):
        if is_excluded(plugin_dir, path):
            continue
        rel = path.relative_to(plugin_dir).as_posix()
        if path.is_symlink():
            digest.update(f"L:{rel}:{path.readlink()}\n".encode())
        elif path.is_file():
            digest.update(f"F:{rel}:".encode())
            digest.update(hashlib.sha256(path.read_bytes()).hexdigest().encode())
            digest.update(b"\n")
    return digest.hexdigest()


# ── version 採番 ───────────────────────────────────────────────────


def cache_dir_name(version: str) -> str:
    """Claude Code がキャッシュディレクトリ名に使う正規化形。

    実測 (2026-08-11): plugin.json の "1.3.0+codex.20260713-1" が
    ~/.claude/plugins/cache/harness-local/harness-creator/1.3.0-codex.20260713-1/
    になっていた。`+` が `-` へ潰れる。異なる version が同じ名前へ潰れると
    「新しい版を install したのに古い copy を見続ける」無音故障になるため、
    採番後にこの形で衝突を検査する。
    """
    return version.replace("+", "-")


def next_version(current: str) -> str:
    """内容が変わった plugin の次の version を決める。

    harness の version には 2 系統が実在する:
        "0.2.0"                    素の semver
        "1.3.0+codex.20260713-1"   build metadata 付き

    採番規則は **core の patch を 1 進め、prerelease と build metadata は捨てる**。

    patch 固定にする理由: この script が知っているのは「内容が変わった」ことだけで、
    破壊的変更かどうかは判定できない。分からないものを minor/major と名乗るのは
    嘘なので、最小の主張である patch に倒す。major/minor を上げたいときは
    plugin.json を手で編集すればよい (status が released になり、bump されずに
    対応表だけ更新される — 手動採番を尊重する経路が既にある)。

    build metadata を捨てる理由は 2 つ。
      1. `1.3.1+codex.20260713-1` は「2026-07-13 の Codex ビルド」という嘘になる。
         由来を示す値を、由来が変わった後も引きずるのは誤情報。
      2. semver では build metadata は版の優先順位に参加しない。つまり
         `1.3.1+a` と `1.3.1+b` は同一版と解釈されうる。version が copy の
         同一性キーである以上、優先順位に参加しない情報を識別子へ混ぜると
         更新判定が曖昧になる。

    パースできない形式は握り潰さず止める。ここで黙って通すと、後段が誤った
    version を plugin.json へ書き込み、install 済み copy との対応が壊れる。
    """
    core = current.split("+", 1)[0].split("-", 1)[0]
    parts = core.split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise SystemExit(
            f"[build-plugin-release] version {current!r} を解釈できない。"
            "major.minor.patch 形式へ手で直すこと"
        )
    major, minor, patch = (int(p) for p in parts)
    bumped = f"{major}.{minor}.{patch + 1}"
    if cache_dir_name(bumped) == cache_dir_name(current):
        raise SystemExit(
            f"[build-plugin-release] {current!r} -> {bumped!r} がキャッシュ名として同一"
        )
    return bumped


# ── 状態の突き合わせ ───────────────────────────────────────────────


def load_fingerprints() -> dict:
    if not FINGERPRINTS.exists():
        return {}
    return json.loads(FINGERPRINTS.read_text(encoding="utf-8")).get("plugins", {})


def save_fingerprints(state: dict) -> None:
    FINGERPRINTS.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "$comment": (
            "build-plugin-release.py の生成物。内容 hash と、その hash が記録された "
            "時点の version の対応表。手で編集しない。"
        ),
        "marketplace": MARKETPLACE_NAME,
        "plugins": dict(sorted(state.items())),
    }
    FINGERPRINTS.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def seconds_since_last_touch(plugin_dir: pathlib.Path) -> float:
    """plugin ツリー内で最後にファイルが変更されてからの経過秒。

    定時実行では「編集の途中」に出くわす。半分書いたファイルで version を進めると、
    その版が install 済み copy として固定され、直後の続きの編集がまた次の版を作る。
    バージョン列が編集の中間状態で埋まるのを避けるため、静穏期間を設ける。
    """
    newest = 0.0
    for path in content_paths(plugin_dir):
        if is_excluded(plugin_dir, path) or not path.is_file():
            continue
        newest = max(newest, path.stat().st_mtime)
    return max(0.0, time.time() - newest) if newest else float("inf")


class Lock:
    """多重起動を防ぐ。定時実行と手動実行が重なると、同じ plugin を二重に bump して
    誰も install していない版が生まれる。取得できなければ何もせず退く。"""

    def __init__(self, path: pathlib.Path):
        self.path = path
        self.handle = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = self.path.open("w")
        try:
            fcntl.flock(self.handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.handle.close()
            self.handle = None
            return False
        return True

    def __exit__(self, *_exc):
        if self.handle:
            fcntl.flock(self.handle, fcntl.LOCK_UN)
            self.handle.close()


def survey(only: set[str] | None = None) -> list[dict]:
    """各 plugin の (現 version, 現 hash, 記録) を突き合わせて状態を判定する。

    status:
      new       — 対応表に無い (新 plugin)
      changed   — 内容が変わったのに version が据え置き = 上げ忘れ
      released  — 内容が変わり version も上がっている (記録の更新だけ必要)
      clean     — 一致
    """
    recorded = load_fingerprints()
    rows = []
    for plugin_dir in iter_plugins():
        name = plugin_dir.name
        if only and name not in only:
            continue
        version = read_version(plugin_dir)
        digest = fingerprint(plugin_dir)
        prev = recorded.get(name)
        if prev is None:
            status = "new"
        elif prev.get("fingerprint") == digest and prev.get("version") == version:
            status = "clean"
        elif prev.get("version") != version:
            status = "released"
        else:
            status = "changed"
        rows.append(
            {
                "name": name,
                "dir": plugin_dir,
                "version": version,
                "fingerprint": digest,
                "recorded": prev,
                "status": status,
            }
        )
    return rows


# ── 下流工程 ───────────────────────────────────────────────────────


def regenerate_local_marketplace() -> None:
    """build-local-marketplace.py を SSOT として import する (subprocess にすると
    exit code しか受け取れず、失敗理由が握り潰される)。"""
    path = ROOT / "scripts" / "build-local-marketplace.py"
    spec = importlib.util.spec_from_file_location("_local_marketplace_for_release", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if module.main([]) != 0:
        raise SystemExit("[build-plugin-release] ローカル marketplace の再生成に失敗")


def regenerate_config_version_lock() -> None:
    """焼き込み config の lockfile を version へ追従させる。

    *.default.json / *.fixed.json を持つ plugin は config-version-lock.json に
    version を控えており、bump するとこれが陳腐化して CI (lint-config-version-sync)
    が落ちる。採番を自動化した以上、随伴する記録も自動で合わせないと bump のたびに
    人手の後始末が要る。lockfile を持つ plugin が無ければ何もしない。
    """
    path = ROOT / "scripts" / "lint-config-version-sync.py"
    if not path.exists():
        return
    result = subprocess.run(
        [sys.executable, str(path), "--write"], cwd=ROOT, capture_output=True, text=True
    )
    if result.returncode != 0:
        raise SystemExit(
            "[build-plugin-release] config-version-lock の再生成に失敗\n"
            f"{result.stdout}{result.stderr}"
        )


def installed_plugin_scopes(project_dir: str) -> dict[str, str]:
    """harness-local から install 済みの plugin 名 -> **実際に入っている scope**。

    install していないものへ update をかけてもエラーになるだけなので実態に絞る。
    名前だけでなく scope まで返すのは、`claude plugin update --scope <s>` が
    「その scope に入っていること」を要求するため。実測 (2026-08-26) では harness-local の
    20 plugin すべてが user scope なのに --scope の既定が project だったので、
    `--install` は毎回 20 件とも exit 1 になっていた。

    project scope の entry は projectPath で絞る。他 project へ入れた同名 plugin を
    掴んで、この repo とは無関係な install 先を更新してしまうのを防ぐ。
    """
    path = pathlib.Path.home() / ".claude" / "plugins" / "installed_plugins.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8")).get("plugins", {})
    except (OSError, json.JSONDecodeError):
        return {}
    here = pathlib.Path(project_dir).resolve()
    suffix = f"@{MARKETPLACE_NAME}"
    out: dict[str, str] = {}
    for key, entries in data.items():
        if not key.endswith(suffix) or not isinstance(entries, list):
            continue
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            scope = entry.get("scope")
            if not isinstance(scope, str):
                continue
            if scope == "project":
                raw = entry.get("projectPath")
                if not isinstance(raw, str) or pathlib.Path(raw).resolve() != here:
                    continue
            # 同一 plugin が複数 scope に居ることはありうる。より狭い project を優先する
            # (この repo で作業している人が見ているのはそちら)。
            name = key[: -len(suffix)]
            if name not in out or scope == "project":
                out[name] = scope
    return out


def run_install(
    targets: dict[str, str], dry_run: bool, project_dir: str
) -> int:
    """`claude plugin` CLI を駆動する。targets は plugin 名 -> update する scope。

    実測 (2026-08-11) で確かめた 2 つの必須条件:
      - plugin は `<name>@<marketplace>` 形式で指す。裸の名前は
        `Plugin "harness-creator" not found` になる。
      - `--scope project` は **cwd の project** を対象にする。project dir を渡す
        option が無いため、cwd を移して実行するしかない。
    """
    commands = [["claude", "plugin", "marketplace", "update", MARKETPLACE_NAME]]
    commands += [
        ["claude", "plugin", "update", f"{name}@{MARKETPLACE_NAME}", "--scope", scope]
        for name, scope in sorted(targets.items())
    ]
    failed = 0
    for command in commands:
        print(f"  $ {' '.join(command)}")
        if dry_run:
            continue
        try:
            result = subprocess.run(
                command, capture_output=True, text=True, cwd=project_dir, timeout=300
            )
        except subprocess.TimeoutExpired:
            # 定時実行では、応答しない CLI が次回起動まで lock を握り続けると
            # 以後の実行が全て空振りする。待たずに失敗として次へ進む。
            failed += 1
            print("    ! timeout (300s)")
            continue
        if result.returncode != 0:
            failed += 1
            print(f"    ! exit {result.returncode}: {result.stderr.strip()[:200]}")
        else:
            tail = [ln for ln in result.stdout.splitlines() if ln.strip()]
            if tail:
                print(f"    {tail[-1].strip()}")
    return failed


def drive_install(args, only: set[str] | list[str]) -> int:
    """`--install` の実体。update 対象を決めて run_install を回し exit code を返す。

    `--scope` 未指定は「実態へ追随する」を意味する。install 済み copy がどの scope に
    居るかは利用者の環境が決めることで、release script が決め打ちする筋合いがない。
    決め打ちしていた頃は、全 plugin が user scope の環境で project を要求し続けて
    `--install` が常時全滅していた。
    """
    targets = installed_plugin_scopes(args.project_dir)
    if args.scope is not None:
        skipped = {n: s for n, s in targets.items() if s != args.scope}
        targets = {n: s for n, s in targets.items() if s == args.scope}
        if skipped:
            # 黙って落とすと「対象 0 件で成功」に化ける。どこに居るのかまで出す。
            detail = ", ".join(f"{n}({s})" for n, s in sorted(skipped.items()))
            print(f"  skip   --scope {args.scope} 以外に install 済み: {detail}")
    if only:
        targets = {n: s for n, s in targets.items() if n in only}
    if not targets:
        # ここを exit 0 にすると、bump した新版がどこにも届いていないのに成功に見える。
        print(
            "[build-plugin-release] update 対象の install 済み plugin がありません。"
            f"`claude plugin install <name>@{MARKETPLACE_NAME}` で入れてください",
            file=sys.stderr,
        )
        return 1
    return 1 if run_install(targets, args.dry_run, args.project_dir) else 0


# ── CLI ────────────────────────────────────────────────────────────


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="内容変更を検出して plugin version を進め、install 済み copy へ届ける"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="書き込まず、version 上げ忘れがあれば exit 1 (CI ゲート)",
    )
    parser.add_argument(
        "--install",
        action="store_true",
        help="bump 後に claude CLI で marketplace / plugin を update する",
    )
    parser.add_argument("--only", action="append", default=[], help="対象 plugin 名を限定")
    parser.add_argument("--dry-run", action="store_true", help="実行内容だけ表示する")
    parser.add_argument(
        "--project-dir",
        default=str(pathlib.Path.cwd()),
        help="--install の実行 cwd。--scope project は cwd の project を対象にするため必須",
    )
    parser.add_argument(
        "--scope",
        default=None,
        choices=["user", "project", "local", "managed"],
        help="update する scope。既定は install 済み copy が実際に居る scope へ追随する",
    )
    parser.add_argument(
        "--quiet-period",
        type=float,
        default=0.0,
        metavar="MINUTES",
        help="直近 N 分以内に更新された plugin は編集中とみなし今回は触らない (定時実行用)",
    )
    parser.add_argument(
        "--lock",
        metavar="PATH",
        help="多重起動を防ぐ lock file。取得できなければ何もせず exit 0",
    )
    args = parser.parse_args(argv)

    if args.lock:
        lock = Lock(pathlib.Path(args.lock))
        if not lock.__enter__():
            print("[build-plugin-release] 別プロセスが実行中のため退出")
            return 0
        try:
            return _run(args)
        finally:
            lock.__exit__()
    return _run(args)


def _run(args) -> int:
    only = set(args.only) or None
    rows = survey(only)
    pending = [r for r in rows if r["status"] in ("changed", "new", "released")]
    recorded = load_fingerprints()
    retired = (
        sorted(set(recorded) - {row["name"] for row in rows})
        if only is None
        else []
    )

    if args.quiet_period > 0:
        threshold = args.quiet_period * 60
        editing = [r for r in pending if seconds_since_last_touch(r["dir"]) < threshold]
        for row in editing:
            print(f"  skip  {row['name']}: 直近 {args.quiet_period:g} 分以内に更新 (編集中とみなす)")
        pending = [r for r in pending if r not in editing]

    # 空の version は設定の誤りなので、--check でも書き込みでも exit 2 で止める。
    # 1 件でもあれば何も書かない (一部の plugin だけ書かれた状態を作らない)。
    blank = [r for r in pending if is_blank_version(r["version"])]
    if blank:
        for row in blank:
            print(_blank_version_message(row["name"], row["version"]), file=sys.stderr)
        return 2

    if args.check:
        stale = [r for r in pending if r["status"] == "changed"]
        for row in pending:
            print(f"[{row['status']:8}] {row['name']} {row['version']}")
        for name in retired:
            print(f"[retired ] {name}")
        if stale:
            print(
                f"\n[build-plugin-release] version 上げ忘れ {len(stale)} 件。"
                "python3 scripts/build-plugin-release.py で解消する",
                file=sys.stderr,
            )
            return 1
        if pending or retired:
            print(
                f"\n[build-plugin-release] 対応表が未更新 "
                f"{len(pending) + len(retired)} 件。"
                "python3 scripts/build-plugin-release.py で解消する",
                file=sys.stderr,
            )
            return 1
        print(f"[build-plugin-release] OK ({len(rows)} plugins)")
        return 0

    if not pending and not retired:
        print(f"[build-plugin-release] 変更なし ({len(rows)} plugins)")
        if args.install:
            return drive_install(args, only)
        return 0

    state = recorded
    for name in retired:
        state.pop(name, None)
        print(f"  prune  {name}: plugin directory retired")
    bumped = []
    for row in pending:
        version = row["version"]
        digest = row["fingerprint"]
        if row["status"] == "changed":
            version = next_version(version)
            if not args.dry_run:
                write_version(row["dir"], version)
                # version を書いた瞬間 plugin.json が変わるので hash を取り直す。
                # 書き込み前の hash を記録すると、次の --check が自分自身の書き込みを
                # 「未記録の変更」と見なして永久に落ち続ける。
                digest = fingerprint(row["dir"])
            bumped.append(row["name"])
            print(f"  bump  {row['name']}: {row['version']} -> {version}")
        else:
            if not args.dry_run:
                # `released` / `new` は manifest の version が先に進み、fingerprint
                # 台帳だけが未登録の状態。merge 後などに公開 marketplace や Codex
                # manifest が古いままでも、従来は record だけして不整合を固定して
                # いた。採番を変えず全派生面を正本 version へ同期してから、その
                # 実内容を fingerprint として記録する。
                write_version(row["dir"], version)
                digest = fingerprint(row["dir"])
            print(f"  record {row['name']}: {version} ({row['status']})")
        state[row["name"]] = {"version": version, "fingerprint": digest}

    if args.dry_run:
        print("[build-plugin-release] --dry-run のため書き込みなし")
        return 0

    regenerate_local_marketplace()
    # A failed downstream step leaves the old ledger in place. On retry the
    # already-bumped manifests are `released`, so repair their lock as well.
    regenerate_config_version_lock()
    save_fingerprints(state)
    print(f"[build-plugin-release] {len(bumped)} 件 bump / marketplace 再生成 完了")

    if args.install:
        return drive_install(args, only)
    if bumped:
        print("  反映するには: python3 scripts/build-plugin-release.py --install")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
