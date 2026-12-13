---
description: 名前付きの harness plugin bundle と依存を Claude Code・Codex・Grok・Antigravity へ一括導入する。
argument-hint: "<bundle-name>  例: skills-full / skills-intake"
allowed-tools: Read, Bash
disable-model-invocation: true
name: install-bundle
kind: command
version: 0.1.0
owner: team-platform
since: 2026-05-24
---

# /install-bundle

`$ARGUMENTS` の bundle 名を対象 clone の `.claude-plugin/bundles.json` で照合し、依存を含む対象と導入先の製品を利用者と確認する。

## 振る舞い

1. 導入が明示されたら、対象 clone の `install-local-plugins.py --bundle <名前>` に `--repo-root <clone の絶対パス>` と確認した `--platform` を渡す。Grok は利用者が hook・MCP・skill を読んで信頼すると答えた場合に `--trust-grok` を付ける。
2. 導入が exit 0 の場合だけ C01 `sync-native-surfaces.py --apply` → `--check` を実行する。共通契約 `native-surfaces.toml` が、リポジトリ所有の `.claude/settings.json`、`.codex/hooks.json`、`.codex/config.toml`、`.agents/plugins/marketplace.json` の同期を定める。
3. 導入の receipt と各製品のフックの確認手順を案内する。Antigravity のフックの信頼と有効化は `pending_user_gate` として利用者に引き継ぐ。

## 引数

| 引数 | 説明 |
|---|---|
| `skills-full` | `bundles.json` に列挙された全配布対象 plugin (推奨) |
| `skills-intake` | 非エンジニア向け intake パイプライン (skill-intake + skill-governance-secrets + 共通runtimeのskill-governance-adapters) |

## 失敗時

- 未知の bundle 名は exit 3。clone の `.claude-plugin/bundles.json` にある名前を示す。
- Claude Code に `@skills` など別の目録から同名の plugin が入っていると、導入は全製品で停止する。新しい ID は `@harness-local`。receipt の `conflicting_plugin_ids` と `next_action` を伝え、利用者の判断を待つ。
- 導入が非 0 で終わった場合は receipt の中断点と成功済みの操作を伝える。設定の同期は導入が成功してから行う。
- native settings apply/check が失敗したら、導入済みという事実と設定の照合が未完了という状況を伝え、再試行に `make native-surfaces` を案内する。

## 注意

- 共通の導入ツールが bundle を展開し、各 plugin の依存も対象に含める。Claude Code も同じ目録から公式 `plugin.json.dependencies` の依存を解決する。
- 配布対象の新規 plugin を追加するときは、`bundles.json` の該当 bundle に登録する（リポジトリ直下の検査器 `validate-plugin-completeness.py` の BD-001 で検査する）。非配布の plugin は登録しない（「bundles.json に登録されるのは配布対象 plugin のみ」の項を参照）。
- bundle の導入には対象リポジトリの clone が要る。ターミナルから設定の同期まで行うには `PLATFORMS=<製品のカンマ区切り> scripts/install-bundle.sh <bundle>` を使う。このラッパーも `install-local-plugins.py --bundle` に委ねる。
- bundles.json に登録されるのは配布対象 plugin のみ。harness-creator / prompt-creator 自体は非配布のため、どの bundle にも含まれない (clone 環境では `.claude/` symlink 経由で利用)。
- 通常の外部知能runtimeは `skill-governance-adapters` が単一の `UserPromptSubmit` callerとengine/adapterを配布する。全consumer pluginが公式dependenciesで同providerを宣言し、全標準bundleも同pluginを含むため、個別・bundleの両経路でcallerが有効になる。
- PR 準備では install をやり直さず `make native-surfaces-pr-ready` を使い、repo-owned 設定を apply→check した差分を review 対象に含める。このコマンド自体は commit/push/PR を行わない。
