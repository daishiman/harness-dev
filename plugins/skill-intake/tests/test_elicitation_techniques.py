"""問い設計カタログがスキーマの技法を網羅しているか検証する。"""

import json
import re
from pathlib import Path

import yaml


REFERENCES = Path(__file__).resolve().parents[1] / "references"
SECTIONS = re.compile(r"^## (?P<title>[^\n]+)\n(?P<body>.*?)(?=^## |\Z)", re.M | re.S)
TECHNIQUE = re.compile(r"\d+\. (.+?)（.+） `([^`]+)`")
CATALOG_ROW = re.compile(r"^\| ([^|]+?) \| `([^`]+)` \|", re.M)


def test_catalog_matches_technique_enum():
    schema = json.loads((REFERENCES / "intake.schema.json").read_text(encoding="utf-8"))
    items = schema["$defs"]["purpose_excavator"]["properties"]["techniques_used"]["items"]
    expected = {value for value in items["enum"] if not value.startswith("skip:")}

    catalog = (REFERENCES / "elicitation-techniques.md").read_text(encoding="utf-8")
    headings = list(SECTIONS.finditer(catalog))
    sections = {section["title"]: section["body"] for section in headings}
    assert len(sections) == len(headings), "同じ見出しが複数ある"
    overview = sections["この文書で解説する技法"]
    rows = CATALOG_ROW.findall(overview)
    assert CATALOG_ROW.findall(catalog) == rows, "技法の一覧行は一覧表に置く"
    identifiers = {identifier for _, identifier in rows}
    assert identifiers == expected
    assert len(rows) == len(identifiers), "同じ技法の識別子が表に複数ある"

    documented = []
    for heading, body in sections.items():
        if not re.match(r"\d+\.", heading):
            continue
        match = TECHNIQUE.fullmatch(heading)
        assert match, f"技法の見出しに名前と識別子が必要: {heading}"
        documented.append(match.groups())
        for field in ("目的", "適用条件"):
            row = re.search(rf"^\| {field} \|([^|]*)\|$", body, re.M)
            assert row and row[1].strip(), f"{heading}: {field}が空"
        fields = dict(re.findall(
            r"^\*\*([^*\n]+)\*\*\s*:?[ \t]*(.*?)(?=^\*\*|^---$|\Z)",
            body, re.M | re.S,
        ))
        for field in ("問いかけ例", "期待される回答", "避けるべき誤用"):
            assert fields.get(field, "").strip(), f"{heading}: {field}が空"

    assert sorted(documented) == sorted(rows), "一覧表と節の技法名・識別子が一致しない"
    flow = sections["技法選択フロー"]
    diagram = re.fullmatch(r"\s*```\n(.*?)\n```\s*", flow, re.S)
    assert diagram, "技法選択フローにコードブロックが必要"
    destinations = re.findall(r"^\s*[├└]─ [^\n]+ → (.+)$", diagram[1], re.M)
    names = {name for line in destinations for name in line.split(" + ")}
    assert names == {title for title, _ in rows}, "技法選択フローと一覧表の技法名が一致しない"


def test_purpose_layer7_questions_name_a_catalog_technique():
    catalog = (REFERENCES / "elicitation-techniques.md").read_text(encoding="utf-8")
    techniques = set(CATALOG_ROW.findall(catalog))
    prompts = yaml.safe_load((REFERENCES / "intake-final-prompts.yaml").read_text(encoding="utf-8"))
    layer7 = prompts["prompts"]["purpose"]["layer7_interaction"]
    for question in [layer7["first_question"], *layer7["followups"]]:
        pairs = set(re.findall(r"（([^（）]+?) / ([^（）]+)）", question))
        assert pairs, f"問いに技法名と識別子が必要: {question}"
        assert pairs <= techniques, f"カタログと技法名・識別子が一致しない: {sorted(pairs - techniques)}"
