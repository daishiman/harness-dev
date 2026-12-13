"""scripts/validate-mcp-route.py の試験。

MCP の経路の規則の正本の分け方は skills/ref-pkg-contract/SKILL.md の「MCP の経路」にある: package-contract の形は
schema、判定の規則は services/plugin-mcp/scripts/mcp-route.ts の実装 (歩き方と振り分けは build-bundles.ts、pack に
入れるものは runtime-tar.ts)、mcp-route-cases.json は TS と Python が共有する例の表、validate-mcp-route.py は同じ表に
従う写し。ここでは写しのずれを 3 つの方法で止める。
  1. 共有の表を Python に (contract の表は schema にも) 当てる。TS には services/plugin-mcp/test/scripts/ の試験が
     同じ表を当てる
  2. Python に写した定数 (名前・hook・歩き方・振り分け・頭書き・応答の予算) を、build が書き出す
     build/bundles/route-rules.json と突き合わせる (TS の字面は読まない。schema とは直に突き合わせる)
  3. tmp の plugin で MR-001〜MR-008 と exit code を確かめる。MR-006 は、build_model から build と同じ形の目録・
     routes.json・runtime pack を作って通ることを見てから、1 か所ずつ崩して止まるかを見る
services/plugin-mcp が無い repo (harness-creator だけを配った先) では表の試験を、route-rules.json がまだ無い
(build の前) ときはその照合を skip する。
"""
from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

sys.dont_write_bytecode = True


PLUGIN = Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]
SCRIPT = PLUGIN / "scripts" / "validate-mcp-route.py"
SCHEMA = PLUGIN / "skills" / "ref-pkg-contract" / "schemas" / "package-contract.schema.json"
SERVICE = REPO / "services" / "plugin-mcp"
TABLE = SERVICE / "scripts" / "mcp-route-cases.json"
CATALOG = SERVICE / "build" / "bundles" / "catalog.js"
RULES = SERVICE / "build" / "bundles" / "route-rules.json"

_spec = importlib.util.spec_from_file_location("validate_mcp_route", SCRIPT)
assert _spec and _spec.loader
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)

needs_service = pytest.mark.skipif(not TABLE.is_file(), reason="services/plugin-mcp が無い repo")
needs_rules = pytest.mark.skipif(not RULES.is_file(), reason="route-rules.json がまだ無い (pnpm -C services/plugin-mcp bundles の前)")


def _md_schema() -> dict:
    """mcp_distribution の schema。$ref (#/$defs/...) が解けるように、根の $defs を添える。"""
    root = json.loads(SCHEMA.read_text(encoding="utf-8"))
    return {**root["properties"]["mcp_distribution"], "$defs": root["$defs"]}


def _cases() -> list[dict]:
    return json.loads(TABLE.read_text(encoding="utf-8"))["cases"] if TABLE.is_file() else []


def _python_outcome(text: str | None) -> str:
    try:
        return mod.read_mcp_route(text, "sample")["route"]
    except mod.McpRouteError:
        return "error"


def _schema_outcome(text: str | None) -> str | None:
    """schema の結論。JSON として読めない・最上位が object でないものは schema の外なので None。"""
    if text is None:
        return "included"
    try:
        parsed = json.loads(text)
    except ValueError:
        return None
    if not isinstance(parsed, dict):
        return None
    if "mcp_distribution" not in parsed:
        return "included"
    md = parsed["mcp_distribution"]
    if not Draft202012Validator(_md_schema()).is_valid(md):
        return "error"
    return md["route"]


# --- 共有の表 -------------------------------------------------------------------------


@needs_service
@pytest.mark.parametrize("case", _cases(), ids=lambda c: c["label"])
def test_table_python_matches(case: dict) -> None:
    assert _python_outcome(case["text"]) == case["expect"]


@needs_service
@pytest.mark.parametrize("case", _cases(), ids=lambda c: c["label"])
def test_table_schema_matches(case: dict) -> None:
    verdict = _schema_outcome(case["text"])
    if verdict is None:
        assert case["expect"] == "error"  # 読めない contract は Python も TS も止める
    else:
        assert verdict == case["expect"]


@needs_service
def test_table_has_all_outcomes_and_unique_labels() -> None:
    cases = _cases()
    assert {c["expect"] for c in cases} == {"included", "excluded", "error"}
    assert len({c["label"] for c in cases}) == len(cases)


# --- 写した定数がそろっている (schema と Python、build の route-rules.json と Python) ------------------


def test_reason_rules_agree_with_schema() -> None:
    md = _md_schema()
    line = md["$defs"]["oneLineText"]
    # 禁止の字の範囲は、schema と Python で同じ文字クラスで書く (TS とは route-rules.json の FORBIDDEN で照らす)
    cls = r"[\u0000-\u001f\u007f-\u009f\u2028\u2029\ufeff]"
    assert mod.FORBIDDEN_RE.pattern == cls
    assert cls in line["pattern"] and line["minLength"] == 1 and line["type"] == "string"
    reason = md["properties"]["reason"]
    assert reason == {"description": reason["description"], "$ref": "#/$defs/oneLineText", "maxLength": mod.REASON_MAX}


def test_guide_rules_agree_with_schema() -> None:
    md = _md_schema()
    guide = md["properties"]["guide"]
    summary = guide["properties"]["summary"]
    examples = guide["properties"]["examples"]
    item = examples["items"]
    assert mod.SUMMARY_MAX == summary["maxLength"]
    assert mod.PROMPT_MAX == item["properties"]["prompt"]["maxLength"]
    assert mod.EXAMPLES_MAX == examples["maxItems"]
    assert examples["minItems"] == 1
    # summary・prompt は reason と同じ 1 行の規則 ($defs/oneLineText) で、上限の数だけが違う
    for leaf in (summary, item["properties"]["prompt"]):
        assert leaf["$ref"] == "#/$defs/oneLineText" and set(leaf) == {"description", "$ref", "maxLength"}
    # skill の形: schema は Python と同じ字面に、末尾の改行を止める (?!\n) を足す
    # (jsonschema は Python の re.search で当てるので、$ が "run-x\n" の改行の前でも合ってしまう)
    assert item["properties"]["skill"]["pattern"] == mod.SKILL_ID_RE.pattern + r"(?!\n)"
    # 知らないキーは止め、excluded では guide を書けない
    assert guide["additionalProperties"] is False and item["additionalProperties"] is False
    assert guide["required"] == ["examples"] and item["required"] == ["prompt"]
    assert md["then"]["not"] == {"anyOf": [{"required": ["guide"]}, {"required": ["local_runtime"]}]}


def test_local_runtime_rules_agree_with_schema() -> None:
    md = _md_schema()
    lr = md["properties"]["local_runtime"]
    # mode は pack か off だけ (TS の CatalogLocalRuntime とは route-rules.json の LOCAL_RUNTIME_MODES で照らす)。
    # 知らないキーは止め、mode は必須
    assert lr["properties"]["mode"] == {"enum": list(mod.LOCAL_RUNTIME_MODES)}
    assert lr["required"] == ["mode"] and lr["additionalProperties"] is False
    # off の理由は mcp_distribution.reason と同じ 1 行の規則 (上限も REASON_MAX)
    leaf = lr["properties"]["reason"]
    assert leaf["$ref"] == "#/$defs/oneLineText" and leaf["maxLength"] == mod.REASON_MAX
    # off には理由が要り、pack には理由を書けない
    assert lr["if"] == {"properties": {"mode": {"const": "off"}}}
    assert lr["then"] == {"required": ["reason"]} and lr["else"] == {"not": {"required": ["reason"]}}


def _guide_text(guide: object, route: str = "included", **extra: object) -> str:
    return json.dumps({"mcp_distribution": {"route": route, **extra, "guide": guide}})


def test_guide_is_copied_with_known_keys_only() -> None:
    guide = {"summary": "skill を作る", "examples": [{"prompt": "新しい skill を作りたい", "skill": "run-build-skill"}, {"prompt": "直したい"}]}
    assert mod.read_mcp_route(_guide_text(guide), "sample") == {"route": "included", "guide": guide}
    bare = {"examples": [{"prompt": "直したい"}]}
    assert mod.read_mcp_route(_guide_text(bare), "sample") == {"route": "included", "guide": bare}
    # guide を書かなければ guide のキー自体を持たない (目録の照合で「contract に書いたか」を見分けるため)
    assert list(mod.read_mcp_route(json.dumps({"mcp_distribution": {"route": "included"}}), "sample")) == ["route"]


@pytest.mark.parametrize(
    "text, message",
    [
        (_guide_text({"examples": [{"prompt": "a"}, {"prompt": "b\nc"}]}),
         "p: mcp_distribution.guide.examples[1].prompt に改行・タブなどの制御文字を入れないでください (1 行で書きます)"),
        (_guide_text({"examples": []}), "p: mcp_distribution.guide.examples は 1〜6 件の配列にしてください"),
        (_guide_text({"examples": [{"prompt": "a"}] * 7}), "p: mcp_distribution.guide.examples は 1〜6 件の配列にしてください"),
        (_guide_text({"summary": "s"}), "p: mcp_distribution.guide.examples は 1〜6 件の配列にしてください"),
        (_guide_text({"examples": [{"prompt": "a", "skill": "A"}]}),
         "p: mcp_distribution.guide.examples[0].skill は skill のフォルダ名 (英小文字・数字・-) にしてください"),
        (_guide_text({"examples": [{"prompt": "a"}]}, route="excluded", reason="r"),
         "p: mcp_distribution.guide は route が excluded のときは書けません (MCP に載らないので、使い方を出す先がありません)"),
        (_guide_text(["a"]), "p: mcp_distribution.guide は object にしてください"),
        (_guide_text({"examples": [{"prompt": "a"}], "z": 1, "b": 2}), "p: mcp_distribution.guide に知らないキーがあります: b, z"),
        (_guide_text({"summary": " ", "examples": [{"prompt": "a"}]}), "p: mcp_distribution.guide.summary に、何ができるかを書いてください"),
        (_guide_text({"summary": "あ" * 201, "examples": [{"prompt": "a"}]}), "p: mcp_distribution.guide.summary は 200 字までにしてください"),
        (_guide_text({"examples": [{"prompt": "あ" * 301}]}), "p: mcp_distribution.guide.examples[0].prompt は 300 字までにしてください"),
        (_guide_text({"examples": ["a"]}), "p: mcp_distribution.guide.examples[0] は object にしてください"),
        (_guide_text({"examples": [{"prompt": "a", "note": 1}]}), "p: mcp_distribution.guide.examples[0] に知らないキーがあります: note"),
        (_guide_text({"examples": [{"skill": "run-a"}]}), "p: mcp_distribution.guide.examples[0].prompt は文字列にしてください"),
    ],
    ids=["prompt に改行", "例が 0 件", "例が 7 件", "examples が無い", "skill が大文字", "excluded に guide",
         "guide が配列", "guide に知らないキー", "summary が空白だけ", "summary が 201 字", "prompt が 301 字",
         "例が文字列", "例に知らないキー", "prompt が無い"],
)
def test_guide_error_messages_match_ts(text: str, message: str) -> None:
    """mcp-route.ts の readGuide と同じ順で判定し、同じ文で止める (test/scripts/mcp-route.test.ts と同じ文)。"""
    with pytest.raises(mod.McpRouteError) as exc:
        mod.read_mcp_route(text, "p")
    assert str(exc.value) == message


def _lr_text(local_runtime: object, route: str = "included", **extra: object) -> str:
    return json.dumps({"mcp_distribution": {"route": route, **extra, "local_runtime": local_runtime}})


def test_local_runtime_is_copied_only_when_written() -> None:
    """mcp-route.ts の readLocalRuntime と同じ値を返す (TS は localRuntime、Python は local_runtime のキー)。"""
    assert mod.read_mcp_route(_lr_text({"mode": "pack"}), "sample") == {"route": "included", "local_runtime": {"mode": "pack"}}
    # off の理由は前後の空白も削らずにそのまま持つ (TS の試験と同じ " 配らない ")
    assert mod.read_mcp_route(_lr_text({"mode": "off", "reason": " 配らない "}), "sample") == {
        "route": "included", "local_runtime": {"mode": "off", "reason": " 配らない "},
    }
    guide = {"examples": [{"prompt": "直したい"}]}
    both = json.dumps({"mcp_distribution": {"route": "included", "guide": guide, "local_runtime": {"mode": "pack"}}})
    assert mod.read_mcp_route(both, "sample") == {"route": "included", "guide": guide, "local_runtime": {"mode": "pack"}}
    # 書かなければ local_runtime のキー自体を持たない (目録の照合では pack として扱う)
    plain = mod.read_mcp_route(json.dumps({"mcp_distribution": {"route": "included"}}), "sample")
    assert "local_runtime" not in plain
    assert mod.effective_local_runtime(plain) == {"mode": "pack"}
    assert mod.effective_local_runtime(mod.read_mcp_route(None, "sample")) == {"mode": "pack"}
    off = mod.read_mcp_route(_lr_text({"mode": "off", "reason": "配らない"}), "sample")
    assert mod.effective_local_runtime(off) == {"mode": "off", "reason": "配らない"}
    excluded = mod.read_mcp_route(json.dumps({"mcp_distribution": {"route": "excluded", "reason": "外す"}}), "sample")
    assert mod.effective_local_runtime(excluded) is None


LR = "p: mcp_distribution.local_runtime"


@pytest.mark.parametrize(
    "text, message",
    [
        (_lr_text({"mode": "off"}), f"{LR}.reason は文字列にしてください"),
        (_lr_text({"mode": "off", "reason": " "}), f"{LR}.reason に、手元で動かす部品を配らない理由を書いてください"),
        (_lr_text({"mode": "off", "reason": "あ" * 201}), f"{LR}.reason は 200 字までにしてください"),
        (_lr_text({"mode": "off", "reason": "a\nb"}), f"{LR}.reason に改行・タブなどの制御文字を入れないでください (1 行で書きます)"),
        (_lr_text({"mode": "pack", "reason": "r"}), f"{LR}.reason は mode が off のときだけ書きます (pack は配るので、理由は要りません)"),
        (_lr_text({"mode": "x"}), f'{LR}.mode は "pack" か "off" にしてください'),
        (_lr_text({}), f'{LR}.mode は "pack" か "off" にしてください'),
        (_lr_text({"mode": "pack", "b": 1, "a": 2}), f"{LR} に知らないキーがあります: a, b"),
        (_lr_text({"mode": "PACK", "files": []}), f"{LR} に知らないキーがあります: files"),
        (_lr_text("pack"), f"{LR} は object にしてください"),
        (_lr_text(None), f"{LR} は object にしてください"),
        (_lr_text([{"mode": "pack"}]), f"{LR} は object にしてください"),
        (_lr_text({"mode": "pack"}, route="excluded", reason="r"),
         f"{LR} は route が excluded のときは書けません (MCP に載らないので、手元の部品を渡す入口がありません)"),
        (_lr_text({"mode": "pack"}, route="excluded", reason="r", guide={"examples": [{"prompt": "a"}]}),
         "p: mcp_distribution.guide は route が excluded のときは書けません (MCP に載らないので、使い方を出す先がありません)"),
        (_lr_text({"mode": "pack"}, route="excluded"), "p: mcp_distribution.reason は文字列にしてください"),
    ],
    ids=["off に理由が無い", "off の理由が空白だけ", "off の理由が 201 字", "off の理由に改行", "pack に理由",
         "mode が知らない値", "mode が無い", "知らないキー (並べて出す)", "知らないキーは mode より先", "文字列",
         "null", "配列", "excluded に local_runtime", "excluded では guide を先に言う", "excluded では理由を先に言う"],
)
def test_local_runtime_error_messages_match_ts(text: str, message: str) -> None:
    """mcp-route.ts の readMcpRoute・readLocalRuntime と同じ順で判定し、同じ文で止める。"""
    with pytest.raises(mod.McpRouteError) as exc:
        mod.read_mcp_route(text, "p")
    assert str(exc.value) == message


def test_line_error_messages_and_js_whitespace() -> None:
    assert mod.line_error("あ" * (mod.PROMPT_MAX + 1), "prompt", mod.PROMPT_MAX, "頼み方") == f"prompt は {mod.PROMPT_MAX} 字までにしてください"
    assert mod.line_error(" ", "summary", mod.SUMMARY_MAX, "何ができるか") == "summary に、何ができるかを書いてください"
    # 空白かどうかは JS の \s で決める: U+FEFF は JS では空白 (空として止める)、U+0085 は JS では空白でない (制御文字として止める)
    assert mod.line_error(chr(0xFEFF), "summary", 200, "何ができるか") == "summary に、何ができるかを書いてください"
    assert mod.line_error(chr(0x85), "summary", 200, "何ができるか") == "summary に改行・タブなどの制御文字を入れないでください (1 行で書きます)"
    # 知らないキーは JS の sort と同じ UTF-16 の単位の順 (astral の字は U+FF5E より前)
    assert mod._unknown_keys({chr(0xFF5E): 1, chr(0x1F600): 1, "a": 1}, ()) == ["a", chr(0x1F600), chr(0xFF5E)]


ASTRAL = chr(0x1F600)  # UTF-16 では 2 単位、code point では 1 字


@pytest.mark.parametrize(
    "guide, expect",
    [
        ({"examples": [{"prompt": "a", "skill": "run-skill\n"}]}, "error"),
        ({"examples": [{"prompt": "a", "skill": "-run"}]}, "error"),
        ({"examples": [{"prompt": "a", "skill": "run_x"}]}, "error"),
        ({"examples": [{"prompt": "a", "skill": 1}]}, "error"),
        ({"examples": [{"prompt": "a", "skill": "9run"}]}, "included"),
        ({"examples": [{"prompt": ASTRAL * 300}]}, "included"),
        ({"examples": [{"prompt": ASTRAL * 301}]}, "error"),
        ({"summary": "あ" * 200, "examples": [{"prompt": "a"}]}, "included"),
        ({"summary": None, "examples": [{"prompt": "a"}]}, "error"),
        ({"examples": [{"prompt": "a" + chr(0x2028) + "b"}]}, "error"),
        ({"examples": "a"}, "error"),
    ],
    ids=["skill の末尾に改行", "skill が - で始まる", "skill に _", "skill が数", "skill が数字で始まる",
         "astral の prompt が 300 字", "astral の prompt が 301 字", "summary がちょうど 200 字", "summary が null",
         "prompt に U+2028", "examples が文字列"],
)
def test_guide_extra_cases_agree_python_and_schema(guide: dict, expect: str) -> None:
    """共有の表に無い境界を、Python と schema に当てる (表は services/plugin-mcp の持ち物なので、ここで足す)。"""
    text = _guide_text(guide)
    assert _python_outcome(text) == expect
    assert _schema_outcome(text) == expect


def test_first_sentence_matches_ts() -> None:
    assert mod.first_sentence(" 一文目。二文目。") == "一文目。"
    assert mod.first_sentence("句点の無い説明") == "句点の無い説明"
    # JS の trim と同じ字だけを落とす (U+FEFF は落とし、U+0085 は残す)
    assert mod.first_sentence(chr(0xFEFF) + "一文目。二文目。") == "一文目。"
    assert mod.first_sentence(chr(0x85) + "一文目") == chr(0x85) + "一文目"


@needs_rules
def test_route_rules_json_matches_python() -> None:
    """build が書いた規則の定数 (route-rules.json) が、Python の写しと同じ。"""
    doc = json.loads(RULES.read_text(encoding="utf-8"))
    assert mod.route_rules_problems(doc) == [], (
        "build の規則と写しがずれている。pnpm -C services/plugin-mcp bundles を流してから再実行し、"
        "それでも違えば scripts/route-rules.ts の正本に合わせて validate-mcp-route.py の写しを直す"
    )


def test_route_rules_problems_names_each_drift() -> None:
    """写しと違う欄を「節.名前」で言う (CI が何を直せばよいかを読める)。"""
    rules = mod.route_rules()
    assert mod.route_rules_problems(json.loads(json.dumps(rules))) == []
    drifted = json.loads(json.dumps(rules))
    drifted["contract"]["REASON_MAX"] += 1
    del drifted["pack"]["TEST_DIRS"]
    drifted["classify"]["NEW_RULE"] = []
    drifted["routeTable"][0]["inBody"] = False
    drifted["extra"] = 1
    assert mod.route_rules_problems(drifted) == [
        "classify.NEW_RULE", "contract.REASON_MAX", "extra", "pack.TEST_DIRS", "routeTable",
    ]
    assert mod.route_rules_problems([]) == ["(最上位が object でない)"]
    # 画面の名前 (adminLabel など) は写さないので、違っても言わない
    labels = json.loads(json.dumps(rules))
    labels["routeTable"][0] |= {"adminLabel": "別の名前", "g4Label": "別"}
    assert mod.route_rules_problems(labels) == []


def test_route_table_rows_derive_python_rules() -> None:
    """振り分けと pack の定数は、届け方の表 (ROUTE_TABLE) から作る (表を直せば写しも動く)。"""
    assert mod.PLUGIN_LEVEL_EXCLUDED == {"agents": ("agent", "agent"), "commands": ("command", "prompt"), "hooks": ("hook", None)}
    assert mod.TEST_DIRS == {r["anyDepthDir"] for r in mod.ROUTE_TABLE if r["kind"] == "test"}
    assert mod.PACK_SKIP_DIRS == mod.TEST_DIRS | mod.GENERATED_DIRS
    assert set(mod.PLUGIN_LEVEL_EXCLUDED) <= mod.PLUGIN_TOP_DIRS
    assert mod.CODE_EXT == frozenset(mod.NEEDS_BY_EXT)
    assert [len(c) for c in mod.HOOK_COMMANDS] == sorted((len(c) for c in mod.HOOK_COMMANDS), reverse=True)
    assert mod.LOCAL_RUNTIME_MODES == ("pack", "off")


# --- 共有の表 (contract の外の規則) ------------------------------------------------------

CODEX_MAP = mod.load_codex_hook_map()


def _table(key: str) -> list[dict]:
    return json.loads(TABLE.read_text(encoding="utf-8"))[key] if TABLE.is_file() else []


@needs_service
def test_every_table_is_run() -> None:
    """表を足したら、ここと TS の試験の両方で流す (流さない表は写しのずれを止めない)。"""
    keys = set(json.loads(TABLE.read_text(encoding="utf-8")))
    assert keys == {"description", "cases", "hooks", "names", "promptCollisions", "codexHooks", "codexHooksFile",
                    "hookEnv", "localRoot", "pathRefs", "pack", "frontmatter"}


def _frontmatter_outcome(text: str) -> dict:
    """表の 1 行を Python の写しで読む (skill の id は sample-skill、場所は sample)。"""
    try:
        fm = mod.read_frontmatter(text, "sample")
        assert fm is not mod._UNREAD, "表の行は写しが読み切る書き方だけにする (読み切らない書き方は build に任せる)"
        return {"skill": mod.skill_head(fm, "sample-skill", "sample")}
    except mod.McpRouteError as exc:
        return {"error": str(exc)}


@needs_service
def test_frontmatter_table_shape() -> None:
    rows = _table("frontmatter")
    assert any("skill" in r for r in rows) and any("error" in r for r in rows)
    assert len({r["label"] for r in rows}) == len(rows)
    assert all(("skill" in r) != ("error" in r) for r in rows)


@needs_service
@pytest.mark.parametrize("case", _table("frontmatter"), ids=lambda c: c["label"])
def test_table_frontmatter(case: dict) -> None:
    got = _frontmatter_outcome(case["text"])
    if "error" in case:
        assert case["error"] in got.get("error", ""), got
    else:
        assert got == {"skill": case["skill"]}


@needs_service
@pytest.mark.parametrize("case", _table("names"), ids=lambda c: f"{c['kind']} {c['name'][:20]} ({len(c['name'])})")
def test_table_names(case: dict) -> None:
    err = mod.name_error(case["kind"], case["name"])
    if case["ok"]:
        assert err is None
    else:
        assert err is not None and case["error"] in err


@needs_service
@pytest.mark.parametrize("case", _table("promptCollisions"), ids=lambda c: c["label"])
def test_table_prompt_collisions(case: dict) -> None:
    assert mod.prompt_collisions(case["skills"], case["commands"]) == case["expect"]


def _hooks_text(case: dict) -> str:
    return case["text"] if case.get("text") is not None else json.dumps(case["doc"])


@needs_service
@pytest.mark.parametrize("case", _table("hooks"), ids=lambda c: c["label"])
def test_table_hooks(case: dict) -> None:
    text = _hooks_text(case)
    if "error" in case:
        with pytest.raises(mod.McpRouteError) as exc:
            mod.normalize_hooks(text, "s")
        assert str(exc.value).startswith("s: hooks/hooks.json の") and case["error"] in str(exc.value)
    else:
        assert mod.normalize_hooks(text, "s") == case["hooks"]


@needs_service
def test_hooks_table_shape() -> None:
    cases = _table("hooks")
    assert len({c["label"] for c in cases}) == len(cases)
    for c in cases:
        assert (c.get("text") is not None) != ("doc" in c), c["label"]
        assert ("error" in c) != ("hooks" in c), c["label"]
    for c in _table("codexHooks"):
        assert all(h["event"] in mod.CLAUDE_HOOK_EVENTS for h in c["hooks"]), c["label"]


@needs_service
@pytest.mark.parametrize("case", _table("codexHooks"), ids=lambda c: c["label"])
def test_table_codex_hooks(case: dict) -> None:
    got = mod.codex_hook_settings(case["hooks"], CODEX_MAP)
    assert got["settings"] == case["settings"]
    assert got["unreachable"] == case["unreachable"]


@needs_service
@pytest.mark.parametrize("case", _table("codexHooksFile"), ids=lambda c: c["label"])
def test_table_codex_hooks_file(case: dict) -> None:
    assert ("text" in case) != ("doc" in case) and ("error" in case) != ("file" in case), case["label"]
    text = case["text"] if "text" in case else json.dumps(case["doc"])
    if "error" in case:
        with pytest.raises(mod.McpRouteError) as exc:
            mod.codex_hooks_file(text, "s")
        assert str(exc.value).startswith("s: .codex-plugin/plugin.json の") and case["error"] in str(exc.value)
    else:
        assert mod.codex_hooks_file(text, "s") == case["file"]


def test_harness_creator_observe_reaches_codex() -> None:
    """harness-creator の Codex manifest は hooks/codex-hooks.json を指す。runtime pack の Codex 用の hook はそこから作り、
    external-intelligence-observe は Codex で当たらない hook (codexUnreachable) に入らない。"""
    contract = PLUGIN / "references" / "package-contract.json"
    route = mod.read_mcp_route(contract.read_text(encoding="utf-8") if contract.is_file() else None, PLUGIN.name)
    model = mod.build_model(PLUGIN, PLUGIN.name, route, CODEX_MAP)
    assert model["parts"] == []
    assert [u for u in model["codex_unreachable"] if "external-intelligence-observe" in u["command"]] == []
    codex = model["runtime"]["manifest"]["hooks"]["codex"]
    observe = [g.get("matcher") for g in codex["PostToolUse"]
               if any("external-intelligence-observe" in h["command"] for h in g["hooks"])]
    assert observe == ["Bash|apply_patch"]
    # 目録の hooks と Claude Code 用の写しは、hooks/hooks.json のまま (PostToolUseFailure を含む)。
    assert any(h["event"] == "PostToolUseFailure" for h in model["hooks"])


@needs_service
@pytest.mark.parametrize("case", _table("hookEnv"), ids=lambda c: c["label"])
def test_table_hook_env(case: dict) -> None:
    hooks = [{"event": "Stop", "matcher": "", "command": c} for c in case["commands"]]
    assert mod.hook_env(hooks) == case["env"]


@needs_service
@pytest.mark.parametrize("case", _table("localRoot"), ids=lambda c: c["text"][:30])
def test_table_local_root(case: dict) -> None:
    assert mod.uses_local_root(case["text"]) is case["uses"]


@needs_service
@pytest.mark.parametrize("case", _table("pack"), ids=lambda c: c["path"])
def test_table_pack(case: dict) -> None:
    assert mod.pack_includes(case["path"]) is case["pack"]


@needs_service
def test_path_refs_table_shape() -> None:
    """本文が指す path は build-bundles だけが数える (Python には写さない)。表の形だけを見る。"""
    cases = _table("pathRefs")
    assert cases and len({c["label"] for c in cases}) == len(cases)
    assert {r["base"] for c in cases for r in c["refs"]} <= {"plugin", "relative", "skill"}
    assert not hasattr(mod, "extract_path_refs")


# --- hook と Codex の写し (表に無い境界) ------------------------------------------------


def test_normalize_hooks_names_the_plugin() -> None:
    with pytest.raises(mod.McpRouteError) as exc:
        mod.normalize_hooks("{", "dev-graph")
    assert str(exc.value) == "dev-graph: hooks/hooks.json の中身を JSON として読めません"


def test_claude_hook_settings_round_trips_the_written_fields() -> None:
    doc = {
        "hooks": {
            "PreToolUse": [{"matcher": "Bash", "hooks": [
                {"type": "command", "command": "a", "timeout": 5, "if": "Bash(git *)", "onFailure": "block"}]}],
            "Stop": [{"hooks": [{"type": "command", "command": "b"}, {"type": "command", "command": "c", "asyncRewake": True}]}],
        },
    }
    assert mod.claude_hook_settings(mod.normalize_hooks(json.dumps(doc), "s")) == doc["hooks"]


@pytest.mark.parametrize(
    "matcher, expected, unreachable",
    [("", "", []), (".*", ".*", []), ("Read", None, ["Read"]), ("Bash", "Bash", []),
     ("Bash|Glob", "Bash", ["Glob"]), ("Glob", None, ["Glob"]), ("Agent", "Agent", []),
     ("Edit|Write", "apply_patch|Edit|Write", []), (" Bash | apply_patch ", "Bash|apply_patch", []),
     ("WebSearch|Bash|Glob", "Bash", ["WebSearch", "Glob"]),
     ("shell_command|exec_command", None, ["shell_command", "exec_command"])],
    ids=["空", "全部", "Read は Codex に無い", "Bash は Codex でも Bash", "当たらない名前を返す", "どれも当たらない",
         "Codex に同じ名前", "重なりは 1 つ", "前後の空白", "当たらない名前は書いた順", "古い shell の名前は当たらない"],
)
def test_translate_codex_matcher(matcher: str, expected: str | None, unreachable: list[str]) -> None:
    assert mod.translate_codex_matcher(matcher, CODEX_MAP) == {"matcher": expected, "unreachable": unreachable}


MAP_BASE = {"codexEvents": [], "toolScopedEvents": [], "matcherAliases": [], "codexHandlerFields": [],
            "toolMap": {}, "eventTimeoutMaxSeconds": {}}


@pytest.mark.parametrize(
    "text, message",
    [("{", "中身を JSON として読めません"),
     ("[]", "最上位は object にしてください"),
     (json.dumps({**MAP_BASE, "x": 1}), "最上位に知らないキーがあります: x"),
     (json.dumps({**MAP_BASE, "codexEvents": "Stop"}), "codexEvents は文字列の配列にしてください"),
     (json.dumps({**MAP_BASE, "toolMap": {"Bash": "Bash"}}), "toolMap は「Claude の tool 名 → Codex の tool 名の配列」にしてください"),
     (json.dumps({**MAP_BASE, "eventTimeoutMaxSeconds": {"SessionEnd": 0}}), "eventTimeoutMaxSeconds は「event → 正の秒数」にしてください")],
    ids=["JSON でない", "配列", "知らないキー", "event が文字列", "tool の写しが文字列", "上限が 0"],
)
def test_read_codex_hook_map_errors(text: str, message: str) -> None:
    with pytest.raises(mod.McpRouteError) as exc:
        mod.read_codex_hook_map(text)
    assert str(exc.value) == f"codex-hook-map.json の{message}"


def test_load_codex_hook_map_reports_the_path(tmp_path: Path) -> None:
    bad = tmp_path / "codex-hook-map.json"
    bad.write_text("[]", encoding="utf-8")
    with pytest.raises(mod.InputError) as exc:
        mod.load_codex_hook_map(bad)
    assert str(exc.value) == f"{bad}: codex-hook-map.json の最上位は object にしてください"
    with pytest.raises(mod.InputError):
        mod.load_codex_hook_map(tmp_path / "none.json")


def test_codex_hook_map_names_only_claude_events() -> None:
    """Codex の event と field は、Codex にしか無いもの (model の要求の前後・中断の event と additionalContextLimit) を除けば
    Claude Code の hook の名前と同じ (違う名前は写す先が無い)。"""
    assert [e for e in CODEX_MAP["codexEvents"] if e not in mod.CLAUDE_HOOK_EVENTS] == [
        "PreModelRequest", "PostModelRequest", "Interrupt"]
    assert set(CODEX_MAP["toolScopedEvents"]) <= set(mod.CLAUDE_HOOK_EVENTS)
    assert set(CODEX_MAP["eventTimeoutMaxSeconds"]) <= set(CODEX_MAP["codexEvents"])
    assert set(CODEX_MAP["codexHandlerFields"]) <= {"type", "command", "additionalContextLimit", *mod.CLAUDE_HANDLER_FIELDS}


@pytest.mark.parametrize(
    "scripts, commands, extra, expected",
    [(["scripts/a.py", "x/b.SH"], ["sh x", "${R}/hooks/x.js --a", "node a"], [], ["bash", "node", "python3"]),
     ([], ["ruby a.rb"], [], ["python3", "ruby"]),
     (["README"], [], ["npm"], ["npm"])],
    ids=["拡張子と頭と直の script", "hook があれば python3 (runtime.py)", "拡張子の無い script と setup"],
)
def test_runtime_needs(scripts: list[str], commands: list[str], extra: list[str], expected: list[str]) -> None:
    assert mod.runtime_needs(scripts, commands, extra) == expected


def test_estimate_tokens_counts_like_budget_ts() -> None:
    assert [mod.estimate_tokens(t) for t in ("", "abcd", "abcde", "あ", ASTRAL, "abあ")] == [0, 1, 2, 1, 2, 2]
    assert mod.strip_frontmatter("---\nname: a\n---\nbody\n") == "body\n"


@pytest.mark.skipif(not CATALOG.is_file(), reason="目録がまだ無い (pnpm -C services/plugin-mcp bundles の前)")
def test_bundled_file_set_matches_generated_catalog() -> None:
    """Python が数える本文のファイルと、build-bundles が実際に目録へ載せたファイルが同じ。"""
    catalog = mod.load_catalog(REPO)
    for entry in catalog["plugins"]:
        pdir = REPO / "plugins" / entry["slug"]
        listed = {f["path"] for f in entry["shared"]} | {
            f"skills/{s['id']}/{f['path']}" for s in entry["skills"] for f in s["files"]
        }
        local = {p.relative_to(pdir).as_posix() for p in mod.bundled_text_files(pdir)}
        assert local == listed, (
            f"{entry['slug']}: 目録が古いか、規則の写しがずれている。"
            "pnpm -C services/plugin-mcp bundles を流してから再実行し、それでも違えば build-bundles.ts と見比べる"
        )


# --- tmp の plugin で規則と exit code を確かめる --------------------------------------


def _make_plugin(repo: Path, name: str = "sample", *, contract: dict | None = None) -> Path:
    plugin = repo / "plugins" / name
    (plugin / ".claude-plugin").mkdir(parents=True)
    (plugin / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": name, "version": "1.2.3", "description": "見本のプラグイン"}), encoding="utf-8"
    )
    skill = plugin / "skills" / "run-sample"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: run-sample\ndescription: 見本の skill。\n---\n本文\n", encoding="utf-8")
    if contract is not None:
        (plugin / "references").mkdir()
        (plugin / "references" / "package-contract.json").write_text(json.dumps(contract), encoding="utf-8")
    return plugin


def _run(capsys, *argv: str) -> tuple[int, dict | None]:
    code = mod.main(list(argv))
    out = capsys.readouterr().out
    return code, (json.loads(out) if out.strip() else None)


def _status(report: dict, check_id: str) -> str:
    return next(c["status"] for c in report["plugins"][0]["checks"] if c["id"] == check_id)


def test_included_plugin_passes_without_contract(tmp_path: Path, capsys) -> None:
    _make_plugin(tmp_path)
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 0 and report["status"] == "pass"
    assert report["plugins"][0]["route"] == "included"
    assert _status(report, "MR-006") == "n/a"


def test_broken_contract_fails_mr001(tmp_path: Path, capsys) -> None:
    _make_plugin(tmp_path, contract={"mcp_distribution": {"route": "excluded"}})
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--plugin", "plugins/sample")
    assert code == 1 and _status(report, "MR-001") == "fail"


def test_excluded_plugin_skips_publish_checks(tmp_path: Path, capsys) -> None:
    plugin = _make_plugin(tmp_path, contract={"mcp_distribution": {"route": "excluded", "reason": "手元の git を書き換える"}})
    (plugin / ".claude-plugin" / "plugin.json").write_text('{"name": "other"}', encoding="utf-8")  # 載せないので問わない
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 0
    assert [_status(report, c) for c in ("MR-002", "MR-003", "MR-004", "MR-005", "MR-007", "MR-008")] == ["n/a"] * 6
    assert report["plugins"][0]["warnings"] == []  # 載せないので guide が無いことも言わない


def test_manifest_and_frontmatter_rules(tmp_path: Path, capsys) -> None:
    plugin = _make_plugin(tmp_path)
    (plugin / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "wrong", "version": "v1", "description": " "}), encoding="utf-8"
    )
    (plugin / "skills" / "run-sample" / "SKILL.md").write_text("---\nname: other\n---\n", encoding="utf-8")
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 1
    assert _status(report, "MR-002") == "fail" and _status(report, "MR-003") == "fail"
    detail = next(c["detail"] for c in report["plugins"][0]["checks"] if c["id"] == "MR-002")
    assert "name" in detail and "description" in detail and "version" in detail


def test_block_scalar_description_is_read(tmp_path: Path, capsys) -> None:
    plugin = _make_plugin(tmp_path)
    (plugin / "skills" / "run-sample" / "SKILL.md").write_text(
        "---\nname: run-sample\ndescription: >-\n  折り返した\n  説明\nallowed-tools: Read\n---\n", encoding="utf-8"
    )
    text = (plugin / "skills" / "run-sample" / "SKILL.md").read_text(encoding="utf-8")
    assert mod.read_frontmatter(text, "sample")["description"] == "折り返した 説明"
    code, _ = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 0


def test_reserved_skill_name_fails_mr004(tmp_path: Path, capsys) -> None:
    plugin = _make_plugin(tmp_path)
    reserved = plugin / "skills" / "_plugin"
    reserved.mkdir()
    (reserved / "SKILL.md").write_text("---\nname: _plugin\ndescription: x\n---\n", encoding="utf-8")
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 1 and _status(report, "MR-004") == "fail"


def test_non_utf8_only_fails_when_bundled(tmp_path: Path, capsys) -> None:
    plugin = _make_plugin(tmp_path)
    for rel in ("tests/data.md", "skills/run-sample/scripts/table.json", ".notes/a.md", "hooks/x.json"):
        (plugin / rel).parent.mkdir(parents=True, exist_ok=True)
        (plugin / rel).write_bytes(b"\xff\xfe")  # 本文にならない場所なら問わない
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 0, report
    (plugin / "skills" / "run-sample" / "references").mkdir()
    (plugin / "skills" / "run-sample" / "references" / "bad.md").write_bytes(b"ok \xff")
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 1 and _status(report, "MR-005") == "fail"
    assert "skills/run-sample/references/bad.md" in next(
        c["detail"] for c in report["plugins"][0]["checks"] if c["id"] == "MR-005"
    )


def _detail(report: dict, check_id: str) -> str:
    return next(c["detail"] for c in report["plugins"][0]["checks"] if c["id"] == check_id)


def _guide_contract(*examples: dict, summary: str | None = None) -> dict:
    guide: dict = {"examples": list(examples)}
    if summary is not None:
        guide["summary"] = summary
    return {"mcp_distribution": {"route": "included", "guide": guide}}


def test_guide_pointing_to_invocable_skill_passes_mr007(tmp_path: Path, capsys) -> None:
    _make_plugin(tmp_path, contract=_guide_contract({"prompt": "見本を動かしたい", "skill": "run-sample"}, {"prompt": "何ができる?"}))
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 0 and _status(report, "MR-007") == "pass"
    assert report["plugins"][0]["warnings"] == []  # guide を書いたので、derived の例が出るとは言わない


def test_guide_pointing_to_missing_skill_fails_mr007(tmp_path: Path, capsys) -> None:
    _make_plugin(tmp_path, contract=_guide_contract({"prompt": "a"}, {"prompt": "b", "skill": "run-missing"}))
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 1 and _status(report, "MR-007") == "fail"
    detail = _detail(report, "MR-007")
    assert "sample: mcp_distribution.guide.examples[1].skill の run-missing は、このプラグインの利用者が呼べる skill にありません" in detail
    assert "skills/run-missing/: SKILL.md がありません" in detail


@needs_service
def test_mr007_message_matches_ts_build_guide(tmp_path: Path, capsys) -> None:
    """MR-007 の文は、build-bundles の buildGuide が throw する文をそのまま含む (目録を作る前に同じ文で止める)。"""
    ts = (SERVICE / "scripts" / "mcp-guide.ts").read_text(encoding="utf-8")
    m = re.search(r"`(\$\{slug\}: mcp_distribution\.guide\.examples\[\$\{i\}\]\.skill [^`]+)`", ts)
    assert m, "mcp-guide.ts の buildGuide の文が見つからない"
    expected = m.group(1).replace("${slug}", "sample").replace("${i}", "0").replace("${e.skill}", "run-missing")
    _make_plugin(tmp_path, contract=_guide_contract({"prompt": "a", "skill": "run-missing"}))
    _, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert expected in _detail(report, "MR-007")


@pytest.mark.parametrize(
    "value, outcome",
    [("false", "false"), ("False", "false"), ("FALSE", "false"), ("false  # 裏で使う", "false"), ("true", "pass"),
     ('"false"', "error"), ("'false'", "error"), ("no", "error"), ("fAlse", "error"), ("# 注釈だけ", "error")],
    ids=["false", "False", "FALSE", "false と注釈", "true",
         "二重引用符の false", "一重引用符の false", "no", "fAlse", "注釈だけ"],
)
def test_user_invocable_must_be_a_yaml_bool(tmp_path: Path, capsys, value: str, outcome: str) -> None:
    """build-bundles が使う yaml (YAML 1.2 の core schema) と同じく、囲まない false / False / FALSE だけが false。

    bool でない値 (引用符の "false"・no・空) は、build と同じく止める (false のつもりの値を、黙って呼べる skill にしない)。
    """
    plugin = _make_plugin(tmp_path, contract=_guide_contract({"prompt": "a", "skill": "run-sample"}))
    (plugin / "skills" / "run-sample" / "SKILL.md").write_text(
        f"---\nname: run-sample\ndescription: 見本の skill。\nuser-invocable: {value}\n---\n本文\n", encoding="utf-8"
    )
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == (0 if outcome == "pass" else 1)
    assert _status(report, "MR-007") == ("pass" if outcome == "pass" else "fail")
    assert _status(report, "MR-003") == ("fail" if outcome == "error" else "pass")
    if outcome == "false":
        assert "skills/run-sample/: 頭書きが user-invocable: false" in _detail(report, "MR-007")
    if outcome == "error":
        assert "sample: skills/run-sample/SKILL.md: 頭書きの user-invocable は true か false にしてください" in _detail(report, "MR-003")
        assert "skills/run-sample/: 頭書きを読めません (MR-003)" in _detail(report, "MR-007")


def test_no_guide_passes_mr007_and_warns(tmp_path: Path, capsys) -> None:
    _make_plugin(tmp_path, contract={"mcp_distribution": {"route": "included"}})
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 0 and _status(report, "MR-007") == "pass"
    assert report["plugins"][0]["warnings"] == [NO_GUIDE_WARNING]


# --- MR-008: 手元で動かす部品 (hook・command・agent) の形 ------------------------------

GOOD_HOOKS = {
    "description": "見本の hook",
    "hooks": {
        "PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": "python3 ${CLAUDE_PLUGIN_ROOT}/scripts/a.py", "timeout": 5, "statusMessage": "確かめる"},
        ]}],
        "Stop": [{"hooks": [{"type": "command", "command": "echo done"}]}],
    },
}
COMMAND_MD = "---\nname: sample-do\ndescription: 見本の command。\n---\n$ARGUMENTS を処理する\n"
AGENT_MD = "---\nname: sample-helper\ndescription: 見本の agent。\n---\n本文\n"


def _write(path: Path, text: str | bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text, encoding="utf-8")


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)


@pytest.mark.skipif(shutil.which("git") is None, reason="git が無い")
def test_walk_skips_git_ignored_like_a_ci_checkout(tmp_path: Path, monkeypatch) -> None:
    """git が無視する未追跡のものは歩かない (CI の checkout に無いので)。追跡しているものは、無視の規則に合っても歩く。"""
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    plugin = _make_plugin(tmp_path)
    _git(tmp_path, "init", "-q")
    _write(plugin / ".gitignore", "vendor/coverage/\n*.log\n")
    _write(plugin / "vendor" / "coverage" / "index.html", "手元だけの試験の結果")
    _write(plugin / "skills" / "run-sample" / "debug.log", "手元だけの記録")
    _write(plugin / "skills" / "run-sample" / "kept.log", "追跡している記録")
    _git(tmp_path, "add", "-f", "plugins/sample/skills/run-sample/kept.log")
    walked, problems = mod.walk_plugin(plugin, "sample")
    rels = {rel for rel, _, _ in walked}
    assert problems == []
    assert {"skills/run-sample/SKILL.md", "skills/run-sample/kept.log", ".gitignore"} <= rels
    assert not {"vendor/coverage/index.html", "skills/run-sample/debug.log"} & rels


def test_walk_keeps_everything_outside_a_git_repo(tmp_path: Path, monkeypatch) -> None:
    """repo の外 (git が答えない) では何も外さない。PLUGINS_DIR を手元の別の木にしたときの build と同じ。"""
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    plugin = _make_plugin(tmp_path)
    _write(plugin / ".gitignore", "*.log\n")
    _write(plugin / "skills" / "run-sample" / "debug.log", "記録")
    assert mod.git_ignored(plugin) == frozenset()
    walked, _ = mod.walk_plugin(plugin, "sample")
    assert "skills/run-sample/debug.log" in {rel for rel, _, _ in walked}


def _parts_plugin(repo: Path, *, contract: dict | None = None, hooks: object = GOOD_HOOKS,
                  files: dict[str, str] | None = None) -> Path:
    """hooks/hooks.json・commands/sample-do.md・agents/sample-helper.md を持つ plugin。files で足す・差し替える。"""
    plugin = _make_plugin(repo, contract=contract)
    if hooks is not None:
        _write(plugin / "hooks" / "hooks.json", hooks if isinstance(hooks, (str, bytes)) else json.dumps(hooks))
    parts = {"commands/sample-do.md": COMMAND_MD, "agents/sample-helper.md": AGENT_MD, **(files or {})}
    for rel, text in parts.items():
        if text is not None:
            _write(plugin / rel, text)
    return plugin


OFF = {"mode": "off", "reason": "hook が手元の git を書き換えるので、MCP の利用者には配らない"}
OFF_CONTRACT = {"mcp_distribution": {"route": "included", "local_runtime": OFF}}
ONE_HOOK = [{"type": "command", "command": "echo"}]
HJ = "sample: hooks/hooks.json の"
COLLISION = "sample: commands/ の run-sample が skill と同じ名前です (MCP の prompt 名がぶつかります)"
RUN_SAMPLE_COMMAND = "---\nname: run-sample\ndescription: d\n---\n"


def test_local_parts_in_shape_pass_mr008(tmp_path: Path, capsys) -> None:
    _parts_plugin(tmp_path)
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 0 and _status(report, "MR-008") == "pass", report
    assert _detail(report, "MR-008") == (
        "commands 1 件・agents 1 件の頭書きがそろっている。"
        "hooks/hooks.json は event 2 件・hook 2 件 (runtime pack で配る。Codex に写せない hook は 0 件)"
    )
    assert report["plugins"][0]["warnings"] == [NO_GUIDE_WARNING]


def test_plugin_without_local_parts_passes_mr008(tmp_path: Path, capsys) -> None:
    _make_plugin(tmp_path)
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 0 and _status(report, "MR-008") == "pass"
    assert _detail(report, "MR-008") == "commands 0 件・agents 0 件の頭書きがそろっている。hooks/hooks.json は無い"


def test_hook_codex_cannot_run_passes_with_warning(tmp_path: Path, capsys) -> None:
    """Codex に無い event の hook は止めない。pack の manifest に載せ、利用者に見せることを warnings に書く。"""
    _parts_plugin(tmp_path, hooks={"hooks": {"Notification": [{"hooks": ONE_HOOK}]}})
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 0 and _status(report, "MR-008") == "pass", report
    assert "hooks/hooks.json は event 1 件・hook 1 件 (runtime pack で配る。Codex に写せない hook は 1 件)" in _detail(report, "MR-008")
    assert (
        "Codex に写せない hook が 1 件 (event・field・tool が Codex に無い。"
        "runtime pack の manifest.json の hooks.codexUnreachable に載り、prepare_runtime が利用者に見せる)"
    ) in report["plugins"][0]["warnings"]


@pytest.mark.parametrize(
    "hooks, needle",
    [
        ("{", f"{HJ}中身を JSON として読めません"),
        ({"hooks": {"Stop": [{"hooks": ONE_HOOK}]}, "version": 1}, f"{HJ}最上位に知らないキーがあります: version"),
        ({"hooks": {"Stopp": [{"hooks": ONE_HOOK}]}}, f"{HJ}event Stopp は Claude Code の hook の event ではありません"),
        ({"hooks": {"Stop": [{"hooks": [{"type": "http", "command": "x"}]}]}}, f'{HJ}Stop[0].hooks[0].type は "command" にしてください'),
        ({"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "x", "timeout": 0}]}]}},
         f"{HJ}Stop[0].hooks[0].timeout は正の秒数"),
    ],
    ids=["JSON でない", "最上位に知らないキー", "event の綴りが違う", "type が http", "timeout が 0"],
)
def test_broken_hooks_json_fails_mr008(tmp_path: Path, capsys, hooks: object, needle: str) -> None:
    """崩れ方の一覧は共有の表 (hooks) が受け持つ。ここは build_model が MR-008 に渡すことだけを見る。"""
    _parts_plugin(tmp_path, hooks=hooks)
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 1 and _status(report, "MR-008") == "fail"
    assert needle in _detail(report, "MR-008")


CODEX_ONLY_HOOKS = {"hooks": {"PostToolUse": [{"matcher": "Bash|apply_patch", "hooks": [
    {"type": "command", "command": "python3 ${PLUGIN_ROOT}/scripts/codex.py"}]}]}}


def _codex_manifest(**extra: object) -> str:
    return json.dumps({"name": "sample", "version": "1.2.3", **extra})


def _sample_model(plugin: Path) -> dict:
    return mod.build_model(plugin, "sample", mod.read_mcp_route(None, "sample"), CODEX_MAP)


def test_codex_manifest_hooks_file_feeds_codex_settings(tmp_path: Path) -> None:
    """Codex の manifest が別のファイルを指すなら、Codex への写しはそのファイルから作り、Claude Code への写しは変えない。"""
    plugin = _parts_plugin(tmp_path, files={
        ".codex-plugin/plugin.json": _codex_manifest(hooks="./hooks/codex-hooks.json"),
        "hooks/codex-hooks.json": json.dumps(CODEX_ONLY_HOOKS),
    })
    model = _sample_model(plugin)
    assert model["parts"] == []
    manifest = model["runtime"]["manifest"]
    assert manifest["hooks"]["claude"] == GOOD_HOOKS["hooks"]
    assert manifest["hooks"]["codex"] == CODEX_ONLY_HOOKS["hooks"]
    assert manifest["hooks"]["codexUnreachable"] == []
    # 環境変数と依存は、両方のファイルの command から決める。
    assert manifest["hookEnv"] == ["CLAUDE_PLUGIN_ROOT", "PLUGIN_ROOT"]


@pytest.mark.parametrize("extra", [{}, {"hooks": "./hooks/hooks.json"}], ids=["hooks を書いていない", "既定のファイルを指す"])
def test_codex_manifest_default_keeps_claude_hooks(tmp_path: Path, extra: dict) -> None:
    plugin = _parts_plugin(tmp_path, files={".codex-plugin/plugin.json": _codex_manifest(**extra)})
    model = _sample_model(plugin)
    assert model["parts"] == []
    assert model["runtime"]["manifest"]["hooks"]["codex"] == mod.codex_hook_settings(model["hooks"], CODEX_MAP)["settings"]


@pytest.mark.parametrize(
    "files, needle",
    [
        ({".codex-plugin/plugin.json": _codex_manifest(hooks="./hooks/codex-hooks.json")},
         "sample: .codex-plugin/plugin.json の hooks が指す hooks/codex-hooks.json がありません"),
        ({".codex-plugin/plugin.json": _codex_manifest(hooks=["./hooks/hooks.json"])},
         'sample: .codex-plugin/plugin.json の hooks は "./" で始まる 1 つのファイルの path にしてください'),
        ({".codex-plugin/plugin.json": _codex_manifest(hooks="./hooks/codex-hooks.json"), "hooks/codex-hooks.json": "{"},
         "sample: hooks/codex-hooks.json の中身を JSON として読めません"),
    ],
    ids=["指すファイルが無い", "path の配列", "指すファイルが JSON でない"],
)
def test_broken_codex_hooks_file_fails_mr008(tmp_path: Path, capsys, files: dict, needle: str) -> None:
    _parts_plugin(tmp_path, files=files)
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 1 and _status(report, "MR-008") == "fail"
    assert needle in _detail(report, "MR-008")


@pytest.mark.parametrize(
    "files, needle",
    [
        ({"commands/Sample_Do.md": "---\nname: Sample_Do\ndescription: d\n---\n"},
         "sample: commands/Sample_Do.md: command の名前 (ファイル名) Sample_Do は英小文字・数字・- にしてください"),
        ({"agents/-helper.md": "---\nname: -helper\ndescription: d\n---\n"},
         "sample: agents/-helper.md: agent の名前 (ファイル名) -helper は英小文字・数字・- にしてください"),
        ({f"commands/{'c' * 65}.md": "---\ndescription: d\n---\n"}, f"command の名前 (ファイル名) {'c' * 65} は 64 字までにしてください"),
        ({"commands/sample-do.md": "---\nname: other\ndescription: d\n---\n"},
         "sample: commands/sample-do.md の frontmatter の name (other) を、ファイル名と同じにしてください"),
        ({"agents/sample-helper.md": "---\nname: true\ndescription: d\n---\n"},
         "sample: agents/sample-helper.md の frontmatter の name (true) を、ファイル名と同じにしてください"),
        ({"commands/run-sample.md": RUN_SAMPLE_COMMAND}, COLLISION),
        ({"skills/run-sample/agents/sample-helper.md": AGENT_MD},
         "sample: agent sample-helper が agents/sample-helper.md と skills/run-sample/agents/sample-helper.md の 2 か所にあります"),
        ({"commands/README.txt": "メモ"}, "sample: commands/ には .md のファイルだけを置きます (README.txt)"),
    ],
    ids=["command の名前に大文字と _", "agent の名前が - で始まる", "command の名前が 65 字", "command の name が違う",
         "agent の name が bool", "command と skill の名前が重なる", "agent が 2 か所", "commands/ に .md でないファイル"],
)
def test_component_rules_mr008(tmp_path: Path, capsys, files: dict, needle: str) -> None:
    _parts_plugin(tmp_path, files=files)
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 1 and _status(report, "MR-008") == "fail"
    assert needle in _detail(report, "MR-008")


def test_command_must_not_share_name_even_with_non_invocable_skill(tmp_path: Path, capsys) -> None:
    """build-bundles は user-invocable: false の skill も prompt 名の重なりに数えるので、同じ名前の command で止まる。"""
    plugin = _parts_plugin(tmp_path, files={"commands/run-sample.md": RUN_SAMPLE_COMMAND})
    (plugin / "skills" / "run-sample" / "SKILL.md").write_text(
        "---\nname: run-sample\ndescription: 見本の skill。\nuser-invocable: false\n---\n本文\n", encoding="utf-8"
    )
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 1 and _status(report, "MR-008") == "fail"
    assert COLLISION in _detail(report, "MR-008")


def test_only_md_files_are_components(tmp_path: Path, capsys) -> None:
    """commands/ と agents/ の直下に .md でないもの (ファイルも dir も) を置くと、build-bundles の readMdDir が止まる。"""
    _parts_plugin(tmp_path, files={"commands/README.txt": "メモ", "agents/notes/x.md": "頭書きなし"})
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 1 and _status(report, "MR-008") == "fail"
    detail = _detail(report, "MR-008")
    assert "sample: commands/ には .md のファイルだけを置きます (README.txt)" in detail
    assert "sample: agents/ には .md のファイルだけを置きます (notes)" in detail


def test_skill_agents_openai_yaml_is_skipped(tmp_path: Path, capsys) -> None:
    """skills/<id>/agents/openai.yaml (Codex の skill metadata) の 1 ファイルだけは、readMdDir と同じく読み飛ばす。
    プラグイン直下の agents/openai.yaml と、skills/<id>/agents/ のほかの .md でないものは今までどおり止める。"""
    yaml = "policy:\n  allow_implicit_invocation: false\n"
    _parts_plugin(tmp_path / "ok", files={"skills/run-sample/agents/openai.yaml": yaml})
    code, report = _run(capsys, "--repo-root", str(tmp_path / "ok"), "--all")
    assert code == 0 and _status(report, "MR-008") == "pass", report
    assert "agents 1 件" in _detail(report, "MR-008")

    _parts_plugin(tmp_path / "ng", files={
        "skills/run-sample/agents/openai.yaml": yaml,
        "skills/run-sample/agents/other.yaml": yaml,
        "agents/openai.yaml": yaml,
    })
    code, report = _run(capsys, "--repo-root", str(tmp_path / "ng"), "--all")
    assert code == 1 and _status(report, "MR-008") == "fail"
    detail = _detail(report, "MR-008")
    assert "sample: agents/ には .md のファイルだけを置きます (openai.yaml)" in detail
    assert "sample: skills/run-sample/agents/ には .md のファイルだけを置きます (other.yaml)" in detail
    assert "skills/run-sample/agents/ には .md のファイルだけを置きます (openai.yaml)" not in detail


@pytest.mark.parametrize(
    "text",
    ["見本の command\n", "---\nname: sample-do\n---\n本文\n", '---\nname: sample-do\ndescription: ""\n---\n本文\n',
     "---\nname: sample-do\ndescription: 閉じていない\n"],
    ids=["頭書きが無い", "description が無い", "description が空", "頭書きが閉じていない"],
)
def test_command_without_description_passes_with_warning(tmp_path: Path, capsys, text: str) -> None:
    """build は description が無くても止まらない (MCP の一覧で説明が空になるだけ)。warnings で知らせる。"""
    _parts_plugin(tmp_path, files={"commands/sample-do.md": text})
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 0 and _status(report, "MR-008") == "pass", report
    assert "commands/sample-do.md の頭書きに description が無いので、MCP の一覧に説明が出ません" in report["plugins"][0]["warnings"]


def test_non_utf8_command_fails_mr005(tmp_path: Path, capsys) -> None:
    _parts_plugin(tmp_path, files={"commands/sample-do.md": b"---\nname: sample-do\ndescription: \xff\n---\n"})
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 1 and _status(report, "MR-005") == "fail" and _status(report, "MR-008") == "pass"
    assert _detail(report, "MR-005") == "UTF-8 で読めない: commands/sample-do.md"


@pytest.mark.parametrize("count, fits", [(7400, True), (7401, False)], ids=["予算ちょうど", "1 token 多い"])
def test_command_body_must_fit_prompt_budget(tmp_path: Path, capsys, count: int, fits: bool) -> None:
    """本文 + 予備 (RESERVE_TOKENS) + 引数 (COMMAND_ARGUMENTS_BUDGET) が 1 回の応答 (RESPONSE_MAX_TOKENS) に収まる。"""
    assert mod.RESPONSE_MAX_TOKENS - mod.RESERVE_TOKENS - mod.COMMAND_ARGUMENTS_BUDGET == 7400
    _parts_plugin(tmp_path, files={"commands/sample-do.md": "---\nname: sample-do\ndescription: d\n---\n" + "あ" * count})
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == (0 if fits else 1) and _status(report, "MR-008") == ("pass" if fits else "fail")
    if not fits:
        assert _detail(report, "MR-008") == "sample: commands/sample-do.md が MCP の prompt の予算 (1 回の応答) に収まりません"


def test_local_runtime_off_passes_and_says_hooks_are_not_delivered(tmp_path: Path, capsys) -> None:
    _parts_plugin(tmp_path, contract=OFF_CONTRACT)
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 0 and _status(report, "MR-008") == "pass", report
    assert _detail(report, "MR-008").endswith(
        "hooks/hooks.json は event 2 件・hook 2 件 (local_runtime が off なので hook は配らない)")
    assert (
        "local_runtime が off なので、hooks/hooks.json の hook と手元の script は MCP の利用者に配りません"
        f" (理由: {OFF['reason']})"
    ) in report["plugins"][0]["warnings"]


def test_local_runtime_off_still_checks_hooks_and_commands(tmp_path: Path, capsys) -> None:
    """off でも build-bundles は hooks.json を読む (目録の hooks に載る) ので、形の崩れで止まる。command も prompt として出る。"""
    _parts_plugin(tmp_path, contract=OFF_CONTRACT, hooks="{", files={"commands/run-sample.md": RUN_SAMPLE_COMMAND})
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 1 and _status(report, "MR-008") == "fail"
    detail = _detail(report, "MR-008")
    assert f"{HJ}中身を JSON として読めません" in detail and COLLISION in detail


LOCK_NEEDLE = "sample: scripts/package.json に dependencies があるのに、隣に package-lock.json がありません。"
PACKAGE_JSON = json.dumps({"dependencies": {"left-pad": "1.3.0"}, "scripts": {"postinstall": "node x.js"}})


@pytest.mark.parametrize(
    "contract, files, fails",
    [(None, {"scripts/package.json": PACKAGE_JSON}, True),
     (None, {"scripts/package.json": PACKAGE_JSON, "scripts/package-lock.json": "{}"}, False),
     (OFF_CONTRACT, {"scripts/package.json": PACKAGE_JSON}, False)],
    ids=["pack で lockfile が無い", "pack で lockfile がある", "off は依存を入れない"],
)
def test_dependencies_need_lockfile_when_packed(tmp_path: Path, capsys, contract: dict | None, files: dict, fails: bool) -> None:
    _parts_plugin(tmp_path, contract=contract, files=files)
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert _status(report, "MR-008") == ("fail" if fails else "pass"), report
    assert (LOCK_NEEDLE in _detail(report, "MR-008")) is fails


# --- MR-004: build が止まる名前と置き場所 ---------------------------------------------------


def _link_outside(plugin: Path) -> None:
    outside = plugin.parents[1] / "outside.md"
    outside.write_text("外", encoding="utf-8")
    (plugin / "references").mkdir(exist_ok=True)
    os.symlink(outside, plugin / "references" / "link.md")


LONG_SKILL = "s" * 65


@pytest.mark.parametrize(
    "arrange, needle",
    [
        (lambda p: _write(p / "_plugin-mcp" / "x.md", "x"), "sample: _plugin-mcp は runtime pack の予約の名前です"),
        (_link_outside, "sample: references/link.md の symlink が、プラグインの外を指しています"),
        (lambda p: _write(p / "skills" / LONG_SKILL / "SKILL.md", f"---\nname: {LONG_SKILL}\ndescription: d\n---\n"),
         f"sample: skill の id (フォルダ名) {LONG_SKILL} は 64 字までにしてください"),
        (lambda p: _write(p / "skills" / "_agents" / "SKILL.md", "---\nname: _agents\ndescription: d\n---\n"),
         "sample: skill の id (フォルダ名) _agents は予約済みです (_plugin・_agents・_commands は束の名前に使います)"),
        (lambda p: _write(p / "skills" / "x.md", "x"), "sample: skills/ の直下にはファイルを置けません (skills/x.md)"),
        (lambda p: _write(p / "misc" / "a.md", "x"), "sample: プラグイン直下の dir misc/ は、MCP の経路の表"),
        (lambda p: _write(p / "skills" / "run-other" / "references" / "a.md", "x"), "sample: skills/run-other/ に SKILL.md がありません"),
    ],
    ids=["_plugin-mcp", "外を指す symlink", "skill の id が 65 字", "skill の id が _agents", "skills/ の直下のファイル",
         "表に無い直下の dir", "SKILL.md の無い skill"],
)
def test_build_stopping_layout_fails_mr004(tmp_path: Path, capsys, arrange, needle: str) -> None:
    arrange(_make_plugin(tmp_path))
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 1 and _status(report, "MR-004") == "fail"
    assert needle in _detail(report, "MR-004")


def test_build_rules_for_fixtures_templates_and_generated_dirs(tmp_path: Path) -> None:
    """fixtures/ と .example の雛形は本文として配る。tests/・dot の dir・生成物の dir は数えない (build-bundles と同じ)。"""
    plugin = _make_plugin(tmp_path)
    for rel in ("fixtures/x.json", "skills/run-sample/fixtures/y.json", "skills/run-sample/.env.example",
                "skills/run-sample/node_modules/a/index.md", "skills/run-sample/__pycache__/a.md", "tests/a.md",
                ".notes/a.md", "skills/run-sample/.hidden.md"):
        _write(plugin / rel, "x")
    got = {p.relative_to(plugin).as_posix() for p in mod.bundled_text_files(plugin)}
    assert got == {"fixtures/x.json", "skills/run-sample/SKILL.md", "skills/run-sample/fixtures/y.json",
                   "skills/run-sample/.env.example"}


def test_local_runtime_off_without_hooks_json_has_no_warning(tmp_path: Path, capsys) -> None:
    _parts_plugin(tmp_path, contract={"mcp_distribution": {"route": "included", "local_runtime": OFF}}, hooks=None)
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 0 and _status(report, "MR-008") == "pass"
    assert not any("local_runtime が off" in w for w in report["plugins"][0]["warnings"])


def test_excluded_plugin_skips_local_parts(tmp_path: Path, capsys) -> None:
    _parts_plugin(tmp_path, contract={"mcp_distribution": {"route": "excluded", "reason": "外す"}}, hooks="{",
                  files={"commands/run-sample.md": "頭書きなし"})
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 0 and _status(report, "MR-008") == "n/a"


# build-bundles が contract に guide の無い plugin へ作る guide の形 (中身は Python では作り直さない)。
DERIVED_GUIDE = {"source": "derived", "summary": "見本のプラグイン", "examples": [{"prompt": "sample でできることを一覧にして"}]}
NO_GUIDE_WARNING = (
    "guide が無いので、画面には skill の説明から作った例が出ます"
    " (references/package-contract.json の mcp_distribution.guide に、何ができるかと頼み方の例を書けます)"
)


GUIDE_EXAMPLES = [{"prompt": "見本を動かしたい", "skill": "run-sample"}, {"prompt": "sample で何ができる?"}]
DESCRIPTION = "  見本のプラグイン。二文目は要約に入れない。"


def _guided_plugin(repo: Path, summary: str | None = None) -> Path:
    """contract に guide を書き、plugin.json の description を 2 文にした plugin。"""
    plugin = _make_plugin(repo, contract=_guide_contract(*GUIDE_EXAMPLES, summary=summary))
    (plugin / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "sample", "version": "1.2.3", "description": DESCRIPTION}), encoding="utf-8"
    )
    return plugin


# --- MR-006: 目録・routes.json・runtime pack との照合 --------------------------------------

FAKE_RUNTIME = "# runtime.py の見本\n".encode("utf-8")
META_MANIFEST = "_plugin-mcp/manifest.json"
META_RUNTIME = "_plugin-mcp/runtime.py"
ZERO_SHA = "0" * 64
REVIEWER_MD = "---\nname: sample-reviewer\ndescription: skill の中の見本の agent。\n---\n本文\n"


def _write_catalog(repo: Path, plugins: list[dict], routes: list[dict] | None = None,
                   skipped: list[dict] | None = None) -> Path:
    """build/bundles/catalog.js・routes.json・route-rules.json を書く。pack の中の写しと比べる元の runtime/runtime.py も置く。

    route-rules.json は Python の写しと同じ中身にする (build と写しがそろっている状態)。
    """
    service = repo / "services" / "plugin-mcp"
    _write(service / "runtime" / "runtime.py", FAKE_RUNTIME)
    bundles = service / "build" / "bundles"
    doc = {"plugins": plugins, "skippedPlugins": skipped or []}
    _write(bundles / "catalog.js", "export default " + json.dumps(doc, ensure_ascii=False) + ";\n")
    _write(bundles / "routes.json", json.dumps({"schema": 1, "plugins": routes or []}, ensure_ascii=False))
    _write(bundles / "route-rules.json", json.dumps(mod.route_rules(), ensure_ascii=False))
    return service


def _tar_gz(members: dict[str, tuple[int, bytes]]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for name, (mode, body) in sorted(members.items()):
            info = tarfile.TarInfo(name)
            info.size, info.mode, info.mtime = len(body), mode, 0
            tf.addfile(info, io.BytesIO(body))
    return buf.getvalue()


def _bundle_outputs(plugin: Path, ported: frozenset[str] = frozenset()) -> dict:
    """build_model から、build-bundles と同じ形の目録の 1 件・routes.json の 1 件・runtime pack の中身を作る。

    MR-006 が照合する値は build_model から写す (Python の写しと TS のずれは、表と字面の試験が見る)。
    崩す試験は、ここで作ったものを 1 か所だけ変える。
    """
    slug = plugin.name
    contract = plugin / "references" / "package-contract.json"
    route = mod.read_mcp_route(contract.read_text(encoding="utf-8") if contract.is_file() else None, slug)
    model = mod.build_model(plugin, slug, route, CODEX_MAP, ported)
    description = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["description"]

    def file_row(path: str, chars: int, sha: str) -> dict:
        return {"path": path, "chars": chars, "sha256": sha}

    skills = [{"id": sid, **head,
               "files": [file_row(rel[len(f"skills/{sid}/"):], *v) for rel, v in model["files"].items()
                         if rel.startswith(f"skills/{sid}/")]}
              for sid, head in model["skills"].items()]
    shared = [file_row(rel, *v) for rel, v in model["files"].items() if not rel.startswith("skills/")]
    if "guide" in route:
        g = route["guide"]
        guide = {"source": "contract", "summary": g.get("summary", mod.first_sentence(description)), "examples": g["examples"]}
    else:
        guide = DERIVED_GUIDE
    agents = []
    for name, a in model["agents"].items():
        item = {"name": name, "description": f"{name} の説明", "tools": "", "model": "",
                "file": file_row(f"{name}.md", a["chars"], a["sha256"]), "path": a["path"], "needsRuntime": False}
        if a["skill"]:
            item["skill"] = a["skill"]
        agents.append(item)
    rows = [{"path": rel, **row} for rel, row in model["rows"].items()]
    entry = {
        "slug": slug, "name": slug, "description": description, "version": model["version"],
        "skills": skills, "shared": shared,
        "scripts": [{"id": rel, "source": rel, "title": rel, "sourceSha256": model["sha_by_path"][rel]} for rel in sorted(ported)],
        "excluded": [{"path": r["path"], "kind": r["kind"], "reason": "見本", "via": r["via"]}
                     for r in rows if r["via"] not in ("body", "run_script")],
        "routes": {"files": len(rows), "byVia": dict(model["by_via"]), "unresolvedRefs": 0},
        "guide": guide,
        "agents": agents,
        "commands": [{"name": n, "description": "", "argumentHint": "", "allowedTools": "", "usesArguments": True,
                      "file": file_row(f"{n}.md", c["chars"], c["sha256"]), "needsRuntime": False}
                     for n, c in model["commands"].items()],
        "hooks": model["hooks"],
        "codexUnreachable": model["codex_unreachable"],
        "localRuntime": model["local_runtime"],
        "runtime": None,
    }
    members = None
    rt = model["runtime"]
    if rt:
        members = {rel: (mode, (plugin / rel).read_bytes()) for rel, (mode, _sha) in rt["entries"].items()}
        members[META_RUNTIME] = (0o755, FAKE_RUNTIME)
        shown = [{"name": a["name"], "path": a["path"], **({"skill": a["skill"]} if "skill" in a else {}),
                  "description": a["description"], "tools": a["tools"], "model": a["model"]} for a in agents]
        members[META_MANIFEST] = (0o644, json.dumps(rt["manifest"] | {"agents": shown}, ensure_ascii=False).encode("utf-8"))
        entry["runtime"] = {"files": len(rt["entries"]) + 2, "needs": rt["needs"], "setup": rt["setup"]}
    return {"entry": entry, "route": {"slug": slug, "files": rows, "unresolvedRefs": []}, "members": members}


def _publish(repo: Path, plugin: Path, *, pre=None, post=None, ported: frozenset[str] = frozenset()) -> dict:
    """build と同じ形の目録・routes.json・pack を書く。pre は pack を作る前に、post は pack を作った後に 1 か所を崩す。"""
    out = _bundle_outputs(plugin, ported)
    if pre:
        pre(out)
    entry, out["asset"], asset_path = out["entry"], None, None
    service = repo / "services" / "plugin-mcp"
    if out["members"] is not None and isinstance(entry.get("runtime"), dict):
        data = _tar_gz(out["members"])
        sha = hashlib.sha256(data).hexdigest()
        entry["runtime"].update(path=f"/_runtime/{entry['slug']}/{sha}.tar.gz", sha256=sha, bytes=len(data))
        out["asset"], asset_path = data, service / "build" / "public" / "_runtime" / entry["slug"] / f"{sha}.pack"
    if post:
        post(out)
    if out["asset"] is not None:
        _write(asset_path, out["asset"])
    _write_catalog(repo, [entry] if entry else [], [out["route"]] if out["route"] else [])
    return out


def _at(out: dict, path: tuple):
    target = out
    for key in path:
        target = target[key]
    return target


def _set(*path, value):
    """out の中の path (dict のキーか list の添字) を value にする。"""
    return lambda out: _at(out, path[:-1]).__setitem__(path[-1], value)


def _drop(*path):
    return lambda out: _at(out, path[:-1]).__delitem__(path[-1])


def _row(rel: str, **changes):
    """routes.json の rel の行を変える。changes が空なら行を消す。"""
    def pre(out: dict) -> None:
        files = out["route"]["files"]
        i = next(i for i, r in enumerate(files) if r["path"] == rel)
        if changes:
            files[i] = files[i] | changes
        else:
            del files[i]
    return pre


def _member(name: str, value: tuple[int, bytes] | None):
    def pre(out: dict) -> None:
        if value is None:
            del out["members"][name]
        else:
            out["members"][name] = value
    return pre


def _manifest(edit):
    """pack の _plugin-mcp/manifest.json を読み直して edit で変える。"""
    def pre(out: dict) -> None:
        mode, body = out["members"][META_MANIFEST]
        doc = json.loads(body)
        edit(doc)
        out["members"][META_MANIFEST] = (mode, json.dumps(doc, ensure_ascii=False).encode("utf-8"))
    return pre


def _asset(data):
    """pack の file を data(元の bytes) に差し替える。None を返せば file を置かない。"""
    return lambda out: out.__setitem__("asset", data(out["asset"]))


def _full_plugin(repo: Path) -> Path:
    """hook・command・agent (直下と skill の中)・共有の参照・TS に移した script を持つ plugin。"""
    return _parts_plugin(repo, files={"scripts/a.py": "print('a')\n", "references/guide.md": "参照\n",
                                      "skills/run-sample/agents/sample-reviewer.md": REVIEWER_MD})


PORTED = frozenset({"scripts/a.py"})
PORTED_WARNING = "TS 版を run_script で出す script が 1 件"


def _check_publish(tmp_path: Path, capsys, plugin: Path, **kw) -> tuple[int, dict]:
    _publish(tmp_path, plugin, **kw)
    return _run(capsys, "--repo-root", str(tmp_path), "--all", "--check-catalog")


def test_catalog_in_sync_passes_mr006(tmp_path: Path, capsys) -> None:
    code, report = _check_publish(tmp_path, capsys, _make_plugin(tmp_path))
    assert code == 0 and _status(report, "MR-006") == "pass", report
    assert _detail(report, "MR-006") == "目録と一致 (1 skills・ファイル 2 件・runtime pack なし)"
    assert report["plugins"][0]["warnings"] == [NO_GUIDE_WARNING]


def test_catalog_with_every_part_in_sync_passes_mr006(tmp_path: Path, capsys) -> None:
    """hook・command・agent (skill の中も)・共有の参照・TS 版の script・runtime pack まで、build と同じなら通る。"""
    code, report = _check_publish(tmp_path, capsys, _full_plugin(tmp_path), ported=PORTED)
    assert code == 0 and _status(report, "MR-006") == "pass", report
    assert _detail(report, "MR-006") == "目録と一致 (1 skills・ファイル 8 件・runtime pack あり)"
    assert report["plugins"][0]["warnings"] == [PORTED_WARNING, NO_GUIDE_WARNING]


@pytest.mark.parametrize(
    "local_runtime, how",
    [({"mode": "pack"}, "local_runtime が pack なので、runtime pack に入れて prepare_runtime から手元に渡す"),
     (OFF, "local_runtime が off なので MCP からは配らない。プラグインの経路で入れて手元で動かす")],
    ids=["pack と書く", "off と理由"],
)
def test_catalog_local_runtime_from_contract_passes_mr006(tmp_path: Path, capsys, local_runtime: dict, how: str) -> None:
    plugin = _parts_plugin(tmp_path, contract={"mcp_distribution": {"route": "included", "local_runtime": local_runtime}},
                           files={"scripts/b.py": "print('b')\n"})
    code, report = _check_publish(tmp_path, capsys, plugin)
    assert code == 0 and _status(report, "MR-006") == "pass", report
    pack = "あり" if local_runtime["mode"] == "pack" else "なし"
    # contract も本文のファイルに数える (plugin.json・SKILL.md・contract・hook・command・agent・script)
    assert _detail(report, "MR-006") == f"目録と一致 (1 skills・ファイル 7 件・runtime pack {pack})"
    assert report["plugins"][0]["warnings"][0] == f"MCP の上では動かない script が 1 件 ({how}。一覧は build/bundles/g4-excluded.md)"


TAMPERS = [
    # 目録の 1 件
    pytest.param(_set("entry", "version", value="1.2.2"), None, "目録の version 1.2.2 が manifest の 1.2.3 と違う", id="版"),
    pytest.param(_set("entry", "skills", value={}), None,
                 "目録の skills か shared が object の配列になっていない (古い build の目録)", id="skills が配列でない"),
    pytest.param(_set("entry", "skills", 0, "userInvocable", value=False), None,
                 "目録の skill (id・name・description・user-invocable) が手元と違う (中身が違う: run-sample)", id="user-invocable"),
    pytest.param(_set("entry", "skills", 0, "name", value="other"), None,
                 "目録の skill (id・name・description・user-invocable) が手元と違う (中身が違う: run-sample)", id="skill の name"),
    pytest.param(_set("entry", "skills", 0, "description", value=""), None,
                 "目録の skill (id・name・description・user-invocable) が手元と違う (中身が違う: run-sample)", id="skill の description"),
    pytest.param(lambda o: o["entry"]["skills"].append({"id": "run-old", "name": "run-old", "description": "",
                                                         "userInvocable": True, "files": []}), None,
                 "目録の skill (id・name・description・user-invocable) が手元と違う (余分: run-old)", id="消えた skill"),
    pytest.param(_set("entry", "skills", 0, "files", 0, "sha256", value=ZERO_SHA), None,
                 "目録の 本文のファイル (字数と sha256) が手元と違う (中身が違う: skills/run-sample/SKILL.md)",
                 id="同じ字数の書き換え"),
    pytest.param(_set("entry", "shared", value=[]), None,
                 "目録の 本文のファイル (字数と sha256) が手元と違う (足りない: references/guide.md)", id="共有の本文が足りない"),
    pytest.param(_set("entry", "guide", value={"source": "contract", "summary": "x", "examples": [{"prompt": "x"}]}), None,
                 "目録の guide.source が contract (contract に guide が無いので derived のはず)", id="guide が contract"),
    pytest.param(_drop("entry", "guide"), None, "目録の guide.source が None (contract に guide が無いので derived のはず)",
                 id="guide が無い"),
    pytest.param(_drop("entry", "localRuntime"), None,
                 '目録に localRuntime が無い (古い build の目録。contract からは {"mode": "pack"} のはず)', id="localRuntime が無い"),
    pytest.param(_set("entry", "localRuntime", value=OFF), None,
                 f'目録の localRuntime が {json.dumps(OFF, ensure_ascii=False)} (contract からは {{"mode": "pack"}} のはず)',
                 id="pack のはずが off"),
    pytest.param(_set("entry", "agents", value={"sample-helper": {}}), None,
                 "目録の agents が name を持つ要素の配列になっていない (古い build の目録)", id="agents が object"),
    pytest.param(_set("entry", "agents", 0, "file", "sha256", value=ZERO_SHA), None,
                 "目録の agents (agents/*.md と skills/*/agents/*.md。path と sha256) が手元と違う (中身が違う: sample-helper)",
                 id="agent の本文"),
    pytest.param(_drop("entry", "agents", 1, "skill"), None,
                 "目録の agents (agents/*.md と skills/*/agents/*.md。path と sha256) が手元と違う (中身が違う: sample-reviewer)",
                 id="skill の中の agent の skill"),
    pytest.param(_drop("entry", "agents", 1), None,
                 "目録の agents (agents/*.md と skills/*/agents/*.md。path と sha256) が手元と違う (足りない: sample-reviewer)",
                 id="skill の中の agent が無い"),
    pytest.param(lambda o: o["entry"]["commands"].append({"name": "old-do", "file": {"chars": 0, "sha256": ZERO_SHA}}), None,
                 "目録の commands (commands/*.md の本文の sha256) が手元と違う (余分: old-do)", id="command が余分"),
    pytest.param(_set("entry", "commands", 0, "file", "sha256", value=ZERO_SHA), None,
                 "目録の commands (commands/*.md の本文の sha256) が手元と違う (中身が違う: sample-do)", id="command の本文"),
    pytest.param(_set("entry", "commands", value=["sample-do"]), None,
                 "目録の commands が name を持つ要素の配列になっていない (古い build の目録)", id="commands が文字列の配列"),
    pytest.param(lambda o: o["entry"]["hooks"].pop(), None,
                 "目録の hooks が hooks/hooks.json を normalizeHooks の規則で読んだものと違う", id="hooks"),
    pytest.param(_set("entry", "codexUnreachable",
                      value=[{"event": "Stop", "matcher": "", "command": "echo done", "reason": "event", "projected": False}]),
                 None, "目録の codexUnreachable が codex-hook-map.json で写した結果と違う", id="codexUnreachable"),
    pytest.param(_set("entry", "scripts", value={}), None,
                 "目録の scripts が object の配列になっていない (古い build の目録)", id="scripts が配列でない"),
    pytest.param(_set("entry", "scripts", 0, "source", value="scripts/gone.py"), None,
                 "目録の scripts の元がプラグインに無い: scripts/gone.py", id="TS 版の元が無い"),
    pytest.param(_set("entry", "scripts", 0, "sourceSha256", value=ZERO_SHA), None,
                 "目録の scripts の sourceSha256 が元の script と違う: scripts/a.py", id="元の script だけ直した"),
    pytest.param(_drop("entry", "routes"), None, "目録に routes が無い (古い build の目録)", id="routes が無い"),
    pytest.param(_set("entry", "routes", "files", value=0), None,
                 "目録の routes.files 0 が手元のファイル数 8 と違う", id="routes.files"),
    pytest.param(_set("entry", "routes", "byVia", "body", value=0), None, "目録の routes.byVia が手元から数えた", id="byVia"),
    # routes.json の 1 件
    pytest.param(_set("route", value=None), None, "経路の一覧 (routes.json) にこの plugin の files が無い", id="routes.json に無い"),
    pytest.param(_row("hooks/hooks.json", pack=False), None,
                 "目録の 経路の一覧 (routes.json の行。kind・via・pack・sha256) が手元と違う (中身が違う: hooks/hooks.json)",
                 id="行の pack"),
    pytest.param(_row("skills/run-sample/agents/sample-reviewer.md", agent="other"), None,
                 "(中身が違う: skills/run-sample/agents/sample-reviewer.md)", id="行の agent"),
    pytest.param(_row("references/guide.md"), None, "(足りない: references/guide.md)", id="行が無い"),
    pytest.param(_set("route", "unresolvedRefs", value=[{"from": "x", "ref": "y", "target": "y", "problem": "missing"}]), None,
                 "目録の routes.unresolvedRefs が routes.json の unresolvedRefs の件数と違う", id="unresolvedRefs"),
    # 目録の runtime
    pytest.param(None, _set("entry", "runtime", value=None),
                 "目録に runtime pack が無い (手元で動かす部品があり、local_runtime が pack なので作るはず)", id="runtime が無い"),
    pytest.param(None, _set("entry", "runtime", "path", value="/_runtime/other/x.tar.gz"),
                 "目録の runtime.path /_runtime/other/x.tar.gz が /_runtime/sample/<sha256>.tar.gz の形でない", id="runtime.path"),
    pytest.param(_set("entry", "runtime", "files", value=9), None,
                 "目録の runtime.files 9 が pack に入るはずの数 10 と違う", id="runtime.files"),
    pytest.param(_set("entry", "runtime", "needs", value=[]), None,
                 "目録の runtime.needs [] が手元からは ['python3'] のはず", id="runtime.needs"),
    pytest.param(_set("entry", "runtime", "setup", value=[{"run": "npm ci", "needs": "npm", "cwd": ".", "skippedScripts": []}]),
                 None, "目録の runtime.setup が手元の package.json から作る手順と違う", id="runtime.setup"),
    # build/public の pack
    pytest.param(None, _asset(lambda data: None), "runtime pack の build/public/_runtime/sample/", id="pack の file が無い"),
    pytest.param(None, _asset(lambda data: data + b"\0"), "runtime pack の file が目録の sha256・bytes と違う",
                 id="pack の file が目録と違う"),
    pytest.param(None, _asset(lambda data: b"not a tar.gz"), "runtime pack を tar.gz として読めません", id="tar.gz でない"),
    pytest.param(_member("hooks/hooks.json", (0o644, b"{}")), None,
                 "目録の runtime pack の中のファイル が手元と違う (中身が違う: hooks/hooks.json)", id="pack の中の本文"),
    pytest.param(_member("scripts/a.py", (0o755, b"print('a')\n")), None,
                 "目録の runtime pack の中のファイル が手元と違う (中身が違う: scripts/a.py)", id="pack の中の mode"),
    pytest.param(_member(META_RUNTIME, (0o755, "# 古い runtime\n".encode("utf-8"))), None,
                 "目録の runtime pack の中のファイル が手元と違う (中身が違う: _plugin-mcp/runtime.py)", id="古い runtime.py"),
    pytest.param(_member("tests/a.md", (0o644, b"x")), None,
                 "目録の runtime pack の中のファイル が手元と違う (余分: tests/a.md)", id="pack に tests"),
    pytest.param(_member(META_MANIFEST, None), None, "runtime pack に _plugin-mcp/manifest.json (mode 0644) が無い",
                 id="manifest が無い"),
    pytest.param(_manifest(lambda d: d.__setitem__("hookEnv", ["HOME"])), None,
                 "runtime pack の manifest.json の hookEnv が手元から作るものと違う", id="manifest の hookEnv"),
    pytest.param(_manifest(lambda d: d["hooks"]["codex"].clear()), None,
                 "runtime pack の manifest.json の hooks が手元から作るものと違う", id="manifest の hooks"),
    pytest.param(_manifest(lambda d: d.__setitem__("version", "1.2.2")), None,
                 "runtime pack の manifest.json の version が手元から作るものと違う", id="manifest の version"),
    pytest.param(_manifest(lambda d: d.__setitem__("agents", {})), None,
                 "runtime pack の manifest.json の agents が配列でない", id="manifest の agents が配列でない"),
    pytest.param(_manifest(lambda d: d["agents"][1].pop("skill")), None,
                 "目録の runtime pack の manifest.json の agents が手元と違う (中身が違う: sample-reviewer)",
                 id="manifest の agent の skill"),
    pytest.param(_manifest(lambda d: d["agents"][0].__setitem__("model", "haiku")), None,
                 "runtime pack の manifest.json の agents の description・tools・model が目録の agents と違う",
                 id="manifest の agent の model"),
]


@pytest.mark.parametrize("pre, post, needle", TAMPERS)
def test_catalog_out_of_sync_fails_mr006(tmp_path: Path, capsys, pre, post, needle: str) -> None:
    code, report = _check_publish(tmp_path, capsys, _full_plugin(tmp_path), pre=pre, post=post, ported=PORTED)
    assert code == 1 and _status(report, "MR-006") == "fail"
    detail = _detail(report, "MR-006")
    assert needle in detail and detail.endswith(mod.REBUILD_HINT), detail


def test_catalog_from_old_build_lists_every_missing_key(tmp_path: Path, capsys) -> None:
    """agents・commands・localRuntime・routes のキーが無い目録 (古い build) は、空の plugin でも流し直しを求める。"""
    def strip_keys(out: dict) -> None:
        for key in ("agents", "commands", "localRuntime", "routes"):
            del out["entry"][key]
    code, report = _check_publish(tmp_path, capsys, _make_plugin(tmp_path), pre=strip_keys)
    assert code == 1 and _status(report, "MR-006") == "fail"
    detail = _detail(report, "MR-006")
    for needle in ("目録の agents が name を持つ要素の配列になっていない", "目録の commands が name を持つ要素の配列になっていない",
                   "目録に localRuntime が無い", "目録に routes が無い"):
        assert needle in detail


@pytest.mark.parametrize(
    "pre, needle",
    [(_set("entry", "localRuntime", value={"mode": "pack"}),
      f'目録の localRuntime が {{"mode": "pack"}} (contract からは {json.dumps(OFF, ensure_ascii=False)} のはず)'),
     (_set("entry", "localRuntime", value={"mode": "off", "reason": "別の理由"}),
      f'(contract からは {json.dumps(OFF, ensure_ascii=False)} のはず)'),
     (_set("entry", "runtime", value={"path": f"/_runtime/sample/{ZERO_SHA}.tar.gz", "sha256": ZERO_SHA, "bytes": 0,
                                      "files": 2, "needs": [], "setup": []}),
      "目録に runtime pack があるが、手元からは作らない (手元で動かす部品が無いか、local_runtime が off)")],
    ids=["off のはずが pack", "off の理由が違う", "off なのに runtime pack がある"],
)
def test_catalog_must_follow_local_runtime_off(tmp_path: Path, capsys, pre, needle: str) -> None:
    code, report = _check_publish(tmp_path, capsys, _parts_plugin(tmp_path, contract=OFF_CONTRACT), pre=pre)
    assert code == 1 and _status(report, "MR-006") == "fail"
    assert needle in _detail(report, "MR-006")


@pytest.mark.parametrize(
    "summary, catalog_summary",
    [(None, "見本のプラグイン。"), ("書いた要約", "書いた要約")],
    ids=["summary を書かない (description の最初の文)", "summary を書く"],
)
def test_catalog_guide_from_contract_passes_mr006(tmp_path: Path, capsys, summary: str | None, catalog_summary: str) -> None:
    out_box = {}
    code, report = _check_publish(tmp_path, capsys, _guided_plugin(tmp_path, summary), post=out_box.update)
    assert code == 0 and _status(report, "MR-006") == "pass", report
    assert out_box["entry"]["guide"] == {"source": "contract", "summary": catalog_summary, "examples": GUIDE_EXAMPLES}
    assert NO_GUIDE_WARNING not in report["plugins"][0]["warnings"]


@pytest.mark.parametrize(
    "summary, catalog_guide, needle",
    [
        (None, DERIVED_GUIDE, "目録の guide.source が derived (contract に guide を書いたので contract のはず)"),
        (None, None, "目録の guide.source が None (contract に guide を書いたので contract のはず)"),
        (None, {"source": "contract", "summary": "見本のプラグイン。", "examples": GUIDE_EXAMPLES[:1]},
         "目録の guide.examples が contract の guide.examples と違う"),
        ("書いた要約", {"source": "contract", "summary": "見本のプラグイン。", "examples": GUIDE_EXAMPLES},
         "目録の guide.summary が contract の guide.summary と違う"),
        (None, {"source": "contract", "summary": DESCRIPTION.strip(), "examples": GUIDE_EXAMPLES},
         "目録の guide.summary が plugin.json の description の最初の文と違う"),
    ],
    ids=["source が derived のまま", "guide が無い古い目録", "examples が違う", "summary が contract と違う", "summary が最初の文でない"],
)
def test_catalog_guide_mismatch_fails_mr006(tmp_path: Path, capsys, summary: str | None, catalog_guide: dict | None,
                                            needle: str) -> None:
    pre = _drop("entry", "guide") if catalog_guide is None else _set("entry", "guide", value=catalog_guide)
    code, report = _check_publish(tmp_path, capsys, _guided_plugin(tmp_path, summary), pre=pre)
    assert code == 1 and _status(report, "MR-006") == "fail"
    detail = _detail(report, "MR-006")
    assert needle in detail and detail.endswith(mod.REBUILD_HINT)


def test_catalog_without_the_plugin_fails_mr006(tmp_path: Path, capsys) -> None:
    code, report = _check_publish(tmp_path, capsys, _make_plugin(tmp_path), pre=_set("entry", value=None))
    assert code == 1 and _status(report, "MR-006") == "fail"
    assert _detail(report, "MR-006") == f"目録に載っていません。{mod.REBUILD_HINT}"


EXCLUDED_CONTRACT = {"mcp_distribution": {"route": "excluded", "reason": "外す"}}


SKIPPED_SAMPLE = [{"slug": "sample", "reason": "外す"}]


@pytest.mark.parametrize("in_catalog, in_routes", [(True, False), (False, True), (False, False)],
                         ids=["目録に残る", "routes.json に残る", "どちらにも無い"])
def test_excluded_plugin_must_not_be_listed(tmp_path: Path, capsys, in_catalog: bool, in_routes: bool) -> None:
    _make_plugin(tmp_path, contract=EXCLUDED_CONTRACT)
    _write_catalog(tmp_path, [{"slug": "sample"}] if in_catalog else [], [{"slug": "sample", "files": []}] if in_routes else [],
                   skipped=SKIPPED_SAMPLE)
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all", "--check-catalog")
    listed = in_catalog or in_routes
    assert code == (1 if listed else 0) and _status(report, "MR-006") == ("fail" if listed else "pass")
    assert _detail(report, "MR-006") == (f"excluded なのに目録に載っています。{mod.REBUILD_HINT}" if listed
                                         else "excluded で、目録に載らず skippedPlugins に理由がある")


@pytest.mark.parametrize("skipped", [[], [{"slug": "sample", "reason": "別の理由"}]], ids=["skippedPlugins に無い", "理由が違う"])
def test_excluded_plugin_must_leave_its_reason_in_skipped_plugins(tmp_path: Path, capsys, skipped: list[dict]) -> None:
    """excluded の plugin は、目録の skippedPlugins に contract の reason を残す (黙って外さない)。"""
    _make_plugin(tmp_path, contract=EXCLUDED_CONTRACT)
    _write_catalog(tmp_path, [], skipped=skipped)
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all", "--check-catalog")
    assert code == 1 and _status(report, "MR-006") == "fail"
    assert _detail(report, "MR-006") == (
        f"excluded なのに、目録の skippedPlugins に slug と contract の reason がありません。{mod.REBUILD_HINT}"
    )


def test_included_plugin_must_not_be_in_skipped_plugins(tmp_path: Path, capsys) -> None:
    code, report = _check_publish(tmp_path, capsys, _make_plugin(tmp_path))
    assert code == 0
    _write_catalog(tmp_path, [], skipped=SKIPPED_SAMPLE)
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all", "--check-catalog")
    assert code == 1 and _detail(report, "MR-006") == f"included なのに、目録の skippedPlugins に載っています。{mod.REBUILD_HINT}"


def test_dir_without_manifest_is_listed_as_skipped(tmp_path: Path, capsys) -> None:
    """--all は manifest の無い dir を黙って読み飛ばさず skipped に並べ、目録の skippedPlugins にもあるかを見る。"""
    _make_plugin(tmp_path)
    (tmp_path / "plugins" / "draft").mkdir()
    (tmp_path / "plugins" / ".cache").mkdir()  # dot で始まる名前は部品ではない (build も読まない)
    (tmp_path / "plugins" / "README.md").write_text("x", encoding="utf-8")
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all")
    assert code == 0
    assert report["skipped"] == [
        {"plugin": "draft", "status": "pass", "detail": ".claude-plugin/plugin.json が無いので、plugin として確かめない"}
    ]
    _publish(tmp_path, tmp_path / "plugins" / "sample")
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all", "--check-catalog")
    assert code == 1 and report["skipped"][0]["status"] == "fail"
    assert report["skipped"][0]["detail"].endswith(f"目録の skippedPlugins にもありません。{mod.REBUILD_HINT}")
    service = _write_catalog(tmp_path, [], skipped=[{"slug": "draft", "reason": "manifest が無い"}])
    assert service.is_dir()
    _, report = _run(capsys, "--repo-root", str(tmp_path), "--all", "--check-catalog")
    assert report["skipped"][0] == {
        "plugin": "draft", "status": "pass",
        "detail": ".claude-plugin/plugin.json が無いので、plugin として確かめない (目録の skippedPlugins: manifest が無い)",
    }
    _, report = _run(capsys, "--repo-root", str(tmp_path), "--plugin", "plugins/sample")
    assert "skipped" not in report  # 1 つを指したときは並べない


@pytest.mark.parametrize(
    "arrange, blockers",
    [(lambda repo: _parts_plugin(repo, files={"commands/run-sample.md": RUN_SAMPLE_COMMAND}), "MR-008"),
     (lambda repo: _write(_make_plugin(repo) / "misc" / "a.md", "x"), "MR-004"),
     (lambda repo: _write(_make_plugin(repo) / ".claude-plugin" / "plugin.json", "{"), "MR-002"),
     (lambda repo: _write(_make_plugin(repo) / "skills" / "run-sample" / "SKILL.md", "---\ndescription: a: b\n---\n"), "MR-003")],
    ids=["command と skill の名前が重なる", "表に無い直下の dir", "plugin.json が読めない", "頭書きを YAML として読めない"],
)
def test_catalog_is_not_compared_when_build_would_stop(tmp_path: Path, capsys, arrange, blockers: str) -> None:
    """build が止まる plugin は目録に載らないので、MR-006 は照合せずに止まった理由を指す。"""
    arrange(tmp_path)
    _write_catalog(tmp_path, [])
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all", "--check-catalog")
    assert code == 1 and _status(report, "MR-006") == "n/a"
    assert _detail(report, "MR-006") == f"{blockers} の違反があり、build が目録を作れないので照合しない"


def test_catalog_checks_are_na_without_service(tmp_path: Path, capsys) -> None:
    _make_plugin(tmp_path)
    code, report = _run(capsys, "--repo-root", str(tmp_path), "--all", "--check-catalog")
    assert code == 0 and _status(report, "MR-006") == "n/a"


@pytest.mark.parametrize(
    "arrange, needle",
    [(lambda b: (b / "route-rules.json").unlink(), "route-rules.json がありません。先に pnpm -C services/plugin-mcp bundles を流してください"),
     (lambda b: _write(b / "route-rules.json", "{"), "route-rules.json の JSON を読めません"),
     (lambda b: _write(b / "route-rules.json", json.dumps(mod.route_rules() | {"schema": 2})),
      "route-rules.json の schema が、この検査の写し (validate-mcp-route.py) と違います。"),
     (lambda b: _write(b / "catalog.js", "export default " + json.dumps({"plugins": []}) + ";\n"),
      "skippedPlugins ({slug, reason} の配列) がありません (古い build の目録)。")],
    ids=["route-rules.json が無い", "route-rules.json が読めない", "規則が写しと違う", "skippedPlugins が無い古い目録"],
)
def test_build_rules_and_skipped_plugins_are_required(tmp_path: Path, capsys, arrange, needle: str) -> None:
    """build の規則が写しと違う・目録が古いなら、照合せずに exit 3 で止める (古い写しのまま pass と言わない)。"""
    _make_plugin(tmp_path)
    arrange(_write_catalog(tmp_path, []) / "build" / "bundles")
    code = mod.main(["--repo-root", str(tmp_path), "--all", "--check-catalog"])
    captured = capsys.readouterr()
    assert code == 3 and captured.out == ""
    assert needle in captured.err


def test_missing_catalog_in_service_repo_is_input_error(tmp_path: Path, capsys) -> None:
    _make_plugin(tmp_path)
    (tmp_path / "services" / "plugin-mcp").mkdir(parents=True)
    code = mod.main(["--repo-root", str(tmp_path), "--all", "--check-catalog"])
    captured = capsys.readouterr()
    assert code == 3 and captured.out == ""
    assert "pnpm -C services/plugin-mcp bundles" in captured.err


@pytest.mark.parametrize(
    "argv, expected",
    [([], 2), (["--repo-root", "x"], 2), (["--repo-root", "x", "--all", "--plugin", "y"], 2)],
    ids=["引数なし", "対象なし", "対象が 2 つ"],
)
def test_argument_errors_exit_2(argv: list[str], expected: int, capsys) -> None:
    assert mod.main(argv) == expected
    capsys.readouterr()


def test_unreadable_targets_exit_3(tmp_path: Path, capsys) -> None:
    assert mod.main(["--repo-root", str(tmp_path / "none"), "--all"]) == 3
    assert mod.main(["--repo-root", str(tmp_path), "--plugin", "plugins/none"]) == 3
    capsys.readouterr()


# --- repo の実物 ----------------------------------------------------------------------


@pytest.mark.skipif(not CATALOG.is_file(), reason="目録がまだ無い (pnpm -C services/plugin-mcp bundles の前)")
def test_repository_plugins_pass_with_catalog(capsys) -> None:
    code = mod.main(["--repo-root", str(REPO), "--all", "--check-catalog"])
    captured = capsys.readouterr()
    assert code != 3, captured.err  # 古い build (route-rules.json・skippedPlugins が無い) なら、流し直すよう言う
    report = json.loads(captured.out)
    failed = [(p["plugin"], c["id"], c["detail"]) for p in report["plugins"] for c in p["checks"] if c["status"] == "fail"]
    failed += [(s["plugin"], "skipped", s["detail"]) for s in report["skipped"] if s["status"] == "fail"]
    assert code == 0, failed
