---
name: assign-handout-readability-evaluator
description: 生成した handout 資料が初心者に伝わるか読みやすさレビューを依頼したいとき、独立 context のレビュアーから指摘と根拠つきの verdict を回収したいときに使う。
version: 0.1.0
owner: harness maintainers
source: plugin-plans/guide-doc-generator/component-inventory.json#C03
kind: assign
effect: conversation-output
prefix: assign
# 読みやすさを採点する相手は run-handout-build が生成した資料である
# (proposer ≠ approver: 生成した本人が採点しない)
pair: run-handout-build
hierarchy: L2
user-invocable: false
disable-model-invocation: false
output_language: ja
context: fork
agent: handout-readability-reviewer
argument-hint: "[--html <handout.html>] [--config <handout-config.json>] [--scope <section-ids>]"
allowed-tools: [Read, Bash(python3 *), Task]
depends_on: [C04, C18]
agent_refs:
  - ../../agents/handout-readability-reviewer.md
script_refs:
  - ../../scripts/verify-handout-language.py
responsibility_refs:
  - prompts/R1-review-readability.md
responsibilities:
  - id: R1-assign
    prompt_required: true
    summary: "生成 HTML と正規化済み構成データと決定論ゲートの json-report を独立 context のレビュアー (C06) へ渡し、返った verdict を無加工で呼び出し元へ回収する"
rubric_refs:
  - ref-handout-design-system
combinators: []
runtime_root_policy: host-skill-path
feedback_contract:
  skip_reason: "assign kind は評価委譲のみで自身は反復ループを持たない (evaluator verdict でカバーする)"
---

# assign-handout-readability-evaluator

## 守ること

- 本 skill は判定基準を持たない。読みやすさの良し悪しを本 skill が判定しない。判定の
  規則の正本は委譲先の handout-readability-reviewer (C06) にあり、ここにも持つと基準が
  2 つになってずれる。
- 資料を書き換えない。修正は C01 (run-handout-build) の責務。直す側と測る側を分けて
  おくため。

## Purpose & Output Contract

資料が初心者に伝わるかは意味の判断であり、決定論ゲートでは測れない。本 skill はその
判断を独立 context の sub-agent handout-readability-reviewer (C06) へ委譲し、返った
verdict を呼び出し元 (C01 run-handout-build) へ運ぶ。委譲する理由は品質の上乗せでは
なく、生成した本人が自作を採点する構図 (proposer≠approver の崩れ) を構造で塞ぐこと
にある。

**委譲入力 (本 skill が組み立てて渡すもの)**

| キー | 内容 |
| --- | --- |
| `html_path` | 判定対象の生成 HTML 1 ファイルのパス |
| `config_path` | 出力先へ同梱された正規化済み構成データ JSON のパス |
| `gate_reports` | 決定論ゲート (C16 / C17 / C18 / C22) の json-report のパス一覧と各 exit code |
| `reader_profile` | 構成データの reader / prior_knowledge_level / usage_scene。誰の立場で読むかの指定 |
| `scope` | 任意。読む範囲を絞るときの section id 一覧。省略時は資料全体。指すのは「どこを読むか」だけで、どの軸をどれだけ厳しく見るかは変えない。節をまたぐ軸は C06 が `scope` に関わらず全体で見る |
| `visual_evidence` | 任意。親が取得した実表示の証跡manifest。`skills/ref-handout-design-system/references/visual-evidence-contract.md`に従い現在のHTMLとの結び付きを読取専用で確認し、不足もそのままC06へ運ぶ |

`gate_reports` は本 skill が収集する。`${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/verify-handout-language.py`
は `--json-report` つきで実行し、出力されたレポートのパスと exit code をそのまま載せる。
収集はするが中身の合否を本 skill が解釈し直すことはしない。

実表示証跡の取得・形式・不足の扱いは
`skills/ref-handout-design-system/references/visual-evidence-contract.md` が正本である。
C03はファイルの存在と現在のHTMLへの結び付きを確認するだけで、画面の良し悪しを
判定しない。表示証跡が無くても文字のレビューへ渡せるが、その面は未確認として運ぶ。

**回収する出力 (C06 の戻り値をそのまま返す)**: トップレベルは `status` / `verdict` /
`reviewed_as` / `findings` / `strengths` / `not_reviewed` / `blocked_reason`。
`verdict` の値域は `PASS` と `FAIL`。`findings[]` の各要素は `severity` / `axis` /
`location` (section_id と逐語引用) / `why_not_understood` (根拠) / `suggestion` (改善案) /
`machine_gate_overlap`。項目が欠けた戻り値は不完全な verdict として扱い、補完も要約も
せず、欠落を欠落のまま呼び出し元へ報告する。

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。
- C06 の起動: Claude Code ではこの本文が frontmatter の `context: fork` と `agent:` により C06 の独立 context の中で動くので、C06 を起動し直さず、組み立てた委譲入力をそのまま C06 の入力として判定する。fork が効かない製品では、呼び出し側の context で動くこの本文が C06 を worker として起動する: Grok は `spawn_subagent` に `guide-doc-generator:handout-readability-reviewer` を渡し、Antigravity は同名 subagent を `invoke_subagent` で呼ぶ。Codex は `.codex/agents/handout-readability-reviewer.toml` (name は `handout_readability_reviewer`) を使い、無ければ `spawn_agent` に上で解決した root の `agents/handout-readability-reviewer.md` 本文を `fork_turns="none"` で渡す。どれも子の完了を待って最終応答を受け取る。

## Key Rules

- 決定論ゲート C16 / C17 / C18 / C22 が全て exit0 であることが委譲の前提である。FAIL が
  残る状態では意味レビューへ進まない。この状態で起動された場合 C06 は `status=blocked`
  と `blocked_reason` を返すので、握りつぶさずそのまま呼び出し元へ差し戻す。
- ゲート結果の集約規則 (未実行を通過と読まないことを含む) の正本は `/handout-verify`
  (C09) の CR-GATE-AGG である。本 skill は集約規則を持たず、C09 の結果を運ぶだけ。
- verdict の決め方 (severity=high の扱いを含む) は handout-readability-reviewer (C06)
  側の規則であり、本 skill は再判定しない。回収した verdict を書き換えない。
- 独立 context の価値は「親会話に載っている情報が載っていないこと」で決まる。次のもの
  は委譲入力に含めず渡さない: 構成データの設計意図や狙いの説明、ヒアリングの生ログ、
  参照 HTML の文面、これが何周目の loop かという情報、過去に C06 が出した findings。
- 再レビューの起動と打ち切りは C01 のゴールシークが持つ。本 skill は 1 回の委譲と
  1 回の回収で終わる。

## Gotchas

- verdict を要約して短くしない。`location` の逐語引用は C01 が修正箇所を特定する唯一の
  手掛かりであり、落とすと修正が当て推量になる。
- `findings` が空でも `strengths` と `not_reviewed` は落とさない。次の修正で壊しては
  ならない箇所と、そもそも読んでいない面が分からなくなる。
- レビュアーへ「前回ここを直した」と伝えたくなるが、それが最も独立 context を壊す。
  伝えた瞬間、直した箇所だけを見る Goodhart 化が起きる。

## Additional Resources

- `../../agents/handout-readability-reviewer.md` — 委譲先 (C06) の判定規範と出力契約
- `prompts/R1-review-readability.md` — R1-assign の責務プロンプト (7layer)
- `../../scripts/verify-handout-language.py` — 言語と日付の決定論ゲート (C18)
- `ref-handout-design-system` — 文章設計の型 (レビューの評価規範の正本)
