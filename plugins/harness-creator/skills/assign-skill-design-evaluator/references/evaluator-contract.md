# Evaluator Output Contract

正本は `scripts/render-findings-score.py` の実出力。本書と `schemas/evaluator-output.schema.json` はその写しで、出力のキーを足したら 3 か所を同時に直す。`tests/scripts-plugins/test_harness_creator__render_findings_score.py` が実出力をこの schema で検証する。

## STDOUT schema (JSON, 1 object)

```json
{
  "rubric_id": "skill-design",
  "rubric_version": "<合成後 rubric の rubric_version>",
  "rubric_hash": "sha256:<L0 rubric ファイルの hex>",
  "composition_hash": "sha256:<合成結果の hex>",
  "rubric_refs": ["<合成順の rubric path>"],
  "target": "<SKILL.md の絶対 path>",
  "plugin": "harness-creator",
  "skill": "run-goal-seek",
  "score": 90,
  "threshold": 80,
  "target_kind": "skill",
  "passed": true,
  "coverage": {
    "applicable_rules": 24,
    "scored": 23,
    "pending_human": 1,
    "unscored": 0,
    "not_applicable": 21,
    "scored_ratio": 0.958
  },
  "machine_checks": [],
  "findings": [
    {
      "id": "FM-003",
      "severity": "medium",
      "area": "frontmatter",
      "message": "trigger count = 4 (expected 2..3)",
      "loc": "frontmatter.description"
    }
  ],
  "required_fixes": [],
  "pending_human": [
    {"id": "BD-004", "reason": "description の trigger と body の手順の 1:1 対応は意味判断が要る (LLM judge)"}
  ],
  "unscored": [],
  "not_applicable": [
    {"id": "AG-001", "applies_to_kinds": ["agent"], "target_kind": "skill"}
  ]
}
```

`blocking_reason` (文字列) は `unscored` に high の rule があるときだけ加わる。`rubric_verdict` (`{"path", "verdict"}`。verdict は `PASS` か `FAIL`) は `--write-rubric-verdict` で rubric-verdict.json を書いたときだけ加わる。

## 各キーの決まり

- `score`: 100 から findings の severity ごとに引く (high -20 / medium -10 / low -3)。0..100 にクランプする。
- `passed`: 次の 3 つがすべて成り立つときだけ `true`。`score >= threshold`、high の finding が無い、`unscored` に high の rule が無い。
- `required_fixes`: findings のうち severity が high のもの。空配列可。
- `pending_human`: 機械で判定しない rule。スコアから引かず、合格の根拠にもしない。入る経路は次の 4 つ。
  1. 合成 rubric の `check` に `TODO(human)` がある (reason は `rubric has TODO(human) marker`)
  2. 意味判断が要る rule (`LLM_JUDGE_RULES`。今は BD-004)
  3. rubric の文面待ちの rule (`BLOCKED_ON_RUBRIC`)。この項目だけ `"blocked_on": "rubric-text"` を持つ
  4. knowledge を持つ skill の KL-002 (6 フィールドの実在は機械で判定済み。値の質は LLM judge)
- `unscored`: 適用対象なのに判定実装が無い rule (`id` / `severity` / `area` / `reason`)。「検査していない」を合格と言わないための申告で、high が 1 件でもあれば `passed=false` になる。
- `not_applicable`: `target_kind` が rule の `applies_to_kinds` に入らない rule。被覆率の分母から外す。
- `coverage`: `applicable_rules` = scored + pending_human + unscored。`scored_ratio` = scored / applicable_rules (小数 3 桁。分母 0 なら 1.0)。
- `plugin` / `skill`: `write-eval-log.py` が `eval-log/<plugin>/` を決めるキー。
- `machine_checks`: 今の実装は P0 検査を内部で回さないので常に空配列。

## 禁則

- Write/Edit tool 不使用（採点者は被採点物を改変しない、09章）。
- STDERR にはログのみ。JSONは必ずSTDOUT。
- `pending_human` と high の `unscored` を、判定なしで合格扱いにしない。`--write-rubric-verdict` で rubric verdict を書くときは、その全件に `--judgments` の判定 (PASS/FAIL と理由) が要る。欠けていれば exit 3 で何も書かない。

## 利用側 (run-build-skill) の使い方

1. `Skill(assign-skill-design-evaluator) target=<path>` を fork で呼ぶ。
2. STDOUTを JSON parse。
3. `passed=false` なら `findings[].message` を編集ヒントに使う。`blocking_reason` があるときは skill ではなく判定実装の不足なので、評価器側を直す。
4. 直して呼び直す周回の上限は run-build-skill に従う (draft は 1 周、release は最大 3 周。正本は run-build-skill SKILL.md の「ゴールシーク実行」)。

## rubric_hash

合成順の先頭 (L0 正本 `ref-skill-design-rubric/references/rubric.json`) のファイルを hash する。L1/L2 を含む合成結果の同一性は `composition_hash` で見る。

```python
import hashlib, pathlib
l0 = pathlib.Path("../ref-skill-design-rubric/references/rubric.json")
print(f"sha256:{hashlib.sha256(l0.read_bytes()).hexdigest()}")
```
