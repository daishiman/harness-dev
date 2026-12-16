#!/usr/bin/env python3
# /// script
# name: lint-skill-runtime-profiles
# purpose: plugins 配下の実 Skill が最小十分な runtime profile を明示し、必要資産と整合することを検査する。
# inputs:
#   - argv: [--repo-root PATH] [--plugin NAME] [--skill NAME] [--json]
# outputs:
#   - stdout: 対象数・profile 内訳または JSON report (絞り込み実行の stale は skipped)
#   - stderr: fail-closed finding / 読めない入力の診断
# exit: 0 = 全対象整合 / 1 = finding・ratchet 違反 / 2 = usage error・読めない入力
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: []
# requires-python: ">=3.10"
# ///
"""全 plugin の Skill runtime profile を同じ規則で検査する。

構築時の component DAG と、完成後 Skill 内の goal-seek runtime は別契約である。
本 lint が扱うのは後者だけ。loop kind は engine/fork を明示し、Task Graph は
実行時依存 DAG と同梱 engine 資産がある場合だけ、SubAgent/Agent Team は Agent
実行権限がある場合だけ受理する。Goal・Checklist・検証契約の内容評価は既存 lint
と content-review に委ねる。workflow manifest は依存先解決・非循環と
delegate Skill/Agent の実在を併せて検査する。

共通アンカーの validator は、SKILL.md が呼ぶパスのルートで写しの置き場所を決める。
`$SKILL_ROOT/scripts/…` と skill 相対の `scripts/…` は skill の scripts/、
`$PLUGIN_ROOT`・`${CLAUDE_PLUGIN_ROOT}`・`../../scripts/…` は plugin の scripts/ に
写しが要る。ファイル名に散文で触れただけの行は呼び出しとみなさない。置いてある写しは、
呼ばれていない側も含めて正本と byte 一致し、plugin の外を指す symlink であってはならない。

全 kind の skill について、Claude の `disable-model-invocation: true` と Codex の
`agents/openai.yaml` の `policy.allow_implicit_invocation: false` が揃っていることも検査する
(Codex は前者を読まないため、後者が無いと Codex では暗黙起動される)。

engine=task-graph の 4 資産は、skill の scripts/ に置いた写しか、script_refs から
正本 (harness-creator の run-build-skill/templates/task-graph-engine/scripts/) を指す
参照のどちらかで足りる。参照で足りるのは、参照元 skill と同じ plugin の中に正本が
あるときだけ。install された plugin は自分の skills/ しか持たないので、別 plugin から
正本を指す参照は finding にし、写しの同梱を求める。置いてある写しは正本と byte 一致する。

ratchet の免除リスト (LEGACY_LOOP_BASELINE_PATHS・FORK_TOOLS_BASELINE) は、全体実行の
ときだけ陳腐化 (返済済み・消滅済み) を検査する。--plugin/--skill の絞り込み実行では
検査しないので、stdout は stale=skipped と出す。

Exit 0 = 全対象整合、1 = finding・ratchet 違反、2 = usage error・読めない入力
(写しや正本を読めない、plugins/ を列挙できない)。
"""

from __future__ import annotations

import argparse
import json
from graphlib import CycleError, TopologicalSorter
import re
import sys
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path


LOOP_KINDS = {"run", "wrap", "delegate"}
ENGINE_VALUES = {"inline", "run-goal-seek", "task-graph"}
FORK_VALUES = {"inline", "subagent", "agent-team"}
TASK_GRAPH_ASSETS = (
    "extract-ready-set-from-checklist.py",
    "build-self-reflection-entry.py",
    "extract-capability-dependency-graph.py",
    "build-capability-graph-knowledge-entry.py",
)
# task-graph engine の正本。plugins/ 起点の parts で持ち、plugin 名は先頭要素で取る。
TASK_GRAPH_CANONICAL_PARTS = (
    "harness-creator", "skills", "run-build-skill", "templates",
    "task-graph-engine", "scripts",
)
GOAL_SEEK_ANCHOR = "validate-inline-goal-seek-anchor.py"
# SKILL.md が anchor validator を呼ぶ・参照するパス。ルートで写しの置き場所が決まる。
# 直前が語・パスの文字なら別の場所 (正本の templates/ など) への言及なので数えない。
ANCHOR_CALL_RE = re.compile(
    r"(?:(?P<skill>\$\{?SKILL_ROOT\}?/)"
    r"|(?P<plugin>\$\{?(?:CLAUDE_)?PLUGIN_ROOT(?::-\$\{?CLAUDE_PLUGIN_ROOT\}?)?\}?/"
    r"|(?<![\w./-])\.\./\.\./)"
    r"|(?<![\w./-])(?:\./)?)"
    r"scripts/" + re.escape(GOAL_SEEK_ANCHOR)
)
ANCHOR_CANONICAL_PARTS = (
    "harness-creator", "skills", "run-build-skill", "templates",
    "goal-seek-runtime", "scripts", GOAL_SEEK_ANCHOR,
)

# goal_seek block 未宣言のまま残る既存 loop skill の ratchet。
# 数を数えず「何が残っているか」で固定する。数値 ratchet は「別の新規 legacy が
# baseline 以内なら素通りする」穴があり、負債の総量しか守れないため。
#
# 配布複製: plugin 追加のたび機械的に複製される skill。path 固定にすると新規 plugin の
# 追加が常にブロックされるので skill 名で一括許容する。複製元 template 側で goal_seek を
# 宣言すれば全複製が一度に解消するので、返済は 1 箇所で足りる。
LEGACY_LOOP_REPLICA_SKILLS = frozenset({"run-skill-feedback"})

# 配布複製以外で goal_seek 未宣言のまま残る既存 loop skill。宣言移行が済んだら path を削る。
# ここに無い legacy loop skill が現れたら新規負債として fail。
LEGACY_LOOP_BASELINE_PATHS = frozenset(
    {
        "plugins/skill-governance-adapters/skills/run-governance-adapters/SKILL.md",
        "plugins/system-dev-planner/skills/run-system-dev-plan/SKILL.md",
        # x-longpost-creator は本 lint 導入後に main へ入った既存 plugin。
        # allowed-tools に Agent/Task が無く goal-seek/task-graph 資産も参照しないため
        # 宣言値は inline/inline に決まるが、SKILL.md を触ると content-review の
        # skill_md_sha256 pin が無効化され無関係な verdict 8 件の再生成を誘発するので、
        # 宣言の追加は当該 plugin 側の変更に合わせて行う。
        "plugins/x-longpost-creator/skills/run-x-longpost-create/SKILL.md",
        "plugins/x-longpost-creator/skills/run-x-multipost-create/SKILL.md",
        "plugins/x-longpost-creator/skills/run-x-shortpost-optimize/SKILL.md",
        "plugins/x-longpost-creator/skills/run-x-visual-generate/SKILL.md",
    }
)

# has_goal_seek=False の loop skill に限り ratchet 扱いへ降格する finding。
LEGACY_FINDING_MARKERS = (
    "goal_seek block がない",
    "goal_seek.engine が未宣言",
    "goal_seek.fork が未宣言",
)

# fork=subagent と allowed-tools の不整合が導入前から存在する skill。
# 修正は SKILL.md 変更 = live-trial closure の再試行を伴うため、
# closure 更新と同時に解消するまで path 固定で ratchet 扱い。追加は不可。
FORK_TOOLS_MARKER = "allowed-tools に Agent/Task がない"
FORK_TOOLS_BASELINE = frozenset(
    {
        "plugins/system-spec-harness/skills/run-system-spec-compile/SKILL.md",
        "plugins/system-spec-harness/skills/run-system-spec-doc-fetch/SKILL.md",
    }
)

# Claude の `disable-model-invocation: true` を Codex は読まない。Codex で暗黙起動を
# 止めるのは skill dir の `agents/openai.yaml` の `policy.allow_implicit_invocation: false`
# だけ (既定は true)。片方だけだと、同じ skill が Claude では明示呼び出し専用なのに
# Codex では文脈から勝手に起動される。
IMPLICIT_POLICY_FILE = ("agents", "openai.yaml")
IMPLICIT_POLICY_MARKER = "Codex では暗黙起動される"

# 本 check 導入前から openai.yaml を持たない disable-model-invocation: true の skill。
# openai.yaml の追加は skill dir の content-review digest と plugin-mcp の bundle 検査に
# 触れるため、各 plugin 側の変更に合わせて置く。path 固定・両方向 ratchet (追加は不可、
# 置き終えた path は削除を強制)。
IMPLICIT_POLICY_BASELINE = frozenset(
    {
        "plugins/contract-generator/skills/run-contract-finalize/SKILL.md",
        "plugins/contract-generator/skills/run-contract-generate/SKILL.md",
        "plugins/contract-generator/skills/run-template-sync/SKILL.md",
        "plugins/extract-system-blueprint/skills/run-blueprint-apply/SKILL.md",
        "plugins/system-dev-planner/skills/assign-system-dev-plan-evaluator/SKILL.md",
        "plugins/system-spec-harness/skills/ref-system-design-knowledge/SKILL.md",
    }
)

# 意図して openai.yaml を置かない skill (skill 名 -> 理由 1 行)。ratchet の負債ではなく
# 判断済みの例外。黙って通さないため、免除した finding の後ろに理由を付けて出す。
# 理由が頼る前提 (effect: external-mutation と preview-confirm-authorize-execute の
# external_mutation_guard) を各 SKILL.md で確かめ、崩れた写しは免除しない。
# 該当 skill がどれも欠落 finding を出さなくなったら陳腐化として削除を強制する。
IMPLICIT_POLICY_EXEMPT_SKILLS: dict[str, str] = {
    "run-skill-feedback": (
        "全 plugin へ byte 一致で写す配布複製で、写し先は harness-creator の担当外。"
        "effect: external-mutation に external_mutation_guard (preview-confirm-authorize-execute) "
        "が付き、暗黙起動されても利用者の確認なしに外部へ書かない"
    ),
}
IMPLICIT_POLICY_EXEMPT_TAG = "意図した例外:"
IMPLICIT_POLICY_EXEMPT_GUARD_FLOW = "preview-confirm-authorize-execute"


@dataclass(frozen=True)
class RuntimeProfile:
    path: str
    plugin: str
    skill: str
    kind: str
    applicable: bool
    engine: str | None
    fork: str | None
    has_goal_seek: bool
    findings: tuple[str, ...]

    @property
    def is_legacy_loop(self) -> bool:
        return self.applicable and not self.has_goal_seek

    def split_findings(self) -> tuple[tuple[str, ...], tuple[str, ...]]:
        """(enforced, legacy) に分ける。

        legacy は未宣言 loop skill の宣言系 finding と、
        FORK_TOOLS_BASELINE に path 固定された既存不整合と、
        IMPLICIT_POLICY_BASELINE に登録済みの openai.yaml 欠落と、
        IMPLICIT_POLICY_EXEMPT_SKILLS の前提を満たして理由を付けた欠落だけ。
        """
        enforced: list[str] = []
        legacy: list[str] = []
        for finding in self.findings:
            if self.is_legacy_loop and any(
                marker in finding for marker in LEGACY_FINDING_MARKERS
            ):
                legacy.append(finding)
            elif (
                self.path in FORK_TOOLS_BASELINE
                and FORK_TOOLS_MARKER in finding
            ):
                legacy.append(finding)
            elif IMPLICIT_POLICY_MARKER in finding and (
                self.path in IMPLICIT_POLICY_BASELINE
                or IMPLICIT_POLICY_EXEMPT_TAG in finding
            ):
                legacy.append(finding)
            else:
                enforced.append(finding)
        return tuple(enforced), tuple(legacy)


def _unlisted_legacy_paths(paths: Iterable[str]) -> tuple[str, ...]:
    """ratchet に登録されていない legacy loop skill の repo 相対 path を昇順で返す。

    `paths` は goal_seek 未宣言の loop skill (is_legacy_loop=True) の path だけが渡る。
    返り値が非空なら新規負債とみなして main が exit 1 にする。

    許容の根拠は 2 系統ある: 配布複製 (`LEGACY_LOOP_REPLICA_SKILLS`、skill 名で一括許容)
    と、複製以外の既知の残存 (`LEGACY_LOOP_BASELINE_PATHS`、path 固定)。path は
    `plugins/<plugin>/skills/<skill>/SKILL.md` 形式で、skill 名は末尾から 2 番目の要素。
    """
    unlisted: set[str] = set()
    for path in paths:
        if path in LEGACY_LOOP_BASELINE_PATHS:
            continue
        # path は常に "/" 区切りの repo 相対文字列なので split で十分。Path(...).parent.name は
        # Windows 由来の "\\" も分割してしまい、照合対象を広げる方向に緩むため使わない。
        segments = path.split("/")
        skill_name = segments[-2] if len(segments) >= 2 else ""
        if skill_name in LEGACY_LOOP_REPLICA_SKILLS:
            continue
        unlisted.add(path)
    return tuple(sorted(unlisted))


def _stale_legacy_paths(paths: Iterable[str], *, full_scope: bool) -> tuple[str, ...]:
    """返済済み・消滅済みなのに ratchet へ残ったままの登録 path を昇順で返す。

    `paths` は `_unlisted_legacy_paths` と同じく「今なお legacy な loop skill」の path。
    ここに現れない登録 path は、goal_seek を宣言し終えたか、リネーム/削除で実在しなくなったか
    のどちらか。放置すると同じ path が将来再登場した際に黙って再免除され、ratchet が
    締まる方向にしか効かなくなる (片方向 ratchet)。返済を検知した時点で削除を強制することで、
    免除リストが「現に残っている負債」と常に一致する。

    `full_scope=False` (--plugin/--skill による絞り込み実行) では常に空を返す。登録は repo 全体
    の定数なので、範囲外 plugin の登録が「今回集めた path に無い」ことは返済の証拠にならず、
    誤検出になる。しかもその誤検出に従って登録を削ると、次の全体実行で同じ path が今度は
    unlisted 判定になる — ratchet を壊す方向へ利用者を誘導してしまう。
    消滅済み path の検出は「集めた path との交差」では原理的にできない (消えた path は
    どのスコープにも現れない) ため、絞り込み時は検査ごと落とす方を選ぶ。
    """
    if not full_scope:
        return ()
    return tuple(sorted(LEGACY_LOOP_BASELINE_PATHS - set(paths)))


def _stale_fork_tools_paths(
    profiles: Iterable["RuntimeProfile"], *, full_scope: bool
) -> tuple[str, ...]:
    """FORK_TOOLS_BASELINE のうち、もう Agent/Task 不足の finding を出さない登録を返す。

    allowed-tools を直した・skill が消えた登録を残すと、同じ path が将来また不整合に
    なったときに黙って免除される。`_stale_legacy_paths` と同じく両方向の ratchet にする
    (以前は返済検知が無く、解消しても登録が残る片方向 ratchet だった)。
    絞り込み実行では範囲外の登録を判定できないので空を返す。
    """
    if not full_scope:
        return ()
    still_failing = {
        profile.path
        for profile in profiles
        if any(FORK_TOOLS_MARKER in finding for finding in profile.findings)
    }
    return tuple(sorted(FORK_TOOLS_BASELINE - still_failing))


def _stale_implicit_policy(
    profiles: Iterable["RuntimeProfile"], *, full_scope: bool
) -> tuple[str, ...]:
    """openai.yaml 欠落の免除のうち、もう免除が要らない登録を返す。

    path 登録は、その skill がもう欠落 finding を出さない (openai.yaml を置いた・
    disable-model-invocation をやめた・skill が消えた) とき陳腐化する。意図した例外の
    skill 名登録は、その名の skill がどれも欠落 finding を出さなくなったとき陳腐化する。
    絞り込み実行では範囲外の登録を判定できないので空を返す。
    """
    if not full_scope:
        return ()
    failing = [
        profile
        for profile in profiles
        if any(IMPLICIT_POLICY_MARKER in finding for finding in profile.findings)
    ]
    failing_paths = {profile.path for profile in failing}
    failing_skills = {profile.skill for profile in failing}
    stale = set(IMPLICIT_POLICY_BASELINE - failing_paths)
    stale.update(
        f"skill:{name}" for name in IMPLICIT_POLICY_EXEMPT_SKILLS.keys() - failing_skills
    )
    return tuple(sorted(stale))


def _policy_block_value(text: str, block: str, key: str) -> tuple[str | None, str | None]:
    """YAML の top-level `block:` 直下の `key` の生の値を (値, 読めない理由) で返す。

    Codex は openai.yaml を serde_yaml で読む。ここでは公式の書き方 (block 形式の
    mapping・key は引用しない) だけを受け、flow 形式や重複 key は読めない扱いにする
    (fail-closed)。key が無ければ (None, None)。
    """
    lines = text.splitlines()
    starts = [
        index
        for index, line in enumerate(lines)
        if re.match(rf"^{re.escape(block)}:", line)
    ]
    if not starts:
        return None, None
    if len(starts) > 1:
        return None, f"top-level の {block}: が {len(starts)} 個ある"
    head = lines[starts[0]].split(":", 1)[1].split("#", 1)[0].strip()
    if head:
        return None, f"{block}: を block 形式で書いていない ({head!r})"
    indent: str | None = None
    found: list[str] = []
    for line in lines[starts[0] + 1 :]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith((" ", "\t")):
            break
        current = line[: len(line) - len(line.lstrip())]
        if indent is None:
            indent = current
        if current != indent:
            continue  # 孫要素
        match = re.match(rf"^{re.escape(indent)}([^\s:#]+)\s*:(.*)$", line)
        if match and match.group(1) == key:
            found.append(match.group(2).split(" #", 1)[0].strip())
    if len(found) > 1:
        return None, f"{block}.{key} が {len(found)} 個ある"
    return (found[0], None) if found else (None, None)


def _implicit_policy_exemption(path: Path, fm: str) -> str:
    """意図した例外の skill なら、欠落 finding の後ろに付ける文を返す (対象外なら空)。

    前提を満たせば `IMPLICIT_POLICY_EXEMPT_TAG` と理由を付け、split_findings が legacy へ回す。
    前提が崩れた写しには、免除しない旨だけを付けて enforced のままにする。
    """

    reason = IMPLICIT_POLICY_EXEMPT_SKILLS.get(path.parent.name)
    if reason is None:
        return ""
    guard = _top_scalar(fm, "external_mutation_guard") or ""
    if (
        _top_scalar(fm, "effect") == "external-mutation"
        and IMPLICIT_POLICY_EXEMPT_GUARD_FLOW in guard
    ):
        return f" {IMPLICIT_POLICY_EXEMPT_TAG} {reason}"
    return (
        " (例外登録はあるが、前提の effect: external-mutation と "
        f"{IMPLICIT_POLICY_EXEMPT_GUARD_FLOW} の external_mutation_guard が無いので免除しない)"
    )


def _implicit_policy_findings(path: Path, fm: str) -> list[str]:
    """disable-model-invocation と Codex の allow_implicit_invocation の対応を検査する。"""

    disabled = (_top_scalar(fm, "disable-model-invocation") or "").lower() == "true"
    policy_path = path.parent.joinpath(*IMPLICIT_POLICY_FILE)
    shown = "/".join(IMPLICIT_POLICY_FILE)
    if not policy_path.is_file():
        if disabled:
            return [
                f"disable-model-invocation: true だが {shown} が無い。"
                f"{IMPLICIT_POLICY_MARKER} (policy.allow_implicit_invocation: false を置く)"
                + _implicit_policy_exemption(path, fm)
            ]
        return []
    try:
        text = policy_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"{shown} を読めない: {exc}"]
    value, problem = _policy_block_value(text, "policy", "allow_implicit_invocation")
    if problem:
        return [f"{shown} の policy を読めない: {problem}"]
    if value is not None and value not in {"true", "false"}:
        return [
            f"{shown} の policy.allow_implicit_invocation が真偽値でない: {value!r} "
            "(引用符なしの false / true で書く。引用すると文字列になり Codex が読めない)"
        ]
    if disabled and value != "false":
        state = "が true" if value == "true" else "が無い"
        return [
            f"disable-model-invocation: true だが {shown} の policy.allow_implicit_invocation "
            f"{state}。{IMPLICIT_POLICY_MARKER} (false にする)"
            + _implicit_policy_exemption(path, fm)
        ]
    if not disabled and value == "false":
        return [
            f"{shown} は Codex の暗黙起動を止めているが disable-model-invocation: true が無い"
            " (Claude では暗黙起動されるので、両方を揃える)"
        ]
    return []


def _strip_scalar(value: str) -> str:
    """単純 YAML scalar から末尾コメントと引用符を除く。"""

    value = value.strip()
    if not value:
        return ""
    if value[0] in {'"', "'"}:
        quote = value[0]
        end = value.find(quote, 1)
        if end != -1:
            return value[1:end]
    return value.split("#", 1)[0].strip()


def _frontmatter(text: str) -> str:
    if not text.startswith("---\n"):
        return ""
    end = text.find("\n---", 4)
    return text[4:end] if end != -1 else ""


def _top_scalar(frontmatter: str, key: str) -> str | None:
    match = re.search(
        rf"^{re.escape(key)}:\s*(.*?)\s*$", frontmatter, re.MULTILINE
    )
    return _strip_scalar(match.group(1)) if match else None


def _nested_scalars(frontmatter: str, key: str) -> dict[str, str]:
    """2-space indent の frontmatter mapping を読む（goal_seek 用）。"""

    lines = frontmatter.splitlines()
    start = next(
        (i for i, line in enumerate(lines) if re.match(rf"^{re.escape(key)}:\s*(?:#.*)?$", line)),
        None,
    )
    if start is None:
        return {}
    values: dict[str, str] = {}
    for line in lines[start + 1 :]:
        if line and not line.startswith((" ", "\t")):
            break
        match = re.match(r"^  ([A-Za-z_][\w-]*):\s*(.*?)\s*$", line)
        if match:
            values[match.group(1)] = _strip_scalar(match.group(2))
    return values


def _list_values(frontmatter: str, key: str) -> list[str]:
    """top-level の YAML list を読む（block 形式 `- a` と flow 形式 `[a, b]`）。"""

    lines = frontmatter.splitlines()
    start = next(
        (i for i, line in enumerate(lines) if re.match(rf"^{re.escape(key)}:", line)),
        None,
    )
    if start is None:
        return []
    inline = _strip_scalar(lines[start].split(":", 1)[1])
    if inline.startswith("[") and inline.endswith("]"):
        return [
            value
            for value in (_strip_scalar(item) for item in inline[1:-1].split(","))
            if value
        ]
    values: list[str] = []
    for line in lines[start + 1 :]:
        if line and not line.startswith((" ", "\t", "-")):
            break
        match = re.match(r"^\s*-\s*(.*?)\s*$", line)
        if match and (value := _strip_scalar(match.group(1))):
            values.append(value)
    return values


def _canonical_engine_refs(
    path: Path, frontmatter: str, plugins_root: Path, plugin: str
) -> tuple[set[str], list[str]]:
    """script_refs のうち task-graph engine の正本を指すものを (同梱扱い, 別 plugin) に分ける。

    解決は validate-frontmatter.py と同じく repo root 起点、次に skill 起点で試す。
    同梱扱いにするのは、参照元 skill と同じ plugin の中に正本があるときだけ。
    install された plugin が持つのは自分の skills/ だけなので、別 plugin の正本は
    install 先では解決できない。
    """

    canonical_dir = plugins_root.joinpath(*TASK_GRAPH_CANONICAL_PARTS)
    canonical = {
        (canonical_dir / name).resolve(): name
        for name in TASK_GRAPH_ASSETS
        if (canonical_dir / name).is_file()
    }
    if not canonical:
        return set(), []
    plugin_dir = (plugins_root / plugin).resolve()
    repo_root = plugins_root.parent
    bundled: set[str] = set()
    foreign: list[str] = []
    for ref in _list_values(frontmatter, "script_refs"):
        for candidate in (repo_root / ref, path.parent / ref):
            name = canonical.get(candidate.resolve())
            if name is None:
                continue
            if candidate.resolve().is_relative_to(plugin_dir):
                bundled.add(name)
            else:
                foreign.append(ref)
            break
    return bundled, sorted(set(foreign))


def _has_agent_tool(frontmatter: str) -> bool:
    """Codex の Agent と Claude Code の Task のどちらも受理する。"""

    return bool(
        re.search(r"^\s*-\s*(?:Agent|Task)\s*(?:#.*)?$", frontmatter, re.MULTILINE)
        or re.search(
            r"^allowed-tools:\s*.*\b(?:Agent|Task)\b", frontmatter, re.MULTILINE
        )
    )


def _undeclared_delegation_lines(text: str, frontmatter: str) -> list[str]:
    """Agent/Task 権限が無いのに委譲を必須化する本文を検出する。"""

    if _has_agent_tool(frontmatter):
        return []
    findings: list[str] = []
    for line in text.splitlines():
        if not re.search(r"`(?:Agent|Task)`", line):
            continue
        if not re.search(r"fork|分離\s*context|SubAgent|委譲", line, re.IGNORECASE):
            continue
        if re.search(r"禁止|使わない|不要|しない", line):
            continue
        findings.append(line.strip())
    return findings


def _skill_identity(path: Path, plugins_root: Path) -> tuple[str, str]:
    relative = path.relative_to(plugins_root)
    return relative.parts[0], relative.parts[2]


def _mode_manifest_findings(path: Path, payload: dict) -> list[str]:
    """三モードの入口・完了条件・必要な前後関係を現物に照合する。"""
    modes = payload.get("modes")
    if (
        payload.get("schemaVersion") != 2
        or "phases" in payload
        or not isinstance(modes, dict)
        or set(modes) != {"audit", "improve", "create"}
    ):
        return ["manifest は schemaVersion 2 の audit・improve・create を定義する"]
    headings = set(path.read_text(encoding="utf-8").splitlines())
    findings: list[str] = []
    for name, mode in modes.items():
        if not isinstance(mode, dict):
            findings.append(f"manifest mode {name} が object でない")
            continue
        entrypoint = mode.get("entrypoint")
        prefix = f"{path.name}#"
        if (
            not isinstance(entrypoint, str)
            or not entrypoint.startswith(prefix)
            or f"## {entrypoint.removeprefix(prefix)}" not in headings
        ):
            findings.append(f"manifest mode {name} の entrypoint が解決できない")
        completion = mode.get("completion")
        if not isinstance(completion, list) or not completion or not all(
            isinstance(item, str) and item.strip() for item in completion
        ):
            findings.append(f"manifest mode {name} に有効な completion がない")
        order = mode.get("requires_before")
        if not isinstance(order, list) or not all(
            isinstance(pair, list) and len(pair) == 2
            and all(isinstance(item, str) and item.strip() for item in pair)
            for pair in order
        ):
            findings.append(f"manifest mode {name} の requires_before が無効")
            continue
        graph: TopologicalSorter[str] = TopologicalSorter()
        for before, after in order:
            graph.add(after, before)
        try:
            graph.prepare()
        except CycleError:
            findings.append(f"manifest mode {name} の requires_before が循環する")
    return findings


def _manifest_findings(
    path: Path, frontmatter: str, repo_root: Path, plugin: str
) -> list[str]:
    """モードの入口と順序、または既存のフェーズ依存と委譲先を検査する。"""

    manifest_ref = _top_scalar(frontmatter, "manifest")
    if not manifest_ref:
        return []
    manifest_path = path.parent / manifest_ref
    if not manifest_path.is_file():
        return [f"manifest が解決できない: {manifest_ref}"]
    # `manifest` はデータ定義 YAML を指す既存 Skill もある。ここでは
    # workflow-manifest JSON の依存 DAG だけを検査し、他形式は各ドメイン lint に委ねる。
    if manifest_path.suffix.lower() != ".json":
        return []
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"manifest が読めない: {manifest_ref}: {exc}"]
    if not isinstance(payload, dict):
        return [
            f"manifest の top-level が object でない ({type(payload).__name__}): {manifest_ref}"
        ]
    if payload.get("workflowId") == "run-build-skill":
        return _mode_manifest_findings(path, payload)
    phases = payload.get("phases")
    if not isinstance(phases, list):
        return [f"manifest.phases が array でない: {manifest_ref}"]

    findings: list[str] = []
    ids = [phase.get("id") for phase in phases if isinstance(phase, dict)]
    if len(ids) != len(phases) or any(
        not isinstance(item, str) or not item for item in ids
    ):
        return ["manifest phase の id が未宣言または無効"]
    duplicates = sorted({item for item in ids if ids.count(item) > 1})
    if duplicates:
        findings.append(f"manifest phase id が重複: {duplicates}")
    id_set = set(ids)
    graph: dict[str, list[str]] = {}
    for phase in phases:
        phase_id = phase["id"]
        depends_on = phase.get("dependsOn", []) or []
        if isinstance(depends_on, str):
            depends_on = [depends_on]
        if not isinstance(depends_on, list) or not all(
            isinstance(dep, str) and dep for dep in depends_on
        ):
            findings.append(f"manifest phase {phase_id} dependsOn が無効")
            continue
        graph[phase_id] = depends_on
        dangling = sorted(set(depends_on) - id_set)
        if dangling:
            findings.append(
                f"manifest phase {phase_id} の dependsOn が dangling: {dangling}"
            )

        delegate_skill = phase.get("delegateSkill")
        if isinstance(delegate_skill, str) and delegate_skill:
            matches = list(
                (repo_root / "plugins").glob(f"*/skills/{delegate_skill}/SKILL.md")
            )
            if not matches:
                findings.append(
                    f"manifest phase {phase_id} の delegateSkill が不在: "
                    f"{delegate_skill}"
                )
        if phase.get("delegateType") == "agent":
            delegate_name = phase.get("delegateName")
            agent_path = (
                repo_root / "plugins" / plugin / "agents" / f"{delegate_name}.md"
            )
            if not isinstance(delegate_name, str) or not agent_path.is_file():
                findings.append(
                    f"manifest phase {phase_id} の delegate agent が不在: "
                    f"{delegate_name!r}"
                )

    state: dict[str, int] = {}

    def visit(node: str, trail: list[str]) -> list[str] | None:
        if state.get(node) == 1:
            return trail + [node]
        if state.get(node) == 2:
            return None
        state[node] = 1
        for dependency in graph.get(node, []):
            if dependency not in graph:
                continue
            cycle = visit(dependency, trail + [node])
            if cycle:
                return cycle
        state[node] = 2
        return None

    for phase_id in graph:
        cycle = visit(phase_id, [])
        if cycle:
            findings.append(f"manifest dependsOn が循環: {' -> '.join(cycle)}")
            break
    return findings


class UnreadableInput(Exception):
    """比べるべき写しや正本を読めない。finding (1) と区別して main が 2 を返す。"""


def _read_bytes(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise UnreadableInput(f"{path}: {exc.strerror or exc}") from exc


def _anchor_findings(
    text: str, path: Path, plugins_root: Path, plugin: str
) -> list[str]:
    """共通アンカー validator の写しを、SKILL.md が呼ぶパスのルートと突き合わせる。"""

    skill_copy = path.parent / "scripts" / GOAL_SEEK_ANCHOR
    plugin_copy = plugins_root / plugin / "scripts" / GOAL_SEEK_ANCHOR
    required: dict[str, Path] = {}
    for match in ANCHOR_CALL_RE.finditer(text):
        if match.group("plugin") is not None:
            required["plugin の scripts/"] = plugin_copy
        else:
            required["skill の scripts/"] = skill_copy
    if not required:
        return []

    repo_root = plugins_root.parent
    findings = [
        f"{GOAL_SEEK_ANCHOR} を呼ぶが、呼び出しのルートに当たる {where} に写しが不在: "
        f"{copy.relative_to(repo_root).as_posix()}"
        for where, copy in sorted(required.items())
        if not copy.is_file()
    ]
    plugin_dir = (plugins_root / plugin).resolve()
    present: list[Path] = []
    for copy in (skill_copy, plugin_copy):
        if not copy.is_file():
            continue
        if not copy.resolve().is_relative_to(plugin_dir):
            findings.append(
                f"{GOAL_SEEK_ANCHOR} の写しが plugin の外を指す symlink: "
                f"{copy.relative_to(repo_root).as_posix()}"
            )
            continue
        present.append(copy)
    canonical = plugins_root.joinpath(*ANCHOR_CANONICAL_PARTS)
    if not canonical.is_file():
        findings.append(
            f"{GOAL_SEEK_ANCHOR} の Harness Creator 正本が見つからない: "
            f"{canonical.relative_to(repo_root).as_posix()}"
        )
    elif present:
        expected = _read_bytes(canonical)
        if any(_read_bytes(copy) != expected for copy in present):
            findings.append(f"{GOAL_SEEK_ANCHOR} が Harness Creator 正本と不一致")
    return findings


def inspect_skill(path: Path, plugins_root: Path) -> RuntimeProfile:
    plugin, skill = _skill_identity(path, plugins_root)
    relative = path.relative_to(plugins_root.parent).as_posix()
    findings: list[str] = []
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return RuntimeProfile(
            relative, plugin, skill, "", False, None, None, False, (f"read error: {exc}",)
        )

    fm = _frontmatter(text)
    kind = (_top_scalar(fm, "prefix") or _top_scalar(fm, "kind") or "").strip()
    applicable = kind in LOOP_KINDS
    goal_seek = _nested_scalars(fm, "goal_seek")
    engine = goal_seek.get("engine")
    fork = goal_seek.get("fork")

    findings.extend(_manifest_findings(path, fm, plugins_root.parent, plugin))
    findings.extend(_implicit_policy_findings(path, fm))

    if applicable:
        if not goal_seek:
            findings.append(
                "loop kind に goal_seek block がない（engine/fork を最小十分に明示する）"
            )
        if engine not in ENGINE_VALUES:
            findings.append(
                f"goal_seek.engine が未宣言または無効: {engine!r} "
                f"(allowed={sorted(ENGINE_VALUES)})"
            )
        if fork not in FORK_VALUES:
            findings.append(
                f"goal_seek.fork が未宣言または無効: {fork!r} "
                f"(allowed={sorted(FORK_VALUES)})"
            )
        if fork in {"subagent", "agent-team"} and not _has_agent_tool(fm):
            findings.append(
                f"fork={fork} だが allowed-tools に Agent/Task がない"
                "（宣言だけで実行不能）"
            )
        undeclared = _undeclared_delegation_lines(text, fm)
        if undeclared:
            findings.append(
                "allowed-tools に Agent/Task がないが本文が分離委譲を必須化: "
                + " | ".join(undeclared[:3])
            )
        findings.extend(_anchor_findings(text, path, plugins_root, plugin))
        if fork == "agent-team":
            missing_team_wiring = [
                token
                for token in ("fan-out", "fan-in")
                if token not in text
            ]
            if not any(
                token in text
                for token in ("ownership", "所有", "write scope", "single writer")
            ):
                missing_team_wiring.append("ownership")
            if missing_team_wiring:
                findings.append(
                    f"fork=agent-team だが並列所有権配線が不足: "
                    f"{missing_team_wiring}"
                )

        scripts_dir = path.parent / "scripts"
        present_assets = {
            name for name in TASK_GRAPH_ASSETS if (scripts_dir / name).is_file()
        }
        if engine == "task-graph":
            referenced, foreign = _canonical_engine_refs(path, fm, plugins_root, plugin)
            if foreign:
                findings.append(
                    "別 plugin の task-graph engine 正本を script_refs で参照している"
                    "（install 先では届かないので skill の scripts/ に写しを置く）: "
                    f"{foreign}"
                )
            missing = sorted(set(TASK_GRAPH_ASSETS) - present_assets - referenced)
            if missing:
                findings.append(
                    f"engine=task-graph だが engine asset が不足"
                    "（skill の scripts/ に写しを置くか、同じ plugin の正本を "
                    f"script_refs で参照する）: {missing}"
                )
            canonical_dir = plugins_root.joinpath(*TASK_GRAPH_CANONICAL_PARTS)
            drifted = sorted(
                name
                for name in present_assets
                if not (canonical_dir / name).is_file()
                or _read_bytes(scripts_dir / name)
                != _read_bytes(canonical_dir / name)
            )
            if drifted:
                findings.append(
                    f"task-graph engine asset が正本と不一致: {drifted}"
                )
            if goal_seek.get("engine_profile") != "checklist-graph":
                findings.append(
                    "engine=task-graph だが engine_profile=checklist-graph でない"
                )
            if goal_seek.get("full_task_spec_graph") != "false":
                findings.append(
                    "engine=task-graph だが full_task_spec_graph=false でない"
                )
            required_wiring = (
                "depends_on",
                "extract-ready-set-from-checklist.py",
                "build-self-reflection-entry.py",
                "ready_set",
                "selected_item",
            )
            missing_wiring = [token for token in required_wiring if token not in text]
            if missing_wiring:
                findings.append(
                    f"engine=task-graph だが runtime wiring が不足: {missing_wiring}"
                )
        elif present_assets:
            findings.append(
                f"engine={engine or '<missing>'} だが task-graph asset が残存: "
                f"{sorted(present_assets)}"
            )
    elif goal_seek:
        findings.append("non-loop kind に goal_seek block がある（runtime profile 非適用）")

    return RuntimeProfile(
        relative,
        plugin,
        skill,
        kind,
        applicable,
        engine,
        fork,
        bool(goal_seek),
        tuple(findings),
    )


def collect_skills(
    repo_root: Path, *, plugin: str | None = None, skill: str | None = None
) -> list[Path]:
    """plugins/<plugin>/skills/<skill>/SKILL.md の正本だけを列挙する。"""

    plugins_root = repo_root / "plugins"
    if plugin and skill:
        candidate = plugins_root / plugin / "skills" / skill / "SKILL.md"
        return [candidate] if candidate.is_file() else []
    plugin_dirs = [plugins_root / plugin] if plugin else sorted(plugins_root.iterdir())
    targets: list[Path] = []
    for plugin_dir in plugin_dirs:
        skills_dir = plugin_dir / "skills"
        if not skills_dir.is_dir():
            continue
        targets.extend(
            sorted(
                candidate / "SKILL.md"
                for candidate in skills_dir.iterdir()
                if candidate.is_dir() and (candidate / "SKILL.md").is_file()
            )
        )
    return targets


def build_report(
    repo_root: Path, *, plugin: str | None = None, skill: str | None = None
) -> dict[str, object]:
    plugins_root = repo_root / "plugins"
    profiles = [
        inspect_skill(path, plugins_root)
        for path in collect_skills(repo_root, plugin=plugin, skill=skill)
    ]
    by_profile: dict[str, int] = {}
    for profile in profiles:
        key = (
            f"{profile.engine}/{profile.fork}"
            if profile.applicable
            else "not-applicable"
        )
        by_profile[key] = by_profile.get(key, 0) + 1
    skill_entries: list[dict[str, object]] = []
    enforced_total = 0
    legacy_total = 0
    legacy_skills = 0
    for profile in profiles:
        enforced, legacy = profile.split_findings()
        entry = asdict(profile)
        entry["enforced_findings"] = list(enforced)
        entry["legacy_findings"] = list(legacy)
        # property は asdict に載らないが、ratchet 判定が report 経由で行われるため明示する。
        entry["is_legacy_loop"] = profile.is_legacy_loop
        skill_entries.append(entry)
        enforced_total += len(enforced)
        legacy_total += len(legacy)
        legacy_skills += profile.is_legacy_loop
    legacy_paths = tuple(entry["path"] for entry in skill_entries if entry["is_legacy_loop"])
    full_scope = plugin is None and skill is None
    return {
        # 1.2.0: summary へ stale_checked / fork_tools_registered / fork_tools_stale を additive 追加。
        # 1.3.0: summary へ implicit_policy_registered / implicit_policy_exempt_skills
        #        (skill 名 -> 理由) / implicit_policy_stale を additive 追加。
        "schema_version": "1.3.0",
        "repo_root": str(repo_root),
        "summary": {
            "skills": len(profiles),
            "loop_skills": sum(profile.applicable for profile in profiles),
            "findings": sum(len(profile.findings) for profile in profiles),
            "enforced_findings": enforced_total,
            "legacy_findings": legacy_total,
            "legacy_loop_skills": legacy_skills,
            "legacy_loop_registered": len(LEGACY_LOOP_BASELINE_PATHS),
            "legacy_loop_unlisted": list(_unlisted_legacy_paths(legacy_paths)),
            # 返済済み/消滅済みの登録は削除を強制する。免除リストを両方向で実態へ縛るため。
            "legacy_loop_stale": list(
                _stale_legacy_paths(legacy_paths, full_scope=full_scope)
            ),
            # 絞り込み実行では陳腐化を検査しない。空リストを「0 件」と読み違えないための印。
            "stale_checked": full_scope,
            "fork_tools_registered": len(FORK_TOOLS_BASELINE),
            "fork_tools_stale": list(
                _stale_fork_tools_paths(profiles, full_scope=full_scope)
            ),
            "implicit_policy_registered": len(IMPLICIT_POLICY_BASELINE),
            "implicit_policy_exempt_skills": dict(sorted(IMPLICIT_POLICY_EXEMPT_SKILLS.items())),
            "implicit_policy_stale": list(
                _stale_implicit_policy(profiles, full_scope=full_scope)
            ),
            "by_profile": dict(sorted(by_profile.items())),
        },
        "skills": skill_entries,
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--plugin")
    parser.add_argument("--skill")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.skill and not args.plugin:
        parser.error("--skill requires --plugin")
    return args


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    if not (repo_root / "plugins").is_dir():
        sys.stderr.write(f"plugins directory not found: {repo_root / 'plugins'}\n")
        return 2
    try:
        report = build_report(repo_root, plugin=args.plugin, skill=args.skill)
    except (UnreadableInput, OSError) as exc:
        sys.stderr.write(f"error: 入力を読めない: {exc}\n")
        return 2
    if not report["skills"]:
        sys.stderr.write("no canonical SKILL.md target found\n")
        return 2

    summary = report["summary"]
    stale = len(summary["legacy_loop_stale"]) if summary["stale_checked"] else "skipped"
    fork_stale = len(summary["fork_tools_stale"]) if summary["stale_checked"] else "skipped"
    policy_stale = (
        len(summary["implicit_policy_stale"]) if summary["stale_checked"] else "skipped"
    )
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(
            "skill-runtime-profile: "
            f"skills={summary['skills']} loop={summary['loop_skills']} "
            f"enforced={summary['enforced_findings']} "
            # 分子/分母の意味が揃わない "27/6+replica" 表記はやめ、内訳を独立した数として出す。
            f"legacy={summary['legacy_loop_skills']} "
            f"registered={summary['legacy_loop_registered']} "
            f"unlisted={len(summary['legacy_loop_unlisted'])} "
            f"stale={stale} "
            f"fork_tools_stale={fork_stale} "
            f"implicit_policy_stale={policy_stale} "
            f"profiles={summary['by_profile']}"
        )
        for profile in report["skills"]:
            for finding in profile["enforced_findings"]:
                sys.stderr.write(f"{profile['path']}: {finding}\n")
            for finding in profile["legacy_findings"]:
                sys.stderr.write(f"{profile['path']}: [legacy] {finding}\n")
    if summary["enforced_findings"]:
        return 1
    if summary["legacy_loop_unlisted"]:
        sys.stderr.write(
            "legacy loop skill ratchet 超過: goal_seek 未宣言の新規 loop skill が"
            f"{len(summary['legacy_loop_unlisted'])} 件ある。宣言するか、既存負債なら "
            "LEGACY_LOOP_BASELINE_PATHS へ根拠付きで登録すること: "
            f"{summary['legacy_loop_unlisted']}\n"
        )
        return 1
    if summary["legacy_loop_stale"]:
        sys.stderr.write(
            "legacy loop skill ratchet の免除が陳腐化: 登録済み path が既に legacy でない"
            f"({len(summary['legacy_loop_stale'])} 件)。返済済みなら "
            "LEGACY_LOOP_BASELINE_PATHS から削って ratchet を締めること: "
            f"{summary['legacy_loop_stale']}\n"
        )
        return 1
    if summary["fork_tools_stale"]:
        sys.stderr.write(
            "fork/allowed-tools ratchet の免除が陳腐化: 登録済み path が既に Agent/Task 不足でない、"
            f"または実在しない ({len(summary['fork_tools_stale'])} 件)。解消済みなら FORK_TOOLS_BASELINE から"
            f"削って ratchet を締めること: {summary['fork_tools_stale']}\n"
        )
        return 1
    if summary["implicit_policy_stale"]:
        sys.stderr.write(
            "openai.yaml ratchet の免除が陳腐化: 登録済みの path / 意図した例外の skill 名が既に "
            f"agents/openai.yaml 欠落でない、または実在しない ({len(summary['implicit_policy_stale'])} 件)。"
            "解消済みなら IMPLICIT_POLICY_BASELINE / IMPLICIT_POLICY_EXEMPT_SKILLS から削って "
            f"ratchet を締めること: {summary['implicit_policy_stale']}\n"
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
