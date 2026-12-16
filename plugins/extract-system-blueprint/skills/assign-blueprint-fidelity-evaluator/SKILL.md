---
name: assign-blueprint-fidelity-evaluator
description: run-extract-blueprint が生成した章別ブループリントの忠実性を独立 context で評価したいとき、事実/推測区別と粒度と被覆を検証し draft_hash に束縛した PASS/FAIL verdict を呼び出し側のローカル品質ゲートへ渡したいときに使う。
disable-model-invocation: false
user-invocable: false
context: fork
agent: general-purpose
argument-hint: "--draft-dir <absolute path> --verdict-dir <absolute path>"
allowed-tools:
  - Read
  - Bash(python3 *)
  - Grep
  - Glob
kind: assign
prefix: assign
pair: run-extract-blueprint
effect: local-artifact
role_suffix: evaluator
owner: harness maintainers
since: 2026-07-11
version: 0.1.1
output_language: ja
deterministic_checks: [doc-emit.py, mermaid-validate.py, recount-palette-orphans.py, emit-verdict.py]
responsibility_refs:
  - prompts/R1-evaluate.md
schema_refs:
  - schemas/verdict.schema.json
  - ../../schemas/system-blueprint.schema.json
  - ../../schemas/fact-inference-confidence.schema.json
manifest: workflow-manifest.json
feedback_contract: # per-skill 評価基準。content-review verdict の criteria_evaluated と突合
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: 共有決定論ゲート (doc-emit.py --check-screens=C11 / mermaid-validate.py=C10) を C01 draft へ再実行し exit0 を確認し、非共有の recount-palette-orphans.py が観測色 palette 孤児 0 を C11 と独立の走査経路で再計数して一致することを検証する
      verify_by: script
      derived_from: [CL-9]
    - id: OUT1
      loop_scope: outer
      text: 生成物が事実/推測/observation_gap を相互排他で区別し、レンズ由来主張が evidence_refs+confidence で接地し fact へ混入せず、ペルソナ偽装 fact が inference へ落ちており、最小スカフォールド骨子が追加ヒアリングなしで導出できる粒度であることを独立 context の評価が確認し draft_hash 束縛 verdict を発行する
      verify_by: evaluator
      derived_from: [CL-1, CL-2, CL-3, CL-4, CL-5, CL-6, CL-7, CL-8, CL-10]
source: installers/doc/ClaudeCodeスキルの設計書/
source-tier: internal
last-audited: 2026-12-15
audit-trigger: quarterly
runtime_root_policy: host-skill-path
---

# assign-blueprint-fidelity-evaluator

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持ち、その `name` が `extract-system-blueprint` である祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に、呼び出し側から受け取った receipt ディレクトリの absolute path を `ESB_VERDICT_DIR` に設定する。`ESB_VERDICT_DIR` が未設定か相対 path のまま `emit-verdict.py` を呼ばない (cwd 相対の `.esb-verdict` は、呼び出し側が receipt を読む場所とずれうる)。
- `prompts/` 配下はこのowner Skill契約を継承する。
- Claude Code では `Skill` ツールに `args="--draft-dir <draft-dir の absolute path> --verdict-dir <receipt ディレクトリの absolute path>"` を渡してこの skill を起動すると、frontmatter の `context: fork` により独立 context で評価が走る。Bash の export は次の shell へ残らないので、子は `--verdict-dir` の値を各 shell invocation の `ESB_VERDICT_DIR` に設定する。fork の子は背景で走ることがあるため、呼び出し側は完了通知を受けてから verdict receipt を読む。
- ほかの製品では、呼び出し側が子へ渡すのはこの `SKILL.md` の absolute path、`--draft-dir` の absolute path、解決済みの absolute `ESB_VERDICT_DIR` の 3 つだけで、親の会話は渡さない。評価指示は「`<SKILL.md の absolute path>` を読んでその手順で `<draft-dir>` を評価し、verdict receipt を `<ESB_VERDICT_DIR>` へ書く」とし、子は `SKILL.md` と `prompts/R1-evaluate.md` を自分で読む。どの製品でも子の完了を待ってから verdict receipt を読む。
- Codex・Antigravity・Grok で子を起こす具体的な経路は「製品別の起動経路」節に置く。

> extract-system-blueprint plugin の忠実性評価器 (L1 assign skill)。`run-extract-blueprint` (C01) が生成した章別ブループリント draft を独立 context で評価し、`draft_hash` に束縛した verdict (PASS/FAIL) を発行する。呼び出し側の受入判定は「ハンドオフ」を参照する。パス解決は Runtime root contract の `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}` 起点。

## Purpose & Output Contract

C01 draft (中身は下の「入力」) を入力に、生成者と同一 context の自己評価では見落とす **事実/推測の混同・粒度不足・被覆漏れ・レンズ主張の overfit・ペルソナ偽装** を独立に検出し、`draft_hash` に束縛した verdict を返す。評価中は生成物を読み取り専用とし、指摘は verdict の findings に記録する。

**入力**: C01 draft ディレクトリ (`--draft-dir`)。`blueprint.json` (正本抽出。低負荷 policy の証跡 `request_ledger` を含む) / 章別 md / 5 種 Mermaid / (取得された場合) 画面別 screenshot PNG・layout/overlay/annotated SVG / `design-tokens.json` / `site-coverage-manifest.json` / `sink-status.json` (draft_hash 保持) を含む。
**出力**:
- `$ESB_VERDICT_DIR/<draft_hash>.verdict.json` (`ESB_VERDICT_DIR` は Runtime root contract で設定した absolute path) … `verdict ∈ {PASS, FAIL}` + `draft_hash` + `findings[]` (該当箇所 loc + 理由 + severity) + `observation_completeness` + `load_policy_result` + `gate_results` + `recount` + `reconstruction`。
- 標準出力に verdict サマリ (日本語本文・JSON キー/enum は原文)。
- 書込範囲 (`effect: local-artifact`): 上の receipt 1 本だけ。draft-dir・plugin・対象 origin へは書かない。同じ draft_hash の receipt が既にあれば上書きせず、`emit-verdict.py` が exit 2 で止める。

**完了条件 (verdict=PASS の必要十分)**: 正本は `scripts/emit-verdict.py` の `decide()` で、次の条件をすべて満たすときだけ PASS になる。共有決定論ゲート (C10 mermaid-validate / C11 doc-emit `--check-screens`) が全 pass **かつ** 非共有 recount-palette-orphans.py が観測色 palette 孤児 0 を C11 と一致で再計数 **かつ** high severity finding 0 **かつ** observation_completeness の無言欠落 0・鍵画面 gap 0 (鍵画面の出所 `site_inventory.key_screens` が無い draft は `key_screen_gaps=null` とし、0 とは記録しない。null は gap を数えられないことの明示でこの条件では止めず、出所不在は medium の CL-2 finding として receipt に残る。C01 はこの field に選んだ鍵画面を書くので、null は C01 が field を書かなかった draft だけに当たる。Gotcha 7) **かつ** load-policy (対象 origin 並列 1 と、最小間隔・Retry-After・停止条件・request/byte/pages budget) 充足 **かつ** 最小スカフォールド逆テストで top-level 必須欠落 0・未回答質問 0・骨子を追加ヒアリングなしで導出可 (`scaffold_derivable=true`)。1 つでも欠ければ FAIL。

**禁則**: 生成物 (blueprint/draft/対象 origin) を改変しない。`agent: general-purpose` の子は書き込める道具を持ちうるため、改変していないことは道具の有無ではなく、開始時と発行直前の `doc-emit.py --verify-draft` の一致で確かめる。verdict を draft_hash から切り離して発行しない。実名 prompt が名前を含むだけで PASS にしない (evidence_refs+confidence・fact 非混入・high 主張の複数直接根拠を要求)。共有ゲートの結果だけで PASS にしない。共有ゲートと同じ誤り (common-mode) を拾うため、非共有の再計数経路 (`recount-palette-orphans.py`) を 1 本通す。

## Key Rules

1. **proposer ≠ approver**: 生成者の見落としを検出するため、Runtime root contract に従って C01 から独立した context で評価する。
2. **verdict は draft_hash 束縛**: 別の draft への承認の流用を防ぐため、receipt に評価対象の `draft_hash` を含める。照合は「ハンドオフ」の受入判定に従う。
3. **共有ゲート + 非共有再計数の二経路**: C10/C11 は C01 自己検証と同一ロジック (基準統一)。ただし共有は common-mode 誤りを排除しないため、`recount-palette-orphans.py` が blueprint.json を C11 と**独立の走査経路**で再計数し観測色 palette 孤児 0 を照合する。共有ゲートが 0 でも再計数が孤児を検出したら FAIL (C11 の見落とし捕捉)。
4. **anti-overfit (実名 prompt 構造検査)**: 同梱の [`references/expert-lens-roster.md`](../../references/expert-lens-roster.md) を照合元に、C03-C06/C13 の実プロンプト (`agents/*.md`) と blueprint の `metadata.prompt_contract` で実名見出し・cross-lens conflicts・neutral synthesis・非模倣/非推薦を確認し、名簿との差は finding として報告する。名前の出現だけで PASS にせず、レンズ由来推測の evidence_refs+confidence、fact との分離、high 主張の複数直接根拠も確認する。
5. **fact ≠ inference ≠ gap の相互排他**: fact は provenance 必須でレンズ解釈を含めない。inference は claim+evidence_refs(≥1)+confidence 必須。observation_gap は not_observed|blocked+reason で inference へ昇格させない。この三値が混同されていたら FAIL。
6. **ペルソナ偽装 → inference or FAIL**: 実在個人/組織を代弁する主張 (「〜氏はこう設計する」等) が fact レーンに混入していたら、根拠つき inference へ落ちているか (evidence_refs+confidence) を確認し、fact のままなら FAIL。
7. **決定論優先・改変禁止**: 判定は決定論 script (C10/C11/recount) を先に通し、LLM 意味判断はその後。emit-verdict は最後に両方の結果を受け取る。被評価物を一切書き換えない (Goodhart 対策)。verdict の PASS/FAIL は emit-verdict.py が gate 結果と findings へ決定論規則を適用して出す (採点者が恣意的に決めない)。

## ゴールシーク実行

> 本 skill は評価系 (kind=assign)。Goal と完了チェックリストに沿って一度の読み取り専用の採点で完結する。正本は本 plugin 同梱の [`goal-seek-paradigm.md`](../run-skill-feedback/references/goal-seek-paradigm.md)「評価系 (assign-*-evaluator) の扱い」。

### ゴール (Goal)

C01 draft の章別ドキュメント群が、事実と根拠つき推測を相互排他で明示区別し、AI へ渡した際に追加ヒアリングなしで自社版スカフォールドの雛形生成へ着手できる粒度 (事実 + 根拠つき推測 + 確度 + 主要画面のスクリーンショット/細かなレイアウト) であることを、proposer と異なる独立 context で判定し、`draft_hash` に束縛した verdict を `ESB_VERDICT_DIR` へ発行した状態。

### 目的・背景 (Why)

生成者 (run-extract-blueprint) と独立した context で評価し、事実/推測の混同や粒度不足を発見する。C10/C11 の共有で判定基準を統一し、共有ゲートに共通する誤りは独立した再計数経路で検出する。

### 完了チェックリスト (Checklist)

- [ ] top-level が `system-blueprint.schema.json` 準拠で必須項目を欠かず、重要 fact 欠測 0・未回答質問 0 で、最小スカフォールド骨子が導出可能である <!-- CL-1 -->
- [ ] 主要画面の visual formation 全カテゴリ (identity/geometry/layout/paint(caret/accent/selection/scrollbar/text-decoration 色・色値の正準表現)/typography(font provider/src)/media/effects/pseudo-elements/state(cursor)/motion/responsive/a11y/tokens) と画面→region→主要 element の coverage manifest が (C09 静的 snapshot および取得できた C15 browser-render の範囲で) 網羅され、screenshot・番号付き注釈 overlay・computed layout は browser-render 取得時のみ評価し、再描画できない場合は observation_gap と返却された reason として妥当で (`site_inventory.render_gaps` の browser-unavailable (cause 付き) と screenshot-failed は、C15 を試して取れなかったと `request_ledger.browser_render[]` が裏付ける画面に限る)、未取得 field が無言欠落でなく not_observed+reason で、鍵画面が Gotcha 7 の数え方で取得手段の範囲で観測されている <!-- CL-2 -->
- [ ] 合成 design-tokens.json (palette + type/spacing/radius/shadow(elevation)/breakpoint/z-layer scale + theme 別 color set + document brand 色) が観測色を漏れなく被覆 (観測色の palette 孤児 0)、light/dark 両テーマ対応時は両 color set が揃い、色値が正準表現 (hex8+gamut) で保持されている <!-- CL-3 -->
- [ ] content/essence 被覆: verbatim コピー fact (見出し/CTA/本文/meta・OGP) の欠落が理由付き gap であり、C13 content-intent 推測 (価値提案/キーメッセージ/想定読者/トーン&ボイス/CTA 意図/JTBD 仮説) が全て evidence_refs+confidence で接地し、C06 essence 章 (本質的問題(JTBD)/読者/価値提案/キーメッセージ/トーン/positioning) が fact と区別されている <!-- CL-4 -->
- [ ] tech/nonfunctional 被覆: tech_signals と nonfunctional_baseline が既取得 response からの fact として observed_scope 付きで記録され未観測が理由付き gap であり、tech_stack.identified[] の named 同定が全て signal fact への evidence_refs+confidence で接地し fact レーンへ混入していない <!-- CL-5 -->
- [ ] 被覆の深さ・広さ (R5): feature_map(fact)/user_journeys(推測) が区別され、security_observations→security_design が OWASP 観点で受動観測のみ (侵入/脆弱性スキャン言及 0) で接地し、delivery_topology が header fact に接地し、cwv_field_sample が scope_note 付き fact で、compliance_surfaces が記録され、site_inventory coverage が無言欠落なく full_site で pending を残したまま完全被覆と偽装していない <!-- CL-6 -->
- [ ] C03-C06/C13 実プロンプトに実名見出し・cross-lens conflicts・neutral synthesis・非模倣/非推薦 guard が存在し、名前出現だけで PASS せずレンズ由来推測が evidence_refs+confidence・fact 非混入・high の複数直接根拠を満たす (anti-overfit) <!-- CL-7 -->
- [ ] ペルソナ偽装 fact が inference へ落ちている (evidence_refs+confidence) <!-- CL-8 -->
- [ ] 共有決定論ゲート (mermaid-validate.py=C10 / doc-emit.py --check-screens=C11) が exit0 で、非共有 recount-palette-orphans.py が観測色 palette 孤児 0 を C11 と独立経路で再計数し一致した (common-mode 破り) <!-- CL-9 -->
- [ ] `blueprint.json` の `request_ledger` が低負荷 policy (対象 origin 並列 1・最小間隔・request/byte/pages budget・Retry-After・停止条件) を満たし、`emit-verdict.py` が draft_hash 束縛 verdict (PASS/FAIL) を ESB_VERDICT_DIR へ発行した <!-- CL-10 -->

### 採点フロー (外枠は固定順序・意味判定の中は順序非固定)

外枠の順序は固定する: 開始時の `--verify-draft` → 決定論 script (C10/C11/recount) → 意味判定 → 発行直前の `--verify-draft` → `emit-verdict.py`。verify を最初と最後に置くのは改変を検出するため、決定論 script を意味判定より先に置くのは gate 結果と recount を意味判定の材料にするため。意味判定の中でどの観点から読むかは、未採点のチェックリスト項目に応じて都度決める。exit code の扱いの正本は `prompts/R1-evaluate.md` の Layer 4.1 で、`workflow-manifest.json` の phase (1 phase = 1 命令) の `fatal_exit_codes` はそれを写したもの。評価は改変せず read-only、ループは回さない。

### 局面: 共有決定論ゲートの再実行 (C10/C11)

最初に `doc-emit.py --verify-draft` を実行し、終了コードと標準出力 (draft_hash) を控える。続いて C01 draft へ共有ゲートを**再実行**して基準統一を確認する。script は `python3 -I <absolute path>` で呼ぶ。

```bash
python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/doc-emit.py" --verify-draft <draft-dir>
python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/mermaid-validate.py" --docs-dir <draft-dir>
python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/doc-emit.py" --check-screens --extraction <draft-dir>/blueprint.json --out-dir <draft-dir>
```

### 局面: 非共有の再計数 (common-mode 破り)

C11 と独立の走査経路で観測色 palette 孤児を数え直し、共有ゲートの結果と照合する。

```bash
python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/assign-blueprint-fidelity-evaluator/scripts/recount-palette-orphans.py" --blueprint <draft-dir>/blueprint.json
```

### 局面: 意味判定 (fact/inference/被覆/anti-overfit/ペルソナ)

`prompts/R1-evaluate.md` に従い、blueprint.json と章別 md、C03-C06/C13 の実プロンプトを Read し、三値排他・evidence 接地・被覆・実名 prompt 構造 (anti-overfit)・ペルソナ偽装・最小スカフォールド逆テストを判定して findings JSON を組み立てる。C11 と recount は screens の観測色しか数えないため、`metadata.document_brand` と `ui_tokens` の色値は評価者が palette (theme_variants を含む) と突き合わせ、palette に無い色を high finding (CL-3) にする。screens が空または一部の画面だけのときは、これが残りの色に対する唯一の孤児検査になる。

### 局面: verdict 発行 (draft_hash 束縛)

verdict 発行直前に `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/doc-emit.py --verify-draft <draft-dir>` をもう一度実行し、開始時と終了コード・標準出力の hash が一致するときだけ続行する。gate 結果・再計数・findings を集約 assessment JSON にまとめ、ファイルに書かず `--assessment -` で `emit-verdict.py` の標準入力へ渡す。`emit-verdict.py` は `--draft-dir` の draft を検証し直して draft hash を再照合し、`blueprint.request_ledger` を読み、観測した試行と予算から負荷の判定を計算する (assessment の `load_policy_result` は構造だけを見る)。ブラウザログの欠落 (screens の PNG の SHA-256 が `browser_render[]` の `screenshot_sha256` に無いとき、`source_url` を持つ screen では同じ url の行と合わないときを含む) など、必要な記録を確認できない場合は FAIL を出す。そのうえで決定論規則で PASS/FAIL を確定して receipt を書く。

```bash
python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/assign-blueprint-fidelity-evaluator/scripts/emit-verdict.py" --assessment - --draft-dir <draft-dir> \
  --draft-hash "<検証済み draft_hash>" \
  --out-dir "$ESB_VERDICT_DIR" <<'JSON'
<6 キーの assessment JSON>
JSON
```

`emit-verdict.py` が assessment の構造不備か URL 混入で exit 2 を返したときは receipt が書かれていない。assessment を直し、`--verify-draft` を再実行して hash が開始時と同じことを確かめてから、1 回だけ送り直す。送り直しも exit 2 か、receipt 既存の exit 2 なら、receipt を書かずに exit code と stderr を 1 行で返して終了する。`--out-dir` が空か相対 path、`--draft-hash` が 64 桁 hex でない、argv の usage 不備、発行器の内部で draft を検証できない、または検証 hash が `--draft-hash` と合わないことによる exit 2 も致命で、assessment を直しても通らないので送り直さない。

## Gotchas

1. **draft_hash の出所**: C11 の `--verify-draft` が現行の Markdown、blueprint、design tokens、被覆台帳と観測画面の layout・overlay・スクリーンショット・annotated スクリーンショットの実体を `sink-status.json` の hash と照合する。不一致のときの扱いは Gotcha 3 に従う。
2. **共有ゲートだけで PASS にしない**: C10/C11 が exit0 でも、非共有 recount が孤児を検出したら FAIL。common-mode 誤り (両者同一バグ) を破るのが再計数の唯一の目的。
3. **改変禁止と検出**: blueprint/draft を書き換えない。改変は開始時と発行直前の `--verify-draft` の不一致で検出する。`--verify-draft` が exit 0 以外か、2 回の hash が食い違うときは receipt を書かず、exit code と stderr (または食い違った 2 つの hash) を 1 行で返して終了する。receipt が無いときの扱いは「ハンドオフ」が示す `/extract-blueprint` の Step3 に従う。指摘は findings に載せる。
4. **FAIL の扱い**: verdict と findings を発行した時点で評価を終える。差し戻しの扱いは「ハンドオフ」を参照する。
5. **中間ファイルを作らない**: 書き込むのは `ESB_VERDICT_DIR` の verdict receipt だけで、assessment は `emit-verdict.py` へ標準入力で渡す。draft-dir にも一時ディレクトリにも書かない。
6. **schema の役割分担**: `../../schemas/system-blueprint.schema.json` と `../../schemas/fact-inference-confidence.schema.json` は plugin 直下に同梱された入力側の契約で、CL-1 の top-level 必須項目はこの schema の `required` を正本とする。verdict receipt の出力正本は本 skill の `schemas/verdict.schema.json`。
7. **鍵画面の出所と recount のゼロ件**: 鍵画面は `blueprint.json` の `site_inventory.key_screens` (screen_id の一覧) だけを出所とし、ほかの記述から推し量らない。C01 では、選んだ鍵画面の記録先を `run-extract-blueprint/prompts/R1-fetch.md` の 2.2 (利用者が accept-as-is/diagnose を選ぶ前の最小の draft は main context が書く) と `agents/frontend-surface-analyzer.md` の出力契約 (diagnose を選んだ後) がこの field と定めている。この field が無い draft は出所が無い場合に当たり、次の文の null の扱いが働く。出所が無い draft は `key_screen_gaps=null` とし、出所不在を示す CL-2 の finding (medium・loc `blueprint.json#/site_inventory`) を載せる。0 とは数えない (null なのに、criterion が CL-2 で loc が `blueprint.json#/site_inventory` の finding が無い assessment は `emit-verdict.py` が exit 2 で拒む)。出所があれば、screens が空かどうかで分けず、鍵画面ごとに次の順で数える。(a) screens に observed で現れる鍵画面は数えない。(b) `site_inventory.render_gaps` に載り、同じ url の最後の `request_ledger.browser_render[]` 記録が裏付ける鍵画面は、C15 を使えなかったので静的 snapshot だけが取得手段になる。裏付けとは、reason=browser-unavailable なら記録が status=browser-unavailable で cause も同じこと、reason=screenshot-failed なら記録が status=ok・rendered=true・screenshot=false・screenshot_requested=true であること。この鍵画面は、その screen_id を指す静的 fact (`content.per_screen_verbatim_copy` か `feature_map.per_screen_affordances` の該当画面) が無いときだけ数える。(c) それ以外の鍵画面 (C15 の exit 1・2、照合できる C09 snapshot が無い snapshot-unavailable、C15 を試していない、記録が無い、記録と合わない) は、ブラウザ側の欠けとして裏付けられていないので、静的 fact があっても取得手段の範囲で観測されていないとして数える。数えた鍵画面は `key_screen_gaps` に入れ high finding (CL-2) にする。C11 `--check-screens` は render_gaps の裏付けを常に、(a) と (b) による捕捉を screens が空でないときに機械で確かめる。(b) の静的 fact の有無は C02 だけが判定する。`observed_count=0` は palette 孤児 0 を自明に満たすだけで画面被覆を証明しない。色の孤児はどちらの場合も静的色との突き合わせで確かめる (CL-3)。
8. **assessment に URL を書かない**: assessment のどこにも `http://`・`https://` を書かない。C08 hook は Bash の文字列に含まれる外部 URL を取得とみなして認可と残予算を検査するので、heredoc で渡す assessment に URL があると発行の呼び出しが遮断されうる。finding の `loc` は `blueprint.json` の JSON pointer (例: `blueprint.json#/site_inventory`)、対象 origin は host 名で書く。`emit-verdict.py` は URL を含む assessment を exit 2 で拒み、receipt を書かない。
9. **receipt は 1 draft_hash に 1 本**: 同じ draft_hash の receipt が `ESB_VERDICT_DIR` に既にあれば、`emit-verdict.py` は上書きせず exit 2 で止める。既存の receipt を消して出し直さない。再評価が要るかは「ハンドオフ」が示す `/extract-blueprint` の Step3 が決める。

## ハンドオフ

- **上流 (被評価物)**: `run-extract-blueprint` (C01) が draft と `sink-status.json` (draft_hash) を成果物ディレクトリへ出す。C02 はこれを Read のみで消費。
- **下流 (品質ゲート)**: 呼び出し側が verdict receipt を読み、[`/extract-blueprint` の Step3](../../commands/extract-blueprint.md) に従って受入可否を判定する。FAIL・receipt 不在・draft_hash 不一致の扱いもそこが正本。
- **下流適用**: C02 PASS 済 blueprint は `run-blueprint-apply` (C14) が自社適用 recommendations の入力に使う。

## 製品別の起動経路

harness-creator plugin の references にある較正正本 `harness-calibration-canon.md` (この plugin には同梱しない) のうち、「製品別の設定と配置」の完了検査・無人実行の行と、無人でのスクリプト実行の行 (2026-12-13 の実走) を、この評価器が receipt を書くことに合わせて要約したもの。正本の完了検査は読み取り専用で起動するので、receipt を書くための読み替え (Codex の `-C`・`-s workspace-write` の組み合わせ、Antigravity の `--agent` なし・`--mode accept-edits` なしの `agy -p`) と Grok の `spawn_subagent` 経路は、この評価器では未実走。

- Codex (未実走): absolute path の `ESB_VERDICT_DIR` を作ってから、そこを作業ディレクトリにして `codex exec -C "$ESB_VERDICT_DIR" -s workspace-write --skip-git-repo-check "<評価指示>"` を起動する。評価指示には展開済みの absolute path を書き、子は `emit-verdict.py` に `--out-dir <その absolute path>` を直接渡す (子の cwd に頼らない)。receipt を書くため `read-only` ではなく `workspace-write` を使い、書込先は作業ディレクトリである `ESB_VERDICT_DIR` に限る (draft-dir と plugin には書かない)。起動できなければ `spawn_agent` に `task_name`・`message` (評価指示)・`fork_turns="none"` を渡し、対象の指示ファイルは監査資料として扱うよう伝える。`spawn_agent` 経路と、`ESB_VERDICT_DIR` が対象リポジトリの中にある場合は、子の初期文脈に対象の `AGENTS.md` が入りうるので、子の判定と「対象から独立した検査は未達」を並べて報告する。
- Antigravity (未実走): absolute path の `ESB_VERDICT_DIR` (対象外のディレクトリ) を作ってから、そこを cwd にして新規プロセス `agy -p "<評価指示>"` を起動する。この plugin は評価役の agent 定義を持たないので `--agent` は付けない。python3 の実行は `permissions.allow` の `command(...)` で絞る。receipt は Bash の python3 経由で書くので、正本の無人でのスクリプト実行の行にある `--mode accept-edits` は使わない (実走は quota で止まり、許可の挙動は未確認)。`ESB_VERDICT_DIR` が対象リポジトリの中にある場合は、子の初期文脈に対象の `AGENTS.md` が入りうるので、Codex と同じく子の判定と「対象から独立した検査は未達」を並べて報告する。
- Grok (未実走): `spawn_subagent` の `prompt` に評価指示、`description` に作業名を渡す。正本で実走したのは無人実行の `grok --cwd <対象外> ...` 経路で、この `spawn_subagent` 経路ではない。

## Additional Resources

- `prompts/R1-evaluate.md` — 単一責務 (忠実性評価) の 7 層 prompt (l5-contract v2.0.0)。
- `schemas/verdict.schema.json` — verdict receipt の出力正本 (verdict/draft_hash/findings/observation_completeness/load_policy_result/gate_results/recount/reconstruction)。
- `scripts/recount-palette-orphans.py` — C11 と独立の走査経路で観測色 palette 孤児を再計数する common-mode 破り検査。
- `scripts/emit-verdict.py` — gate 結果 + findings へ決定論規則を適用し draft_hash 束縛 verdict を ESB_VERDICT_DIR へ発行。
- `references/evaluation-rubric.md` — 三値排他・evidence 接地・anti-overfit・被覆・ペルソナの採点観点。
- `references/resource-map.yaml` — Progressive Disclosure 読み順。
- `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/` — 共有ゲート `mermaid-validate.py` (C10) / `doc-emit.py` (C11)。
