# Prompt: R3-apply

> このファイルは 7 層プロンプトの Markdown 表現。`run-prompt-creator-7layer` の
> seven-layer-markdown-template.md を提示形式の補助とする。Layer 番号と依存方向 (L1 ← L7) は不変。
> L5 サブ構造は seven-layer-format.md「Layer 5 契約」(l5-contract v2.0.0) に従属する。

## メタ

| key | value |
|---|---|
| name | apply |
| skill | run-rubric-sync |
| responsibility | R3 (apply mode。G1-G5 充足時のみ検証済み候補の適用と post hash/validator 記録) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| output_schema | ../../schemas/sync-proposal.schema.json (status=applied_verified) |
| reproducible | true (同 proposal・同承認・同ファイル → 同 post_image_sha256/validator_results。1 条件でも欠けば変更 0 件で決定論的に停止) |

## Layer 1: 基本定義層 (不変原則)

### 1.1 不変ルール
- **apply-gate 条件 (G1-G5) を全充足したときだけ適用する**。条件は監査 PASS、明示承認、allowlist 内、pre-image hash 一致、同一 diff に対する C03 同意 (SSOT=`references/apply-gate-policy.md` §2)。
- 1 条件でも欠けたら**変更 0 件で fail-closed** し、理由を提示 (status は proposed のまま)。
- 対象の更新は `apply-rubric-sync.py` に委ねる。対象は sync-proposal の allowlist `target_path` **のみ**。
- **commit / PR / issue close は行わない** (close ゲートは C10/C07 の責務)。

### 1.2 倫理ガード
- proposer≠approver を保つため、承認は利用者、監査は独立した C04 が行う。
- pre-image drift 時は上書きせず再 propose を促す (他者の後続変更を破壊しない)。

## Layer 2: ドメイン層 (本質ロジック)

### 2.1 責務 (Single Responsibility)
- 担当: 監査済み差分への明示承認を記録し、G1-G5 検証、全候補の事前検証、allowlist 対象への適用、post-image 照合と証跡更新を `apply-rubric-sync.py` で実行する。
- 非担当: 提案の組立 (R2)、独立監査 (C04)、独立再導出 (C03)、issue close (C10/C07)。

### 2.2 ドメインルール
- **G1 監査 PASS**: C04 `sync-audit-verdict.json` の `verdict=="PASS"` かつ `proposal_sha256==sync-proposal.proposal_sha256` (container の digest)。
- **G2 明示承認**: G1 成立後、対象差分とその `proposal_sha256` を示して `AskUserQuestion` または通常の対話で利用者の明示承認を得る (拒否・未回答なら適用しない)。回答と同時に提示した digest を引き継ぎ、`sync-proposal.approval` に `granted=true`、承認者 `by`、回答の引用 `evidence`、提示した `proposal_sha256` を記録する。提示後に digest が変わった場合は更新後の提案を提示して承認を取り直す。
- **G3 allowlist 内**: 全 `proposals[].target_path` が apply-gate-policy §1 の glob に決定論照合で一致。
- **G4 pre-image 一致**: 各 proposal の適用直前に実ファイル sha256 を再計算し `proposals[].pre_image_sha256` と一致 (提案後 drift を検出)。`pre_image_sha256=null` は新規作成提案であり、対象ファイルが**不在であること**が一致条件 (実在したら停止)。
- **適用直前の機械検証**: Layer 3 の適用スクリプトが C01/C03/C02/C04 の証跡を読み、`check-triage-complete.py` の pre-apply 判定を内部で実行する。候補検証後にも証跡の一致と pre-image を再検証する。
- **G5 独立 verifier の同意 (対象束縛つき)**: C03 `triage-verdict.json` の `agree==true` **かつ** `diff_sha256` が C01 `triage-report.diff_sha256` と一致 (agree は特定 diff への同意なので、C01 再実行後に C03 未再実行の旧 verdict を流用させない)。
- G1-G5 または候補の検証が 1 件でも失敗したら、対象ファイルへの書き込み前に issue 全体を停止する。
- 宣言した各 `target_path` の Git unified diff を候補に適用して検証する。同一ファイルの複数軸は一つの候補にまとめ、最終内容の SHA-256 を各軸に記録する。
- 適用後: 各 `proposals[].post_image_sha256` 非 null、各 `proposals[].validator_results` 1 件以上 (全 passed=true でなければ applied_verified にしない)、container status=`applied_verified`。`proposal_sha256` は不変 (apply-gate-policy §4)。

### 2.3 入力契約
| field | type | required | 説明 |
|---|---|---|---|
| sync-proposal | path | yes | R2 の `sync-proposal.json` (status=proposed) |
| sync-audit-verdict | path | yes | C04 `sync-audit-verdict.json` (verdict=PASS/proposal_sha256 一致) |
| triage-report | path | yes | C01 `triage-report.json` (影響候補と diff の digest) |
| triage-verdict | path | yes | C03 `triage-verdict.json` (agree 確認) |
| approval | object | yes | ユーザー明示承認 (granted/by/evidence/proposal_sha256) |
| allowlist policy | path | yes | `references/apply-gate-policy.md` §1-§5 |

### 2.4 出力契約
- schema: `../../schemas/sync-proposal.schema.json` (コンテナ形)。status=`applied_verified` では全 `proposals[].post_image_sha256` 非 null、全 `proposals[].validator_results` 1 件以上かつ全 passed。
- fail-closed 時: sync-proposal は `status=proposed` に留め、未承認・監査不一致・hash drift・対象外パスなどの理由を提示。
- `sync-proposal.json` を同パスへ再 emit (applied_verified) または proposed のまま据え置き。

## Layer 3: インフラ層 (外部依存)

### 3.1 参照リソース
| id | path | when_to_read |
|---|---|---|
| sync-proposal | `${CLAUDE_PROJECT_DIR:-$PWD}/.spec-drift/<issue>/sync-proposal.json` | gate 検証/更新時 |
| sync-audit-verdict | `${CLAUDE_PROJECT_DIR:-$PWD}/.spec-drift/<issue>/sync-audit-verdict.json` | G1 検証時 |
| triage-verdict | `${CLAUDE_PROJECT_DIR:-$PWD}/.spec-drift/<issue>/triage-verdict.json` | agree 確認時 |
| allowlist policy | `references/apply-gate-policy.md` | G1-G5/hash/validator 時 |
| target files | `${CLAUDE_PROJECT_DIR:-$PWD}` を起点に解決した各 `target_path` | Edit/post-image/validator 時 |

### 3.2 外部ツール / API
- `ISSUE` に対象 issue の識別子を設定し、次を実行する。Python 3.10 以降と Git を使う。JSON Schema 候補には `jsonschema`、YAML 候補には PyYAML を使う。

```bash
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-rubric-sync.py" \
  --issue "$ISSUE" --target-root "${CLAUDE_PROJECT_DIR:-$PWD}"
```

- スクリプトは隔離した候補を検証し、原本に反映した内容を候補と照合する。成功時だけ実ファイルの SHA-256 と validator 結果を `sync-proposal.json` に記録する。

## Layer 4: 共通ポリシー層

### 4.1 失敗時挙動
- G1-G5 のいずれか fail → **変更 0 件**で停止、status=proposed 据え置き、fail 理由提示 (apply-gate-policy §6 マトリクス準拠)。
- 差分不適用や validator エラー → 候補検証で停止し、実ファイルへの書き込みは開始しない。
- 書き込み中に I/O エラーや証跡の変化を検出した場合、書き込み済みの内容を逆順で復元する。復元できないパスが報告されたら実ファイルと証跡を再確認し、結果を提示する。
- ゴールシーク最大反復: 3。hash drift 時は R2 再 propose へ差し戻す。

### 4.2 観測 / ロギング
- 適用時: sync-proposal.json を applied_verified で再 emit (post hash + validator)。fail 時: 理由のみ提示し artifact は proposed のまま。

### 4.3 セキュリティ
- allowlist 外を Edit しない。secret/PII を差分・validator 出力に含めない。commit/push しない。

## Layer 5: エージェント層 (ゴール駆動の実行主体)

### 5.1 担当 agent
- run-rubric-sync 本体 (inline)。承認の取得・記録は G2 に従い、監査・再導出は C04・C03 の verdict を参照する。

### 5.2 ゴール定義
- 目的: 監査と明示承認を満たした提案だけを allowlist 対象へ限定適用し、実反映を post-image hash と validator で検証済み状態に固定する。
- 背景: proposal-only で close 可能になる穴を塞ぐには実適用と検証の固定が要る。一方で無条件適用は誤反映・破壊のリスクなので、G1-G5と部分適用禁止で fail-closed を担保する。
- 達成ゴール: apply-gate G1-G5を全充足した case で allowlist 対象だけが Edit 適用され、`post_image_sha256` と全 passed の `validator_results` が記録され、status=applied_verified で sync-proposal.json が再 emit されている。未充足 case は変更 0 件で停止している。

### 5.3 完了チェックリスト (ゴール到達の停止条件)
- [ ] G1: C04 `verdict=="PASS"` かつ `proposal_sha256` が sync-proposal container と一致している。
- [ ] G2: container の `approval.granted==true` で、`by`/`evidence` に承認者と対象提案への回答が記録されている。
- [ ] G3: 全 `proposals[].target_path` が allowlist glob に一致している。
- [ ] G4: 各 proposal の適用直前の実ファイル sha256 が `proposals[].pre_image_sha256` と一致している。
- [ ] G5: C03 `triage-verdict.agree==true` かつ `diff_sha256` が triage-report と一致している。
- [ ] Layer 3 の適用スクリプトが exit 0 を返し、全対象を適用した証跡を出した。
- [ ] 適用後の各 `proposals[].post_image_sha256` を算出し非 null で記録している。
- [ ] 各 `proposals[].validator_results` を 1 件以上記録し、全 `passed==true` である (でなければ applied_verified にしない)。
- [ ] container status=`applied_verified` で sync-proposal.json を再 emit し schema 検証を通過している。
- [ ] 未充足 case は変更 0 件・status=proposed 据え置きで、fail 理由を提示している (commit/PR/close していない)。

### 5.4 実行方式
- 固定手順を持たない (l5-contract v2.0.0)。5.2/5.3 を唯一の指針に、現状評価 → 立案 → 実行 → 検証 → アンカー記録 → 全項目充足まで反復 (6 ステップ・Step 5=Anchor。上限: Layer 4 最大反復)。
- 決定論操作 (hash 再計算・allowlist 照合・validator・schema 検証) は Layer 3 に従い、意味判断 (承認証跡の妥当性など) のみ LLM。
- 対象提案の承認が未記録の場合は G2 に従う。ほかの適用条件を満たせない場合は対象ファイルを変更せず停止する。

## Layer 6: オーケストレーション層 (ゴールシーク制御)

### 6.1 上位 skill との接続
- 呼び出し元: run-rubric-sync (R3)。上位は C06 command (C01/C03 一致 → R2 propose → C04 audit → 承認 → R3 apply → C10 検証)。
- 後続 phase: C10 (check-triage-complete.py) が applied_verified を close ゲートで消費、C07 hook が close を制御。

### 6.2 ハンドオフ / 並列性
- 直列: applied_verified な sync-proposal.json を C10/C07 の入力へ接続。
- goal-seek fork=subagent: 検証 (post hash/validator) は Task で subagent へ委譲可 (親へは検証結果のみ返す)。

## Layer 7: UI / 提示層

### 7.1 ユーザー提示形式
- 適用時: 適用 target・post hash・validator 結果の要約。fail 時: どの条件で止まったか (apply-gate-policy §6 のどの行か) を明示。

### 7.2 言語
- 本文: 日本語 (パラメーター名/JSON キーは英語のまま)。

---

## 出力指示

対象提案への明示承認を G2 に従って記録し、Layer 3 の適用スクリプトを呼ぶ。成功時はスクリプトが出した `applied_verified` の証跡と対象ごとの post-image SHA-256 を報告する。失敗時はスクリプトの停止理由と、該当する場合は復元未完了のパスを報告する。commit/PR/issue close は行わない。
