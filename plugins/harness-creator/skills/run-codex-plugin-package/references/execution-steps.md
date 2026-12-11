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
6. 複数pluginを量産した後は、Claude manifestを持つ全pluginを一括生成・検査する。

   ```bash
   python3 "$PLUGIN_ROOT/scripts/sync-plugin-platforms.py" \
     --repo-root . --all --apply
   python3 "$PLUGIN_ROOT/scripts/sync-plugin-platforms.py" \
     --repo-root . --all --check
   ```
