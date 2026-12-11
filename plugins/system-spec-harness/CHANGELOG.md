# CHANGELOG

## 0.1.32 — 2026-11-25

- writer (`apply-spec-transition.py` 0.2.5) に `migrate-schema` を追加した。確定セルを持つ schema 1.0 の state を、問答・承認・matrix を書き換えずに 1.1 へ移す。根拠束縛は set-foundation と同じ検証で確かめ、設計解釈の無い主根拠 qa にだけ `legacy_exempt` を付ける。
- writer に `sort-qa-design-applications` を追加した。qa の `design_applications` を、各要素を変えずに C14 位相順へ並べ替える。
- `set-decision` が任意 field の `knowledge_refs` を受け付けるようにした。gate と同じ判定で、実在・重複なし・C14 位相順を確かめる。`validate-design-knowledge-refs.py` も `decisions[].knowledge_refs` と、qa 単位の並びの位相順を検査する。
- compile の要件定義書を改めた。
  - 「確定の接地根拠 (承認)」に、現行の承認に加えて、U1〜U9 を接地する前の承認も描く。
  - 各承認の下には、その承認で確定した U の根拠質疑 (`effective_source_refs`) を、名指しの照合より先に並べる。
  - 決定一覧表は、cost_model と箇条の値を読める 1 行にし、「判断に使った設計知識」の列を `knowledge_refs` から描く。

## 0.1.31 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.30 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.29 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.28 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.27 — 2026-11-14

- ref-system-design-knowledge の Gotchas から、harness-creator で削除された stop hook (`check-review-trigger.py`) への言及を外した。content-review の強制は CI / pre-push の `lint-content-review.py` だけになった。

## 0.1.26 — 2026-11-02

- Codexの実spawn・親子関係・fresh子context・監査定義の全文Read・終了応答を、保護された原ログから再検証する監査帰属を追加。
- runtime選択を評価・集約・resumeへ伝播し、Codexでの旧形式・混在台帳・memory上の偽indexを拒否。
- Claude既定の監査台帳1.xとの互換性を維持。host側の記録を必要とし、未観測の監査や自己申告を合格根拠にしない。
