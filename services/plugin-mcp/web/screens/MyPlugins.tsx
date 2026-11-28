// 自分のプラグイン (T08)。権限のあるプラグインを、Claude Code と Codex に入れる手順付きで出す。
// 一覧は Worker の /api/my/plugins が決める (公開中かつ権限があるものだけ)。画面は写すための欄を出すだけ。

import { api } from "../api.ts";
import type { MyPlugin } from "../api.ts";
import { RevokedPermissionText } from "../components/prep-text.tsx";
import { formatInt } from "../format.ts";
import { myPluginPath } from "../logic.ts";
import { CopyField, EmptyState, LoadFailed, Loading, useLoad } from "../ui.tsx";
import type { ScreenProps } from "../ui.tsx";

export function MyPlugins({ navigate }: ScreenProps) {
  const { load, reload } = useLoad(api.myPlugins);
  return (
    <section data-aidd-screen="my-plugins">
      <h1 className="page-title">自分のプラグイン</h1>
      <p data-aidd-copy="next_action">
        使えるプラグインごとに、Claude Code か Codex へ登録するコマンドを写してください。最初の呼び出しでブラウザが開き、ログインを求められます。
        頼み方の例と / で呼べるコマンドは、各プラグインの「使い方と頼み方を見る」にあります。
      </p>
      {load.state === "loading" ? <Loading /> : null}
      {load.state === "failed" ? <LoadFailed error={load.error} onRetry={reload} /> : null}
      {load.state === "ready" ? <PluginCards plugins={load.data.plugins} navigate={navigate} /> : null}
    </section>
  );
}

function PluginCards({ plugins, navigate }: { plugins: MyPlugin[]; navigate: ScreenProps["navigate"] }) {
  if (plugins.length === 0) {
    return (
      <EmptyState title="使えるプラグインはまだありません">
        <p data-aidd-copy="next_action">管理者に、使いたいプラグインの権限を付けてもらってください。</p>
      </EmptyState>
    );
  }
  return (
    <>
      <h2 className="section-heading">
        使えるプラグイン
        <span className="count" data-aidd-copy="value">
          {formatInt(plugins.length)}件
        </span>
      </h2>
      <div className="my-plugins">
        {plugins.map((p) => (
          <article className="card card-pad my-plugin" key={p.slug}>
            <h3 className="my-plugin-name">{p.name}</h3>
            {p.description === "" ? null : <p data-aidd-copy="value">{p.description}</p>}
            <div className="demo-row">
              <button type="button" className="btn btn-secondary" onClick={() => navigate(myPluginPath(p.slug))}>
                使い方と頼み方を見る
              </button>
            </div>
            <CopyField label="Claude Code に登録するコマンド" value={p.claudeCommand} />
            <CopyField label="Codex の設定" hint="~/.codex/config.toml の末尾に足します。" value={p.codexConfig} multiline />
            <CopyField label="Codex でログインするコマンド" value={p.codexLogin} />
          </article>
        ))}
      </div>
      {/* どのプラグインにも同じことなので、カードごとに繰り返さず、一覧の後に 1 度だけ出す */}
      <p data-aidd-copy="irreversible_warning">
        <RevokedPermissionText />
        手元で動かす部品のあるプラグインでは、手元に残る部品と片付け方を「使い方と頼み方を見る」に書いています。
      </p>
    </>
  );
}
