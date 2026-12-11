---
name: {{name}}
description: {{trigger1}}とき、{{trigger2}}ときに使う。
disable-model-invocation: false
user-invocable: true
allowed-tools: [Read, Write, Edit, Bash(python3 *)]
kind: {{kind}}
owner: {{owner}}
since: {{date}}
# doc/21 source-traceability
source: {{source_url_or_path}}
source-tier: {{source_tier | default("internal") }}
last-audited: {{last_audited_date}}
audit-trigger: {{audit_trigger | default("quarterly") }}
role_suffix: {{role_suffix}}
# === Hook 統合スキル ===
# 本 skill は Hook と組で運用される。スキル本文は Hook の存在と結果解釈を明示する。
# 設計書10章: 自然言語の禁則ではなく Hook + permissions.deny の二段防御で守る。
#
# 必須 hook (settings.json に登録):
#   PreToolUse:    scripts/hook-{{name}}-guard.py     (静的 deny を補強)
#   PostToolUse:   scripts/hook-{{name}}-validate.py  (副作用後の検査)
#   SubagentStop:  scripts/hook-{{name}}-verify.py    (evaluator JSON 契約)  [evaluator pair時]
#
# 必須 permissions.deny (settings.json):
#   {{deny_rules_list}}
runtime_root_policy: host-skill-path
---

# {{name}}

<!-- runtime-root-contract:v1 -->
## 実行時のルートの決め方

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Code では、プラグインのルートとして `CLAUDE_PLUGIN_ROOT` を使う。
- Codex では、ホストが示したこの `SKILL.md` の絶対パスから上の階層へたどり、プラグインの定義ファイル（`.codex-plugin/plugin.json` か `.claude-plugin/plugin.json`）を持つ最も近い祖先を、論理上の `PLUGIN_ROOT` とする。
- 作業ディレクトリ（`cwd`）からプラグインのルートを推測しない。置き換える前のプレースホルダをそのままシェルへ渡さない。シェルを呼ぶたびに、その中で解決済みの絶対パスを `PLUGIN_ROOT` に入れる。
<!-- /runtime-root-contract:v1 -->

## 目的と出力契約
{{output_contract}}

## Hook Integration Map

| Hook Event | Script | 役割 | exit code 意味 |
|---|---|---|---|
| PreToolUse | hook-{{name}}-guard.py | 文脈次第の危険操作を block | 2=block, 0=pass |
| PostToolUse | hook-{{name}}-validate.py | 副作用後の整合性検査 | 警告のみ (exit 0固定) |
| {{additional_hook_event}} | {{additional_hook_script}} | {{additional_hook_role}} | {{additional_hook_exit}} |

### Hook 競合解決順序（設計書10章§7.2）
1. `permissions.deny` match → 即 BLOCK（hook 評価せず）
2. `PreToolUse` hook 登録順に評価 → 最初の deny/exit 2 で確定
3. `permissions.allow` / ask 判定
4. tool 実行 → `PostToolUse` hook（副作用後検査）

## 境界
{{boundary}}

## 守ること
- 自然言語で「○○してはいけない」と書いて済ませない。**決定論で守れる境界は Hook に移す**
- `permissions.deny` は access control の最終防衛線。Hook 無効化時も deny は効く
- 同イベントに複数 hook を登録しない（登録順依存で読み取り困難になる）
- PostToolUse で「禁止表現」をしない（副作用が出た後の block は意味がない）

## ゴールシーク実行
> 固定手順は書かない。Gate を完了チェックリストとし、配線・検証の手順は AI が都度判断する。詳細は run-build-skill `references/goal-seek-paradigm.md`。

### ゴール
permissions.deny と Hook の二段防御が配線され、危険操作が決定論的に block される状態。

### 完了チェックリスト
- [ ] `settings.json` の `permissions.deny` に禁止 command/path を列挙した（既存 deny を上書きしていない）
- [ ] `scripts/hook-{{name}}-guard.py` / `-validate.py` を配置し settings.json に matcher 付きで登録した
- [ ] dry-run で guard が想定対象に exit 2（block）を返すことを確認した

### ゴールシークループ
{{resource_policy}}

未達 `[ ]` を特定 → 手順を都度生成 → 実行 → チェックリスト再評価 → 全達成まで反復。

### 局面カタログ（順序は都度判断）
- **静的禁止の宣言**: `settings.json` に deny を追加。
  ```json
  { "permissions": { "deny": [{{deny_rules_list}}] } }
  ```
- **Hook 配線**: `scripts/` に hook 実装を置き settings.json の hooks セクションに登録。
- **動作検証 (dry-run)**:
  ```bash
  echo '{"tool":"Write","tool_input":{"file_path":"<禁止対象>"}}' \
    | python3 scripts/hook-{{name}}-guard.py   # exit 2 が返ればOK
  ```

## Gotchas
- **Hook で access 制御だけ書く**: `permissions.deny` を併用しないと hook 設定ミス時に素通り。設計書10章 §7.5 アンチパターン①
- **PostToolUse で禁止表現**: 副作用後の block は不可。`PreToolUse` + `permissions.deny` で前段で止める
- **`disableAllHooks` 想定外**: settings で hooks 無効化されても安全側に倒れるよう、`permissions.deny` を必ず一段目に置く

## Additional Resources
- 設計書 10章 §7 — Hook 競合解決の意思決定フロー
- `plugins/skill-governance-config/config/claude-settings-hooks.json.example` — 公式 hook 配線例
{{additional_resources}}
