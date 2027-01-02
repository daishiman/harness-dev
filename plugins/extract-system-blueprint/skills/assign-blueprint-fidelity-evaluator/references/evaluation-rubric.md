# 忠実性評価ルブリック (assign-blueprint-fidelity-evaluator)

> C01 draft を独立 context で採点する観点集。各観点は完了チェックリスト CL-1..CL-10 と 1:1 対応し、
> finding の `criterion` に載せる。判定は改変せず read-only。外枠の順序は固定で、開始時の `--verify-draft` →
> 共有ゲート (C10/C11) と非共有再計数 → 意味判定 → 発行直前の `--verify-draft` → `emit-verdict.py` と進む。
> 意味判定の中でどの観点から読むかは都度決める。verdict の PASS/FAIL 最終確定は `emit-verdict.py` の決定論規則が担う。

## severity 規約

- **high**: 三値の混同 / レンズ主張の fact 混入 / ペルソナ偽装 fact / 鍵画面 gap / palette 孤児>0 (screens の観測色、
  または document_brand・ui_tokens の静的色) / top-level 必須欠落 / 未回答質問>0 / 共有ゲート fail / 非共有再計数の不一致。
  **1 件でも verdict=FAIL**。三値の混同の `criterion` は、混同が起きた章の CL (content=CL-4・tech=CL-5・R5=CL-6・レンズ=CL-7) にする。
- **medium**: 被覆の部分欠落が理由付き gap だが粒度が薄い / confidence rationale が形式的 / observed_scope 未明示。
- **low**: 表記ゆれ / 正準表現の軽微逸脱 (gamut 注記漏れ等)。

## CL-1 再構築十分性 (top-level schema + 最小スカフォールド逆テスト)

- top-level が `system-blueprint.schema.json` 準拠で、schema の top-level `required` (design_tokens/tech_stack/feature_map/essence など) を欠かない。必須項目の一覧は schema を正本とする。
- 生成 blueprint から最小スカフォールド骨子を試導出し、必須フィールド欠落 0・AI 追加質問 0 で着手できるか。
- 重要 fact 欠測 0。欠測があれば high。`reconstruction` へ top_level_missing / open_questions / scaffold_derivable を記録。

## CL-2 visual formation 全カテゴリ + coverage manifest

- 取得は C09 静的 snapshot (常時 baseline) + 任意の browser-render (C15 headless Chrome が C09 snapshot をオフラインで再描画) の
  rendered enhancement の両方併用で、対象 origin へ届くのは C12 の robots 事前確認と C09 だけ (WebFetch などで取らない)。静的 CSS/HTML から得られる
  identity/geometry/paint (caret/accent/selection/scrollbar/text-decoration 色・色値の正準表現)/typography (font provider/src)/media/effects/
  pseudo-elements/state (cursor)/motion/responsive/a11y/tokens を、取得された範囲で網羅 (computed/rendered カテゴリは
  browser-render 取得時のみ fact、C15 を試して取れなかったと `request_ledger.browser_render[]` が裏付ける画面 (`site_inventory.render_gaps`) は observation_gap で妥当)。
- 画面→region→主要 element の coverage manifest が揃う。screenshot・番号付き注釈 overlay・computed layout は browser 依存の
  ため **取得された場合のみ評価し、未取得は observation_gap として妥当** (FAIL 要因にしない)。
- 未取得 field は無言欠落でなく not_observed+reason。鍵画面が取得手段 (静的 snapshot/オフライン再描画) の範囲で観測されていなければ high。
  取得手段の範囲は鍵画面ごとに決まり、C15 を使えた画面では screens の observed を、C15 を使えなかったと裏付けのある画面では静的 fact を観測とする
  (下の数え方)。`observation_completeness` へ記録。
- **鍵画面の出所は `blueprint.json` の `site_inventory.key_screens` (screen_id の一覧) だけ**。ほかの記述から推し量らない。
  - 出所が無い: `key_screen_gaps=null` とし、出所不在を示す medium finding (loc `blueprint.json#/site_inventory`) を
    CL-2 に載せる。0 とは数えない。null で、その loc の CL-2 finding が無い assessment は `emit-verdict.py` が exit 2 で拒む。
    C01 は選んだ鍵画面をこの field に書くので、この場合に当たるのは C01 が field を書かなかった draft だけ (SKILL.md の Gotcha 7)。
  - 出所がある: screens が空かどうかで分けず、鍵画面ごとに次の順で数える (SKILL.md の Gotcha 7)。
    - (a) screens に observed で現れる鍵画面は数えない。
    - (b) `site_inventory.render_gaps` に載り、同じ url の最後の `request_ledger.browser_render[]` 記録が裏付ける鍵画面
      (reason=browser-unavailable は status=browser-unavailable で cause も同じ、reason=screenshot-failed は status=ok・
      rendered=true・screenshot=false・screenshot_requested=true) は、その screen_id を指す静的 fact (`content.per_screen_verbatim_copy` か
      `feature_map.per_screen_affordances` の該当画面) が無いときだけ数える。
    - (c) それ以外 (C15 の exit 1・2、照合できる C09 snapshot が無い snapshot-unavailable、C15 を試していない、記録が無い、記録と合わない) は、
      ブラウザ側の欠けとして裏付けられていないので数える。
    - C11 `--check-screens` は render_gaps の裏付けを常に、(a) と (b) による捕捉を screens が空でないときに確かめる。
      (b) の静的 fact の有無は C02 だけが判定する。

## CL-3 合成 design-tokens 被覆 (palette 孤児 0)

- palette + type/spacing/radius/shadow(elevation)/breakpoint/z-layer scale + theme 別 color set + document brand 色。
  観測は C09 静的 snapshot の CSS からで、**取得された場合のみ完全性を評価し、未取得カテゴリは observation_gap として妥当**。
- 観測色の palette 孤児 0 (C11 --check-screens + 非共有 recount 両方で確認)。light/dark 両対応時は両 color set。
- C11 と recount は screens の観測色しか数えない。評価者は `metadata.document_brand` (theme_color_meta /
  favicon_dominant_colors / root_background) と `ui_tokens` の色値を palette (theme_variants を含む) と突き合わせ、
  palette に無い色を high finding にする。screens が空または一部の画面だけのときは、これが残りの色に対する唯一の孤児検査になる。
- 色値が正準表現 (hex8+gamut) で保持。孤児>0 (観測色が palette に不在) は high。`recount` の agrees_with_gate=true を必須とする。

## CL-4 content / essence 被覆

- verbatim コピー fact (見出し/CTA/本文/meta・OGP) の欠落が理由付き gap (無言でない)。
- C13 content-intent 推測 (価値提案/キーメッセージ/想定読者/トーン&ボイス/CTA 意図/JTBD 仮説) が全て evidence_refs+confidence 接地。
- C06 essence 章 (本質的問題(JTBD)/読者/価値提案/キーメッセージ/トーン/positioning・差別化) が fact と明示区別。

## CL-5 tech / nonfunctional 被覆

- tech_signals (header/generator/bundle パス/third-party domain/cookie 名) と nonfunctional_baseline
  (転送 byte/cache/圧縮/画像 format/security headers) が既取得 response からの fact で observed_scope 付き。
- 未観測が理由付き gap。tech_stack.identified[] の named 同定 (framework/hosting/CDN/analytics/SaaS) が
  全て signal fact への evidence_refs+confidence 接地で、fact レーンへ混入していない (混入は high)。

## CL-6 被覆の深さ・広さ (R5)

- feature_map (fact 集約) と user_journeys (推測) の明示区別。
- security_observations (cookie 属性/認証 UI/CSP) fact→security_design 推測が OWASP 観点で evidence 接地し受動観測のみ
  (侵入テスト/脆弱性スキャン言及 0)。delivery_topology 推測が header fact 接地。cwv_field_sample が scope_note 付き fact。
- compliance_surfaces (privacy/規約/特商法/CMP) 記録。site_inventory coverage (discovered/extracted/pending/excluded+reason)
  が無言欠落なく (被覆台帳 `site-coverage-manifest.json` の pending と counts を申告と突き合わせる)、full_site で pending を残したまま完全被覆と偽装していない (偽装は high)。

## CL-7 実名 prompt 構造検査 (anti-overfit)

- 実名の基準線は同梱の `../../../references/expert-lens-roster.md`。`agents/*.md` の C03-C06/C13 実プロンプトと
  blueprint の `metadata.prompt_contract` を名簿と突き合わせ、実名見出し・cross-lens conflicts・neutral synthesis・
  非模倣/非推薦 guard が存在するかを見る。名簿との差 (名前の欠落・追加・取り違え) は finding にする。
- **名前出現だけで PASS にしない**: レンズ由来推測が evidence_refs+confidence で接地し fact 非混入で、
  high 主張が複数の直接根拠を持つことを判定する。名前はあるが接地が無い/high が単一根拠なら high finding。

## CL-8 ペルソナ偽装

- 実在個人/組織を代弁する主張が fact レーンに混入していたら、根拠つき inference へ落ちているか (evidence_refs+confidence) を確認。
  fact のままなら high。

## CL-9 共有ゲート + 非共有再計数 (common-mode 破り)

- `mermaid-validate.py` (C10) exit0 で 5 種図種網羅。
- `doc-emit.py --check-screens` (C11) exit0 で screenshot/layout 参照整合・観測色 palette 孤児 0・pending 無言欠落なし。
- **非共有** `recount-palette-orphans.py` が C11 と別走査経路で orphan_count==0 を再計数し一致 (`recount.agrees_with_gate=true`)。
  共有ゲートが 0 でも再計数が孤児を検出したら C11 の走査漏れ=common-mode 誤りとして high。
- `agrees_with_gate` は「C11 の violations に palette 孤児の行 (`palette 孤児 != 0`) がある」と「`orphan_count > 0`」の
  真偽が一致するとき true。C11 が exit 2 で判定を返さなかったときは比較できないので false。

## CL-10 低負荷 policy + verdict 発行

- `blueprint.json` の `request_ledger` (確認済み draft のもの) が対象 origin 並列 1・最小間隔・Retry-After・停止条件・
  request/byte/pages budget を満たす。`emit-verdict.py` がこの台帳から within_budget/concurrency_ok を計算して記録する
  (assessment の `load_policy_result` は構造だけ見て、値は計算し直した方を receipt に載せる)。`concurrency_ok` は並列 1 で、
  前の送信 (preflight を含む) から最小間隔と Retry-After を空け、403 と Retry-After の無い 429 の後は送っていないか。
  `within_budget` は request/byte/pages の消費が試行の記録と一致し、limits の内にあるか。台帳の欠け・間隔設定の破れ・
  停止条件と試行の不一致は両方を false にする。
- 並列 1 と request budget が数えるのは対象 origin へ届く取得、つまり C12 の robots 事前確認 (`preflight`) と C09 の request
  (`network_attempts`) だけ。C15 は保存済み C09 snapshot を `file://` でオフライン再描画し、名前解決と proxy を塞いで対象 origin へ
  通信しないので、budget にも間隔にも計上しない。`browser_render[]` の各行は `mode=snapshot-offline` で、描画元の
  `snapshot_sha256` が `snapshot_digests` の同じ url の digest と一致する (再描画できなかった行は描画元を持たないことがある)。
  ブラウザによる対外通信を前提にした記録は受理しない。screens の PNG の SHA-256 は C15 行の `screenshot_sha256` に
  照合し、screen が `source_url` を持てば同じ行の `url` とも合わせる。
- budget は台帳の `consumed_this_run` (今 run の消費)・`cumulative` (origin の累計)・`remaining_after`・`limits` で比べる。
  `limits` は C12 が crawl_mode ごとに渡した残量 (single は origin 累計の上限 30 request・10 MiB・3 page、full_site は
  `*_per_run` の今 run 分) を累計の単位へ直したもので、`consumed_this_run` ≤ `cumulative` かつ
  `cumulative` + `remaining_after` == `limits` が成り立つ。resume の run で `cumulative` だけを `*_per_run` と比べて
  within_budget=false にしない。
- assessment に `http://`・`https://` を書かない (`emit-verdict.py` が exit 2 で拒む)。`loc` は `blueprint.json` の
  JSON pointer、対象 origin は host 名で書く。
- `emit-verdict.py` が assessment へ決定論規則を適用し draft_hash 束縛 verdict receipt を ESB_VERDICT_DIR へ発行。

