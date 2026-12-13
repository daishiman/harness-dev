# run-codex-plugin-package 実行手順

SKILL.md の「ゴールシーク実行」が、未充足のチェックに応じてこの中から必要な手順だけを選ぶ。順に全部を回す固定手順ではない。

1. repo root と `plugins/<plugin-name>` が実在し、Claude manifest の
   `name` が directory 名と一致することを確認する。
2. `plugins/<plugin-name>/references/package-contract.json` に `codex_distribution` がある場合、
   `distributable=true` と source/marketplace の一致を確認する。
3. 先に check を実行する。`PLUGIN_ROOT` は SKILL.md の Runtime root contract に従って、このSkillの
   absolute `SKILL.md` pathから解決済みのabsolute plugin rootを使う。

   ```bash
   python3 "$PLUGIN_ROOT/scripts/sync-plugin-platforms.py" \
       --repo-root . \
       --plugin "plugins/<plugin-name>" \
       --check
   ```

4. drift を確認後、同じ引数で `--apply` し、再度 `--check` を実行する。
   新規 marketplace 名を固定する場合だけ `--marketplace-name <name>` を追加する。
   省略時は既存 marketplace 名を保存し、無ければ repo directory 名から作る。
5. SKILL.md の完了チェックリストを 1 項目ずつ確かめる。Codex 固有の interface/component は
   `.codex-plugin-overrides.json` だけを入力にする (Claude manifest から推測しない)。
   override に `"portable_manifest": true` がある plugin では、`--apply` が root の `plugin.json` も
   生成し、`--check` がその drift も報告する。root を新しく opt-in したときは、Codex が
   `extensions.com.openai` を優先して読むので、`.codex-plugin/plugin.json` と同じ hooks・interface に
   なっていることを差分で確かめる。
6. 5 までが通った後に Antigravity 向けの配布物を足す (2段目)。対象指定は 1 段目とそろえる。

   ```bash
   python3 "$PLUGIN_ROOT/scripts/sync-plugin-platforms.py" \
       --repo-root . \
       --plugin "plugins/<plugin-name>" \
       --antigravity --apply
   python3 "$PLUGIN_ROOT/scripts/sync-plugin-platforms.py" \
       --repo-root . \
       --plugin "plugins/<plugin-name>" \
       --antigravity --check
   ```

   対象ごとの `antigravity.path` が配布物の場所、`antigravity.native_validation` が agy の厳格検証の結果である。
   全件指定の正常時は各結果を出力の `plugins[]` から読む。PATH に `agy` が無いと `native_validation.status=not-run` になるので、検証したいときは両方のコマンドに
   `--agy <agy の絶対パス>` を足す。exit 3 の扱いは SKILL.md の完了チェックリストにある。

7. 複数pluginを量産した後は、Claude manifestを持つ全pluginを一括生成・検査する。
   `--all --apply` は削除された plugin の entry も取り除くため、先に `--all --check` の差分を確認してから進む。

   ```bash
   python3 "$PLUGIN_ROOT/scripts/sync-plugin-platforms.py" \
     --repo-root . --all --check
   python3 "$PLUGIN_ROOT/scripts/sync-plugin-platforms.py" \
     --repo-root . --all --apply
   python3 "$PLUGIN_ROOT/scripts/sync-plugin-platforms.py" \
     --repo-root . --all --check
   python3 "$PLUGIN_ROOT/scripts/audit-capability-parity.py" \
     --repo-root . --all

   # 1 段目の再 check と parity audit が通った後に 2 段目を実行
   python3 "$PLUGIN_ROOT/scripts/sync-plugin-platforms.py" \
     --repo-root . --all --antigravity --apply
   python3 "$PLUGIN_ROOT/scripts/sync-plugin-platforms.py" \
     --repo-root . --all --antigravity --check
   ```
