#!/usr/bin/env python3
# /// script
# name: feedback_contract_ssot
# purpose: feedback_contract.criteria 制約の単一正本 (SSOT)。複数 lint/validator が共有する。
# inputs: []  (import 専用モジュール。CLI なし)
# outputs: []
# requires-python = ">=3.10"
# dependencies: []
# contexts: [A, B, C, D, E]
# network: false
# write-scope: none
# ///
"""feedback_contract.criteria の制約を一箇所に集約した SSOT モジュール。

従来 `id` の pattern / `verify_by` の enum / `loop_scope` / 必須キーは
  - build-flags.schema.json#/properties/feedback_contract
  - skill-build-trace.schema.json#/properties/feedback_contract
  - validate-build-trace.py の CRITERIA_ID_RE / CRITERIA_VERIFY_BY
の3者にミラーされ「値を変える際は3者同時更新」という drift 温床だった。
本モジュールを唯一の正本とし、validate-build-trace.py / lint-feedback-contract.py /
lint-content-review.py が import して共有する (Python による機械 SSOT)。

JSON schema 側は cross-file $ref をハンドロール validator が解決できないため、
本モジュールを正本とし schema の制約記述は「正本=feedback_contract_ssot.py」と注記する。
"""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

# --- criteria 単一正本 (この4定数が唯一の真実) ---
CRITERIA_ID_RE = re.compile(r"^(IN|OUT|C)[0-9]+$")
CRITERIA_VERIFY_BY = {"lint", "test", "script", "evaluator", "elegant-review", "live-trial", "human", "verification-obligation"}
LOOP_SCOPES = {"inner", "outer"}
REQUIRED_CRITERION_KEYS = ("id", "loop_scope", "text", "verify_by")

# --- kind 分類 (loop 実行系=criteria 必須 / ref・assign=N/A escape 可) ---
FEEDBACK_LOOP_KINDS = {"run", "wrap", "delegate"}
FEEDBACK_SKIP_KINDS = {"ref", "assign"}

# --- kind 抽出の単一実装 (lint 群が共有。末尾 # コメント / ハイフン kind を許容) ---
# 従来 lint-feedback-contract.py と lint-content-review.py が別正規表現を持ち、
# 片方だけ末尾コメントを許容する乖離 (kind: run  # ... を一方が None 誤判定) があった。
_KIND_RE = re.compile(r"^kind:\s*([a-z-]+)\s*(?:#.*)?$", re.M)


def read_kind(text: str) -> str | None:
    """SKILL.md frontmatter から kind 値を抽出 (末尾コメント・ハイフン許容)。"""
    m = _KIND_RE.search(text)
    return m.group(1) if m else None


# --- fail-closed フォールバック文面の単一正本 ---
# brief が per-skill criteria を持たない場合、render-frontmatter.py が下記既定を焼き込む。
# 全 loop-kind で skill 名/goal を差し替えただけの同語反復になり per-skill 性が空洞化する
# (Goodhart の罠)。内容妥当性は LLM 層 (content-review) が担保する二層分離が前提だが、
# 機械層でも「フォールバック既定がそのまま残存」は is_fallback_text で WARN 可視化する。
FALLBACK_INNER_SUFFIX = "の完了チェックリストと決定論 lint が全て exit0 で通過する"
FALLBACK_OUTER_SUFFIX = "が利用者の完了条件を満たすことを独立した文脈で確認する"
_LEGACY_FALLBACK_OUTER_PATTERN = re.compile(r"がユーザー目的を満たし、[\w-]+ の4条件が全て PASS する$")


def fallback_inner_text(skill_name: str) -> str:
    """brief 不在時の inner criteria 既定文 (render-frontmatter と同源)。"""
    return f"{skill_name} {FALLBACK_INNER_SUFFIX}"


def fallback_outer_text(goal: str) -> str:
    """brief 不在時の outer criteria 既定文 (render-frontmatter と同源)。"""
    return f"{goal} {FALLBACK_OUTER_SUFFIX}"


def is_fallback_text(text: object) -> bool:
    """criteria.text が brief 非導出のフォールバック既定 (同語反復) かを判定。"""
    t = str(text or "").strip()
    return t.endswith((FALLBACK_INNER_SUFFIX, FALLBACK_OUTER_SUFFIX)) or bool(
        _LEGACY_FALLBACK_OUTER_PATTERN.search(t)
    )


def validate_criteria(
    criteria: object,
    *,
    require_both_scopes: bool = True,
    prefix: str = "feedback_contract.criteria",
) -> list[str]:
    """criteria 配列を検査し errors のリストを返す (kind 非依存の純検査)。

    - 各 criterion に id/loop_scope/text/verify_by を要求
    - id は ^(IN|OUT|C)[0-9]+$ / 重複禁止
    - verify_by は CRITERIA_VERIFY_BY のいずれか
    - loop_scope は inner|outer
    - require_both_scopes=True なら inner と outer を最低各1件
    """
    errs: list[str] = []
    if not isinstance(criteria, list) or not criteria:
        return [f"{prefix} must be a non-empty array"]
    seen_ids: set[str] = set()
    seen_scopes: set[str] = set()
    for idx, item in enumerate(criteria):
        if not isinstance(item, dict):
            errs.append(f"{prefix}[{idx}] must be object")
            continue
        for key in REQUIRED_CRITERION_KEYS:
            v = item.get(key)
            if not (isinstance(v, str) and v.strip()):
                errs.append(f"{prefix}[{idx}].{key} is empty")
        cid = str(item.get("id", "")).strip()
        if cid and not CRITERIA_ID_RE.match(cid):
            errs.append(f"{prefix}[{idx}].id={cid!r} must match ^(IN|OUT|C)[0-9]+$")
        if cid and cid in seen_ids:
            errs.append(f"{prefix}[{idx}].id={cid!r} duplicated")
        seen_ids.add(cid)
        vb = str(item.get("verify_by", "")).strip()
        if vb and vb not in CRITERIA_VERIFY_BY:
            errs.append(
                f"{prefix}[{idx}].verify_by={vb!r} not in {sorted(CRITERIA_VERIFY_BY)}"
            )
        scope = str(item.get("loop_scope", "")).strip().lower()
        if scope and scope not in LOOP_SCOPES:
            errs.append(f"{prefix}[{idx}].loop_scope={scope!r} must be inner or outer")
        elif scope:
            seen_scopes.add(scope)
    if require_both_scopes:
        for required_scope in ("inner", "outer"):
            if required_scope not in seen_scopes:
                errs.append(
                    f"{prefix} must include >=1 {required_scope} loop_scope criterion"
                )
    return errs


# ─────────────────────────────────────────────────────────────────────────
# dogfooding 境界の SSOT (ADR)
# ─────────────────────────────────────────────────────────────────────────
# harness-creator 自身 (skill を量産する生成器メタプラグイン) に対する除外/非除外
# ルールは **機構ごとに非対称** である。従来は制御リテラル "harness-creator" が
#   - scripts/lint-feedback-protocol.py                         (feedback 配備/周知から除外)
#   - plugins/.../run-build-skill/scripts/sync-runtime-assets.py      (symlink 配備除外)
#   - scripts/lint-content-review.py (EXEMPT_PLUGINS=set() で「非除外」を空集合で暗黙表現)
# の3 consumer に独立散在し、非対称ルールの SSOT が存在しなかった (findings SS-01/08/10)。
# 本ブロックを唯一の正本とし、各 consumer は下記述語を import 共有する。除外プラグインを
# 足す / 意味を変える際は **ここだけ** を編集すれば全 consumer に伝播する。
#
# 非対称ルールの要約 (なぜ除外/非除外か):
#   | 機構                          | harness-creator | 理由                                            |
#   |-------------------------------|---------------|-------------------------------------------------|
#   | feedback-loop 配備/周知 (symlink/R6/R7) | 除外 (True) | 生成器自身=run-skill-feedback の正本。自分への symlink は循環 |
#   | content-review verdict (CI/pre-push)    | 非除外 (False) | dogfooding 対象。自己改善の品質も CI で機械強制する |
#   | iter-improve 被験体コピー (INV7)        | 交差時 True   | エンジン閉包 skill を被験体にすると編集エンジン=被験体の自己言及。隔離コピー強制 |
SELF_DOGFOODING_PLUGIN = "harness-creator"

# 収束ポリシー / 評価経路を構成するエンジン閉包 (INVARIANT 7)。iter-improve が
# この閉包の skill 自体を被験体にすると、編集エンジンと被験体が同一実体になり
# 評価が自己言及で壊れる。閉包の列挙はこの frozenset のみ (consumer への
# ハードコード散在禁止 = 上記 ADR と同じ規律)。閉包を広げる時はここだけを編集する。
ENGINE_SKILLS = frozenset({"run-build-skill"})

# Codex はプラグイン単体を cache へコピーするため、他プラグインから
# harness-creator 配下へ向く symlink は配布後に解決できない。そのため
# run-skill-feedback は各プラグインへ byte-identical な物理コピーとして配備する。
# ただし repo 全体の lint/eval では正本を1回だけ評価しないと、配布コピーが
# 独立 skill として重複計上される。下記の content-addressed 判定をその境界の
# SSOT とし、名前だけでは除外せず「正本とツリーが完全一致」の場合のみ除外する。
VENDORED_FEEDBACK_SKILL = "run-skill-feedback"

# byte-compile の生成物は配布物ではない。.pyc には元ファイルの絶対パスと mtime が
# 埋まるため、CI の py_compile や pytest の import で正本とコピーに別々に生成されると、
# 中身が同じでもツリーが不一致になり配布コピーが独立 skill として重複計上される。
# スクリプトを実行しただけで隣に __pycache__ ができるので、パスで除外して digest を
# 「実行したかどうか」ではなく配布する中身だけで決まる値にする。
_BYTECODE_CACHE_DIR = "__pycache__"
_BYTECODE_SUFFIXES = (".pyc", ".pyo")
# macOS の Finder がディレクトリを開くと置く .DS_Store も配布物ではない。正本とコピーの片方だけに
# できると、中身が同じでも digest が食い違い、配布コピーが独立 skill として重複計上される。
_FINDER_METADATA = ".DS_Store"
# pytest は起動したディレクトリに .pytest_cache (前回の失敗の記録など) を作る。skill のディレクトリで
# pytest を回しただけで content-review の digest が変わり、PASS の verdict が stale になる。
# .gitignore の対象で CI の checkout には無いので、置いたまま記録した digest は CI の値とも食い違う。
_PYTEST_CACHE_DIR = ".pytest_cache"


def _is_bytecode_cache(relative: Path) -> bool:
    return _BYTECODE_CACHE_DIR in relative.parts or relative.suffix in _BYTECODE_SUFFIXES


def _is_local_artifact(relative: Path) -> bool:
    """digest に含めない、手元で生成されるファイル (bytecode cache・pytest cache・.DS_Store)。"""
    return (
        _is_bytecode_cache(relative)
        or _PYTEST_CACHE_DIR in relative.parts
        or relative.name == _FINDER_METADATA
    )


def _is_excluded(relative: str, exclude: frozenset[str]) -> bool:
    return any(relative == item or relative.startswith(item + "/") for item in exclude)


# content-review verdict の target.skill_dir_digest が結び付く範囲。SKILL.md は
# target.skill_md_sha256 が bytes で結ぶので外す。scripts/・tests/・fixtures/ はモデルが
# 指示として読むものではなく、挙動は test と coverage 記録が確かめるので外す。
# references/・prompts/・schemas/・templates/ などモデルが読む文書は含める
# (references/ を変えても verdict が古くならなかった穴を塞ぐ。harness-g67)。
CONTENT_REVIEW_DIGEST_EXCLUDE = frozenset({"SKILL.md", "scripts", "tests", "fixtures"})


def content_review_dir_digest(skill_dir: Path) -> str | None:
    """content-review verdict の target.skill_dir_digest に書く値。"""
    return directory_content_sha256(skill_dir, exclude=CONTENT_REVIEW_DIGEST_EXCLUDE)


# 改善後の範囲つき再レビュー (scoped re-review) で verdict を結び直せる範囲 (harness-g67)。
# 範囲つき再レビューは変えた節だけを見るので、変更が大きい・契約や基準に触れる・何度も重なる
# ときは全体の再レビューに戻す。sync-content-review-sha.py --scoped-review (書く側) と
# scripts/lint-content-review.py の連鎖検査 (読む側) が同じ値を使う。
SCOPED_REVIEW_KIND = "scoped-content-review"
SCOPED_REVIEW_DIR = "scoped-reviews"
SCOPED_REVIEW_MAX_SECTIONS = 3
SCOPED_REVIEW_MAX_CHANGED_LINES = 60
# 1 回の全体レビューのあとに範囲つき再レビューで結び直せる回数。全体レビューは verdict を
# 置き換えて sha_rebinds を空に戻すので、sha_rebinds の中の scoped_review の数で数える。
SCOPED_REVIEW_MAX_PER_FULL_REVIEW = 2
# 変えると成果物の約束そのものが変わる節。範囲つき再レビューでは結び直さない。
SCOPED_REVIEW_CONTRACT_SECTIONS = frozenset({"Purpose & Output Contract", "入出力契約"})
# 変更した本人や親 context は、自分の変更の範囲つき再レビューを書けない。
SCOPED_REVIEW_NON_INDEPENDENT = frozenset({"root", "self", "elegant-improvement-executor"})


def directory_content_sha256(root: Path, *, exclude: frozenset[str] = frozenset()) -> str | None:
    """Return a deterministic digest of a directory tree, or None if absent.

    Relative paths, entry kinds, file bytes, and symlink targets all participate
    in the digest.  This intentionally does not follow symlinks.  Python
    bytecode caches (``__pycache__`` / ``*.pyc`` / ``*.pyo``) are excluded
    because they are generated locally and embed the source path, and so are
    pytest's cache directory (``.pytest_cache``) and macOS Finder metadata
    (``.DS_Store``).  A directory participates only if it has a file, symlink,
    or other non-directory descendant left after exclusions.  An entry that
    cannot be read (file bytes or symlink target) yields None instead of raising.

    ``exclude`` names root-relative POSIX paths left out of the digest; a
    directory name leaves out everything beneath it as well.  The
    content-review verdict uses it through :func:`content_review_dir_digest`.
    """
    root = Path(root)
    if not root.is_dir():
        return None
    entries: list[tuple[Path, bytes]] = []
    populated_dirs: set[Path] = set()
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if _is_local_artifact(relative) or _is_excluded(relative.as_posix(), exclude):
            continue
        if path.is_symlink():
            kind = b"L"
        elif path.is_file():
            kind = b"F"
        elif path.is_dir():
            kind = b"D"
        else:
            kind = b"O"
        if kind != b"D":
            populated_dirs.update(relative.parents)
        entries.append((relative, kind))

    digest = hashlib.sha256()
    for relative, kind in sorted(entries, key=lambda entry: entry[0].as_posix()):
        if kind == b"D" and relative not in populated_dirs:
            continue
        payload = b""
        try:
            if kind == b"L":
                payload = os.readlink(root / relative).encode("utf-8")
            elif kind == b"F":
                payload = (root / relative).read_bytes()
        except OSError:
            return None
        digest.update(kind + b"\0" + relative.as_posix().encode("utf-8") + b"\0" + payload + b"\0")
    return digest.hexdigest()


def is_vendored_feedback_skill(skill_dir: Path, *, plugins_dir: Path) -> bool:
    """Whether skill_dir is an exact distribution copy of the canonical skill.

    The canonical harness-creator skill itself and same-named but modified copies
    remain evaluation targets.  Only byte-identical non-canonical copies are
    de-duplicated from repository-wide quality measurements.
    """
    skill_dir = Path(skill_dir)
    if skill_dir.name != VENDORED_FEEDBACK_SKILL:
        return False
    canonical = Path(plugins_dir) / SELF_DOGFOODING_PLUGIN / "skills" / VENDORED_FEEDBACK_SKILL
    try:
        if skill_dir.resolve() == canonical.resolve():
            return False
    except OSError:
        return False
    canonical_digest = directory_content_sha256(canonical)
    return canonical_digest is not None and directory_content_sha256(skill_dir) == canonical_digest


def is_feedback_deploy_exempt(plugin: str) -> bool:
    """run-skill-feedback の配備/周知 (symlink 配置・R6/R7 lint) から除外するか。

    harness-creator は True。harness-creator は run-skill-feedback の SSOT 正本を保持する
    生成器自身であり、自分自身へ symlink を貼ると循環参照になる。周知 (R6) も生成器
    には不要。sync-runtime-assets.apply_feedback_loop の symlink 配備除外も
    「量産先へ配備する対象から生成器自身を外す」という同一概念なのでこの述語を共有する。
    """
    return plugin == SELF_DOGFOODING_PLUGIN


def is_content_review_exempt(plugin: str) -> bool:
    """content-review verdict (CI/pre-push) の必須化から除外するか。

    常に False。harness-creator (生成器メタプラグイン) 自身も自己改善 (dogfooding) の
    品質を保証する対象であり、SKILL.md 変更時は
    eval-log/<plugin>/<skill>/content-review/{elegance,rubric}-verdict.json を必須とする。
    上の2述語と異なり **生成器自身も除外しない** のが非対称性の要点。現状この機構で
    除外されるプラグインは存在しないため常に False を返す (空集合 EXEMPT_PLUGINS の置換)。
    """
    return False


def requires_subject_copy(plugin_name: str, target_skill: str) -> bool:
    """iter-improve が被験体を隔離コピーしてから編集すべきか (INVARIANT 7)。

    harness-creator 自身のエンジン閉包 (ENGINE_SKILLS = 収束ポリシー/評価経路を構成する
    skill) を被験体にする交差時のみ True。編集エンジンと被験体の同一実体化 (自己言及で
    評価が壊れる) を防ぐ。通常 skill は直接編集を維持する (コピー強制は閉包交差時のみ)。
    """
    return plugin_name == SELF_DOGFOODING_PLUGIN and target_skill in ENGINE_SKILLS


def criteria_ids(criteria: object) -> set[str]:
    """criteria 配列から id 集合を抽出 (空白/非 dict は無視)。"""
    out: set[str] = set()
    if not isinstance(criteria, list):
        return out
    for item in criteria:
        if isinstance(item, dict):
            cid = str(item.get("id", "")).strip()
            if cid:
                out.add(cid)
    return out


def is_loop_kind(kind: object) -> bool:
    """loop 実行系 (run/wrap/delegate) なら True。criteria 必須判定に使う。"""
    return str(kind or "").strip().lower() in FEEDBACK_LOOP_KINDS


def extract_frontmatter_feedback_contract(skill_md_text: str) -> dict | None:
    """SKILL.md テキストの YAML frontmatter から feedback_contract dict を抽出。

    yaml が import 可能ならそれを使う。無ければ feedback_contract ブロックを
    最小インデントパーサで読む (criteria の id/loop_scope/text/verify_by のみ抽出)。
    見つからなければ None。
    """
    if not skill_md_text.startswith("---"):
        return None
    parts = skill_md_text.split("\n---", 1)
    if len(parts) < 2:
        return None
    fm_text = parts[0].lstrip("-").lstrip("\n")
    try:  # 任意依存
        import yaml  # type: ignore

        data = yaml.safe_load(fm_text) or {}
        if isinstance(data, dict):
            fc = data.get("feedback_contract")
            return fc if isinstance(fc, dict) else None
    except Exception:
        pass
    return _parse_feedback_contract_block(fm_text)


def _strip_inline_comment(raw: str) -> str:
    """YAML スカラ値から行末インラインコメントを落とし、引用符を外す。

    PyYAML 搭載環境と非搭載環境で値が食い違うと、ローカル緑・CI 赤 (あるいはその逆) を生む。
    実際 `verify_by: evaluator  # 検証主体は deck-evaluator` が PyYAML では 'evaluator'、
    こちらでは 'evaluator  # 検証主体は…' となり CI だけ enum 不一致で落ちた。
    YAML の規約どおり「空白に続く #」だけをコメント開始とみなす (URL の `a#b` は値の一部)。
    引用符付きスカラは閉じ引用符までを値とし、その内側の # は落とさない。
    """
    val = raw.strip()
    if val[:1] in ('"', "'"):
        quote = val[0]
        end = val.find(quote, 1)
        if end != -1:
            return val[1:end]
        return val[1:]
    return re.split(r"\s+#", val, maxsplit=1)[0].strip()


def _parse_feedback_contract_block(fm_text: str) -> dict | None:
    """yaml 非搭載環境向けの最小パーサ。

    frontmatter から `feedback_contract:` ブロックを取り出し、その配下の
    `criteria:` 配列要素 (- id: .. / loop_scope: .. / text: .. / verify_by: ..) を
    抽出する。max_iterations / skip_reason のスカラも拾う。
    """
    lines = fm_text.splitlines()
    n = len(lines)
    i = 0
    fc_indent = None
    block: list[str] = []
    while i < n:
        line = lines[i]
        if fc_indent is None:
            # `feedback_contract:` 行末に YAML インラインコメント (# ...) が付くケースを許容。
            # 実 SKILL.md は `feedback_contract: # per-skill 評価基準...` の形を取るため
            # `\s*$` 固定だと yaml 非搭載環境でブロックを取りこぼし全 criteria が None になる。
            if re.match(r"^feedback_contract:\s*(#.*)?$", line):
                fc_indent = len(line) - len(line.lstrip())
                i += 1
                continue
            i += 1
            continue
        # ブロック内: より浅いインデントの非空行で終了
        if line.strip() and (len(line) - len(line.lstrip())) <= fc_indent:
            break
        block.append(line)
        i += 1
    if fc_indent is None:
        return None
    fc: dict = {}
    criteria: list[dict] = []
    cur: dict | None = None
    for line in block:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        m = re.match(r"^(max_iterations|skip_reason):\s*(.+)$", stripped)
        if m and "- " not in line.split(":", 1)[0]:
            key, val = m.group(1), _strip_inline_comment(m.group(2))
            fc[key] = int(val) if key == "max_iterations" and val.isdigit() else val
            continue
        if stripped.startswith("- "):
            cur = {}
            criteria.append(cur)
            stripped = stripped[2:].strip()
            if not stripped:
                continue
        if cur is not None and ":" in stripped:
            key, val = stripped.split(":", 1)
            cur[key.strip()] = _strip_inline_comment(val)
    if criteria:
        fc["criteria"] = criteria
    return fc or None
