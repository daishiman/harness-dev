# skills

`skills` は、Claude Code・Codex・Antigravity・Grok を強化する **plugin 群** (機能拡張パッケージ) です。各製品に「スキルを作る」「品質を検査する」「非エンジニアからヒアリングする」といった能力を後から追加できます。

> **plugin (プラグイン)**: Claude Code・Codex・Antigravity・Grok の本体を書き換えずに、後から機能を足すための小さな部品。スマートフォンアプリのようなものと考えてください。

---

## このドキュメントの読み方

- **入れたい方** → [Part 1: 導入](#part-1-導入)
- **API キーを設定したい方** → [Part 2: API キーの安全な保存 (Keychain)](#part-2-api-キーの安全な保存-keychain)
- **どの plugin を入れるか迷う方** → [Part 3: plugin 一覧と役割](#part-3-plugin-一覧と役割)
- **plugin の中身を理解したい方** → [Part 4: plugin の仕組み](#part-4-plugin-の仕組み)

---

# Part 1: 導入

この Part が導入手順の正本です。各 plugin の README には、その plugin だけを入れる最小のコマンドと、ここへのリンクだけを置きます。

> **marketplace (マーケットプレイス)**: plugin が並んでいるお店のような場所。この repo には目録 (marketplace) が 3 つあり、載っている plugin が違います。

## 入口を選ぶ

| 目録 | ファイル | 名前 | 載っている plugin | clone |
|---|---|---|---|---|
| Claude Code の公開目録 | `.claude-plugin/marketplace.json` | `skills` | [一覧](#part-3-plugin-一覧と役割)で「公開」が ○ のもの | 不要 |
| Claude Code のローカル目録 | `marketplaces/local/.claude-plugin/marketplace.json` | `harness-local` | 全 plugin | 必要 |
| Codex の目録 | `.agents/plugins/marketplace.json` | `harness-dev` | 全 plugin | Git から入れるなら不要 |

Grok と Antigravity は目録を使わず、plugin のディレクトリを直接入れます。

| 製品 | clone なしで入れる | clone から入れる |
|---|---|---|
| Claude Code | [公開目録から](#claude-code-公開目録から入れる) | [全 plugin を一括で](#clone-から全-plugin-を入れる) |
| Codex | [Git の目録から](#codex) | [全 plugin を一括で](#clone-から全-plugin-を入れる) |
| Grok | 未確認 | [全 plugin を一括で](#clone-から全-plugin-を入れる)、または [1 件ずつ](#grok) |
| Antigravity | 未確認 | [1 件・全件・bundle](#antigravity) |

公開目録に載らない plugin (一覧で「公開」が — のもの) は、開発用の前提や個人の素材を含むため、`references/package-contract.json` で `distribution.distributable: false` を宣言しています。これを `.claude-plugin/marketplace.json` に書くと `scripts/validate-plugin-completeness.py` が止めます。

## Claude Code: 公開目録から入れる

`claude --version` が動く環境が要ります。入っていなければ <https://docs.claude.com/claude-code/setup> を参照してください。

Claude Code のセッションで目録を足します。

```text
/plugin marketplace add daishiman/harness-dev
```

`marketplace add` に渡すのは **リポジトリ名** `daishiman/harness-dev`、`install` の `@` の後ろに付けるのは **目録の名前** `skills` (`.claude-plugin/marketplace.json` の `name`) です。`/plugin marketplace list` に `skills` が出れば足せています。

まずは最小構成 (やりたいことを Skill にする入口) から入れます。

```text
/plugin install skill-intake@skills
```

品質の検査も使うなら、governance (運用検査) を足します。

```text
/plugin install skill-governance-config@skills
/plugin install skill-governance-lint@skills
/plugin install skill-governance-hooks@skills
```

公開目録に載る plugin を clone からまとめて入れるには、`.claude-plugin/bundles.json` にある **bundle** の名前を `--bundle` で指定します。`skills-full` は配布対象をまとめた構成、`skills-intake` は `skill-intake` と、それが使う `skill-governance-adapters`・`skill-governance-secrets` です。

```bash
git clone https://github.com/daishiman/harness-dev.git
python3 /absolute/path/to/harness-dev/plugins/harness-creator/scripts/install-local-plugins.py \
  --bundle skills-full --platform claude
```

Claude Code で bundle を入れると ID は `<name>@harness-local` になります。選ばれた plugin が `@skills` など別の目録から導入済みなら、共通入口は `conflicting_plugin_ids` を返して全製品への導入を中断します。利用者が既存の導入を整理してから再実行します。リポジトリの設定も続けて同期する場合は、`PLATFORMS=claude bash /absolute/path/to/harness-dev/scripts/install-bundle.sh skills-full` を使えます。

## clone から全 plugin を入れる

clone の中の全 plugin を、PATH に CLI がある製品 (Claude Code・Codex・Grok・Antigravity) へまとめて入れます。スクリプトは自分の置き場所から repo の root を決めるので、どのディレクトリから実行しても同じです。

```bash
git clone https://github.com/daishiman/harness-dev.git
python3 /absolute/path/to/harness-dev/plugins/harness-creator/scripts/install-local-plugins.py --all
```

- `--all`、`--plugin <plugin-name>` (繰り返し可)、`--bundle <bundle-name>` のどれか 1 種類を選びます。導入状態だけを確かめるには `--check` を足します。
- CLI が無い製品は receipt の `skipped_platforms` に理由とともに載ります。特定の製品を必須にするなら `--platform claude,codex,grok,antigravity` から必要な製品をカンマで並べます。PATH 外の `agy` は `--agy /absolute/path/to/agy` で指定できます。隔離導入には製品に対応する `--claude-config-dir`、`--codex-home`、`--grok-home`、`--antigravity-home` を使います。Antigravity は専用の環境変数がないため、観測した挙動に基づき agy を呼ぶときだけ `HOME` を変更します。
- Grok には、`--trust-grok` を付けたときだけ入れます。付けなければ Grok には何も書かず、実行すべきコマンドを示して止まります。選んだ plugin の hooks・MCP・skill を確かめてから付けてください。

| 製品 | 登録する目録の root | 入る範囲と、実際に読まれる中身 |
|---|---|---|
| Claude Code | `<repo>/marketplaces/local` (`harness-local`) | user scope / cache への `copy` |
| Codex (clone から) | `<repo>` (`harness-dev`) | user-global / clone を直接読む `live-source` |
| Codex (Git ref から) | `daishiman/harness-dev` (`harness-dev`) | user-global / CLI が管理する `git-snapshot` |
| Grok | なし (plugin のディレクトリを直接指定。Claude Code 用の `.claude-plugin/` を読む) | user-global (`${GROK_HOME:-~/.grok}`) / 導入時点の `copy` |
| Antigravity | なし (Antigravity 用配布物を生成) | user (`<--antigravity-home または ~>/.gemini/config/plugins`) / 導入時点の `copy` |

receipt の `status=verified` は `--check` で対象の導入を照合したことを示します。Antigravity では名前・版・配布物と導入先の digest を照合し、有効化とフックの信頼は `activation` に `pending_user_gate` として残します。`status=pending_user_gate` (exit 1) の場合は、`next_action` と、該当する競合 ID・同名の有効化状況・Grok の信頼状態を確認してください。

Claude Code へ手で入れるときは、ローカル目録を足してから `@harness-local` で入れます。scope は全 project から見える `user` にします。

```bash
claude plugin marketplace add /absolute/path/to/harness-dev/marketplaces/local
claude plugin install <plugin-name>@harness-local --scope user
```

**Claude Code への install は copy です。** 中身は `~/.claude/plugins/cache/harness-local/<name>/<version>/` へ写されるため、clone を編集しても入れたものには届きません。届けるには、plugin の `version` を上げ、目録を作り直してから、同じ helper をもう一度実行します (Claude Code は目録と plugin を update し、Codex は登録と install をやり直して確かめます)。

```bash
python3 scripts/build-local-marketplace.py --check   # 目録がずれていれば exit 1
python3 scripts/build-local-marketplace.py           # 目録を作り直す
python3 /absolute/path/to/harness-dev/plugins/harness-creator/scripts/install-local-plugins.py --all
```

`make lint` がこの `--check` を実行するため、作り直し忘れは CI で赤くなります。

## Codex

Git の目録から入れるなら clone は要りません。`main` に merge 済みの plugin が入ります (codex-cli 0.165.0 の `codex plugin --help` で確かめた形)。

```bash
codex plugin marketplace add daishiman/harness-dev --ref main
codex plugin add <plugin-name>@harness-dev
```

clone があれば、同じ登録と install を実行し、installed・enabled・実行した CLI・manifest の version・runtime の置き場を receipt で確かめる helper も使えます。`--source` に clone の絶対パスを渡すと、Git の snapshot ではなく clone を直接読みます。

```bash
python3 /absolute/path/to/harness-dev/plugins/harness-creator/scripts/install-codex-plugin.py \
  --source daishiman/harness-dev --ref main --plugin <plugin-name>
```

hook は install とは別に trust が要ります。`/hooks` か Plugins 画面で中身を確かめて trust し、新しい thread で使います。CLI に `codex plugin add` が無いときは、`codex plugin marketplace add` で目録だけを足し、ChatGPT desktop の Plugins Directory から入れます。

## Grok

clone の plugin のディレクトリを直接入れます。Grok は Claude Code 用の `.claude-plugin/` をそのまま読みます (grok 1.0.97 の `grok plugin --help` で確かめた形)。

```bash
grok plugin validate /absolute/path/to/harness-dev/plugins/<plugin-name>
grok plugin install /absolute/path/to/harness-dev/plugins/<plugin-name>
```

`--trust` を付けなければ、入れる前に信頼の確認が出ます。hook と MCP は信頼した plugin でしか動きません。install は導入時点の copy で、symlink は落ちます。`grok plugin update` は clone から入れたものを更新しないため、中身が変わった plugin は `grok plugin uninstall <plugin-name> --keep-data` してから入れ直します。Git から直接入れる手順は、この repo では確かめていません (未確認)。

## Antigravity

Antigravity CLI (`agy`) と Python 3.10 以上を使います。共通の入口で対象を選ぶと、依存順に配布物を作り、厳格検証を通ったものを導入します。

```bash
HARNESS_REPO_ROOT="/absolute/path/to/harness-dev"
python3 "$HARNESS_REPO_ROOT/plugins/harness-creator/scripts/install-local-plugins.py" \
  --platform antigravity --bundle skills-intake
python3 "$HARNESS_REPO_ROOT/plugins/harness-creator/scripts/install-local-plugins.py" \
  --platform antigravity --bundle skills-intake --check
```

1 件なら `--plugin <name>`、全件なら `--all` で対象を選びます。全件の配布物を作るコマンドは `sync-plugin-platforms.py --all --antigravity --apply` です。フックを持つ plugin には Antigravity 用の `.antigravity-plugin/hooks.json` が必要です。導入後は利用者が有効化とフックの信頼を判断します。[4 製品向けの配布手順](plugins/harness-creator/references/antigravity-packaging.md) と [Google Antigravity のプラグイン仕様](https://antigravity.google/docs/build-plugins/)

## 動作確認

Claude Code のセッションで次を打ち、補完に出て実行が始まれば成功です。始まったら、キャンセル (`Ctrl-C` か「やめる」と返答) して構いません。Codex では同じ skill を `$run-skill-intake` のように `$` を付けて呼びます。

```text
/skill-intake:run-skill-intake
```

## 更新と削除

```text
# 公開目録
/plugin marketplace update skills
/plugin update skill-intake@skills
/plugin uninstall skill-intake@skills
/plugin marketplace remove skills

# ローカル目録 (clone を git pull し、上の手順で目録を作り直したあと)
/plugin marketplace update harness-local
```

Codex は `codex plugin marketplace upgrade harness-dev` で Git の snapshot を取り直し、`codex plugin remove <plugin-name>@harness-dev` で外します。Grok は `grok plugin uninstall <plugin-name>` で外します。

## トラブルシュート

| 症状 | 対処 |
|---|---|
| `/plugin` コマンドが効かない | Claude Code の版が古い可能性。`claude --version` を確かめて最新にする |
| `marketplace add` で `not found` | リポジトリ名を確かめる。`daishiman/harness-dev` が正しい (旧名 `manju/skills` はありません) |
| `install` で `authentication failed` | `gh auth login` でログインする。このリポジトリは public です |
| PR を merge したのに新しい plugin が出てこない | `/plugin marketplace update skills` で目録を取り直す。それでも出なければ公開目録に載らない plugin なので、[一覧](#part-3-plugin-一覧と役割)を見て [clone から](#clone-から全-plugin-を入れる) 入れる |
| Skill が補完に出ない | `/plugin list` で `installed` か確かめ、無ければ入れ直す |
| `source: Invalid input` で install に失敗する | `marketplaces/local/plugins` の symlink が壊れている。`python3 scripts/build-local-marketplace.py` を実行し直す |
| clone を編集したのに Claude Code 側が古い | `version` を上げ、目録を作り直して helper を実行し直す ([clone から全 plugin を入れる](#clone-から全-plugin-を入れる)) |
| Codex で変更が見えない | receipt の `artifact_mode` と `runtime_path` を確かめる。clone からなら `live-source`、Git からなら merge 済みの ref の `git-snapshot` を入れ直す |

---

# Part 2: API キーの安全な保存 (Keychain)

`skill-intake` plugin など、外部サービス (Notion 等) を呼ぶ plugin は **API キー (秘密の合言葉)** が必要です。

skills では API キーを **コード・ファイル・環境変数に書かず、Mac の Keychain (キーチェーン) に保存**する方針を取っています。

> **Keychain (キーチェーン)**: Mac に標準で入っている、パスワードや秘密情報を安全に保管してくれる金庫のような仕組み。Safari のパスワード保存にも使われています。

## なぜ Keychain を使うのか?

- `.env` ファイルや環境変数に書くと **間違って git に commit してしまう**事故が起きやすい
- Keychain は OS レベルで暗号化されており、他人が覗けない
- Mac ログイン中だけ取り出せるので、自動で守られる

## Step 1: Keychain に API キーを登録する

例として Notion の API キー (Internal Integration Token) を登録します。Mac のターミナルで実行:

```bash
security add-generic-password \
  -s "notion-api-key.skills" \
  -a "skills" \
  -w "ntn_xxxxxxxxxxxxxxxxxxx" \
  -U
```

- `-s` … サービス名 (=Keychain 内の項目名。plugin が読みに行く名前)
- `-a` … アカウント名 (=どの用途で使うかの区別)
- `-w` … 実際の API キー (この値だけは秘密に)
- `-U` … 既にあれば更新

> 💡 上のコマンドは履歴に API キーが残ります。`-w` を省略するとターミナルが対話的にキーを聞いてくれるので、その方が安全です。

## Step 2: 登録できたか確認

```bash
security find-generic-password -s "notion-api-key.skills" -a "skills" >/dev/null
```

終了コードが `0` なら登録成功。API キー本体は表示しません。

## Step 3: plugin が読みに行くサービス名

各 plugin が期待する Keychain のサービス名は以下です。**この名前で登録してください。**

| plugin | サービス名 (-s) | アカウント名 (-a) | 用途 |
|---|---|---|---|
| `skill-intake` | `notion-api-key.skills` | `skills` | Notion ページ作成 |

このリポジトリでは `.notion-config.json` の `keychain_service` / `keychain_account` が正本です。

## 環境変数で上書きしたい場合

CI など Keychain が使えない環境では、以下の環境変数で上書きできます。

```bash
export NOTION_CONFIG_PATH="/path/to/.notion-config.json"
```

通常の利用では上書き不要です。

---

# Part 3: plugin 一覧と役割

`plugins/` にある全 plugin です。「公開」が ○ のものは Claude Code の公開目録 (`skills`) に載り、clone なしで入ります。— のものは clone から入れます ([Part 1](#part-1-導入))。説明は各 plugin の `.claude-plugin/plugin.json` の `description` を短くしたものです。この表の名前と ○ の付き方は、`tests/test_readme_plugin_list.py` が目録と突き合わせます。

## 作る・聞き取る

| plugin | 公開 | 役割 |
|---|---|---|
| [harness-creator](plugins/harness-creator/) | — | スキルやハーネスを作り・直し・評価し、Claude Code・Codex・Antigravity・Grok 向けに配る |
| [prompt-creator](plugins/prompt-creator/) | — | SubAgent 向けのプロンプトを 7 層構造で作り・直す |
| [plugin-dev-planner](plugins/plugin-dev-planner/) | — | プラグインの構想を、index と 13 フェーズのファイルと部品一覧に分解して計画する |
| [skill-intake](plugins/skill-intake/) | ○ | 非エンジニアからヒアリングし、Markdown と JSON と Notion ページにまとめる |

## 運用検査 (skill-governance-*)

Skill の **品質を機械的に検査する仕組み** です。

| plugin | 公開 | 役割 |
|---|---|---|
| [skill-governance-config](plugins/skill-governance-config/) | ○ | rubric の重みや lint の閾値など、governance の共有設定の正本 |
| [skill-governance-lint](plugins/skill-governance-lint/) | ○ | skill・frontmatter・重複などの lint 群。CI と build 前の検査で使う |
| [skill-governance-hooks](plugins/skill-governance-hooks/) | ○ | Claude Code の hook event に結び付ける品質ゲート |
| [skill-governance-automation](plugins/skill-governance-automation/) | ○ | スキル一覧と未対応の要望の集計、定期の監査ジョブ |
| [skill-governance-adapters](plugins/skill-governance-adapters/) | ○ | Notion・GitHub Actions・VS Code など外部との橋渡し |
| [skill-governance-migration](plugins/skill-governance-migration/) | ○ | 古いスキル構造を今の形へ移す helper |
| [skill-governance-secrets](plugins/skill-governance-secrets/) | ○ | macOS Keychain と環境変数から token を安全に取り出す helper |

> **rubric (ルーブリック)**: 採点表のこと。「ここまでできたら 80 点」のように、Skill が良いか悪いかを数値化する物差し。
>
> **lint (リント)**: 自動チェックツールのこと。「ファイル名のルールが守られているか」「文字数が長すぎないか」を機械的に確認します。
>
> **hook (フック)**: 特定のタイミング (ファイルを変更したとき・コミットしようとしたときなど) に自動で走るスクリプト。

## 仕様と開発計画

| plugin | 公開 | 役割 |
|---|---|---|
| [system-spec-harness](plugins/system-spec-harness/) | ○ | カテゴリ×プラットフォームの網羅表と公式の出典でシステム仕様書を作り、完成度を別に評価する |
| [extract-system-blueprint](plugins/extract-system-blueprint/) | ○ | 参考システムの公開 URL を低負荷で調べ、観測した事実・根拠つきの推測・欠けた点を分けたブループリントを作る |
| [system-dev-planner](plugins/system-dev-planner/) | ○ | 確定した dev-graph の feature を、13 の実行タスクに分解する |
| [dev-graph](plugins/dev-graph/) | ○ | ローカルの task graph と Markdown を正本に、feature の進行・tracker への投影・複数 worktree の実行を管理する |
| [spec-drift-guardian](plugins/spec-drift-guardian/) | ○ | 検知済みの spec-drift の影響を仕分け、rubric・schema・template の更新案を出し、close の前に漏れを止める |

## 資料をつくる

| plugin | 公開 | 役割 |
|---|---|---|
| [slide-report-generator](plugins/slide-report-generator/) | ○ | スライドとレポートの 2 モードで、図解つきの資料を作る |
| [guide-doc-generator](plugins/guide-doc-generator/) | ○ | 初心者向けのレクチャーや導入ガイドを、外部に依存しない 1 枚の HTML として構成データから作る |
| [system-briefing-book](plugins/system-briefing-book/) | ○ | 業務システムの打ち合わせ資料 (ヒアリング結果・要件定義書・仕様書・画面ボード・まとめ HTML) を作り、打ち合わせ後に版を上げる |
| [contract-generator](plugins/contract-generator/) | ○ | 業務委託契約書を、台帳と Drive のひな形から下書き・確定・ひな形の追従の 3 段で作る |
| [flyer-studio](plugins/flyer-studio/) | — | チラシの診断・制作・別担当による評価・知見の還元を、参照指針と印刷検査でつなぐ |

## 個人向け

| plugin | 公開 | 役割 |
|---|---|---|
| [ubm-goal-setting](plugins/ubm-goal-setting/) | — | 目標設定・日次ジャーナル・挑戦宣言・YouTube の取り込み・ナレッジを使う相談 |
| [x-longpost-creator](plugins/x-longpost-creator/) | — | キャッチコピーとメモ (または文字起こし) から X の長文投稿と短文投稿を作る |

## どれを入れるべきか?

- **やりたいことを Skill にする入口だけ試したい** → `skill-intake` (公開目録)
- **Skill を自分で作りたい** → `harness-creator`。AI への指示文も作るなら `prompt-creator` を足す (どちらも clone から)
- **チームで使う・品質を保ちたい** → `skill-governance-config` / `skill-governance-lint` / `skill-governance-hooks`
- **業務システムの打ち合わせ資料を作りたい** → `system-briefing-book`
- **チラシ (印刷用 PDF・画像) を作りたい・既存のチラシを直したい** → `flyer-studio` (写真やロゴなど個人の素材を含むため、clone から)
- **公開目録の plugin をまとめて試したい** → bundle `skills-full`
- **全部入れたい** → [clone から全 plugin を入れる](#clone-から全-plugin-を入れる)

---

# Part 4: plugin の仕組み

ここからは「plugin がどう動いているか」を知りたい方向けの解説です。インストールだけしたい方は読み飛ばして OK です。

## 4.1 plugin に入っている 4 つの部品

1 つの plugin の中には、以下の 4 種類の部品を入れることができます。Claude Code はそれぞれを別の方法で利用します。

| 部品 | 役割 | 利用方法 |
|---|---|---|
| **Skill (スキル)** | 作業手順書 + 知識資料 | `/harness-creator:run-build-skill` のようにスラッシュコマンドで呼ぶ。または AI が自動で発火条件を見て呼ぶ |
| **SubAgent (サブエージェント)** | 独立した別 AI として動く専門家 | Skill から呼ばれて、別の文脈で 1 つの仕事だけをこなす |
| **Hook (フック)** | 特定タイミングで自動実行されるスクリプト | ユーザーが直接呼ばない。「保存したら走る」「コマンド前に走る」など |
| **Slash Command (スラッシュコマンド)** | `/コマンド名` で呼べるショートカット | ユーザーが直接タイプする |

> **SubAgent (サブエージェント)**: 親 AI とは別の文脈で動く子分 AI。先入観を避けたいとき (例: 自分が書いた文章を客観的にレビューするとき) に使います。

### Skill とは具体的に何か?

Skill は **1 つのフォルダ** で、中に以下のような構造を持ちます。

```
plugins/harness-creator/skills/run-build-skill/
├── SKILL.md           ← 必須。何のスキルか、いつ呼ぶか、手順を書く
├── references/        ← 補助資料 (長い仕様書や採点表)
│   ├── resource-map.yaml  ← 補助資料の索引
│   └── ...
├── scripts/           ← Python スクリプト (機械的処理を担当)
└── prompts/           ← AI に渡す指示文の雛形
```

`SKILL.md` の冒頭には **frontmatter (フロントマター)** という設定欄があり、ここで「いつ Claude が自動でこのスキルを呼ぶか」を宣言します。

```yaml
---
name: run-build-skill
description: 新規スキルを作りたいとき、既存スキルを更新したいときに使う。
kind: run
---
```

### SubAgent とは?

SubAgent は **plugin の `agents/` フォルダに `.md` ファイル 1 つ**として置かれます。

```
plugins/skill-intake/agents/skill-intake-purpose-excavator.md
```

Claude Codeでは、呼ばれると **新しい AI 文脈** で起動し、親の会話履歴を引きずらない状態で
1つの仕事をします。Codexでは同じ利用目的へ到達できるSkillをcapability registryに明示し、
元Agentの責務・入力・出力を失わない形で委譲します。

### Hook とは?

Hook は **plugin の `hooks/` フォルダ**にスクリプトとして置かれ、配布用の
`hooks/hooks.json` で「いつ走らせるか」を定義します。Claude Codeはこの標準pathを自動loadするため
manifestへ重ねて書かず、Codex manifestだけが同じファイルを明示参照します。projectの
`settings.json`にも同じhookを重複登録しません。

```
plugins/skill-intake/hooks/pre-publish-secret-scrub.sh
```

例: 「Notion に公開する直前に、API キーが文章に混じっていないか自動チェック」など。

#### Hook を退役・移動するとき

起動済みの Claude Code セッションは、開始時に読んだ `hooks.json` のコマンドでその時点のファイルを起動します。そこで使っているスクリプトを削除すると、起動エラーの終了コードによってツールの実行やターンの終了が止まることがあります。

退役検査は Claude Code・Codex のフック設定と `.antigravity-plugin/hooks.json` を確認します。フックのスクリプトはプラグイン内の `.py` または `.sh` のパスとして command に記載します。Antigravity の橋渡しは配布時の正本と、引数で渡すフックのパスの両方を確認します。

1. 現行の `hooks.json` から旧パスを外します。移動の場合は新しいパスを登録します。
2. 旧パスには `# retired-hook: since=YYYY-MM-DD replaced_by=<プラグイン内の相対パス|none>` を先頭に書いた退役ファイルを置きます。退役ファイルは BOM なしの UTF-8 と LF で保存します。shebang は Python が `#!/usr/bin/env python3`、シェルが `#!/bin/sh` です。シェルと直接起動する Python では必須です。shebang を付ける場合はその直後に退役印を置き、旧パスの実行権限を引き継ぎます。
3. 廃止する場合は `replaced_by=none` とし、標準入力を読み切って終了コード 0 を返します。移動する場合はプラグインのルートからの新パスを `replaced_by` に書き、標準入力と引数をそのまま渡し、終了コードを引き継ぎます。Python の移動先は `-I` で起動します。Windows では `subprocess.run` で終了を待ち、その他の環境では `os.execv` を使います。シェルは `exec` を使います。保護を担うフックの移動には必ず転送を使います。処理の雛形は `scripts/validate-hook-retirement.py` にあります。
4. `python3 -I scripts/validate-hook-retirement.py --base origin/main --worktree` で基準の配布版と照合します。削除できるのは、基準 ref の第一親履歴に退役ファイルが入ってから 30 日が経過した後です。削除の検査には基準 ref の完全な履歴が必要です。`since` には退役作業の日付（UTC）を記録します。

退役判定の実装を変えたら、同じスクリプトの `--sync-projections` で単独配布先に反映し、`--check-projections` で一致を確認します。

### Slash Command とは?

`/intake` のように打つだけで Skill を起動するClaude Codeのショートカット。**plugin の
`commands/` フォルダ**に置かれます。Codexでは同じ操作を行うSkill入口を提供します。

```
plugins/skill-intake/commands/intake.md
```

## 4.2 plugin の最小構造

新しい plugin を作るなら、最低限以下があれば動きます。

```
plugins/my-plugin/
├── .claude-plugin/
│   └── plugin.json    ← Claude Code manifest
├── .codex-plugin/
│   └── plugin.json    ← Codex manifest（共通metadataはClaude側と一致）
├── skills/            ← Skill 群を置く (任意)
├── agents/            ← SubAgent を置く (任意)
├── hooks/             ← Hook を置く (任意)
├── commands/          ← Claude Code Slash Command (任意)
└── package-contract.json ← 依存関係・能力対応・意図的省略の契約
```

`plugin.json` の例:

```json
{
  "name": "my-plugin",
  "version": "1.0.0",
  "description": "私の作業を自動化する plugin"
}
```

## 4.3 marketplace にどう登録されているか

Claude Codeの公開目録はリポジトリ直下の`.claude-plugin/marketplace.json`、Codexの目録は
`.agents/plugins/marketplace.json`です。全 plugin を載せる Claude Code のローカル目録は
`marketplaces/local/.claude-plugin/marketplace.json`に生成します。

```json
{
  "name": "skills",
  "plugins": [
    {"name": "skill-intake",  "source": "./plugins/skill-intake"},
    {"name": "contract-generator", "source": "./plugins/contract-generator"}
  ]
}
```

Claude Codeは`/plugin marketplace add daishiman/harness-dev`で公開目録を読み、実体をcacheへ
copyします。Codexはrepository rootまたはGit refをmarketplaceとして登録し、localではsourceを
直接、GitではCLIが管理するsnapshotを読みます。

## 4.4 `.claude/` と `~/.claude/` の役割

インストール後、ファイルがどこに置かれるかを整理します。

| 場所 | 中身 | 性質 |
|---|---|---|
| `plugins/<plugin>/` (リポジトリ内) | plugin の **正本** (オリジナル) | これが本物 |
| `~/.claude/plugins/...` (ホームディレクトリ) | Claude Code が自動で保持するキャッシュ | 自動管理、編集しない |
| Codex CLIが返す`runtime_path` | Codexが実際に読むplugin root | local=`live-source`、Git=`git-snapshot` |
| `<repo>/.claude/skills/...` | 開発用の **派生 (symlink)** | `plugins/` の正本へのショートカット |
| `.claude/aidd-agent-kit.manifest` に載った `.claude/` `.agents/` `.codex/` 配下 | 外部キット aidd-agent-kit が置く **実ファイル** | キットのインストーラが管理。ハーネスの skill lint は対象外 (symlink 経由の投影は除外しない) |

> **symlink (シンボリックリンク)**: ファイルの近道。実体は別の場所にあり、symlink はその場所を指すだけ。Windows のショートカットや、Mac の Finder の「エイリアス」と似た仕組み。

### なぜ symlink を使うのか?

リポジトリ内では `plugins/` が正本ですが、Claude Code は本来 `~/.claude/` 配下しか見ないため、**開発中の plugin を即座に試す**には `.claude/skills/` 等にコピーする必要があります。コピーだと差分管理が大変なので、symlink で「`.claude/skills/run-foo` は実は `plugins/.../run-foo` を指している」とすることで、片方を編集すれば両方反映される仕組みにしています。

利用者として `/plugin install` で入れる場合、symlink の存在を意識する必要はありません。

## 4.5 scripts / references がホームディレクトリ配下にあるとき

Claude Codeの`/plugin install`では、実体が`~/.claude/plugins/cache/.../`に展開されます。
Codexでは固定のcache pathを仮定せず、CLIが返した実在`runtime_path`を正本として検証します。
どちらもSkillが参照するscriptsやreferencesはplugin root内に閉じるため、**ユーザーが直接触る必要はありません**。

カスタマイズしたい場合のみ、リポジトリを clone してローカルの `plugins/` を編集し、[clone から全 plugin を入れる](#clone-から全-plugin-を入れる) の手順で入れ直します。

## 4.6 plugin が読み込む順番

Claude Code セッション起動時:

1. `~/.claude/settings.json` を読む
2. 登録済 marketplace から `marketplace.json` を読む
3. `installed` 状態の plugin の `plugin.json` を読む
4. 各 plugin の `skills/` / `agents/` / `commands/` / `hooks/` を Claude Code に登録
5. ユーザーが `/コマンド` を打つ、または会話の文脈が Skill の `description` (発火条件) に合致すると起動

---

# Part 5: 参考リンク

## Claude Code 公式

- Plugin 作成: <https://code.claude.com/docs/en/plugins>
- Plugin reference: <https://code.claude.com/docs/en/plugins-reference>
- Marketplace 作成と配布: <https://code.claude.com/docs/en/plugin-marketplaces>
- Plugin の発見とインストール: <https://code.claude.com/docs/en/discover-plugins>

## このリポジトリの設計資料

- 設計思想と詳細仕様: `installers/doc/ClaudeCodeスキルの設計書/` (01〜35章)
- 配布境界の取り決め: `CONVENTIONS.md`

---

# 運用メモ (上級者向け)

- `plugins/` は配布対象の **正本**。
- `installers/doc/`, `eval-log/`, `.claude/` は設計・評価・ローカル運用のためのディレクトリで、配布対象には含まれません。
- pluginのartifact modeに関係なく、plugin rootの外側を`../`で参照しないでください。
- 他 plugin と共有したい共通ファイルは、marketplace 内の sibling plugin として置くか、同一 plugin 内に取り込んでください。
- 依存する sibling plugin を実行時に呼ぶときは、`<plugin root>/..` から場所を推測せず、各 plugin に同梱した
  `scripts/extract-plugin-root.py <name>` で場所を求めてください。install 先 (`<cache>/<marketplace>/<plugin>/<version>/`)
  では `<plugin root>/..` が同じ plugin の別 version 群を指すためです。`scripts/lint-sibling-plugin-paths.py` が検査します。
