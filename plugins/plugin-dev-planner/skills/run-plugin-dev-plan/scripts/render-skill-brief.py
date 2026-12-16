#!/usr/bin/env python3
# /// script
# name: render-skill-brief
# purpose: component-inventory.json の skill component を run-build-skill の仕様変換に渡す skill-brief JSON に射影する。
# inputs:
#   - argv: --inventory FILE --component ID [--goal-spec FILE] [--out PATH] | --self-test
# outputs:
#   - stdout: skill-brief JSON (--out 省略時) / OK サマリ
#   - stderr: 非 skill 射影・実 schema 違反 (required・余剰キー・型・値・件数・長さ・pattern・allOf)・名前の接頭辞と kind の不一致・checklist へ載らない criterion / standalone 開示
#   - exit: 0=OK / 1=violation / 2=usage error
# contexts: [C, E]
# network: false
# write-scope: --out 指定パスのみ (省略時 none)
# dependencies: []
# requires-python: ">=3.10"
# ///
"""inventory の skill component から skill-brief JSON を決定論射影する。

handoff routes[].build_args.brief_path (plan_dir 相対・推奨 briefs/skill-brief-<id>.json) が
宣言する brief 実体を生成する renderer。射影は 3 段:

  (1) planner 固有キー (build 軸 routing / plan 品質ゲート / sibling coupling) を除去する
      (goal_seek は後段で必要性を判断できるよう skill-brief へ保持する)。
      feedback_contract は schema に無いので brief へは写さず、各 criterion の text だけを
      checklist の末尾へ足す (宣言順・重複なし)。run-build-skill の --convert-brief は
      checklist を completion へ入れるので、criterion は L4 の完了条件へ届く。loop_scope・
      verify_by・max_iterations は plan 側 (inventory) に残る
  (2) skill_kind→kind へ写像する (inventory は component_kind との衝突回避で skill_kind を
      canonical に携帯する。解決は specfm._skill_kind_of と同一)
  (3) 実 schema (plugins/harness-creator/skills/run-build-skill/schemas/skill-brief.schema.json
      additionalProperties:false) と突合する。base required + allOf 条件付き required の充足、
      余剰キー 0、allOf が禁じるキー (`properties: {X: false}`) の不在に加え、各キーの値を
      schema の語彙 (type・const・enum・not・anyOf・required・properties・additionalProperties・
      items・contains・件数・長さ・pattern・minimum・allOf・if/then/else・`$defs` を指す `$ref`)
      で評価する。allOf の then/else が課す値の条件 (prefix→kind の const など) も同じ評価器で見る。
      run-build-skill の brief 変換が拒む「skill_name の接頭辞と kind の不一致」も違反にする。
      本 script が評価しない語彙が schema に現れたら違反にする (読み飛ばすと規則が黙って消える)。
      単独 install 等で実 schema が無ければ突合を skip し standalone を stderr へ情報開示する
      (fail-open の明示)

plan の時点では check-build-handoff.py が同じ project_brief・validate_against_schema・
criteria_carry_errors を skill component ごとに当てる (OUT2: 無加工で写せる粒度を evaluator の
ゲートで確かめる)。

skill-brief の語彙は実 schema を正本とする引用形連携で、harness-creator の解決ロジックは
再実装しない (通常の計画で必要な 14 項目は specfm.PLANNED_SKILL_BRIEF_FIELDS として二重保持台帳に登録済・
本 script はそれを import する)。ここで必須キー・余剰キー・値の条件を照合する。
後段は `render-frontmatter.py --convert-brief` で変換した仕様の形を検査する。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import specfm  # noqa: E402

# skill-brief.schema.json (additionalProperties:false) の properties に無い planner 固有キー。
# build 軸 routing / plan 品質ゲート / sibling coupling は plan 側
# (inventory/handoff) に残し brief へ写さない。goal_seek は生成器が
# inline/task-graph 変種を決める必要入力なので schema どおり pass-through する。
# features は plan 側の適用述語 (G1 knowledge_loop の opt-in など) で、brief へは
# knowledge_loop 本体だけを写す (schema の properties に features は無い)。
# skill_kind/kind は (2) の rename 対象として project_brief が別扱いする。
PLANNER_ONLY_KEYS = frozenset({
    "id", "component_kind", "name", "depends_on", "couples_with", "spec", "status",
    "build_target", "builder", "builder_status", "build_kind", "build_args", "placement_scope", "gap_ref",
    "quality_gates", "harness_coverage", "entities_covered", "applicability",
    "prompt_layer", "combinators", "feedback_contract", "features",
})
# 実 schema (owner) の plugins/ 配下相対パス。
SCHEMA_REL = "harness-creator/skills/run-build-skill/schemas/skill-brief.schema.json"


def find_schema_path() -> Path | None:
    """実 schema を script 位置起点 (cwd 非依存) で解決する。無ければ None (standalone)。"""
    here = Path(__file__).resolve()
    candidates: list[Path] = []
    if len(here.parents) > 4:
        candidates.append(here.parents[4] / SCHEMA_REL)  # <repo>/plugins/ 起点
    candidates.append(Path.cwd() / "plugins" / SCHEMA_REL)  # repo-root cwd fallback
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def criteria_texts(comp: dict) -> list[str]:
    """feedback_contract.criteria[].text を宣言順・重複なしで返す (空でない文字列だけ)。"""
    feedback = comp.get("feedback_contract")
    criteria = feedback.get("criteria") if isinstance(feedback, dict) else None
    texts: list[str] = []
    for item in criteria if isinstance(criteria, list) else ():
        text = item.get("text") if isinstance(item, dict) else None
        if isinstance(text, str) and text.strip() and text not in texts:
            texts.append(text)
    return texts


def criteria_carry_errors(comp: dict, brief: dict) -> list[str]:
    """inventory の criterion の text が brief の checklist に載ったかを照らす。

    skill-brief schema は feedback_contract を持たないので、criterion が L4 の完了条件へ
    届く経路は checklist だけ。載っていなければ build 後の受入確認から黙って抜ける。
    """
    checklist = brief.get("checklist")
    carried = checklist if isinstance(checklist, list) else []
    return [
        f"feedback_contract の criterion が brief の checklist に無い (L4 の完了条件へ届かない): {text}"
        for text in criteria_texts(comp) if text not in carried
    ]


def project_brief(comp: dict, user_request: str | None = None) -> dict:
    """skill component を brief dict へ決定論射影する (planner キー除去 + skill_kind→kind)。

    キー順は 通常の計画で必要な 14 項目 (specfm.PLANNED_SKILL_BRIEF_FIELDS 順) → 残余キー辞書順で安定させる
    (同一 inventory → byte 同一 brief の再現性)。user_request は goal-spec の
    user_request_verbatim で、component 自身が持たないときだけ brief へ入れる。
    """
    ck = str(comp.get("component_kind", "")).strip()
    if ck != "skill":
        raise ValueError(f"component_kind={ck!r} は skill-brief 射影の対象外 (skill のみ)")
    kind = specfm._skill_kind_of(comp)
    if not kind:
        raise ValueError("skill_kind/kind が空で brief の kind を解決できない")
    passthrough = {
        k: v for k, v in comp.items()
        if k not in PLANNER_ONLY_KEYS and k not in ("kind", "skill_kind")
    }
    if user_request and "user_request_verbatim" not in passthrough:
        passthrough["user_request_verbatim"] = user_request
    carried = criteria_texts(comp)
    # checklist が配列でない component は書き換えない (型違反は schema 照合が報告する)。
    if carried and isinstance(passthrough.get("checklist", []), list):
        base = list(passthrough.get("checklist", []))
        passthrough["checklist"] = base + [text for text in carried if text not in base]
    brief: dict = {}
    for field in specfm.PLANNED_SKILL_BRIEF_FIELDS:
        if field == "kind":
            brief["kind"] = kind
        elif field in passthrough:
            brief[field] = passthrough.pop(field)
    brief.update(sorted(passthrough.items()))
    return brief


# 実 schema の型名 → Python 型。bool は int の部分型なので integer/number から外す (上流と同じ)。
_SCHEMA_TYPES = {
    "object": (dict,), "array": (list,), "string": (str,), "integer": (int,),
    "number": (int, float), "boolean": (bool,), "null": (type(None),),
}
# 評価する語彙と、値を縛らない注釈の語彙。どちらでもない語彙は _unknown_keywords が違反にする。
_ASSERTION_KEYWORDS = frozenset({
    "$ref", "type", "const", "enum", "not", "anyOf", "required", "properties",
    "additionalProperties", "items", "contains", "minItems", "maxItems", "uniqueItems",
    "minLength", "maxLength", "pattern", "minimum", "allOf", "if", "then", "else",
})
_ANNOTATION_KEYWORDS = frozenset({
    "$schema", "$id", "$defs", "$comment", "title", "description", "default", "examples",
})


def _resolve_ref(ref, schema: dict):
    """`#/$defs/<name>` だけを解く。解けなければ None。"""
    if isinstance(ref, str) and ref.startswith("#/$defs/"):
        target = schema.get("$defs", {}).get(ref.removeprefix("#/$defs/"))
        if isinstance(target, (dict, bool)):
            return target
    return None


def _type_ok(value, accepted) -> bool:
    names = [accepted] if isinstance(accepted, str) else list(accepted)
    for name in names:
        types = _SCHEMA_TYPES.get(name, ())
        if isinstance(value, bool) and bool not in types:
            continue
        if isinstance(value, types):
            return True
    return False


def _pattern_ok(pattern: str, value: str) -> bool:
    # 上流 (render-frontmatter.py の _schema_error) と同じく `^…$` は全体一致、それ以外は部分一致。
    if pattern.startswith("^") and pattern.endswith("$"):
        return re.fullmatch(pattern, value) is not None
    return re.search(pattern, value) is not None


def _schema_violations(value, fragment, schema: dict, path: str = "$") -> list[str]:
    """value を schema 断片で評価し、違反した JSON パスと語彙を全部返す (空なら適合)。"""
    if fragment is True:
        return []
    if fragment is False:
        return [f"{path} (false schema)"]
    if not isinstance(fragment, dict):
        return [f"{path} (schema 断片が object でも boolean でもない)"]
    if "$ref" in fragment:
        target = _resolve_ref(fragment["$ref"], schema)
        if target is None:
            return [f"{path} ($ref を解けない: {fragment['$ref']})"]
        return _schema_violations(value, target, schema, path)
    if "type" in fragment and not _type_ok(value, fragment["type"]):
        return [f"{path} (type: {fragment['type']})"]
    out: list[str] = []
    if "const" in fragment and value != fragment["const"]:
        out.append(f"{path} (const: {json.dumps(fragment['const'], ensure_ascii=False)})")
    if "enum" in fragment and value not in fragment["enum"]:
        out.append(f"{path} (enum)")
    if "not" in fragment and not _schema_violations(value, fragment["not"], schema, path):
        out.append(f"{path} (not)")
    if "anyOf" in fragment and all(_schema_violations(value, o, schema, path) for o in fragment["anyOf"]):
        out.append(f"{path} (anyOf)")
    if isinstance(value, dict):
        props = fragment.get("properties", {})
        for key in fragment.get("required", ()):
            if key not in value:
                out.append(f"{path}.{key} (required)")
        extra = fragment.get("additionalProperties", True)
        for key, item in value.items():
            child = props.get(key, extra)
            if child is False and key not in props:
                out.append(f"{path}.{key} (additionalProperties)")
            else:
                out.extend(_schema_violations(item, child, schema, f"{path}.{key}"))
    if isinstance(value, list):
        if "minItems" in fragment and len(value) < fragment["minItems"]:
            out.append(f"{path} (minItems: {fragment['minItems']})")
        if "maxItems" in fragment and len(value) > fragment["maxItems"]:
            out.append(f"{path} (maxItems: {fragment['maxItems']})")
        if fragment.get("uniqueItems") and any(item in value[:i] for i, item in enumerate(value)):
            out.append(f"{path} (uniqueItems)")
        if "items" in fragment:
            for i, item in enumerate(value):
                out.extend(_schema_violations(item, fragment["items"], schema, f"{path}[{i}]"))
        if "contains" in fragment and all(
            _schema_violations(item, fragment["contains"], schema, f"{path}[{i}]") for i, item in enumerate(value)
        ):
            out.append(f"{path} (contains)")
    if isinstance(value, str):
        if "minLength" in fragment and len(value) < fragment["minLength"]:
            out.append(f"{path} (minLength: {fragment['minLength']})")
        if "maxLength" in fragment and len(value) > fragment["maxLength"]:
            out.append(f"{path} (maxLength: {fragment['maxLength']})")
        if "pattern" in fragment and not _pattern_ok(fragment["pattern"], value):
            out.append(f"{path} (pattern)")
    if (
        "minimum" in fragment and isinstance(value, (int, float)) and not isinstance(value, bool)
        and value < fragment["minimum"]
    ):
        out.append(f"{path} (minimum: {fragment['minimum']})")
    for sub in fragment.get("allOf", ()):
        out.extend(_schema_violations(value, sub, schema, path))
    if "if" in fragment:
        branch = "then" if not _schema_violations(value, fragment["if"], schema, path) else "else"
        if branch in fragment:
            out.extend(_schema_violations(value, fragment[branch], schema, path))
    return out


def _unknown_keywords(fragment, found: set[str]) -> set[str]:
    """schema 全体を辿り、評価も注釈もしない語彙を集める (`x-` 始まりは注釈とみなす)。"""
    if not isinstance(fragment, dict):
        return found
    for key, value in fragment.items():
        if key.startswith("x-") or (key in _ANNOTATION_KEYWORDS and key != "$defs"):
            continue
        if key not in _ASSERTION_KEYWORDS and key not in _ANNOTATION_KEYWORDS:
            found.add(key)
        if key in ("properties", "$defs") and isinstance(value, dict):
            for child in value.values():
                _unknown_keywords(child, found)
        elif key in ("items", "contains", "not", "if", "then", "else", "additionalProperties"):
            _unknown_keywords(value, found)
        elif key in ("allOf", "anyOf") and isinstance(value, list):
            for child in value:
                _unknown_keywords(child, found)
    return found


def _branch_errors(brief: dict, branch, schema: dict) -> list[str]:
    """allOf 節 (の then/else) が brief に課す required・禁止キー・値の条件を評価する。"""
    if branch is True:
        return []
    if not isinstance(branch, dict):
        return ["実 schema allOf の節が brief を全て拒む (false schema)"]
    errors: list[str] = []
    missing: set[str] = set()
    for key in branch.get("required", []):
        if key not in brief or (
            key not in specfm.SKILL_BRIEF_PRESENCE_ONLY and brief[key] in (None, "", [])
        ):
            errors.append(f"実 schema allOf 条件付き required 欠落: {key}")
            missing.add(key)
    props = branch.get("properties", {})
    for key, cond in props.items():
        if key not in brief:
            continue
        if cond is False:
            errors.append(f"実 schema allOf が禁じるキーがある: {key}")
        elif key not in missing:
            errors.extend(
                f"実 schema allOf の条件に合わない: {v}"
                for v in _schema_violations(brief[key], cond, schema, f"$.{key}")
            )
    rest = {k: v for k, v in branch.items() if k not in ("required", "properties")}
    if "additionalProperties" in rest:
        rest["properties"] = {key: True for key in props}
    if rest:
        errors.extend(f"実 schema allOf の条件に合わない: {v}" for v in _schema_violations(brief, rest, schema))
    return errors


def _name_kind_errors(brief: dict) -> list[str]:
    """run-build-skill の `render-frontmatter.py --convert-brief` が拒む接頭辞と kind の不一致を見る。"""
    name = brief.get("skill_name")
    if not isinstance(name, str) or not name:
        return []
    prefix = name.split("-", 1)[0]
    kind = brief.get("kind") or brief.get("prefix") or prefix
    if kind != prefix:
        return [f"skill_name の接頭辞と kind が一致しない (run-build-skill の brief 変換が拒む): {name} / {kind}"]
    return []


def validate_against_schema(brief: dict, schema: dict) -> list[str]:
    """brief を実 schema と突合する。

    base required の充足、additionalProperties:false の余剰キー 0、各キーの値の条件
    (型・const・enum・件数・長さ・pattern など)、allOf の各節 (if の成否で then/else を選び、
    required・禁止キー・値の条件を見る) を評価する。allOf の `$ref` は `#/$defs/<name>` だけを
    解き、解けなければ違反にする。最後に skill_name の接頭辞と kind の一致を見る
    (run-build-skill の brief 変換が同じ規則で拒む)。
    """
    errors: list[str] = []
    unknown = sorted(_unknown_keywords(schema, set()))
    if unknown:
        errors.append(f"実 schema に本 script が評価しない語彙がある (評価器の追従が要る): {unknown}")
    props = schema.get("properties", {})
    for key in schema.get("required", []):
        if key not in brief:
            errors.append(f"実 schema base required 欠落: {key}")
    extras = sorted(set(brief) - set(props))
    if extras:
        errors.append(
            f"実 schema properties 外の余剰キーが残る (additionalProperties:false で reject される): {extras}"
        )
    for key, value in brief.items():
        if key in props:
            errors.extend(
                f"実 schema の型・値の条件に合わない: {v}"
                for v in _schema_violations(value, props[key], schema, f"$.{key}")
            )
    for clause in schema.get("allOf", []):
        ref = clause.get("$ref") if isinstance(clause, dict) else None
        if isinstance(ref, str):
            target = _resolve_ref(ref, schema)
            if not isinstance(target, dict):
                errors.append(f"実 schema allOf の $ref を解けない: {ref}")
                continue
            clause = target
        if not isinstance(clause, dict):
            errors.extend(_branch_errors(brief, clause, schema))
            continue
        own = {k: v for k, v in clause.items() if k not in ("if", "then", "else")}
        if own:
            errors.extend(_branch_errors(brief, own, schema))
        if "if" in clause:
            matched = not _schema_violations(brief, clause["if"], schema)
            errors.extend(_branch_errors(brief, clause.get("then" if matched else "else", True), schema))
    errors.extend(_name_kind_errors(brief))
    return errors


# ─────────────────────────── self-test (埋め込み最小 fixture) ───────────────────────────
def _self_test() -> tuple[int, list[str]]:
    """specfm skeleton fixture で射影・kind 解決・非 skill 拒否・schema 突合を自己検査する。"""
    msgs: list[str] = []

    comp = specfm.minimal_frontmatter("skill", spec_id="C01", skill_kind="run")
    comp.update({
        "name": "run-sample", "skill_kind": "run", "builder": "run-build-skill",
        "build_kind": "skill", "build_target": "plugins/x/skills/run-sample/",
    })
    brief = project_brief(comp)
    leaked = sorted((set(brief) & PLANNER_ONLY_KEYS) | ({"skill_kind"} & set(brief)))
    if leaked:
        msgs.append(f"planner 固有キーが brief へ漏れた: {leaked}")
    missing = [f for f in specfm.SKILL_BRIEF_FIELDS if f not in brief]
    if missing:
        msgs.append(f"base required (SKILL_BRIEF_FIELDS) が brief に欠落: {missing}")
    if brief.get("kind") != "run":
        msgs.append(f"skill_kind→kind 写像が不正: {brief.get('kind')!r}")
    if criteria_texts(comp) and criteria_carry_errors(comp, brief):
        msgs.append(f"criterion が checklist へ載らない: {criteria_carry_errors(comp, brief)}")

    # 旧 golden 互換: skill_kind 無しで kind のみ携帯しても解決できる (fallback)
    legacy = {k: v for k, v in comp.items() if k != "skill_kind"}
    if project_brief(legacy).get("kind") != "run":
        msgs.append("kind fallback (skill_kind 欠落時) の解決が不正")

    # 非 skill component は明示エラー
    try:
        project_brief(specfm.minimal_frontmatter("script", spec_id="C09"))
        msgs.append("非 skill component の射影が明示エラーにならない")
    except ValueError:
        pass

    # 実 schema が在れば skeleton 射影が required 充足 + 余剰キー 0 を満たす (無ければ standalone skip)
    schema_path = find_schema_path()
    if schema_path is not None:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        errs = validate_against_schema(brief, schema)
        if errs:
            msgs.append(f"skeleton 射影が実 schema 突合に落ちる: {errs}")

    return (1 if msgs else 0), msgs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="inventory の skill component から skill-brief JSON を射影する")
    ap.add_argument("--inventory", default=None, help="component-inventory.json")
    ap.add_argument("--component", default=None, help="component id (例 C01)")
    ap.add_argument(
        "--goal-spec", default=None,
        help="goal-spec.json (省略時は inventory と同じ dir の goal-spec.json を探す)。user_request_verbatim を brief へ写す",
    )
    ap.add_argument("--out", default=None, help="出力先 (省略時 stdout。推奨 <plan-dir>/briefs/skill-brief-<id>.json)")
    ap.add_argument("--self-test", action="store_true", help="埋め込み skeleton fixture で射影と schema 突合を自己検査する")
    args = ap.parse_args(argv)

    if args.self_test:
        code, msgs = _self_test()
        if code == 0:
            sys.stdout.write("OK: render-skill-brief の射影と schema 突合が期待どおり\n")
            return 0
        for m in msgs:
            sys.stderr.write(m + "\n")
        return code

    if not args.inventory or not args.component:
        sys.stderr.write(
            "usage: render-skill-brief.py --inventory FILE --component ID [--goal-spec FILE] [--out PATH] | --self-test\n"
        )
        return 2
    inventory_path = Path(args.inventory)
    if not inventory_path.is_file():
        sys.stderr.write(f"component-inventory.json が見つからない: {inventory_path}\n")
        return 2
    try:
        data = json.loads(inventory_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        sys.stderr.write(f"component-inventory JSON parse error: {exc}\n")
        return 2
    components = data.get("components") if isinstance(data, dict) else None
    comp = next(
        (c for c in (components if isinstance(components, list) else [])
         if isinstance(c, dict) and str(c.get("id", "")).strip() == args.component),
        None,
    )
    if comp is None:
        sys.stderr.write(f"component {args.component!r} が components[] に存在しない: {inventory_path}\n")
        return 2

    goal_spec_path = Path(args.goal_spec) if args.goal_spec else inventory_path.parent / "goal-spec.json"
    user_request = None
    if goal_spec_path.is_file():
        try:
            goal_spec = json.loads(goal_spec_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            sys.stderr.write(f"goal-spec JSON parse error: {exc}\n")
            return 2
        value = goal_spec.get("user_request_verbatim") if isinstance(goal_spec, dict) else None
        user_request = value if isinstance(value, str) and value.strip() else None
    elif args.goal_spec:
        sys.stderr.write(f"goal-spec.json が見つからない: {goal_spec_path}\n")
        return 2

    try:
        brief = project_brief(comp, user_request)
    except ValueError as exc:
        sys.stderr.write(f"[{args.component}] {exc}\n")
        return 1

    schema_path = find_schema_path()
    if schema_path is None:
        sys.stderr.write(
            f"standalone: 実 schema (plugins/{SCHEMA_REL}) が見つからないため schema 突合を "
            "省略した。生成側は変換後の仕様を検査する。\n"
        )
    else:
        try:
            schema = json.loads(schema_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            sys.stderr.write(f"skill-brief.schema.json parse error: {exc}\n")
            return 2
        errors = validate_against_schema(brief, schema)
        if errors:
            for e in errors:
                sys.stderr.write(f"[{args.component}] {e}\n")
            return 1
    carry_errors = criteria_carry_errors(comp, brief)
    if carry_errors:
        for e in carry_errors:
            sys.stderr.write(f"[{args.component}] {e}\n")
        return 1

    payload = json.dumps(brief, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload, encoding="utf-8")
        sys.stdout.write(f"OK: skill-brief を射影した ({args.component} → {out_path})\n")
    else:
        sys.stdout.write(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
