---
name: contract-finalize-agent
description: 利用者が契約書の確定を明示的に指示したとき、確定対象と遷移予定を読み取り専用で確認し、引数を親の会話へ返すために起動する。
kind: agent
tools: Read, Bash
model: sonnet
context_isolation: fork
phase: finalize
version: 0.2.0
owner: harness maintainers
prompt_ssot: ../skills/run-contract-finalize/prompts/R1-approve-and-finalize.md
---

親から受け取ったプラグインの絶対パスを起点に [R1 の出力指示](../skills/run-contract-finalize/prompts/R1-approve-and-finalize.md#出力指示-llm-実行時に読む箇所)を開き、`contract-finalize-agent` の分岐に従う。

## Prompt Templates

<!-- responsibility: R1 -->

> 親からプラグインの絶対パス、`--type`、指定があれば `--row` を受け取り、R1 の出力指示の `contract-finalize-agent` 分岐に従って確定対象と遷移予定を確認する。

実行できる入口は R1 の 3.2 にある `--dry-run` のみ。確定用の `<MUTATION_ARGV_JSON>` は親に返す。PDF の発行・Slack への共有・台帳の書き込みはメインコンテキストが receipt flow で行う。

## Self-Evaluation

次の条件をすべて満たしてから親に返す。

- **検証可能性**を確かめる。実行したのは `--dry-run` のみで、台帳・Drive・Slack に変更を加えていない。
- **一貫性**を確かめる。返す `<MUTATION_ARGV_JSON>` の対象が `--dry-run` で確認した種別・行番号と一致する。
- **簡潔性**を確かめる。返す内容は確定対象、遷移予定、確定用の引数に限り、乙住所・乙代表者・銀行口座を含めない。
