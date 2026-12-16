#!/usr/bin/env python3
# /// script
# name: sync-runtime-assets
# purpose: 明示した既存スキルに実行資産を配備する。
# inputs:
#   - argv: --task-graph SKILL_DIR または --feedback-loop PLUGIN_DIR [--refresh]
# outputs:
#   - stdout: 配備先の一覧
#   - stderr: 宣言の不一致、既存資産との競合またはファイル操作のエラー
# contexts: [B, C]
# network: false
# write-scope: 指定されたスキルの SKILL.md と scripts/ またはプラグインの skills/run-skill-feedback
# dependencies: []
# requires-python: ">=3.10"
# ///
"""既存スキル向けの実行資産を、宣言に従って明示的に配備する。"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"


import os


def _manifest_name(root: Path) -> str | None:
    """<root>/.claude-plugin/plugin.json の name。読めなければ None (raise しない)。"""
    try:
        manifest = json.loads(
            (root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
        )
    except Exception:
        return None
    return manifest.get("name") if isinstance(manifest, dict) else None


def _self_plugin_name() -> str | None:
    """このファイル自身が属する plugin の manifest name。

    リテラル直書きは制御リテラル散在として禁止 (tests/test_dogfooding_boundary.py)、
    SSOT 定数は「SSOT を探すのに plugin root が要る」循環のため使えない (この関数の
    結果が _load_feedback_contract_ssot() の入力になる)。__file__ は循環せず改名にも
    自動追従する第三の出所。plugin は入れ子にならないので、上向きに最初に見つかる
    manifest が自 plugin のもので確定する。
    """
    try:
        parents = Path(__file__).resolve().parents
    except Exception:
        return None
    for parent in parents:
        name = _manifest_name(parent)
        if name:
            return name
    return None


def _hc_env_root() -> Path | None:
    """env から自 plugin root を得る。他 plugin を指す値は拒否する。

    他 repo が .claude 平置き projection で本 plugin を借用している場合、
    env CLAUDE_PLUGIN_ROOT は **別 plugin** を指していることがある
    (ObsidianMemo では ubm-goal-setting)。空ではなく「存在するが別物」なので
    `if env:` では弾けない。manifest の name で自 plugin か検証する。
    借用側は HC_ROOT を設定すれば明示指定できる。
    拒否するのは manifest が読めて **別 plugin と確認できた** 場合だけにする。
    判定材料が無い (manifest 不在) env は従来どおり採用し、既存挙動を後退
    させない。vendored コピー先 (company-master / skill-intake) でも同様。
    読み込み時に呼ばれるため例外を外に伝えない。
    """
    expected = _self_plugin_name()
    if not expected:
        return None
    for _var in ("HC_ROOT", "CLAUDE_PLUGIN_ROOT"):
        raw = os.environ.get(_var)
        if not raw:
            continue
        try:
            root = Path(raw).expanduser()
        except Exception:
            continue
        _name = _manifest_name(root)
        if _name is None or _name == expected:
            return root.resolve()
    return None


def _load_feedback_contract_ssot():
    """feedback_contract_ssot が見つからないときは代わりの値を返す。"""
    import importlib.util

    candidates: list[Path] = []
    plugin_root = _hc_env_root()
    if plugin_root:
        candidates.append(plugin_root / "scripts" / "feedback_contract_ssot.py")
    here = Path(__file__).resolve()
    for ancestor in here.parents:
        candidates.append(ancestor / "scripts" / "feedback_contract_ssot.py")
    for cand in candidates:
        try:
            if cand.is_file():
                spec = importlib.util.spec_from_file_location("feedback_contract_ssot", cand)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)  # type: ignore[union-attr]
                return mod
        except Exception:
            continue
    return _fallback_feedback_contract_ssot()


def _fallback_feedback_contract_ssot():
    """SSOT 全滅時の最小 fallback。実行資産の配備で使う述語のみ提供。

    自プラグイン名を __file__ パス (plugins/<self>/skills/<skill>/scripts/) から
    導出し、判定用リテラルを直書きせず変数比較する (配備除外判定は「対象が自プラグイン
    自身か」であり self-derive が意味的に正しい)。SSOT 実装と同値で drift せず、散在
    リテラル禁止 (test_dogfooding_boundary) も満たす。vendored コピーが常在するため
    通常ここには到達しない (最終安全弁)。
    """
    import types

    self_plugin = Path(__file__).resolve().parents[3].name
    fc = types.SimpleNamespace()
    fc.SELF_DOGFOODING_PLUGIN = self_plugin
    fc.is_feedback_deploy_exempt = lambda plugin: plugin == self_plugin
    return fc


_FC = _load_feedback_contract_ssot()


TASK_GRAPH_ENGINE_SCRIPTS = (
    "extract-ready-set-from-checklist.py",
    "build-self-reflection-entry.py",
    "extract-capability-dependency-graph.py",
    "build-capability-graph-knowledge-entry.py",
)

# 2026-08 の script naming 正規化前に生成した task-graph engine 資産。
# update では新名資産と並存させず、旧 canonical bytes と一致する場合だけ除去する。
# 利用者が編集した同名 file や symlink/directory は自動削除せず fail-closed で止める。
LEGACY_TASK_GRAPH_ENGINE_SHA256 = {
    "ready-set-from-checklist.py": "bf3f65d197acc5043415acda4d078dbbd1bd7219499735274efa2e4a05f2b5fb",
    "self-reflect-append.py": "cf9c405abe3de42dec56412e82f55f87c2132bfd4e61d44ecce0e5d41a5d91dd",
    "record-capability-graph-knowledge.py": "65fdcc9f87095014b5a843b28d4fc221ae3d6f5377e1b42c80c947ead0edc862",
}


class DeploymentError(RuntimeError):
    pass


def _profile_requests_task_graph(profile: dict, skill_dir: Path | None = None) -> bool:
    """task-graph を要求する仕様または既存の宣言かを判別する。

    無指定の既存スキルはそれまでの実行形態を維持する。
    実在する依存グラフを扱う設計が `goal_seek.engine: task-graph`
    を指定した場合だけ engine 資産を同梱する。
    """
    goal_seek = profile.get("goal_seek")
    explicit = (
        str(goal_seek.get("engine", "")).strip() if isinstance(goal_seek, dict) else ""
    )
    if explicit:
        return explicit == "task-graph"
    if skill_dir is None:
        return False
    skill_md = skill_dir / "SKILL.md"
    if skill_md.is_symlink() or not skill_md.is_file():
        return False
    text = skill_md.read_text(encoding="utf-8")
    parts = text.split("---", 2)
    if not text.startswith("---") or len(parts) < 3:
        return False
    match = re.search(
        r"(?ms)^goal_seek\s*:\s*(?:#.*)?$.*?^\s+engine\s*:\s*([^\s#]+)", parts[1]
    )
    return bool(match and match.group(1).strip("'\"") == "task-graph")


def _set_goal_seek_scalar(text: str, key: str, value: str) -> str:
    """SKILL.md frontmatter の goal_seek.<key> を決定論的に upsert する。"""
    lines = text.splitlines()
    try:
        fm_end = lines.index("---", 1)
    except ValueError as exc:
        raise DeploymentError("generated SKILL.md frontmatter is not closed") from exc
    parent = next(
        (i for i in range(1, fm_end) if re.match(r"^goal_seek:\s*(?:#.*)?$", lines[i])),
        None,
    )
    if parent is None:
        raise DeploymentError("generated SKILL.md has no goal_seek frontmatter block")
    end = fm_end
    for i in range(parent + 1, fm_end):
        if lines[i] and not lines[i].startswith((" ", "\t", "#")):
            end = i
            break
    replacement = f"  {key}: {value}"
    for i in range(parent + 1, end):
        if re.match(rf"^\s+{re.escape(key)}\s*:", lines[i]):
            lines[i] = replacement
            return "\n".join(lines) + ("\n" if text.endswith("\n") else "")
    insert_at = parent + 1
    if key != "engine":
        for i in range(parent + 1, end):
            if re.match(r"^\s+engine\s*:", lines[i]):
                insert_at = i + 1
                break
    lines.insert(insert_at, replacement)
    return "\n".join(lines) + ("\n" if text.endswith("\n") else "")


def materialize_task_graph_engine(
    profile: dict, skill_dir: Path, templates_dir: Path
) -> list[Path]:
    """task-graph 宣言 の全 engine 資産と capability profile を冪等 materialize。

    同一宣言 + template bytes なら何度実行しても生成 bytes は同一。既に一致する
    ファイルは書き直さず、欠落または drift だけを canonical bytes へ戻す。
    """
    if not _profile_requests_task_graph(profile, skill_dir):
        return []
    source_dir = templates_dir / "task-graph-engine" / "scripts"
    dest_dir = skill_dir / "scripts"
    skill_md = skill_dir / "SKILL.md"

    # 全競合を write/unlink より前に検査する。途中で別 path の競合を発見して
    # legacy だけ消えた／一部 asset だけ更新された状態を残さない。
    if dest_dir.is_symlink():
        raise DeploymentError(f"task-graph engine destination directory is a symlink: {dest_dir}")
    if dest_dir.exists() and not dest_dir.is_dir():
        raise DeploymentError(f"task-graph engine destination is not a directory: {dest_dir}")
    if skill_md.is_symlink():
        raise DeploymentError(f"generated SKILL.md is a symlink: {skill_md}")
    if not skill_md.is_file():
        raise DeploymentError(f"generated SKILL.md is missing or not a file: {skill_md}")

    source_bytes: dict[str, bytes] = {}
    for name in TASK_GRAPH_ENGINE_SCRIPTS:
        source = source_dir / name
        if source.is_symlink() or not source.is_file():
            raise DeploymentError(f"missing or unsafe task-graph engine template: {source}")
        source_bytes[name] = source.read_bytes()
        dest = dest_dir / name
        if dest.is_symlink():
            raise DeploymentError(f"task-graph engine destination is a symlink: {dest}")
        if dest.exists() and not dest.is_file():
            raise DeploymentError(f"task-graph engine destination is not a file: {dest}")

    legacy_to_remove: list[Path] = []
    for name, expected_sha in LEGACY_TASK_GRAPH_ENGINE_SHA256.items():
        legacy = dest_dir / name
        if legacy.is_symlink():
            raise DeploymentError(f"legacy task-graph engine destination is a symlink: {legacy}")
        if not legacy.exists():
            continue
        if not legacy.is_file():
            raise DeploymentError(f"legacy task-graph engine destination is not a file: {legacy}")
        actual_sha = hashlib.sha256(legacy.read_bytes()).hexdigest()
        if actual_sha != expected_sha:
            raise DeploymentError(
                f"legacy task-graph engine asset was modified; migrate manually: {legacy}"
            )
        legacy_to_remove.append(legacy)

    content = skill_md.read_text(encoding="utf-8")
    content = _set_goal_seek_scalar(content, "engine", "task-graph")
    content = _set_goal_seek_scalar(
        content,
        "engine_profile",
        "checklist-graph  # planner の full task-spec graph と非同等 (縮小 profile)",
    )
    content = _set_goal_seek_scalar(
        content,
        "full_task_spec_graph",
        "false  # fail-closed capability claim。gap 一覧は build-plan.capability_gaps 参照",
    )

    dest_dir.mkdir(parents=True, exist_ok=True)
    for legacy in legacy_to_remove:
        legacy.unlink()

    written: list[Path] = []
    for name in TASK_GRAPH_ENGINE_SCRIPTS:
        dest = dest_dir / name
        expected = source_bytes[name]
        if not dest.is_file() or dest.read_bytes() != expected:
            dest.write_bytes(expected)
        written.append(dest)

    # 値だけでなく説明コメントも 1 定数として upsert し、量産物単体で claim の
    # 意味 (checklist-graph≠planner full graph / gap の所在) が読めるようにする。
    # 検査側 (_frontmatter_nested_value / lint check_engine_profile) は末尾
    # コメントを除去して照合するため byte 冪等・parity とも両立する。
    if skill_md.read_text(encoding="utf-8") != content:
        skill_md.write_text(content, encoding="utf-8")
    written.append(skill_md)
    return written


def _feedback_loop_source() -> Path:
    """Return the canonical run-skill-feedback directory from this plugin install."""
    # 他 plugin (例: ubm-goal-setting) も同名 skill を持ちうるため、env root は
    # 自 plugin を指すと確認できたものだけ候補にする (_hc_env_root)。
    plugin_root = _hc_env_root()
    candidates: list[Path] = []
    if plugin_root:
        candidates.append(plugin_root / "skills" / "run-skill-feedback")
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidates.append(parent / "skills" / "run-skill-feedback")
    for candidate in candidates:
        if candidate.is_dir() and not candidate.is_symlink():
            return candidate
    raise OSError("run-skill-feedback source not found")


def apply_feedback_loop(target_plugin_dir: Path, *, refresh: bool = False) -> Path:
    """量産先 plugin ディレクトリに skills/run-skill-feedback を実体コピーで配備する。

    marketplace install では plugin 境界を越える symlink が dangling し得るため、配布先には
    自己完結する実体ディレクトリを置く。既定では既存実体は no-op。refresh は明示した
    開発・配布時だけ正本を上書き同期し、配布先固有の追加ファイルは削除しない。既存 symlink は
    dangling 回帰を避けるため置換する。
    """
    target_plugin_dir = target_plugin_dir.resolve()
    # 生成器自身は配備除外 (自分への自己コピーは不要)。境界判定は SSOT 述語へ委譲。
    if _FC.is_feedback_deploy_exempt(target_plugin_dir.name):
        return target_plugin_dir / "skills" / "run-skill-feedback"
    skills_dir = target_plugin_dir / "skills"
    if skills_dir.is_symlink():
        raise OSError(f"refusing feedback deployment through symlink: {skills_dir}")
    skills_dir.mkdir(parents=True, exist_ok=True)
    dest = skills_dir / "run-skill-feedback"
    if dest.exists() and not dest.is_symlink() and not refresh:
        return dest
    if refresh and dest.is_dir() and not dest.is_symlink():
        # コピーを始める前に全て確認する。一部を更新した後で外向きlinkに気付くのを避ける。
        for existing in dest.rglob("*"):
            if existing.is_symlink():
                raise OSError(f"refusing feedback refresh through symlink: {existing}")
    if dest.is_symlink():
        dest.unlink()
    shutil.copytree(
        _feedback_loop_source(), dest, symlinks=False, dirs_exist_ok=refresh,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", ".pytest_cache", ".DS_Store"),
    )
    return dest


def main(argv=None):
    parser = argparse.ArgumentParser(description="既存スキルへの実行資産の配備")
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument("--task-graph", type=Path, help="task-graph を宣言したスキルのディレクトリ")
    operation.add_argument("--feedback-loop", type=Path, help="フィードバック機能を配備するプラグイン")
    parser.add_argument("--refresh", action="store_true", help="既存のフィードバック機能を正本と同期する")
    args = parser.parse_args(argv)
    if args.refresh and not args.feedback_loop:
        parser.error("--refresh には --feedback-loop を指定する")
    try:
        if args.task_graph:
            paths = materialize_task_graph_engine({}, args.task_graph, TEMPLATES)
            if not paths:
                raise DeploymentError("対象の SKILL.md に goal_seek.engine: task-graph の宣言が必要")
        else:
            paths = [apply_feedback_loop(args.feedback_loop, refresh=args.refresh)]
    except (OSError, DeploymentError) as exc:
        parser.exit(1, f"配備できない: {exc}\n")
    print(json.dumps({"files": [str(path) for path in paths]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
