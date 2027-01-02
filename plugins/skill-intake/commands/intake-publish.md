---
name: intake-publish
description: 完成済みの intake を Notion へ公開・再公開 (run-notion-intake-publish) — ヒアリングはやり直さず、初回は notion_target が許すときだけ新規作成、再公開は既存ページの更新のみ
allowed-tools:
  - Skill
argument-hint: "<skill-name-hint> [--page-url <notion-page-url>|--page-id <notion-page-id>] [--database-id <notion-db-id>]"
---

# /intake-publish

`output/<skill-name-hint>/` に完成済みの intake 一式があることを前提に、Notion REST API での公開だけを実行する。ヒアリングはやり直さない。一式は `intake.json` と `notion-manifest.json` で、`intake.json` が公開写し (`publication` か `legacy_publication` を持つ) でなければ `context.json` も要る (Phase 9 の既定の phase 成果物の経路は公開写しを書き、`context.json` を作らない)。詳しくは `run-notion-intake-publish` の SKILL.md の「入力」。

## 振る舞い

1. `Skill(run-notion-intake-publish, args="$ARGUMENTS")` を呼ぶ。
2. 公開の前に secret-scrub → `validate-notion-ready.py --check-api` → DB スキーマ検証を行う。ready check が PASS した場合、APIキーは再質問しない。
3. 外部変更の確認を得てから公開 pipeline を 1 回起動する。pipeline は verify_assets (PNG 検証) → render → fidelity_guard → quality_gate → publish の順に走り、成功したら URL を `output/<hint>/notion-url.txt` に保存する。
4. 初回か再公開かは公開の痕跡で分ける。
   - 初回 (`--page-id`・`--page-url`・`notion-url.txt`・`notion-publish-result.json` のどれも無い): `intake.json` の `notion_target` が `mode=create-explicit` かつ `allow_create=true` のときだけページを新規作成する。`mode=update` なら、その `page_id` のページを再公開と同じ update 専用で更新する (新規作成へ倒さない)。それ以外は exit 51 で止まる。
   - 再公開: update 専用。出力先 page_id 解決順は `--page-id` > `--page-url` > `output/<hint>/notion-url.txt` > `notion-publish-result.json` > `intake.json` の `notion_target.page_id` (`mode=update` のときだけ)。いずれでも解決できない、または既存の page_id と食い違う場合は exit 51 で停止し、新規ページは作らない。

## 用途

- `run-skill-intake` の P10 から委譲される初回公開
- Notion DB プロパティ追加後の再公開
- PAT 更新 / Integration 切替後の動作確認
- 指定済み Notion ページへの再反映
