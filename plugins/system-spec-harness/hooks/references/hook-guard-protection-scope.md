# guard-confirmed-chapter-overwrite: 保護スコープの設計と境界定義

> `guard-confirmed-chapter-overwrite.py` (PreToolUse: Write|Edit|MultiEdit|Bash) が **何を守り・何を守らないか** の正本。
> hook 本体のコメント (「境界定義: references/hook-guard-protection-scope.md」) と回帰テストが本書を参照する。

> **同 plugin の姉妹 hook**: `record-audit-fork.py` (PostToolUse: `Task|Agent`、matching tool call ごとに 1 回) は保護 hook ではなく **証跡 writer**。
> 監査 sub-agent への fork を append-only 台帳へ記録し、completeness-report の auditor 帰属を自己申告から
> 切り離す。責務・限界は § 6 を参照。

## 0. 位置づけ (defense-in-depth)

- 本 hook は要件 C11 の **二重化 (補助防御)**。仕様状態遷移の正本防御は C01 (`apply-spec-transition.py` の単一 transition writer) と C03 (compile) が担う。
- writer は「確定セルの直接変更を拒否・R4-reopen (要 reason) 経由のみ確定を動かす」を機械強制する。hook はその結果 confirmed になった成果物の **事後的な上書き/巻き戻し** を、writer を経由しない直接書換から守る後段の層。
- 従って hook は「唯一のセキュリティ境界」ではない。**表層文字列回避 (adversarial evasion) は設計上許容**し、狙うのは *エージェントによる偶発的上書き* の防止。

## 1. 保護すべき対象 = 「source-of-truth ∧ 非再生成」

| 対象 | 保護 | 根拠 |
|---|---|---|
| 正本 `system-spec/spec-state.json` (確定セルを含む。同じ実体の別名 (hardlink) も含む) | ✅ | 状態遷移の SSOT。直接書換は確定巻き戻しの温床 |
| 確定章のある docset の判定の入力: 生成証跡 `compile-provenance.json`・docset が記録した spec-state (確定セルを含む)・その束ね記録 `<spec-state>.compiled-docsets.json` (§ 1.2) | ✅ | 章を守る判定はこれらを読む。書き換えると判定が変わり、確定章の保護が外れる |
| status:confirmed 章 (全対応セル終端・非 reopen) | ✅ | 確定仕様の実体。compile 再生成可能だが確定内容の無断改変を防ぐ |
| 憲法章 `00-requirements-definition.md` (category:requirements-definition・foundation confirmed 時) | ✅ | requirements_foundation (U1-U9) を正本とする確定物。spec_cells を持たないが保護する |
| `--out-dir` に書いた docset の上の 2 種 (compile の出力先の直下の章。見分け方は § 1.1) | ✅ | 出力先を変えても確定章は確定章。既定の場所と同じ判定 (status:confirmed・再オープン) で守る |
| 記録・生成物 (`fetched-references.json` / `index.md` / `completeness-report.json` / `completeness-findings.json`) | ❌ EXEMPT | 正規 writer が都度全上書きするのが正常動作。監査経路不要 (`EXEMPT_NAMES`) |
| system-spec/ 外で、証跡が無いか、記録の書き先が別の dir と確かめたファイル (利用リポジトリの docs/ 等・別の dir へ写した docset) | ❌ | 本 hook の保護領域外。誤爆回避で通す |
| system-spec/ 外で、証跡はあるのに照らせない dir の status:confirmed 章 (§ 1.1 の unverifiable) | ✅ fail-closed | どの書き先の docset か決められない。証跡を直すか compile を再実行すれば戻る |
| 守る docset の中で、stat・読み込みが権限などで失敗する `.md` (既定の場所も同じ) | ✅ fail-closed | 確定章か確かめられない。読めるようにすれば元の判定に戻る |
| draft 章 / 新規章 / foundation 未確定の憲法章 / 確定セルなき spec-state | ❌ | 未確定。誤爆回避優先で通す |

章の判定には docset ごとに 1 つの正本を使う。一致する証跡がある docset では `paths.spec_state` を
project root から解く。証跡の無い既定の場所の章は `<root>/system-spec/spec-state.json` を読む。
別の入力を `--spec` で指定した docset でも、確定と再オープンはその入力から判定する。
判定が読むファイルは、どれも直接の書込みから守る (§ 1.2)。
project root は `CLAUDE_PROJECT_DIR` (無ければ cwd) を実パスに解いたもので、書込み先も実パスに解いてから
比べる。root を指す symlink の論理パスで起動しても、同じ操作の判定は実パスで起動したときと同じになる
(L5j までは root を解かずに比べたので、論理パスの root では列挙できない dir の `rm -r` が通っていた)。

「確定セルを含む」は、終端 (確定・対象外) で再オープンされていないセル、状態が契約に無いセル
(`cell_status` が invalid と答えるもの)、確定済みの foundation のどれかがあること。読めない・UTF-8 や
JSON でない・形が違う spec-state も「確定セルを含む」とする (書込みの判定は止める側に倒す)。
章の判定 (読めない正本で確定章を止める) とは読み方を分け、別の関数 (`has_confirmed_content`) で読む。

### 1.1 `--out-dir` に書いた docset の見分け方

- 章と同じ dir に `compile-provenance.json` があれば、既定の場所でも証跡を照合する。判定は
  `compile-spec-doc.py` の `compiled_docset_origin` が受け持つ。評価の入口と同じ証跡の解析
  (`_provenance_record`) と相対パスの解決 (`_recorded_input`) を使う。hook は証跡の有無を
  `lstat` で見て、必要なときだけ compile を読み込む。
- 一致した docset の正本が無い、読めない、UTF-8 や JSON として読めない、構造が不正、実パスが
  project の外のいずれかなら、確定章への Write/Edit/Bash を止める。

| 状態 | 条件 | hook の扱い |
|---|---|---|
| absent | 証跡が無い (証跡のパスの `lstat` が FileNotFound か NotADirectory) | docset でない。通す。compile は読み込まない |
| elsewhere | 証跡を読めて、記録の `paths.out_dir` を今の project root から解いた場所が、この dir の実パスと違う | docset でない。通す (証跡ごと別の dir へ写した docset) |
| match | 記録の書き先が、この dir の実パスと一致し、記録した spec-state が次のどちらか: 既定の正本と同じ実体 (実パスか `(st_dev, st_ino)` が同じ)・既定の場所でない docset で、その spec-state の束ね記録にこの書き先が載っている | docset。証跡の `paths.spec_state` で終端・再オープンを判定して守る |
| unverifiable | 証跡はあるのに照らせない: 読めない (権限)・JSON でない・object でない・`paths` が無いか null・形が違う・通常のファイルでない (dir・行き先の無い symlink)・記録の書き先が project の外か実パスに解けない・探す段階 (`lstat`・`stat`) の OSError・`compile-spec-doc.py` を読み込めない・判定が例外か想定外の状態を返した・既定の場所の docset なのに記録した spec-state が既定の正本と別の実体・記録した spec-state の束ね記録が無いか読めないか、この書き先が載っていない | status:confirmed の章への書込みを止める。新しいファイル・記録と生成物 (`EXEMPT_NAMES`)・draft の章は通す。再オープンでも緩めない |

- 既定の場所の docset は、証跡が一致しても、記録した spec-state が既定の正本と同じ実体のときだけ match にする。
  別の spec-state を記録した証跡を既定の場所に置くと (写した証跡・手で書いた証跡)、既定の正本を読まずに
  章の保護を緩められてしまうので、unverifiable として止める。compile も既定の出力先 (`system-spec/`) へは
  既定の正本からだけ書く (`--spec` に別の spec-state を渡すと `require_default_inputs` が拒否し、
  「`--out-dir` で別の dir を指定する」と案内する)。既定の場所の章をどの spec-state で判定するかを 1 つに保つため。
- 束ね記録: 既定の正本でない spec-state `S` から compile すると、compile は証跡より先に `S` の隣へ
  `S.compiled-docsets.json` (`{"spec_state": <相対名>, "docsets": [<書き先>...]}`) を書く。hook は書込み先の隣に
  束ね記録があるかを見て、その spec-state を docset が記録したものとして守る (project を走査しない)。
  手で書いた証跡で別の spec-state を指しても、その spec-state の束ね記録に書き先が載っていないので match にならない。
- unverifiable の倒し方: 止めて、「compile を再実行して生成証跡を書き直す」と診断する (Write・Edit・Bash で同じ文言)。どの書き先の docset か決められないと、どの spec-state が正本か (どのセルが再オープンされたか) も決められない。止めても入力は壊れず、compile をやり直せば証跡が書き直されて match か elsewhere に戻る。L5h までは照らせない証跡を「docset でない」として通していた。照らせないことと、別の書き先と確かめたことを分けていなかったので、証跡が壊れるだけで確定章の保護が外れていた。
- 判定の中で起きる OSError (とくに PermissionError) は、探す段階 (`lstat`・`stat`)・読む段階 (`_provenance_record`)・照らす段階 (`resolve`・`_recorded_input`) のどれでも unverifiable に落とす。黙って absent にも、処理されない例外 (PreToolUse の exit 1 は書込みを通す) にもしない。
- 照らすのは場所だけで、入力の中身 (証跡の `inputs`) は照らさない。compile の後に入力を書き換えた docset は評価では止まるが、確定章の保護は外さない。match の docset では、記録した正本に再オープンや未終端のセルがあれば保護を緩める。`inputs` を記録していない古い形の証跡も、場所が一致すれば match になる。
- セルの読み方はどの docset でも 1 つ (`cell_status`): 終端 (確定・対象外) で再オープンされていない (terminal)、未収集か再オープン済み (open)、dict でない・state が文字列でない・契約に無い状態 (収集中 など)・セルが無い (invalid)。確定章が invalid のセルを指すと、既定の場所でも match でも unverifiable として止める (「apply-spec-transition.py で正しい状態に直す」)。
- 証跡ごと同じ相対位置へ写した docset (別の checkout で同じ `build/spec` に置いたものなど) は、記録の書き先とこの dir が一致するので match になり、写し先の正本 spec-state で守る。証跡には compile の出力と写しを見分ける手がかりが無いので、誤った NG とはしない。写し先で書き換えたいときは、その project で compile を再実行するか R4-reopen を通す。
- 章を確かめられないとき: 守る docset (既定の場所・match・unverifiable) の中で、章の `stat` や読み込みが FileNotFound・NotADirectory 以外の OSError (権限など) を出したら、確定章か確かめられないので止める (「読めるようにしてから書く」)。既定の場所でも同じ (L5h までは素通しだった)。
- 誤った NG として受け入れるもの: hook より強い権限 (sudo など) で読めない dir の `.md` を書くときも止まる。hook はその権限で中を確かめられないので、守る側に倒す。
- 既定の場所 (`system-spec`) が symlink のとき、compile は実パスを書き先として記録する。実パスの側から書いても、この照合で守る。
- Bash: 静的な書込み先は Write/Edit と同じ条件で守る。ディレクトリを削除するときは、明示の
  stack と `os.scandir` で子を走査し、子の symlink はたどらない。保護する章がある場合と、
  project 内に列挙できない dir があり、その中の確定章を確かめられない場合は止める。
- 判定中の例外で書込み先を確かめられなくなった場合は exit 2 で止める。通常の許可は exit 0 を返す。
- compile を読み込むのは、章の隣に証跡があるときだけ。読み込むときは bytecode を書かない。

### 1.2 判定の入力と、その書込みの扱い

不変条件: 確定章を守る判定は、その判定の入力を書き換える操作では外れない。

章の判定 (`chapter_judgement`) が読むファイルは、docset の種類ごとに hook の `DECISION_INPUTS` 表に
1 か所で書く。書込みの判定 (`_input_write_reason`) と試験 (`hooks/tests/test_guard_decision_inputs.py`)
はこの表を使う。

| docset の種類 | 章 | 生成証跡 | spec-state | 束ね記録 |
|---|---|---|---|---|
| 既定の場所 (default: 証跡が無いか、書き先が別) | 読む | 有無と中身を読む | 既定の正本 | 読まない |
| match | 読む | 読む | 記録した spec-state | 記録した spec-state が既定の正本と別の実体のとき読む |
| unverifiable | 読む (status だけ) | 読む | 読まない (章を読んだら止める) | 束ね記録で照らせないとき読む (書き換えると match に変わる) |
| absent・elsewhere (system-spec/ の外) | 守らない | 有無と中身を読む | 読まない | 読まない |

守り方は既定の正本と同じ仕組みで、Write・Edit・MultiEdit・Bash の書込み先 (redirect・`sed -i`・`mv`・
`cp`・`rm`・`rm -r` の dir の中・python の書込み・hard link の作成) の実パスが入力に当たれば止める。

- 生成証跡: 同じ dir に止める章 (確定章・確かめられない章) があれば止める。
- 記録した spec-state: 隣に束ね記録があり、確定セルを含めば止める。束ね記録の有無を確かめられないときも、記録した spec-state とみなして止める。
- 束ね記録: compile だけが書く。束ねる spec-state が在る (か確かめられない) 限り止める。
- 既定の正本: 確定セルを含めば止める。同じ実体の別名 (hardlink・大文字小文字だけ違う名前) も止める。stat が FileNotFound・NotADirectory 以外で失敗したら、別名かもしれないので正本として扱う。
- 既存の hard link: 章・証跡・正本・束ね記録のいずれも、別名の書込みで保護を外せない。通常の単一リンクのファイルは従来の判定を行い、複数リンクの実体だけは project 内の同じ device・inode を探索して各別名の保護判定を行う。保護対象か確かめられないときも止める。
- 大文字小文字を区別しない file system: 同じ実体を指す場合に限り、章の拡張子・証跡・束ね記録・既定の場所の別表記を同じ役割にする。出力先の証跡も dir の実体で照合する。

正規の更新はどれも script 経由で、hook は script の引数を書込み先として読まないので通る。

- spec-state の再オープン: `apply-spec-transition.py apply --op '{"action":"reopen",...}' --out <spec-state>`。再オープンの後は、その章への Write・Edit・Bash が通る。
- 証跡と束ね記録: `compile-spec-doc.py` (束ね記録を先に書き、証跡を後に書く)。compile をやり直すと、照らせない docset は match に戻る。

守らない入力と、その理由:

- absent・elsewhere の docset の証跡: これらの docset の章は守らない。証跡を書き換えても、保護は強まるだけで外れない。
- spec-state を読まない docset (unverifiable) の spec-state: 判定は章を読んだら止めるので、spec-state を書き換えても判定は変わらない。

## 2. 判定原則: 「参照」ではなく「書込先」で判定する

### 2.1 是正前の欠陥 (参照↔書込 conflation)

旧実装は「確定物がコマンド文字列に現れる (`refs_spec_state` / `.md` トークン)」ことを書込指標と混同していた。結果、**確定物を read するだけのコマンドが遮断される** 過剰遮断が多発した:

- `wc -l system-spec/*.md > /tmp/x` / `grep -l x system-spec/*.md > /tmp/x` (read + 安全な redirect)
- `rm -rf $SCRATCH && python3 compile.py --spec system-spec/spec-state.json --out-dir $SCRATCH`
  (spec-state は `--spec` の **read arg**、mutation の対象は scratch)
- `cp system-spec/spec-state.json /tmp/backup` (spec-state は cp の **source**)
- validator (`--matrix system-spec/spec-state.json`) を別 segment の mutation と併記した場合

### 2.2 是正 (書込み先の実パスで判定)

`_bash_write_targets(cmd, root)` がコマンドを shell として字句解析 (`shlex`) し、**実際に書き込む/削除する先だけ** を集める:

1. **redirect 先**: `>`/`>>`/`>|` 等の対象。`2>&1` などの fd 複製は除外し、`/dev/null` は保護対象でない具体パスとして通る。
2. **変更系コマンドの宛先**: cp/mv/install/ln は宛先 (宛先がディレクトリなら `<宛先>/<元の basename>`。mv と、`-s` の無い ln (hard link) は元も対象)、tee/rm/truncate/unlink/shred は対象 file 群、dd は `of=`、sed は `-i` 時のみ対象 file。**source・読取 arg・option は除外** (ただし hard link の元は除外しない: 作った別名から守る入力を書き換えられるため)。
3. **python**: `-c` と heredoc 本文 (python の stdin) を `ast` で解析し、`open(...,'w'|'a'|'x'|'+')`・`Path.write_text`・`os.remove`・`shutil.move`・`os.link` と `Path.hardlink_to` (元と別名の両方) 等の対象を集める。
4. **入れ子の shell**: `bash -c` / `sh -c` / `eval` / shell の heredoc は中身を同じ規則で再帰的に解析する (深さ上限 3)。
5. **変数の一段解決**: 同じコマンド内の静的な代入 (`VAR=value`・`env VAR=value`・`export VAR=value`) で書込み先の `$VAR`/`${VAR}` を解決する。再代入で値が割れる変数は解決しない。

遮断は「書込み先の実パス (symlink 解決後) が 正本 spec-state / 確定章 / 憲法章 のとき」に限る (`_protected_target_reason`)。
静的に決まらない書込み先 (未解決変数・glob・コマンド置換・find -exec / xargs の変更系) は、basename が保護対象になりうる
(`_may_hit_protected`: `.md`・`spec-state.json`・動的) ときに限り、コマンドが保護領域を参照していれば安全側で遮断する
(`cp /tmp/a system-spec/*.md` 等)。basename が記録・生成物 (`EXEMPT_NAMES`) なら保護対象になりえないので曖昧扱いしない。

変数解決により、変数分割回避 (`P=sys; Q=tem-spec; echo x > $P$Q/spec-state.json`) は `system-spec/spec-state.json` に還元されて遮断され、
scratch を変数で消す compile (`SCRATCH=/tmp/x; rm -rf $SCRATCH; python3 c.py --spec system-spec/spec-state.json --out-dir $SCRATCH`) は
`/tmp/x` に還元されて通る。

## 3. 既知の残存ギャップ (FN・二重化補助ゆえ許容)

- **引数経由 writer**: `python3 apply-spec-transition.py --out system-spec/spec-state.json` は書込み先として見えず素通り。書込は正規 writer 自身なので実害はない。
- **外部から渡る変数**: コマンド外で設定された環境変数は解決できない。書込み先が保護対象になりうる basename なら書込み先不明として扱い、保護領域を参照するときだけ遮断する。
  `--out-dir` の docset の dir まで外の変数で渡す書込み (`sed -i … $OUT/*.md`) は、docset を指す語がコマンドに現れないので通る。既定の場所でも、`system-spec` の文字列が現れなければ同じく通る。
- **cwd を移してからの相対の書込み**: `cd build/spec && echo x > security.md` は、書込み先を root 起点の `security.md` と解くので通る。既定の場所 (`cd system-spec && …`) でも同じ。
- **docset の直下より深い章**: `--out-dir` の docset として見るのは、証跡と同じ dir にある章だけ。compile は章を直下に書くので、下の dir に置いた `.md` は compile の出力ではない。
- **束ね記録のある作業用 dir の片付け (誤った NG として受け入れる)**: spec-state とその束ね記録がある dir の `rm -r` は、束ねる spec-state が在る限り止まる。確定セルも確定済みの foundation も無い spec-state は直接消せ、束ねる spec-state が無い束ね記録は守らないので、その順で消せば片付く。確定した spec-state を置いた dir は、hook の外 (利用者の端末) で片付ける。守る側に倒した摩擦。

## 4. Write/Edit/MultiEdit 経路

- `decide()` は MultiEdit を Write/Edit と同格に処理する (`hooks/hooks.json` の matcher は `Write|Edit|MultiEdit|Bash`)。
- 正本 spec-state は実パスか実体 `(st_dev, st_ino)` が一致し、確定セルを含む (§ 1 の定義。読めないときも含む) ときに遮断する。
  正本でない判定の入力 (生成証跡・記録した spec-state・束ね記録) は `_input_write_reason` が § 1.2 の規則で遮断する。章は `chapter_verdict` で層別に判定し、
  status:confirmed だが正本 spec-state を解決できない章は confirmed 章限定で安全側に遮断する。
  守る docset の中で章を `stat`・読み込みできないとき (権限など) と、証跡を照らせない dir の status:confirmed 章は、
  `chapter_judgement` が unverifiable と答え、`decide()` は「確定章か確かめられない」と理由を付けて遮断する (§ 1.1)。
- **憲法章 (要件定義書)**: `00-requirements-definition.md` (category:requirements-definition・spec_cells 無) は、
  `requirements_foundation.confirmed=true` のとき確定物として保護する。foundation 未確定 (draft) 時は誤爆回避で通す。

## 5. 検証

- 回帰テスト `hooks/tests/test_guard_confirmed_chapter_overwrite.py`: MUST_BLOCK / MUST_PASS (2.1 の FP 群を含む) / KNOWN_GAP / 保護判定の契約。
- 分岐網羅テスト `tests/test_guard_hook.py`: Write/Edit/Bash × 確定章/再オープン章/新規章/正本 spec-state/symlink 等と stdin→exit の end-to-end。
- `--out-dir` の docset `hooks/tests/test_guard_compiled_out_dir.py`: 実際に `--out-dir build/spec` で compile した確定章への Write/Edit/MultiEdit/Bash が止まること、compile の出力でない dir と別の dir へ写した docset の `.md` は通すこと、照らせない証跡 (壊れた JSON・object でない・paths が無いか null・形の違い・chmod 000・dir や行き先の無い symlink になった証跡・読めない dir・探す段階の PermissionError) の dir では確定章を止め、新しい章・`index.md`・draft の章は通すこと、`compiled_docset_state` の 4 つの状態、入力を書き換えた後と古い形の証跡でも守ること、symlink の既定の場所を実パスから書いても守ること、compile を読み込めないときは安全側に倒すこと、bytecode を書かないこと (§ 1.1)。
- 判定の入力 `hooks/tests/test_guard_decision_inputs.py` (§ 1.2): `DECISION_INPUTS` の表と docset の種類の組を 1 つの表から作り、各入力を書き換えても確定章への書込みが止まること (性質の試験)、判定が開くファイルが表の入力に収まること (audit の `open`)、偽の証跡・別の spec-state・行と foundation の形の違い・invalid のセル・hard link の各回帰 (Write・Edit・`echo >`・`rm -r`)、再オープンと compile のやり直しという正規の道が通ること、hook の読み込み点ごとに失敗を差し込んでも確定した正本の前では exit 2 になること。
- 実行: `python3 -m pytest -q -p no:cacheprovider plugins/system-spec-harness/hooks/tests plugins/system-spec-harness/tests/test_guard_hook.py`

### 5.1 終了コード

PreToolUse では exit 0 (通す) と 2 (止める) 以外は遮断にならず tool が進むので、`main()` は 0 か 2 だけを返す。

| 入力・事象 | 終了コード | 理由 |
|---|---|---|
| 通常の許可 | 0 | |
| 守る対象への書込み | 2 | |
| stdin が JSON でない・UTF-8 でない・空 | 2 | 書込み先が分からず、守る範囲の中か確かめられない (L5j D3 の規則。L5j までは JSON でないと 0、UTF-8 でないと 2 で割れていた) |
| JSON だが object でない (`[]`・`null`) | 2 | 判定中の例外として止める |
| 判定中の例外・KeyboardInterrupt (SIGINT) | 2 | 判定を終えられない。SIGTERM・SIGKILL は Python が例外にしないので扱えない |

## 6. 姉妹 hook `record-audit-fork.py` (PostToolUse: Task|Agent) — per-call 証跡 writer

### 6.1 位置づけ (保護ではなく証跡)

`guard-*` が「書かせない」層なのに対し、本 hook は「**書き残す**」層。何もブロックせず (exit 0 always)、
監査 sub-agent への fork (起動ツール名はハーネス世代で `Task` または `Agent`) が完了した事実だけを
append-only の JSONL 台帳へ追記する。台帳へは観測名をそのまま書く (正規化しない)。

現行 hook 契約では PostToolUse は **matching tool call ごとに 1 回**発火し、payload top-level の
`tool_use_id` と、その call の `tool_input` / `tool_response` を渡す。同じ assistant message から複数の
tool call を parallel dispatch した場合も batch 全体を 1 回で渡すのではなく、call ごとの PostToolUse が
それぞれ並行発火する。batch 全体を扱う別ライフサイクルは PostToolBatch であり、本 writer の入力契約と
混同しない。

解決する欠陥: `assign-system-spec-completeness-evaluator` の評価レポートは観点ごとに `auditor`
(例 `matrix_coverage` → `system-spec-matrix-auditor`) を宣言するが、これは **評価者自身が書く文字列** で
あって fork の実在を示さない。独立監査を 1 件も起動しない実行でも「独立 auditor が PASS を出した」と
名乗るレポートを生成でき、`aggregate-completeness.py --report` は exit 0 で通っていた。レポート digest は
graph node の `confirmation_evidence.evaluated_digest` として confirmed の根拠になるため、fail-closed の
証跡連鎖に「帰属だけ検証されない」穴が残っていた。

なぜ hook でなければならないか: 監査 agent (`system-spec-{matrix,hearing,doc-freshness}-auditor`) は
`tools: Read[, Bash]` のみで **Write を持たない**。自力ではディスク上に痕跡を残せないので、
「モデルが書けない層」である harness 側 (hook) が記録するしかない。

### 6.2 記録するもの / しないもの

| 項目 | 記録 | 根拠 |
|---|---|---|
| `subagent_type` が本 plugin 同梱 agent (`agents/*.md` の stem)、または `system-spec-harness:<stem>` の `Task` | ✅ | pinned plugin の実 payload は qualified 名。本 plugin qualifier のみ受理して stem へ正規化し、レジストリ追加に自動追従する |
| それ以外の `Task` (他 plugin の agent・汎用 agent) | ❌ | 台帳の肥大化を避ける。帰属検証に使わない |
| `session_id` / `ts` / `cwd` / `prompt`・call 全体の `tool_response` の sha256 / `AUDIT_VERDICT` enum | ✅ | response 本文を保存せず判定忠実性を突合する最小メタ |
| schema 1.2 の top-level `tool_use_id` / `verdict_state` | ✅ | parallel call を含む dispatch の同一性と、verdict の `resolved` / `absent` / `pending` / `ambiguous` を下流で fail-closed 照合する |
| `prompt` 本文 / `tool_response` 本文 | ❌ | 機微情報を台帳へ持ち込まない |

schema 1.2 の `response_sha256` は **当該 PostToolUse に渡された call 全体の `tool_response`** を
canonical JSON 化した digest である。nested `tool_use_id` block を探索して response の一部だけへ scope
した digest ではない。`audit_verdict` は同じ per-call `tool_response` の応答本文 key (`content` /
`output` / `result` / `response` / `message`) 配下だけを走査する。各 text block の最終非空行を候補とし、
canonical `AUDIT_VERDICT` marker の候補が **ちょうど 1 件**のときだけ記録する。0 件は未確定、複数件は
曖昧として fail-closed に扱う。fork prompt や応答後 metadata (`agentId` / `status` / usage) を内包しても、
prompt 内の説明用 marker や metadata 文字列を応答本文と混同しない。

現行 `Agent` は top-level `tool_use_id` が非空かつ `tool_response.status=completed` の場合だけ
schema 1.2 の verdict を確定する。ID 欠落は schema 1.1 へ downgrade せず記録対象外とし、
`async_launched`・失敗・status 欠落は本文に marker があっても `verdict_state=pending` / verdict=null とする。
旧 `Task` は status 欠落を互換受理するが、status が明示された場合は `completed` 以外を未完了として扱う。
schema 1.1 の ID 無し互換は旧 `Task` payload にだけ適用する。

consumer / `audit_delegations[]` receipt は schema 1.2 の行に対し、従来の
`session_id` / `tool_name` / `subagent_type` / `response_sha256` / `audit_verdict` に加えて
`tool_use_id` を全一致で照合し、`verdict_state=resolved` だけを完成した監査として受理する。
schema 1.1 の既存行は `tool_use_id` を持たない legacy 互換として従来キーで照合できるが、1.2 の
ID 欠落・不一致を 1.1 扱いへ downgrade してはならない。

台帳位置: `<CLAUDE_PROJECT_DIR>/eval-log/system-spec-harness/audit-fork-ledger.jsonl`
(env `SYSTEM_SPEC_AUDIT_FORK_LEDGER` で上書き可。consumer 側 `aggregate-completeness.py` と同一規則)。

### 6.3 既知の限界 (正直な境界)

- 台帳は同一 response digest の `AUDIT_VERDICT` と receipt `verdict` の一致を検査できるため、
  **実監査の FAIL を PASS へ書き換えることは拒否する**。監査 prompt が実質を伴うか、根拠が妥当かは
  意味層 (content-review / human) の責務である。
- hook が無効化された環境では台帳が空になる。その場合 consumer は fail-closed で「帰属未接地」の
  violation を出す (緑にはならない = 安全側)。
- background / 非同期 launch の「起動受理」response は監査の最終応答ではない。`AUDIT_VERDICT` が
  未確定の `pending` / `absent` 行を completion receipt に使わず、最終応答を得られる foreground 実行へ戻す。
- parallel call の schema 1.2 対応は defensive hardening と canary 検証の対象であり、正式 evaluator
  運用の parallel 許可を意味しない。fresh live-trial で 3 fork 全ての per-call 台帳行、ID / digest /
  verdict 照合、最終 receipt 生成を実証するまでは **1 message = 1 foreground fork** の直列運用を維持する。
- guard hook と同じく **表層的な adversarial evasion は設計上許容**する。狙いは「fork を省略した実行が
  独立監査を名乗って機械層を通過する」という現実に観測された失敗の遮断。

### 6.4 検証

- 回帰テスト `tests/test_record_audit_fork.py`。
- consumer 側の突合テストは
  `skills/assign-system-spec-completeness-evaluator/tests/test_audit_fork_attribution.py`、
  集約・CLI 側は `tests/test_aggregate_completeness.py`。共通 fixture は
  `tests/completeness_test_support.py` に置き、責務別テストを 500 行以下に保つ。
- unit / fixture の parallel 対応 PASS は defensive hardening の証跡であり、正式運用の直列 gate を
  解除しない。解除には current hook runtime による fresh live-trial 証跡を別途要求する。
