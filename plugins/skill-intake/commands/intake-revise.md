---
name: intake-revise
description: 既存 intake に追加要望を聞き取り Notion ページを PATCH 更新 (run-intake-revise) — ヒアリングと Gate R 承認のみで新規ページは作らない
allowed-tools:
  - Skill
argument-hint: "<hint> [--dry-run]"
---

# /intake-revise

既に公開済みの intake (`output/<hint>/intake.md` + Notion ページ) の追加要望をチャットで聞き取り、Gate R と外部変更の承認後に同一ページを更新する。

## 振る舞い

1. `Skill(run-intake-revise, args="$ARGUMENTS")` を呼ぶ。
2. スキル側で入力の読み込み → 差分ヒアリング (`revision-request-<rev>.json` に残す) → 内部解析の再実行 → 改訂候補 (`context-revision-<rev>.json` と、それを render した `intake-revision-<rev>.md`) の作成と差分プレビュー → Gate R → 外部変更の承認 → 同じ Notion ページの更新 → 候補を正本へ昇格 → revision-log 追記 → `update_question_bank.py` dry-run → question-bank 別承認。approve の場合だけ apply、decline は `question-bank-update.json` に skip 理由を残し、改訂本体は成功のまま停止。
3. 完了後、Notion URL と revision_no を返す。`--dry-run` 指定時は Notion API を呼ばず差分のみ表示。

## 用途

- 既存 intake の章追記 / 修正 (新規 hint で `/intake` をやり直さない)
- ユーザー追加要望の取り込み (最大 5 回 / 同一ページ PATCH)
- Notion ページ URL を変えずに内容だけ更新したいとき

## 失敗時

終了コードの正本は run-intake-revise の SKILL.md「エラー処理」。

- exit 2 (利用者の中断: 聞き取りの中断・Gate R cancel・外部変更の確認を断る): Notion は更新しない。聞き取りは `revision-request-<rev>.json`、候補は `context-revision-<rev>.json` / `intake-revision-<rev>.md` に残る (内部解析は聞き取りを読まない)
- exit 44 (Keychain 未登録・401): `keychain-setup.md` を案内
- exit 51 (対象ページを決められない・page-id 不一致): 新規 hint で `/intake` を案内
- exit 52 (対象ページが別の DB): Notion は更新していない。公開記録と設定の DB を確かめる
- exit 60 (revision 5 回超過): 新規 hint へ移行
- exit 61 (revision-log 追記・question-bank の dry-run/apply の失敗): 直した後に P7/P8 から再実行
- exit 62 (前提の欠け・下流の失敗): 復元記録を確かめる
- exit 63 は公開後の昇格の失敗。[公開成功後の昇格](../skills/run-intake-revise/SKILL.md#公開成功後の昇格)の再開手順に従う

## related

- `/intake <topic>`: 新規ヒアリング
- `/intake-publish <hint>`: 既存 intake の再公開 (内容変更なし、再 render のみ)
- `/intake-status <hint>`: 現状確認
