#!/usr/bin/env python3
# /// script
# name: guard-confirmed-chapter-overwrite
# version: 0.1.0
# purpose: 確定済み仕様章 (compile の出力先の status:confirmed 章 かつ docset の正本 spec-state の
#          対応セルが『確定』・非再オープン)・憲法章 (requirements_foundation 確定済みの要件定義書) と
#          正本 spec-state.json 自身への Write/Edit/MultiEdit/Bash 動的書換を
#          PreToolUse で遮断する defense-in-depth の層別 fail-closed hook (要件 C3 の派生安全要件)。
#          Bash はコマンド文字列の字面ではなく書込み先の実パスで判定する。
#          正本防御は C01/C03 の単一 writer/transition gate。本 hook は二重化の補助防御。
#          章は証跡が記録した正本か、証跡の無い既定の場所では system-spec/spec-state.json で判定する。
#          章を守る判定が読むファイル (正本・記録した spec-state・生成証跡・束ね記録) は、
#          確定章がある限り直接の書込みから守る (DECISION_INPUTS の表。正規の更新は script 経由)。
#          章は既定の場所 (system-spec/) のほか、/spec-compile --out-dir で書いた docset
#          (compile-provenance.json が記録した書き先と一致する dir の直下) も同じ判定で守る。
#          証跡はあるのに照らせない dir (壊れている・読めない・形が違う) と読めない章は、
#          確定章にあたりうる .md への書込みを止める (照らせないときは守る側に倒す)。
# inputs:
#   - stdin: PreToolUse hook JSON ({tool_name, tool_input{file_path|command}})
#   - env: CLAUDE_PROJECT_DIR (正本 system-spec/spec-state.json の探索起点。未設定時は cwd)
# outputs:
#   - exit: 0=許可 / 2=ブロック(stderr に理由)。判定は層別:
#           (1) 正本 spec-state.json への直接/動的書換は fail-closed (確定巻き戻し防御)。
#           (2) status:confirmed 章で正本 spec-state 解決不能は confirmed 章限定で fail-closed。
#           (3) 確定章か確かめられない .md (docset の証跡を照らせない dir の status:confirmed 章・
#               守る docset の中の読めない章) は fail-closed。
#           (4) それ以外の章判定は誤爆回避優先 (明確に protected でないものは通す)。
# contexts: [E]
# network: false
# write-scope: none
# dependencies: []
# requires-python: ">=3.9"
# ///
"""PreToolUse(Write|Edit|MultiEdit|Bash) 確定章 / 憲法章 / 正本 spec-state.json 保護ガード。

判定ソース (章保護 = 2 系統の論理積・章粒度の集約):
  1. system-spec/ 配下の章 Markdown の frontmatter 確定マーカー `status: confirmed`
     (対象パス自身を load して判定する。別ファイルの内容には依存しない)。
     `--out-dir` で書いた docset の章も同じに扱う。docset かどうかは、章と同じ dir の
     compile-provenance.json が記録した書き先 (paths.out_dir を project root から解いた場所) が
     その dir と一致するかで決める。照合は compile-spec-doc.py の compiled_docset_origin を使い、
     書き先の検証を hook に二重に持たない。状態は 4 つ: 証跡が無い (absent)・記録の書き先が別と
     確かめた (elsewhere、写した docset) dir の .md は章として扱わない。一致した (match) dir は証跡の paths.spec_state で判定する。証跡はあるのに照らせない (unverifiable: 壊れた JSON・読めない・形が違う・
     場所を記録していない・compile を読み込めない) dir では、どの spec-state が正本か決められないので
     再オープンで緩めず、status:confirmed の .md と読めない .md への書込みを止める。
  2. C03 実出力 frontmatter の `spec_cells:[<cat>.<pf>, ...]` (後方互換で単一
     `cell`/`cell_id`/`spec_cell` や `category`+`platform` も可) が指す全対応セルが
     正本 spec-state.json 上で終端状態 (確定 or 対象外) かつ再オープン対象を含まないこと

判定の正本は docset ごとに 1 つ。match なら証跡の paths.spec_state、証跡の無い既定の場所では
  `<root>/system-spec/spec-state.json` を読む。配下の fixture 等を探索して補うことはしない。

Write|Edit|MultiEdit:
  (a) file_path が正本 spec-state.json (実パスか実体が一致) かつ確定セルを含む (読めないときも含む)
      なら exit2 (確定巻き戻し防御)。正本でない判定の入力 (生成証跡・docset が記録した spec-state・
      その束ね記録) も、書き換えると確定章の保護が外れうるなら exit2 (_input_write_reason)。
  (b) file_path が status:confirmed 章 かつ 上記 2 条件を満たす確定章なら exit2。
      spec_cells を持たない憲法章 (要件定義書・category:requirements-definition) も、
      requirements_foundation が confirmed なら確定物として exit2。
  (c) file_path が status:confirmed 章 だが 正本 spec-state を解決できない (load 不能) ときは
      confirmed 章限定で安全側 exit2 (F3 層別 fail-closed。誤爆範囲は confirmed 章に限定)。
  それ以外 (通常ファイル・未確定/再オープン章・新規章・foundation 未確定の憲法章・確定セルなき spec-state)
  は exit0 で素通し。

Bash:
  コマンド文字列に保護パスが現れるかではなく、書込み先の実パスで判定する。書込み先として集めるのは
  出力リダイレクト先、変更系コマンド (sed -i/tee/cp/mv/rm/dd/truncate/install/ln) の対象引数
  (cp/mv/install/ln の宛先がディレクトリなら <宛先>/<元の basename>。mv と hard link の ln は元も)、
  python (-c と heredoc の本文) の open(...,'w'|'a'|'x'|'+')・Path.write_text・os.remove・shutil.move・
  os.link・Path.hardlink_to 等の対象引数。
  bash -c / eval は中身を同じ規則で再帰的に解析する。heredoc の本文はコードとして実行される
  (python/bash の stdin) ときだけ解析し、cat > f <<EOF のようなデータ本文は書込み先にしない。
  書込み先の $VAR / ${VAR} は、同じコマンド内の静的な代入 (VAR=value・env VAR=value) で一段解決する
  (値が 1 つに決まる変数だけ。再代入で値が割れる変数や動的な値は解決せず書込み先不明のまま扱う)。
    - 書込み先が 正本 spec-state.json (system-spec/spec-state.json) か、実パス (symlink 解決後) が
      確定章なら exit2。
    - 書込み先を静的に特定できない (変数/glob/コマンド置換/find -exec/xargs 経由) 書込みがあり、
      かつコマンドが保護領域 (system-spec/ 配下・パス境界一致、または --out-dir で書いた docset の
      dir かその直下のファイル) を参照するときは安全側で exit2。docset の参照は静的に読める語で見る
      (build/spec/*.md は glob の手前の build/spec を見る。$OUT/x.md のように dir まで動的なものは見ない)。
      ただし書込み先の basename が静的に読め、.md でも spec-state.json でもなければ保護対象に
      なりえないので曖昧扱いしない ("$OUT/progress.json" や rm -rf **/__pycache__ は通す)。
      記録・生成物 (EXEMPT_NAMES: fetched-references.json / index.md / completeness-*.json) も同様。
    - それ以外 (読み取りのみ・保護領域外への書込み・再オープン章・新規章への具体的書込) は exit0。
  診断のために system-spec/ のパスをデータや読み取り元として書き、書込み先は eval-log/ 等の保護領域外、
  というコマンドは通す (C19 live trial f11 の誤検知)。`system-spec/` はパス境界 (完全なパスセグメント)
  として扱い、自plugin パスの `system-spec-harness/` 等を部分文字列で誤検出しない。
  引用が閉じない等で shell として解析できないときは、書込み指標があれば書込み先不明として扱う。

fail-closed 方針: 章の正本や親ディレクトリを確認できない場合、保護対象の変更か判断できないため止める。
  読めない正本で遮断するのは確定マーカーのある章への書込み。判定中に予期しない例外が起きた場合も
  PreToolUse が遮断と解釈する exit 2 を返す。全書換経路の正本防御は C01/C03 の単一 writer が担う。

block ゲートとの相補関係 (C16/C14): required-info-catalog.json の missing_effect=block item が未充足の
間は、上流 C01 R2/R5 が confirm を含む writer apply/chunk に --required-info を付け、
候補 state を既存 validate_required_info で検査してからだけ公開する。確定前の元 state に
確定接地を要求せず、候補の qa_ref/qa_refs -> qa_log.required_info_items で接地を確認する。すなわち
「未収集の必須情報を残したまま確定させない」のは上流の収集ゲート側の責務。本 hook はその結果 confirmed になった章の
事後的な上書き/巻き戻しを防ぐ層であり、block ゲートとは前段 (確定させない) / 後段 (確定を保護) の
相補的な二層をなす。本 hook 側で block 未充足を再判定・遮断することはしない (責務境界の明確化)。
"""
from __future__ import annotations

import ast
import json
import os
import re
import shlex
import stat
import sys
from pathlib import Path

CONFIRMED = "確定"
GUARD_NAME = "guard-confirmed-chapter-overwrite"
# 正本位置 (spec-state-contract.md「正本位置」節): <root>/system-spec/spec-state.json の 1 経路のみ。
SPEC_DIR = "system-spec"
SPEC_STATE_NAME = "spec-state.json"
# Bash コマンド内で正本 spec-state を参照しているかの判定に使う末尾構造 (system-spec/spec-state.json)。
_CANONICAL_SUFFIX = f"{SPEC_DIR}/{SPEC_STATE_NAME}"
# 章保護の終端セル状態 (確定 or 対象外)。両者とも settled であり確定章に含まれ得る
# (例: security 章 = web/mobile/tablet 確定 + desktop×3 対象外 の混在でも status:confirmed)。
TERMINAL_STATES = {"確定", "対象外"}
_CELL_STATES = TERMINAL_STATES | {"未収集"}
# writer (apply-spec-transition.py apply_cell_op reopen) が確定巻き戻し時に付す正本キー
# (reopened_from/reopen_reason) + 後方互換キー。いずれかがあれば当該セルは R4-reopen 済み。
_REOPEN_KEYS = ("reopened_from", "reopen_reason", "reopened", "reopen", "reopened_at", "reopened_by")

# 記録・生成物 (保護対象外)。確定物ではなく「都度再生成される」ファイルで、正規 writer
# (C02 build-fetched-references / C03 compile / evaluator) が上書きするのが正常動作。これらへの
# 書込は監査経路 (R4-reopen) を要さないため遮断しない。境界定義: references/hook-guard-protection-scope.md。
EXEMPT_NAMES = frozenset(
    {
        "fetched-references.json",  # C02 の取得記録 (都度全上書きが正規)
        "index.md",                 # C03 の相互参照索引 (status 無し・純生成物)
        "completeness-report.json",  # evaluator の評価レポート
        "completeness-findings.json",  # evaluator の findings
    }
)

# shell として解析できないときの字面の書込み指標 (in-place 変更を行うツール群)。
_MUTATION_TOOLS = (
    (re.compile(r"\bsed\s+(?:-[a-zA-Z]*i|--in-place)\b"), "sed -i"),
    (re.compile(r"\btee\b"), "tee"),
    (re.compile(r"\bcp\b"), "cp"),
    (re.compile(r"\bmv\b"), "mv"),
    (re.compile(r"\brm\b"), "rm"),
    (re.compile(r"\bdd\b"), "dd"),
    (re.compile(r"\btruncate\b"), "truncate"),
    (re.compile(r"\binstall\b"), "install"),
    (re.compile(r"\bln\b"), "ln"),
)
# python のコードを構文解析できないときの字面の書込み指標。
_PY_WRITE = re.compile(
    r"""open\s*\([^)]*['"][wax]\+?b?['"]"""
    r"""|write_text\s*\("""
    r"""|\.write\s*\("""
    r"""|json\.dump\s*\("""
    r"""|os\.(?:remove|unlink|rename|replace|link)\s*\("""
    r"""|hardlink_to\s*\("""
    r"""|shutil\.(?:copy|move|rmtree)\s*\("""
)
# 出力リダイレクト (`>`/`>>`) の対象トークン。`2>&1` 等の fd 複製は (?!&) で除外。
_REDIRECT = re.compile(r"""\d*>>?\s*(?!&)("[^"]*"|'[^']*'|[^\s;|&>]+)""")
# 書込み先トークンが静的に決まらない (変数/コマンド置換/glob/brace 展開) ことを示す文字。
_DYN_CHARS = re.compile(r"[$`*?\[\]{}]")
# 保護領域 (system-spec/ ディレクトリ) をパス境界 (完全なパスセグメント) で参照しているか。
# 前後をデリミタ/末尾で束ねるため、自plugin パスの `system-spec-harness` (直後が '-') には発火しない。
_PROTECTED_SEG = re.compile(r"""(?:^|[\s;|&<>()'"=/])system-spec(?:/|[\s;|&<>()'"]|$)""")

# ── Bash 書込み先の抽出に使う表 ──
# heredoc の開始 (`<<EOF` / `<<-'EOF'` / `<<"EOF"`)。here-string `<<<` は除く。
_HEREDOC_OP = re.compile(r"""(?<!<)<<(-?)[ \t]*(?:'([^'\n]+)'|"([^"\n]+)"|\\?([A-Za-z_][A-Za-z0-9_]*))""")
_HEREDOC_MARK = re.compile(r"__HEREDOC_(\d+)__")
_SHELL_PUNCT = "();<>|&\n"
# 出力リダイレクト演算子 (`>`/`>>`/`&>`/`>|`/`>&`/`<>`)。
_OUT_REDIRECT_OP = re.compile(r"(?:>>?|>\||>&|<>)$")
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_ASSIGN_BUILTINS = {"export", "local", "readonly", "declare", "typeset"}
_VAR_REF = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)")
_PYTHON = re.compile(r"^(?:python|pypy)[0-9.]*$")
_WRAPPERS = {"sudo", "env", "command", "nohup", "time", "exec", "nice"}
# コマンドの前に置かれる予約語 (`for ...; do sed -i ...` の sed をコマンドとして読むため飛ばす)。
_KEYWORDS = {"do", "then", "else", "elif", "if", "while", "until", "!", "{"}
_SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
# 対象ファイルを引数で受けて変更するコマンド (find -exec / xargs 経由の検出にも使う)。
_MUTATORS = {"sed", "tee", "cp", "mv", "rm", "dd", "truncate", "install", "ln", "unlink", "shred"}
# 値を取るオプション (その次のトークンは書込み先ではない)。
_VALUE_OPTS = {
    "cp": {"-S"}, "mv": {"-S"}, "ln": {"-S"}, "install": {"-m", "-o", "-g", "-S"},
    "truncate": {"-s", "-r"},
}
# python: builtin open と同じ引数順の open。
_PY_OPENERS = {"open", "io.open", "codecs.open", "gzip.open", "bz2.open", "lzma.open"}
# python: 関数名 -> 書込み先になる位置引数の番号。
_PY_FUNC_WRITERS = {
    "os.remove": (0,), "os.unlink": (0,), "os.rename": (0, 1), "os.replace": (0, 1),
    "shutil.copy": (1,), "shutil.copy2": (1,), "shutil.copyfile": (1,),
    "shutil.move": (0, 1), "shutil.rmtree": (0,),
    # hard link は元に別名を足す (別名から書けば元が変わる) ので、元も書込み先に数える。
    "os.link": (0, 1),
}
_PY_MODE = re.compile(r"^[rwaxbtU+]+$")
# 入れ子の bash -c / eval を解析する深さの上限 (超えたら書込み先不明として扱う)。
_MAX_DEPTH = 3


# ── パス種別判定 ────────────────────────────────────────────────────────────
def _is_system_spec_md(p: Path) -> bool:
    """system-spec/ 配下の .md か (system-spec を完全なパスセグメントとして判定)。"""
    if p.suffix != ".md":
        return False
    return any(
        parent.name.casefold() == SPEC_DIR
        and _same_file(parent, parent.with_name(SPEC_DIR), unknown=False)
        for parent in p.parents
    )


# --out-dir に書いた docset の判定は compile-spec-doc.py が持つ (生成証跡の書き先の検証を 1 か所に保つ)。
# 隣に compile-provenance.json がある章を判定するときに読み込む。
_COMPILER = Path(__file__).resolve().parents[1] / "skills" / "run-system-spec-compile" / "scripts" / "compile-spec-doc.py"
_PROVENANCE_NAME = "compile-provenance.json"
_compiler_module = None


def _compiler():
    """compile-spec-doc.py を 1 度だけ読み込む (plugin の中に __pycache__ を書かない)。"""
    global _compiler_module
    if _compiler_module is None:
        import importlib.util

        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location("_system_spec_compiler", _COMPILER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            sys.modules.pop(spec.name, None)
            raise
        _compiler_module = module
    return _compiler_module


# docset の状態 (compile-spec-doc.py の DOCSET_* と同じ値)。default は既定の場所 (system-spec/ 配下)。
_DOCSET_DEFAULT = "default"
_DOCSET_ABSENT = "absent"
_DOCSET_ELSEWHERE = "elsewhere"
_DOCSET_MATCH = "match"
_DOCSET_UNVERIFIABLE = "unverifiable"
_DOCSET_STATES = frozenset({_DOCSET_ABSENT, _DOCSET_ELSEWHERE, _DOCSET_MATCH, _DOCSET_UNVERIFIABLE})


def _docset_state(directory: Path, root: Path) -> tuple[str, str, str | None]:
    """証跡と書き先の照合を compile に委ね、match なら記録された正本を受け取る。"""
    provenance = directory / _PROVENANCE_NAME
    try:
        os.lstat(provenance)
    except (FileNotFoundError, NotADirectoryError):
        return _DOCSET_ABSENT, "", None
    except OSError as exc:
        return _DOCSET_UNVERIFIABLE, f"{provenance} を確かめられない: {exc}", None
    try:
        state, detail, source = _compiler().compiled_docset_origin(directory, root)
    except Exception as exc:
        return _DOCSET_UNVERIFIABLE, f"compile-spec-doc.py で {provenance} を照らせない: {exc}", None
    if state not in _DOCSET_STATES:
        return _DOCSET_UNVERIFIABLE, f"compile-spec-doc.py が想定外の状態 {state!r} を返した", None
    # lstat では存在した証跡が照合までに消えたときは保護を外さない。
    if state == _DOCSET_ABSENT:
        return _DOCSET_UNVERIFIABLE, f"{provenance} が照合の途中で消えた", None
    return state, detail, source


def _docset_of(p: Path, root: Path) -> tuple[str, str, str | None]:
    """.md の隣に一致する証跡があれば、既定の場所でもその証跡の正本を使う。"""
    result = _docset_state(_resolve_target_path(p, root).parent, root)
    if result[0] in (_DOCSET_ABSENT, _DOCSET_ELSEWHERE) and _is_system_spec_md(p):
        return _DOCSET_DEFAULT, "", None
    return result


def project_root() -> Path:
    """正本 system-spec/spec-state.json の探索起点。env 優先・無ければ cwd。"""
    env = os.environ.get("CLAUDE_PROJECT_DIR", "").strip()
    if env and Path(env).is_dir():
        return Path(env).resolve()
    return Path.cwd().resolve()


# ── frontmatter / spec-state 読み取り ───────────────────────────────────────
def parse_frontmatter(text: str) -> dict:
    """章 Markdown の YAML 風 frontmatter (--- ... ---) をスカラ辞書へ。"""
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    fm: dict = {}
    for raw in parts[1].splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, _, v = line.partition(":")
        fm[k.strip()] = v.split("#", 1)[0].strip().strip('"').strip("'")
    return fm


def _parse_spec_cells(raw) -> list[tuple[str, str]]:
    """frontmatter の spec_cells を (category, platform) 列へ。

    C03 実出力は `spec_cells: [database.web, database.mobile, ...]` (`.` 区切り list)。
    parse_frontmatter はこれをスカラ文字列 '[database.web, ...]' として渡すため
    文字列/リスト双方を受け、各要素を最初の '.' で category/platform に分割する
    (category・platform とも '.' を含まないため一意)。
    """
    if isinstance(raw, str):
        s = raw.strip()
        if s.startswith("[") and s.endswith("]"):
            s = s[1:-1]
        items = [x.strip() for x in s.split(",")]
    elif isinstance(raw, (list, tuple)):
        items = [str(x).strip() for x in raw]
    else:
        return []
    out: list[tuple[str, str]] = []
    for it in items:
        cat, sep, pf = it.partition(".")
        if sep and cat.strip() and pf.strip():
            out.append((cat.strip(), pf.strip()))
    return out


def _extract_cell_refs(fm: dict) -> list[tuple[str, str]]:
    """frontmatter から spec-state 対応セル (category, platform) 群を得る。

    C03 実出力 (`category` + `spec_cells:[<cat>.<pf>, ...]`) を第一に解釈し、後方互換で
    単一 `cell`/`cell_id`/`spec_cell` (区切り /:|) や `category`+`platform` (単数) も解釈する。
    重複は排除し frontmatter 出現順を保つ。
    """
    refs: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def _add(cat: str, plat: str) -> None:
        key = (cat.strip(), plat.strip())
        if key[0] and key[1] and key not in seen:
            seen.add(key)
            refs.append(key)

    # C03 実形状: spec_cells list
    for cat, plat in _parse_spec_cells(fm.get("spec_cells")):
        _add(cat, plat)
    # 後方互換: 単一 cell 系キー
    for key in ("cell", "cell_id", "spec_cell"):
        v = fm.get(key)
        if isinstance(v, str) and v:
            for sep in ("/", ":", "|"):
                if sep in v:
                    cat, _, plat = v.partition(sep)
                    _add(cat, plat)
                    break
    # 後方互換: category + platform (単数)
    cat, plat = fm.get("category"), fm.get("platform")
    if cat and plat:
        _add(cat, plat)
    return refs


def canonical_spec_state_path(root: Path) -> Path:
    """正本 spec-state.json の絶対想定パス (<root>/system-spec/spec-state.json)。"""
    return root.absolute() / SPEC_DIR / SPEC_STATE_NAME


def load_spec_state(root: Path, recorded: str | None = None) -> dict | None:
    """docset の証跡に正本があればそれを読み、証跡のない既定の場所では既定の正本を読む。"""
    p = _resolve_target_path(Path(recorded) if recorded is not None else canonical_spec_state_path(root), root)
    if not p.is_relative_to(root.resolve()):
        return None
    try:
        content = p.read_bytes()
        text = content.decode("utf-8")
        data = json.loads(text)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("matrix"), dict):
        return None
    if any(not isinstance(row, dict) for row in data["matrix"].values()):
        return None
    foundation = data.get("requirements_foundation", {})
    if not isinstance(foundation, dict) or not isinstance(foundation.get("confirmed", False), bool):
        return None
    return data


def _resolve_cell(spec: dict, category: str, platform: str):
    if not isinstance(spec, dict):
        return None
    row = (spec.get("matrix") or {}).get(category)
    if not isinstance(row, dict):
        return None
    return row.get(platform)


def _cell_reopened(cell: dict) -> bool:
    """セルが R4-reopen 済みか。writer 正本キー reopened_from/reopen_reason を第一に見る。

    apply-spec-transition.py の reopen は確定巻き戻し時に
    {"state":"未収集","reopened_from":"確定","reopen_reason":...} を書く。従来 hook が見ていた
    reopened/reopen/reopened_at/reopened_by は writer 実出力に存在せず死んでいたため正本キーへ整合。
    """
    return any(cell.get(k) for k in _REOPEN_KEYS)


# セルの状態の読み方 (docset の種類に依らず 1 つ)。
_CELL_TERMINAL = "terminal"  # 終端 (確定 or 対象外) で再オープンされていない: 章を守る
_CELL_OPEN = "open"          # 未収集か再オープン済み: 章を守らない
_CELL_INVALID = "invalid"    # dict でない・state が文字列でない・契約に無い状態 (収集中 など)・セルが無い


def cell_status(cell) -> str:
    """spec-state のセル 1 つを terminal / open / invalid に分ける。

    invalid のセルを指す確定章はどの docset でも確かめられない (unverifiable) とし、
    invalid のセルを含む spec-state は書込みの判定で「確定セルあり」とする。
    """
    if not isinstance(cell, dict):
        return _CELL_INVALID
    state = cell.get("state")
    if not isinstance(state, str) or state not in _CELL_STATES:
        return _CELL_INVALID
    if _cell_reopened(cell):
        return _CELL_OPEN
    return _CELL_TERMINAL if state in TERMINAL_STATES else _CELL_OPEN


def _cell_terminal(cell) -> bool:
    """セルが終端状態 (確定 or 対象外) かつ再オープンされていない (=保護対象) か。"""
    return cell_status(cell) == _CELL_TERMINAL


# ── 憲法章 (要件定義書) 判定 ────────────────────────────────────────────────
# 憲法章 = spec_cells を持たないが requirements_foundation (U1-U9) を正本とする確定章。
# 対応セルが無いため「対応セル不明」で通すと保護漏れになる。foundation が confirmed のときは
# 確定物として保護する。
_CONSTITUTION_CATEGORY = "requirements-definition"
_CONSTITUTION_NAME = "00-requirements-definition.md"


def _is_constitution_chapter(p: Path, fm: dict) -> bool:
    """章 p が憲法章 (要件定義書) か。frontmatter category を第一に、ファイル名を後方互換で見る。"""
    return fm.get("category") == _CONSTITUTION_CATEGORY or p.name == _CONSTITUTION_NAME


def _foundation_confirmed(spec: dict) -> bool:
    """正本 spec-state の requirements_foundation が確定済み (confirmed:true) か。"""
    f = spec.get("requirements_foundation") if isinstance(spec, dict) else None
    return isinstance(f, dict) and bool(f.get("confirmed"))


# ── 確定章の層別判定 ────────────────────────────────────────────────────────
# chapter_verdict の戻り値 enum。
_V_PASS = "pass"                       # 明確に protected でない → 通す (誤爆回避優先)
_V_PROTECTED = "protected"             # status:confirmed かつ全対応セル終端・非再オープン → exit2
_V_CONFIRMED_UNRESOLVED = "confirmed_unresolved"  # confirmed だが正本 spec-state 解決不能 → 安全側 exit2
_V_UNVERIFIABLE = "unverifiable"       # 確定章か確かめられない (証跡を照らせない dir の confirmed 章・読めない章) → exit2


def chapter_verdict(p: Path, root: Path) -> str:
    """章ファイル p の確定章判定 (chapter_judgement の判定だけ)。"""
    return chapter_judgement(p, root)[0]


def chapter_judgement(p: Path, root: Path) -> tuple[str, str]:
    """章ファイル p の確定章判定を層別に返す (対象パス自身を load して判定)。(判定, 理由) の組。

    - `pass`: 守る docset の外 (system-spec/ の外で、証跡が無いか記録の書き先が別と確かめた dir) /
       新規 (ファイル不在) / draft / 再オープン・未終端セルを含む章。誤爆回避優先で通す。
    - `protected`: status:confirmed かつ対応セルが 1 つ以上解決でき、その全てが正本 spec-state 上で
       終端状態 (確定 or 対象外) かつ再オープン対象を含まない。security 章のような 確定+対象外 混在も
       status:confirmed なら (全セル終端ゆえ) 保護する。対応セルを持たない憲法章は
       requirements_foundation が confirmed なら保護する。
    - `confirmed_unresolved`: status:confirmed だが 正本 spec-state を load できない (F3 層別
       fail-closed)。誤爆範囲は confirmed 章に限定される。
    - `unverifiable`: 確定章か確かめられない。docset の証跡を照らせない dir の status:confirmed 章
       (どの spec-state が正本か決められないので、再オープンで緩めない) と、守る docset (既定の場所・
       一致した docset・照らせない docset) の中で stat も読み込みもできない章。記録・生成物
       (EXEMPT_NAMES) は照らせない dir でも通す。

    章の確定マーカー (status:confirmed) は対象パス自身の frontmatter から読む。spec-state は
    再オープン/未終端で保護を「緩める」ためだけに参照する (保護を作り出すのは章自身の confirmed)。
    """
    fpath = _role_spelling(p if p.is_absolute() else (root / p))
    if fpath.suffix != ".md":
        return _V_PASS, ""
    docset, detail, source = _docset_of(fpath, root)
    if docset in (_DOCSET_ABSENT, _DOCSET_ELSEWHERE):
        return _V_PASS, ""
    if docset == _DOCSET_UNVERIFIABLE and fpath.name in EXEMPT_NAMES:
        return _V_PASS, ""
    try:
        info = os.stat(fpath)
    except (FileNotFoundError, NotADirectoryError):
        return _V_PASS, ""  # 新規 Write
    except OSError as exc:
        return _V_UNVERIFIABLE, f"章を確かめられない: {exc}。読めるようにしてから書く"
    if not stat.S_ISREG(info.st_mode):
        return _V_PASS, ""
    try:
        content = fpath.read_bytes()
        text = content.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        return _V_UNVERIFIABLE, f"章を読めない: {exc}。読めるようにしてから書く"
    fm = parse_frontmatter(text)
    if fm.get("status") != "confirmed":
        return _V_PASS, ""  # draft 等
    if docset == _DOCSET_UNVERIFIABLE:
        return _V_UNVERIFIABLE, f"{detail}。{_UNVERIFIABLE_REMEDY}"
    # ここから status:confirmed。正本 spec-state が解決できないなら confirmed 章限定で fail-closed。
    spec = load_spec_state(root, source)
    if spec is None:
        return _V_CONFIRMED_UNRESOLVED, f"正本 {source or SPEC_STATE_NAME} を確かめられない"
    refs = _extract_cell_refs(fm)
    if not refs:
        # 憲法章は foundation を正本とする確定章。foundation 未確定の憲法章や
        # その他の対応セル不明章は誤爆回避で通す。
        if _is_constitution_chapter(p, fm) and _foundation_confirmed(spec):
            return _V_PROTECTED, ""
        return _V_PASS, ""
    # 章粒度の集約: 全対応セルが終端かつ非再オープンのときだけ保護。1 つでも
    # 非終端 / 再オープン / 解決不能セルがあれば「明確に protected」でない → 通す。
    statuses = [cell_status(_resolve_cell(spec, cat, plat)) for cat, plat in refs]
    for (cat, plat), status in zip(refs, statuses):
        if status == _CELL_INVALID:
            return _V_UNVERIFIABLE, (
                f"正本 {source or _CANONICAL_SUFFIX} のセル {cat}/{plat} を確かめられない (無いか、状態が契約に無い)。"
                "apply-spec-transition.py で正しい状態に直す"
            )
    if all(status == _CELL_TERMINAL for status in statuses):
        return _V_PROTECTED, ""
    return _V_PASS, ""


# ── 正本 spec-state.json 直接書換ガード ─────────────────────────────────────
def _resolve_target_path(p: Path, root: Path) -> Path:
    """全 tool 共通: 相対 target は project root 起点、authority は symlink 解決後。"""
    p = p.expanduser()
    absolute = p if p.is_absolute() else root / p
    return absolute.resolve()


def _is_canonical_spec_state(p: Path, root: Path) -> bool:
    """対象が正本 spec-state.json (<root>/system-spec/spec-state.json) 自身か。

    実パスか実体 (st_dev, st_ino) が同じときだけ True。別位置の同名 spec-state.json (テスト fixture 等) は
    正本でないため False (交差汚染回避)。どちらかを stat できない (無いのでなく、権限などで) ときは、
    別名 (hardlink) の正本かもしれないので True (守る側)。
    """
    return _same_file(
        _resolve_target_path(p, root), _resolve_target_path(canonical_spec_state_path(root), root), unknown=True
    )


def has_confirmed_content(path: Path) -> bool:
    """spec-state を書き換えると章の保護が外れうるか (書込みの判定用。確かめられなければ True)。

    章の判定 (load_spec_state) とは読み方を分ける。章の判定は読めない正本で確定章を止める側に倒し、
    書込みの判定は読めない正本を「確定セルあり」として書込みを止める側に倒す。
    True: 終端 (確定 or 対象外) で再オープンされていないセルか invalid のセルがある、foundation が
    確定済み、または読めない・UTF-8 でない・JSON でない・形が違う。False: ファイルが無い
    (新規作成を妨げない)、またはすべてのセルが未収集か再オープン済みで foundation も確定していない。
    """
    try:
        data = json.loads(path.read_bytes().decode("utf-8"))
    except (FileNotFoundError, NotADirectoryError):
        return False
    except Exception:
        return True
    if not isinstance(data, dict) or not isinstance(data.get("matrix"), dict):
        return True
    foundation = data.get("requirements_foundation", {})
    if not isinstance(foundation, dict) or not isinstance(foundation.get("confirmed", False), bool):
        return True
    if foundation.get("confirmed"):
        return True
    for row in data["matrix"].values():
        if not isinstance(row, dict):
            return True
        if any(cell_status(cell) != _CELL_OPEN for cell in row.values()):
            return True
    return False


def spec_state_has_confirmed_cell(root: Path) -> bool:
    """正本 spec-state.json を書き換えると章の保護が外れうるか (has_confirmed_content を正本に掛ける)。"""
    return has_confirmed_content(_resolve_target_path(canonical_spec_state_path(root), root))


# ── 判定の入力 (章の保護の判定が読むファイル) ─────────────────────────────
# compile-spec-doc.py の BINDING_SUFFIX と同じ値 (試験で一致を確かめる)。既定の正本でない spec-state から
# compile すると、compile はその spec-state の隣に束ね記録を書く。hook は書込み先の隣に束ね記録があれば、
# その spec-state を docset が記録した spec-state として守る (project を走査しない)。
_BINDING_SUFFIX = ".compiled-docsets.json"
_INPUT_CHAPTER = "chapter"        # 章自身 (status・spec_cells)
_INPUT_PROVENANCE = "provenance"  # 章と同じ dir の compile-provenance.json (有無と中身で docset の種類が決まる)
_INPUT_SPEC_STATE = "spec_state"  # 判定に使う spec-state (既定の場所は既定の正本、match は記録した spec-state)
_INPUT_BINDING = "binding"        # 記録した spec-state の束ね記録 (既定の正本でない spec-state のとき)
# docset の種類ごとに章の判定 (chapter_judgement) が読むファイル。唯一の表で、書込みの判定
# (_input_write_reason) と試験 (入力を書き換えても保護が外れない) がこの表を使う。
# - default: 証跡が無いか書き先が別なら既定の正本で、証跡が一致すれば記録した spec-state が既定の正本と
#   同じ実体のときだけ既定の正本で判定する (それ以外は unverifiable)。どの道も既定の正本か遮断に行き着く。
# - match: 記録した spec-state が既定の正本でなければ、その束ね記録に書き先があることも確かめる。
# - unverifiable: 章の中身を読まずに止めるので spec-state は読まない。束ね記録に書き先が無くて照らせない
#   ときは束ね記録を書き換えると match に変わるので、束ね記録も入力に数える。
# - absent・elsewhere は system-spec/ の外の章を守らない。証跡を書き換えても保護は強まるだけ。
DECISION_INPUTS = {
    _DOCSET_DEFAULT: (_INPUT_CHAPTER, _INPUT_PROVENANCE, _INPUT_SPEC_STATE),
    _DOCSET_MATCH: (_INPUT_CHAPTER, _INPUT_PROVENANCE, _INPUT_SPEC_STATE, _INPUT_BINDING),
    _DOCSET_UNVERIFIABLE: (_INPUT_CHAPTER, _INPUT_PROVENANCE, _INPUT_BINDING),
    _DOCSET_ABSENT: (_INPUT_PROVENANCE,),
    _DOCSET_ELSEWHERE: (_INPUT_PROVENANCE,),
}
_UNVERIFIABLE_REMEDY = "compile を再実行して生成証跡を書き直す"
_BLOCKING_VERDICTS = frozenset({"protected", "confirmed_unresolved", "unverifiable"})


def _same_file(a: Path, b: Path, *, unknown: bool) -> bool:
    """実パスが同じか、どちらも在って (st_dev, st_ino) が同じ (hardlink・大文字小文字違い) なら True。

    どちらかが無い (FileNotFound・NotADirectory) なら別の実体。それ以外の理由で stat できないときは
    unknown を返す。守る向きは呼ぶ側で決める: 正本かを問うなら True、判定の入力を数えるなら False
    (別の実体とみなすと束ね記録も入力に入る)。
    """
    if a == b:
        return True
    try:
        left, right = os.stat(a), os.stat(b)
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        return unknown
    return (left.st_dev, left.st_ino) == (right.st_dev, right.st_ino)


def _binding_path(spec_state: Path) -> Path:
    return spec_state.with_name(spec_state.name + _BINDING_SUFFIX)


def _role_spelling(path: Path) -> Path:
    """大小文字を区別しない実ファイルシステムでは予約名・拡張子の別表記も同じ役割にする。"""
    folded = path.name.casefold()
    if folded == _PROVENANCE_NAME:
        candidate = path.with_name(_PROVENANCE_NAME)
    elif folded.endswith(_BINDING_SUFFIX):
        candidate = path.with_name(path.name[:-len(_BINDING_SUFFIX)] + _BINDING_SUFFIX)
    elif path.suffix.casefold() == ".md":
        candidate = path.with_suffix(".md")
    else:
        return path
    return candidate if _same_file(path, candidate, unknown=False) else path


def decision_inputs(chapter: Path, root: Path) -> list[tuple[str, Path]]:
    """章 1 つの判定が読むファイルを (役割, 実パス) の列で返す (DECISION_INPUTS から引く)。"""
    fpath = _resolve_target_path(chapter, root)
    docset, _, source = _docset_of(fpath, root)
    paths = {_INPUT_CHAPTER: fpath, _INPUT_PROVENANCE: fpath.parent / _PROVENANCE_NAME}
    canonical = _resolve_target_path(canonical_spec_state_path(root), root)
    if docset == _DOCSET_DEFAULT:
        paths[_INPUT_SPEC_STATE] = canonical
    elif source is not None:  # match と、束ね記録で照らせない unverifiable は記録した spec-state を返す
        spec = _resolve_target_path(Path(source), root)
        paths[_INPUT_SPEC_STATE] = spec
        if not _same_file(spec, canonical, unknown=False):
            paths[_INPUT_BINDING] = _binding_path(spec)
    return [(role, paths[role]) for role in DECISION_INPUTS[docset] if role in paths]


def _blocked_chapter_in(directory: Path, root: Path) -> str:
    """dir の直下に、書込みを止める章 (確定章・確かめられない章) があればその名前を返す。"""
    try:
        with os.scandir(directory) as entries:
            names = sorted(entry.name for entry in entries if entry.name.endswith(".md"))
    except (FileNotFoundError, NotADirectoryError):
        return ""
    except OSError as exc:
        return f"{directory} を列挙できない: {exc}"
    for name in names:
        if name not in EXEMPT_NAMES and chapter_verdict(directory / name, root) in _BLOCKING_VERDICTS:
            return name
    return ""


def _input_write_reason(path: Path, root: Path) -> str:
    """書込み先 (実パス) が、章を守る判定の入力 (章を除く) で、書き換えると保護が外れうるなら理由を返す。

    正規の更新の手段は script (apply-spec-transition.py・compile-spec-doc.py) で、hook はその引数を
    書込み先として読まないので通る。直接の書込み (Write/Edit/Bash の書込み先) だけを止める。
    """
    path = _role_spelling(path)
    if _is_canonical_spec_state(path, root):
        return "正本 spec-state.json (確定セルを含む)" if has_confirmed_content(path) else ""
    if path.name == _PROVENANCE_NAME:
        blocked = _blocked_chapter_in(path.parent, root)
        return f"確定章のある docset の生成証跡 ({blocked})" if blocked else ""
    if path.name.endswith(_BINDING_SUFFIX) and path.name != _BINDING_SUFFIX:
        # 束ね記録は compile だけが書く。書き換えると照らせない docset が match に変わりうるので、
        # 束ねる spec-state が在る (か確かめられない) 限り直接の書込みを止める。
        spec = path.with_name(path.name[: -len(_BINDING_SUFFIX)])
        try:
            os.lstat(spec)
        except (FileNotFoundError, NotADirectoryError):
            return ""
        except OSError:
            pass
        return f"spec-state {spec.name} の束ね記録"
    try:
        os.lstat(_binding_path(path))
    except (FileNotFoundError, NotADirectoryError):
        return ""
    except OSError:
        pass  # 束ね記録の有無を確かめられない: 記録した spec-state とみなす (守る側)
    return "docset が記録した spec-state (確定セルを含む)" if has_confirmed_content(path) else ""


def _linked_write_reason(path: Path, root: Path) -> str:
    """既存の hard link の書込先が、別名の保護対象と同じ実体かを確認する。

    通常のファイルには親以外の探索を行わない。複数のディレクトリエントリを
    持つ実体だけを、project の中で inode と device を照らして判定する。
    """
    try:
        # 呼出元で symlink を解いた実パス。別名の情報は中身を開かずに得る。
        target = os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return ""
    except OSError as exc:
        return f"別名の実体を確かめられない ({exc})"
    if not stat.S_ISREG(target.st_mode) or target.st_nlink < 2:
        return ""

    identity = (target.st_dev, target.st_ino)
    matching = 0
    unreadable = None
    pending = [root]
    while pending:
        directory = pending.pop()
        try:
            with os.scandir(directory) as entries:
                for entry in entries:
                    if entry.is_dir(follow_symlinks=False):
                        pending.append(Path(entry.path))
                        continue
                    if entry.inode() != target.st_ino:
                        continue
                    info = entry.stat(follow_symlinks=False)
                    if (info.st_dev, info.st_ino) != identity:
                        continue
                    matching += 1
                    alias = Path(entry.path)
                    if _input_write_reason(alias, root) or chapter_verdict(alias, root) in _BLOCKING_VERDICTS:
                        return f"保護対象と同じ実体 (hard link) の別名への書込み ({alias})"
                    if matching == target.st_nlink:
                        return ""
        except OSError as exc:
            unreadable = exc
    if unreadable is not None:
        return f"hard link の別名が保護対象か確かめられない ({unreadable})"
    return ""


# ── Bash 解析 (書込み先の実パスで判定) ─────────────────────────────────────
# 書込み先候補の列は str (書込み先のパス) と None (書込みはあるが書込み先を静的に特定できない) からなる。
def _redirect_targets(cmd: str) -> list[str]:
    """字面の出力リダイレクト先 (shell として解析できないときの代替経路)。"""
    out = []
    for m in _REDIRECT.finditer(cmd):
        t = m.group(1).strip().strip('"').strip("'")
        if t:
            out.append(t)
    return out


def _split_heredocs(cmd: str) -> tuple[str, list[str]]:
    """heredoc の本文を shell 部から切り離す。

    区切り語を __HEREDOC_<n>__ に置き換え、本文は n 番目に返す (どのコマンドの stdin かを対応付けるため)。
    終端行が見つからない `<<` (引用内の演算子など) は heredoc とみなさずそのまま残す。
    """
    lines = cmd.split("\n")
    shell: list[str] = []
    bodies: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        for m in list(_HEREDOC_OP.finditer(line)):
            delim = m.group(2) or m.group(3) or m.group(4)
            for j in range(i, len(lines)):
                end = lines[j].lstrip("\t") if m.group(1) else lines[j]
                if end.rstrip() == delim:
                    bodies.append("\n".join(lines[i:j]))
                    line = line.replace(m.group(0), f"<< __HEREDOC_{len(bodies) - 1}__", 1)
                    i = j + 1
                    break
            else:
                break
        shell.append(line)
    return "\n".join(shell), bodies


def _shell_tokens(text: str) -> list[str] | None:
    """shell 部を引用解除済みのトークン列へ。演算子 (; | & 改行 リダイレクト) は独立トークンになる。

    引用が閉じない等で解析できなければ None。`#` はコメントとして扱わない (`${#x}` や URL を
    切り落として後続の書込みを見逃さないため)。
    """
    lex = shlex.shlex(text.replace("\\\n", " "), posix=True, punctuation_chars=_SHELL_PUNCT)
    lex.whitespace_split = True
    lex.whitespace = " \t\r"
    lex.commenters = ""
    try:
        return list(lex)
    except ValueError:
        return None


def _nonopt_args(args: list[str], value_opts: set[str] = frozenset()) -> list[str]:
    """オプションとその値を除いた引数 (`--` 以降は全て引数)。"""
    out: list[str] = []
    skip = False
    for idx, a in enumerate(args):
        if skip:
            skip = False
            continue
        if a == "--":
            out.extend(args[idx + 1:])
            break
        if a in value_opts:
            skip = True
            continue
        if a.startswith("-") and a != "-":
            continue
        out.append(a)
    return out


def _is_dir_target(token: str, root: Path) -> bool:
    if token.endswith("/"):
        return True
    p = Path(token).expanduser()
    try:
        return (p if p.is_absolute() else root / p).is_dir()
    except OSError:
        return False


def _is_hard_link(name: str, args: list[str]) -> bool:
    """ln が symlink でなく hard link を作るか (-s・--symbolic・-sf などの組を見る)。"""
    if name != "ln":
        return False
    return not any(
        a in ("-s", "--symbolic") or (a.startswith("-") and not a.startswith("--") and "s" in a[1:])
        for a in args
    )


def _copy_like_targets(name: str, args: list[str], root: Path) -> list[str]:
    """cp/mv/install/ln の書込み先。宛先がディレクトリなら <宛先>/<元の basename>。

    mv は元も消える。hard link (ln の -s なし) は元に別名を足し、別名から書けば元が変わるので、元も
    書込み先に数える (守る章や spec-state の別名を作らせない)。symlink は実パスで判定するので数えない。
    """
    keep_source = name == "mv" or _is_hard_link(name, args)
    dest = None
    for idx, a in enumerate(args):
        if a == "-t" and idx + 1 < len(args):
            dest = args[idx + 1]
        elif a.startswith("--target-directory="):
            dest = a.split("=", 1)[1]
    pos = [a for a in _nonopt_args(args, _VALUE_OPTS.get(name, set()) | {"-t"}) if a != dest]
    if dest is None:
        if len(pos) < 2:
            return pos  # `ln -s x` のように宛先が cwd になる形。引数自体を候補にしておく
        dest, pos = pos[-1], pos[:-1]
        if not _is_dir_target(dest, root):
            return pos + [dest] if keep_source else [dest]
    joined = [f"{dest.rstrip('/')}/{Path(s).name}" for s in pos]
    return pos + joined if keep_source else joined


def _sed_targets(args: list[str]) -> list[str]:
    """sed の in-place 書込み先 (-i が無ければ stdout へ出すだけなので書込みなし)。"""
    inplace = False
    script_given = False
    files: list[str] = []
    idx = 0
    while idx < len(args):
        a = args[idx]
        if a in ("-e", "--expression", "-f", "--file"):
            script_given = True
            idx += 2
            continue
        if a.startswith(("--expression=", "--file=")):
            script_given = True
        elif a == "--in-place" or a.startswith("--in-place="):
            inplace = True
        elif a.startswith("-") and not a.startswith("--") and len(a) > 1:
            if "i" in a[1:]:
                inplace = True
                # BSD の `sed -i '' ...` は次の空トークンが拡張子。
                if a == "-i" and idx + 1 < len(args) and args[idx + 1] == "":
                    idx += 1
        else:
            files.append(a)
        idx += 1
    if not inplace:
        return []
    return files if script_given else files[1:]


def _uses_mutator(args: list[str]) -> bool:
    """xargs / find -exec が起動するコマンドが変更系か (sed は -i を伴うときだけ)。"""
    names = [os.path.basename(a) for a in args]
    if any(n in _MUTATORS - {"sed"} or n in _SHELLS or _PYTHON.match(n) for n in names):
        return True
    return "sed" in names and any(a.startswith(("--in-place", "-i")) for a in args)


def _py_callee(call: ast.Call) -> str:
    """呼び出し先の dotted 名 (open / os.remove / shutil.move 等)。決まらなければ空文字。"""
    f = call.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
        return f"{f.value.id}.{f.attr}"
    return ""


def _py_path_pattern(node: ast.AST) -> str:
    """書込み先の式を文字列へ。静的に決まらない部分は `$` に置く (後段で書込み先不明として扱う)。"""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(
            v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) else "$" for v in node.values
        )
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return f"{_py_path_pattern(node.left)}/{_py_path_pattern(node.right)}"
    if isinstance(node, ast.Call) and _py_callee(node) in ("Path", "PurePath", "pathlib.Path") and node.args:
        return "/".join(_py_path_pattern(a) for a in node.args)
    return "$"


def _py_mode_writes(mode: ast.AST | None, *, unknown: bool) -> bool:
    """open の mode が書込み (w/a/x/+) か。mode が式で決まらないときは unknown を返す。"""
    if mode is None:
        return False
    if isinstance(mode, ast.Constant) and isinstance(mode.value, str):
        return bool(_PY_MODE.match(mode.value)) and any(c in mode.value for c in "wax+")
    return unknown


def _py_kwarg(call: ast.Call, name: str) -> ast.AST | None:
    return next((kw.value for kw in call.keywords if kw.arg == name), None)


def _python_write_targets(code: str) -> list[str | None]:
    """python コードの書込み先。file handle の .write/json.dump は open 側で捉える。"""
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError):
        return [None] if _PY_WRITE.search(code) else []
    out: list[str | None] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        callee = _py_callee(node)
        f = node.func
        if callee in _PY_OPENERS:
            mode = node.args[1] if len(node.args) > 1 else _py_kwarg(node, "mode")
            if node.args and _py_mode_writes(mode, unknown=True):
                out.append(_py_path_pattern(node.args[0]))
        elif callee in _PY_FUNC_WRITERS:
            out.extend(_py_path_pattern(node.args[k]) for k in _PY_FUNC_WRITERS[callee] if k < len(node.args))
        elif isinstance(f, ast.Attribute) and f.attr == "open":  # Path(...).open('w')
            mode = node.args[0] if node.args else _py_kwarg(node, "mode")
            if _py_mode_writes(mode, unknown=False):
                out.append(_py_path_pattern(f.value))
        elif isinstance(f, ast.Attribute) and f.attr in ("write_text", "write_bytes", "unlink"):
            out.append(_py_path_pattern(f.value))
        elif isinstance(f, ast.Attribute) and f.attr == "hardlink_to":  # alias.hardlink_to(元)
            out.append(_py_path_pattern(f.value))
            out.extend(_py_path_pattern(a) for a in node.args[:1])
    return out


def _command_write_targets(
    args: list[str], stdin_bodies: list[str], root: Path, depth: int
) -> list[str | None]:
    """単純コマンド 1 つの書込み先 (リダイレクトは呼び出し側で集める)。"""
    idx = 0
    wrapped = False
    while idx < len(args) and (
        args[idx] in _WRAPPERS or args[idx] in _KEYWORDS or _ASSIGNMENT.match(args[idx])
        or (wrapped and args[idx].startswith("-"))
    ):
        wrapped = wrapped or args[idx] in _WRAPPERS
        idx += 1
    if idx >= len(args):
        return []
    name = os.path.basename(args[idx])
    rest = args[idx + 1:]
    if _PYTHON.match(name):
        if "-c" in rest:
            pos = rest.index("-c") + 1
            return _python_write_targets(rest[pos]) if pos < len(rest) else []
        # `python3 -` か script 指定なしなら heredoc 本文がコード。script 指定時は本文はデータ。
        if "-" in rest or not _nonopt_args(rest):
            return [t for body in stdin_bodies for t in _python_write_targets(body)]
        return []
    if name in _SHELLS or name == "eval":
        if depth >= _MAX_DEPTH:
            return [None]
        if name == "eval":
            return _bash_write_targets(" ".join(rest), root, depth + 1)
        if "-c" in rest:
            pos = rest.index("-c") + 1
            return _bash_write_targets(rest[pos], root, depth + 1) if pos < len(rest) else []
        if not _nonopt_args(rest):
            return [t for body in stdin_bodies for t in _bash_write_targets(body, root, depth + 1)]
        return []
    if name == "sed":
        return _sed_targets(rest)
    if name in ("cp", "mv", "install", "ln"):
        return _copy_like_targets(name, rest, root)
    if name in ("tee", "rm", "truncate", "unlink", "shred"):
        return _nonopt_args(rest, _VALUE_OPTS.get(name, set()))
    if name == "dd":
        return [a[3:] for a in rest if a.startswith("of=")]
    if name == "xargs":
        return [None] if _uses_mutator(rest) else []
    if name == "find":
        if "-delete" in rest:
            return [None]
        for opt in ("-exec", "-execdir", "-ok", "-okdir"):
            if opt in rest and _uses_mutator(rest[rest.index(opt) + 1:]):
                return [None]
    return []


def _head_assignments(args: list[str]) -> list[tuple[str, str]]:
    """単純コマンド 1 つが行う静的な代入 (VAR=value・env VAR=value・export VAR=value)。"""
    out: list[tuple[str, str]] = []
    idx = 0
    wrapped = False
    while idx < len(args):
        a = args[idx]
        if a in _WRAPPERS or a in _KEYWORDS or (wrapped and a.startswith("-")):
            wrapped = wrapped or a in _WRAPPERS
        elif _ASSIGNMENT.match(a):
            name, value = a.split("=", 1)
            out.append((name, value))
        else:
            break
        idx += 1
    if idx < len(args) and args[idx] in _ASSIGN_BUILTINS:
        for a in args[idx + 1:]:
            if _ASSIGNMENT.match(a):
                name, value = a.split("=", 1)
                out.append((name, value))
    return out


def _resolve_vars(token: str, variables: dict[str, str | None]) -> str:
    """token の $VAR / ${VAR} を、値が 1 つに決まる静的代入で置き換える (未知・値が割れる変数は残す)。"""
    def repl(m: re.Match) -> str:
        value = variables.get(m.group(1) or m.group(2))
        return value if value is not None else m.group(0)

    cur = token
    for _ in range(_MAX_DEPTH):
        nxt = _VAR_REF.sub(repl, cur)
        if nxt == cur:
            break
        cur = nxt
    return cur


def _bash_write_targets(cmd: str, root: Path, depth: int = 0) -> list[str | None]:
    """Bash コマンドの書込み先候補を集める。書込み先の変数は同じコマンド内の静的代入で一段解決する。"""
    shell, bodies = _split_heredocs(cmd)
    toks = _shell_tokens(shell)
    if toks is None:
        # shell として解析できない → 字面のリダイレクト先を拾い、書込み指標があれば書込み先不明とする。
        out: list[str | None] = list(_redirect_targets(shell))
        if any(pat.search(cmd) for pat, _ in _MUTATION_TOOLS) or _PY_WRITE.search(cmd):
            out.append(None)
        return out
    out = []
    args: list[str] = []
    heredocs: list[str] = []
    # 変数名 → 代入値。再代入で値が割れた変数は None (解決しない)。
    variables: dict[str, str | None] = {}

    def flush() -> None:
        if args:
            for name, value in _head_assignments(args):
                variables[name] = value if variables.get(name, value) == value else None
            out.extend(_command_write_targets(list(args), list(heredocs), root, depth))
        args.clear()
        heredocs.clear()

    idx = 0
    while idx < len(toks):
        t = toks[idx]
        if not t or any(c not in _SHELL_PUNCT for c in t):
            args.append(t)
            idx += 1
            continue
        if any(c in t for c in ";|\n()") or "&&" in t or t == "&":
            flush()
        nxt = toks[idx + 1] if idx + 1 < len(toks) else ""
        if _OUT_REDIRECT_OP.search(t):
            if args and args[-1].isdigit():
                args.pop()  # `2>` の fd 番号
            if not (t.endswith(">&") and (nxt.isdigit() or nxt == "-")):  # `2>&1` は fd 複製
                out.append(nxt)
            idx += 2
            continue
        if t.endswith("<"):  # `<` / `<<` / `<<<` の次は入力元
            m = _HEREDOC_MARK.fullmatch(nxt)
            if m and int(m.group(1)) < len(bodies):
                heredocs.append(bodies[int(m.group(1))])
            idx += 2
            continue
        idx += 1
    flush()
    return [_resolve_vars(t, variables) if t else t for t in out]


def _bash_chapter_reason(p: Path, root: Path, token: str) -> str:
    """Bash の書込み先 p (章 .md) を止める理由。止めないなら空文字。

    Write/Edit と同じ chapter_judgement を通し、正本や章を確かめられない場合も止める。
    """
    verdict, detail = chapter_judgement(p, root)
    if verdict == _V_PROTECTED:
        return f"確定章への書込み ('{token}') を遮断"
    if verdict in (_V_UNVERIFIABLE, _V_CONFIRMED_UNRESOLVED):
        return f"確定章か確かめられない章への書込み ('{token}') を遮断 ({detail})"
    return ""


def _protected_target_reason(token: str, root: Path) -> str:
    """静的に決まった書込み先 1 件が保護対象なら遮断理由、そうでなければ空文字。

    相対パスは root 起点で解決し、symlink を辿った実パスでも確定章 / 正本 spec-state を判定する。
    dir の書込み先 (rm -r 等) は配下の章ごとに判定する。project 内に列挙できない dir があれば、
    その中の確定章を確かめられないため止める。
    """
    real = _role_spelling(_resolve_target_path(Path(token), root))
    if _is_canonical_spec_state(real, root):
        return f"正本 spec-state.json への書込み ('{token}' の実パス) を遮断"
    reason = _input_write_reason(real, root)
    if reason:
        return f"{reason}への書込み ('{token}' の実パス) を遮断 (更新は apply-spec-transition.py か compile で行う)"
    reason = _bash_chapter_reason(real, root, token)
    if reason:
        return reason
    reason = _linked_write_reason(real, root)
    if reason:
        return reason
    try:
        is_dir = stat.S_ISDIR(os.stat(real).st_mode)
    except (FileNotFoundError, NotADirectoryError):
        return ""
    except OSError as exc:
        if real.is_relative_to(root):
            return f"確かめられない書込み先 ('{token}': {exc}) の変更を遮断"
        return ""
    # rm/mv/shutil.rmtree 等は directory 自体でなく配下の実体も変更する。
    # cp/install の directory 宛先は抽出側で実ファイルへ展開済みである。
    if not is_dir:
        return ""
    canon = _resolve_target_path(canonical_spec_state_path(root), root)
    try:
        canon_present = canon.is_file()
    except OSError:
        canon_present = True  # 確かめられないときは在るとみなす (守る側)
    if canon_present and canon.is_relative_to(real):
        return f"正本 spec-state.json を含むディレクトリ ('{token}') の変更を遮断"
    pending = [real]
    while pending:
        directory = pending.pop()
        try:
            with os.scandir(directory) as entries:
                for entry in entries:
                    if entry.is_dir(follow_symlinks=False):
                        pending.append(Path(entry.path))
                    elif entry.name.endswith(_BINDING_SUFFIX):
                        reason = _input_write_reason(Path(entry.path), root)
                        if reason:
                            return f"{reason}を含むディレクトリ ('{token}') の変更を遮断"
                    elif entry.name.endswith(".md"):
                        verdict = chapter_verdict(Path(entry.path), root)
                        if verdict == _V_PROTECTED:
                            return f"確定章を含むディレクトリ ('{token}') の変更を遮断"
                        if verdict in (_V_UNVERIFIABLE, _V_CONFIRMED_UNRESOLVED):
                            return f"確定章か確かめられない章を含むディレクトリ ('{token}') の変更を遮断"
        except OSError:
            if directory.is_relative_to(root):
                return f"列挙できない dir ('{directory}') があるため確定章を確かめられない ('{token}')"
    return ""


def _may_hit_protected(token: str) -> bool:
    """静的に決まらない書込み先が保護対象 (章 .md / spec-state.json) でありうるか。

    basename が静的に読めて .md でも spec-state.json でもなければ、変数部分が何であれ保護対象にならない。
    記録・生成物 (EXEMPT_NAMES) も保護対象にならない。
    """
    base = token.rstrip("/").rsplit("/", 1)[-1]
    if base in EXEMPT_NAMES:
        return False
    return (
        bool(_DYN_CHARS.search(base)) or base.endswith(".md") or base == SPEC_STATE_NAME
        or base == _PROVENANCE_NAME or base.endswith(_BINDING_SUFFIX)
    )


def _refs_canonical_spec_state(cmd: str) -> bool:
    """コマンドが正本 spec-state (system-spec/spec-state.json) を参照するか。"""
    return _CANONICAL_SUFFIX in cmd


def _refs_protected_area(cmd: str) -> bool:
    """コマンドが保護領域 (system-spec/ ディレクトリ) をパス境界付きで参照するか。

    `system-spec-harness/` 等の自plugin パス部分文字列では発火しない (パスセグメント境界一致)。
    """
    return bool(_PROTECTED_SEG.search(cmd))


def _refs_compiled_docset(cmd: str, root: Path, targets: list[str] = ()) -> bool:
    """コマンドが --out-dir に書いた docset (その dir か直下のファイル) を、静的に読める語で参照するか。

    語の途中に変数や glob があれば、その手前の dir を見る (build/spec/*.md は build/spec を参照する)。
    targets には、同じコマンドの代入で変数を解いた後の書込み先を渡す (OUT=build/spec; sed -i .. $OUT/*.md
    の $OUT/*.md は、語のままでは手前の dir を持たない。既定の場所は system-spec の文字列で見分けるので、
    この形でも止まる)。証跡を照らせない (unverifiable) dir も docset として数える (守る側)。
    """
    tokens = _shell_tokens(cmd)
    for token in [*(tokens if tokens is not None else cmd.split()), *targets]:
        head = _DYN_CHARS.split(token, 1)[0]
        if head != token:
            head = head.rsplit("/", 1)[0] if "/" in head else ""
        if not head or head.startswith("-"):
            continue
        path = _resolve_target_path(Path(head), root)
        try:
            is_dir = stat.S_ISDIR(os.stat(path).st_mode)
        except (FileNotFoundError, NotADirectoryError):
            continue
        except OSError:
            is_dir = False  # 中を確かめられない: 直下のファイルとみなし、その dir を照らす
        directory = path if is_dir else path.parent
        if _docset_state(directory, root)[0] in (_DOCSET_MATCH, _DOCSET_UNVERIFIABLE):
            return True
    return False


def bash_decision(cmd: str, root: Path) -> tuple[int, str]:
    """Bash コマンドの許可 (0) / 遮断 (2) を書込み先の実パスで判定する。

    保護パスがコマンド中に現れても、書込み先でなければ通す (読み取り元・診断データとしての言及)。
    """
    try:
        targets = _bash_write_targets(cmd, root)
    except Exception:
        targets = [None]  # 解析器の想定外の失敗は書込み先不明として扱う (保護領域を参照するときだけ遮断)
    ambiguous = False
    dynamic = []
    for t in targets:
        if t is None or _DYN_CHARS.search(t):
            ambiguous = ambiguous or t is None or _may_hit_protected(t)
            if t:
                dynamic.append(t)
            continue
        if t:
            reason = _protected_target_reason(t, root)
            if reason:
                return 2, reason
    # 書込み先を静的に特定できず、保護領域を参照する → 安全側で遮断 (層別 fail-closed)。
    if ambiguous and (
        _refs_protected_area(cmd) or _refs_canonical_spec_state(cmd) or _refs_compiled_docset(cmd, root, dynamic)
    ):
        return 2, (
            "保護領域 (system-spec/ 配下・--out-dir に書いた docset・正本 spec-state.json) を参照し、"
            "書込み先を静的に特定できない書換を安全側で遮断"
        )
    return 0, ""


# ── 中核ディシジョン ───────────────────────────────────────────────────────
def decide(payload: dict, root: Path) -> tuple[int, str]:
    """PreToolUse ペイロードから許可 (0) / 遮断 (2) と理由を返す。"""
    tool = payload.get("tool_name", "")
    ti = payload.get("tool_input") or {}
    if tool in ("Write", "Edit", "MultiEdit"):
        fp = ti.get("file_path") or ti.get("path") or ""
        if not fp:
            return 0, ""
        path = _role_spelling(_resolve_target_path(Path(fp), root))
        # (a) 正本 spec-state.json 自身への直接書換 (確定セルあり) は Bash 経路と同格に遮断。
        #     別位置の同名 spec-state.json (fixture 等) は正本でなく通す (交差汚染回避)。
        if _is_canonical_spec_state(path, root) and has_confirmed_content(path):
            return 2, (
                f"正本 spec-state.json '{fp}' への直接 {tool} を遮断 "
                "(確定セルを含む。確定変更は apply-spec-transition の R4-reopen 経由のみ)"
            )
        reason = _input_write_reason(path, root)
        if reason:
            return 2, (
                f"{reason} '{fp}' への直接 {tool} を遮断 "
                "(章を守る判定の入力。spec-state は apply-spec-transition.py、証跡と束ね記録は compile で更新する)"
            )
        # (b)(c) 確定章判定 (層別 fail-closed)。
        verdict, detail = chapter_judgement(path, root)
        if verdict == _V_PROTECTED:
            return 2, f"確定済み仕様章 '{fp}' への {tool} を遮断 (再オープン経由でのみ変更可)"
        if verdict == _V_CONFIRMED_UNRESOLVED:
            return 2, (
                f"status:confirmed 章 '{fp}' への {tool} を遮断 "
                f"({detail}。確定状態を確認不能)"
            )
        if verdict == _V_UNVERIFIABLE:
            return 2, f"確定章か確かめられない '{fp}' への {tool} を遮断 ({detail})"
        reason = _linked_write_reason(path, root)
        if reason:
            return 2, f"{reason}: '{fp}' への {tool} を遮断"
        return 0, ""
    if tool == "Bash":
        cmd = ti.get("command") or ""
        return bash_decision(cmd, root)
    return 0, ""


def main() -> int:
    """PreToolUse の入力を読み、0 (通す) か 2 (止める) を返す。ほかの終了コードは返さない。

    exit 0 と 2 以外は PreToolUse の遮断にならず tool が進むので、判定が終わらないときは止める側に倒す。
    - 入力が UTF-8 でない・JSON でない: 書込み先が分からず、守る範囲の中か確かめられない (L5j D3 の規則)。
    - 判定中の例外と KeyboardInterrupt (SIGINT): 判定を終えられないので止める。SIGTERM・SIGKILL は
      Python が例外にしないので、この関数では扱えない。
    """
    try:
        try:
            payload = json.load(sys.stdin)
        except ValueError as exc:  # UnicodeDecodeError と JSONDecodeError は ValueError
            code, reason = 2, (
                f"hook の入力 (PreToolUse の JSON) を読めず、書込み先が守る範囲の中か確かめられない "
                f"({type(exc).__name__}: {exc})"
            )
        else:
            code, reason = decide(payload, project_root())
    except (Exception, KeyboardInterrupt) as exc:
        # 対象の範囲を確かめられないときも保護する。exit 1 は PreToolUse の遮断にならない。
        code, reason = 2, f"書込み先の保護を確かめられない ({type(exc).__name__}: {exc})"
    if code == 2:
        sys.stderr.write(
            f"[{GUARD_NAME}] BLOCKED: {reason}。\n"
            "  確定済み仕様章 / 正本 spec-state.json は C01/C03 の単一 writer (根拠付き R4-reopen) 経由でのみ変更してください。\n"
        )
    return code


if __name__ == "__main__":
    sys.exit(main())
