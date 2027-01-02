// 1 つのプラグインの入れ方と使い方 (/my/<slug>)。権限がある人だけが開ける (Worker の /api/my/plugins/:slug が決める)。
//
// - 入れ方: Claude Code と Codex を並べる。登録 (Claude Code はコマンド、Codex は利用者が config.toml に足す)、ログイン、
//   つながったかの確かめ方。このサービスは ~/.codex を書き換えない
// - 頼み方の例: package-contract.json の mcp_distribution.guide (作った人が書いた例) か、skill の説明から作った例
// - / で呼べるコマンド: MCP の prompt (userInvocable な skill と、プラグインの slash command)。Claude Code の / の一覧と同じ並び
// - サブエージェント: 手元の client (Claude Code・Codex) が get_agent で定義を読み、subagent として動かすもの。
//   runtime pack があれば、同意して入れると名前で呼べる (書き先は下の「手元で動かすもの」の手順)
// - 手元で動かすもの: script・hook・subagent (runtime pack)。prepare_runtime で手元に用意し、依存・hook・subagent は同意してから入れる
// - できること: AI が裏で呼ぶ tool (利用者が打つものではない)
// - この MCP で届かないもの: 目録の excluded (MCP の本文に入れていないファイル) を届け方ごとに、種類とファイルの数を添えて。
//   届け方の句は src/catalog.ts の ROUTE_TEXT、理由の文は目録のもの (どちらも画面に写さない)
//
// 付与されていない・非公開・目録に無いは、どれも 404 で同じ文を出す (どのプラグインがあるかを教えない)。

import { useId } from "react";
import type { ReactNode } from "react";
import { api } from "../api.ts";
import type { ExcludedEntry, ExcludedVia, MyPluginDetail } from "../api.ts";
import { LocalRuntimeSteps } from "../components/local-runtime.tsx";
import { RevokedPermissionText } from "../components/prep-text.tsx";
import { bytesToMb, excludedFilesLabel, excludedKindLabel, formatInt, groupExcluded, viaLabel } from "../format.ts";
import { mySlugFromPath } from "../logic.ts";
import { Badge, CopyButton, CopyField, EmptyState, Facts, LoadFailed, Loading, asFailure, useLoad } from "../ui.tsx";
import type { ScreenProps } from "../ui.tsx";

/** 一覧を、たたまずに出す件数 (残りは「すべて表示」で開く)。 */
const PREVIEW = 6;

export function PluginGuide({ path, navigate }: ScreenProps) {
  const slug = mySlugFromPath(path);
  return (
    <section data-aidd-screen="plugin-guide">
      <div className="demo-row">
        <button type="button" className="btn btn-tertiary" onClick={() => navigate("/my")}>
          自分のプラグインへ戻る
        </button>
      </div>
      {slug === null ? <NotAvailable navigate={navigate} /> : <Detail slug={slug} navigate={navigate} />}
    </section>
  );
}

function Detail({ slug, navigate }: { slug: string; navigate: ScreenProps["navigate"] }) {
  const { load, reload } = useLoad(() => api.myPlugin(slug), [slug]);
  if (load.state === "loading") return <Loading label="使い方を読み込んでいます" />;
  if (load.state === "failed") {
    return asFailure(load.error).status === 404 ? (
      <NotAvailable navigate={navigate} />
    ) : (
      <LoadFailed error={load.error} onRetry={reload} />
    );
  }
  const p = load.data;
  return (
    <>
      <header className="plugin-detail-head">
        <h1 className="page-title">{p.name}</h1>
        <p className="plugin-detail-meta" data-aidd-copy="value">
          <Facts
            items={[
              p.slug,
              p.version === "" ? "版の記録なし" : `版 ${p.version}`,
              `/ で呼べる ${formatInt(p.commands.length)}件`,
              p.agents.length === 0 ? null : `サブエージェント ${formatInt(p.agents.length)}件`,
            ]}
          />
        </p>
        {p.description === "" ? null : (
          <p className="plugin-detail-desc" data-aidd-copy="value">
            {p.description}
          </p>
        )}
      </header>

      <div className="guide-grid">
        <InstallClaude p={p} />
        <InstallCodex p={p} />
      </div>
      <Examples p={p} />
      <Commands p={p} />
      <Agents p={p} />
      <LocalRuntime p={p} />
      <Abilities p={p} />
      <Unreachable p={p} />

      <p data-aidd-copy="irreversible_warning">
        <RevokedPermissionText />
        {p.local.mode === "pack" ? "手元に残る部品と片付け方は、上の「手元で動かすもの」の最後の手順にあります。" : null}
      </p>
      <div className="demo-row">
        <button type="button" className="btn btn-secondary" onClick={() => navigate("/guide")}>
          使い方 (全体) を見る
        </button>
      </div>
    </>
  );
}

function NotAvailable({ navigate }: { navigate: ScreenProps["navigate"] }) {
  return (
    <EmptyState title="このプラグインの使い方は見られません">
      <p data-aidd-copy="next_action">権限が無いか、プラグインが止められています。使いたいときは、管理者に頼んでください。</p>
      <div className="demo-row">
        <button type="button" className="btn btn-secondary" onClick={() => navigate("/my")}>
          自分のプラグインを開く
        </button>
      </div>
    </EmptyState>
  );
}

/** 入れ方 (Claude Code)。登録のコマンドを 1 回実行し、/mcp でログインする。 */
function InstallClaude({ p }: { p: MyPluginDetail }) {
  const h = useId();
  return (
    <section className="plugin-section" aria-labelledby={h}>
      <h2 className="section-heading" id={h}>
        入れ方 (Claude Code)
      </h2>
      <div className="card card-pad guide-card" data-install-target="claude-code">
        <ol className="guide-steps">
          <li>
            <span className="guide-step-title" data-aidd-copy="label">
              {/* 数と単位の間で折り返さない (狭い画面で「1」だけが行末に残る)。\u00a0 は改行しない空白 */}
              登録のコマンドを、端末で {"1\u00a0回"}だけ実行する
            </span>
            <CopyField label="Claude Code に登録するコマンド" value={p.claudeCommand} hint="コマンドを実行したフォルダでだけ使えます。" />
            <CopyField
              label="どのフォルダでも使うとき"
              value={p.claudeUserCommand}
              hint="どちらか 1 つを実行します。両方は要りません。"
            />
          </li>
          <li>
            <span className="guide-step-title" data-aidd-copy="label">
              ログインする
            </span>
            <span className="guide-step-body" data-aidd-copy="next_action">
              Claude Code で <code data-aidd-copy="value">/mcp</code> と打ち、<code data-aidd-copy="value">{p.slug}</code>{" "}
              を選んでログインします。開いたブラウザで、この画面と同じアカウントと確認コードを入れ、「許可する」を押します。
            </span>
          </li>
          <li>
            <span className="guide-step-title" data-aidd-copy="label">
              つながったことを確かめる
            </span>
            <span className="guide-step-body" data-aidd-copy="next_action">
              端末で <code data-aidd-copy="value">claude mcp list</code> を実行し、<code data-aidd-copy="value">{p.slug}</code>{" "}
              の行が{"「✔\u00a0Connected」"}なら使えます。
            </span>
          </li>
        </ol>
      </div>
    </section>
  );
}

/**
 * 入れ方 (Codex)。設定は利用者が自分で ~/.codex/config.toml に足す (このサービスは ~/.codex を書き換えない)。
 * ログインは codex mcp login。ブラウザを開けない端末のために --no-browser も言う。
 */
function InstallCodex({ p }: { p: MyPluginDetail }) {
  const h = useId();
  return (
    <section className="plugin-section" aria-labelledby={h}>
      <h2 className="section-heading" id={h}>
        入れ方 (Codex)
      </h2>
      <div className="card card-pad guide-card" data-install-target="codex">
        <ol className="guide-steps">
          <li>
            <span className="guide-step-title" data-aidd-copy="label">
              設定を、自分で config.toml に足す
            </span>
            <span className="guide-step-body" data-aidd-copy="next_action">
              <code data-aidd-copy="value">~/.codex/config.toml</code>{" "}
              を開き、末尾に次の 2 行を足して保存します。このサービスは、あなたの ~/.codex を書き換えません。
            </span>
            <CopyField label="Codex の設定" value={p.codexConfig} multiline />
          </li>
          <li>
            <span className="guide-step-title" data-aidd-copy="label">
              ログインする
            </span>
            <CopyField
              label="Codex でログインするコマンド"
              value={p.codexLogin}
              hint="開いたブラウザで、この画面と同じアカウントと確認コードを入れ、「許可する」を押します。"
            />
            <span className="guide-step-body" data-aidd-copy="next_action">
              ブラウザを開けない端末 (ssh の先など) では、末尾に <code data-aidd-copy="value">--no-browser</code>{" "}
              を付けます。出てきた URL を手元のブラウザで開いてログインし、案内に従って戻り先の URL を端末に貼ります。
            </span>
          </li>
          <li>
            <span className="guide-step-title" data-aidd-copy="label">
              つながったことを確かめる
            </span>
            <span className="guide-step-body" data-aidd-copy="next_action">
              端末で <code data-aidd-copy="value">codex mcp list</code> を実行し、<code data-aidd-copy="value">{p.slug}</code>{" "}
              の行が出れば登録できています。
            </span>
          </li>
        </ol>
      </div>
    </section>
  );
}

/** 頼み方の例。作った人が書いたものか、skill の説明から作ったものかを分けて言う (後者は書いた人の言葉ではない)。 */
function Examples({ p }: { p: MyPluginDetail }) {
  const h = useId();
  const derived = p.guide.source === "derived";
  return (
    <section className="plugin-section" aria-labelledby={h}>
      <h2 className="section-heading" id={h}>
        頼み方の例
        {derived ? <Badge tone="tag">skill の説明から作った例</Badge> : null}
      </h2>
      <div className="card card-pad guide-card">
        {p.guide.summary === "" ? null : <p data-aidd-copy="value">{p.guide.summary}</p>}
        <p className="guide-note" data-aidd-copy="next_action">
          {derived
            ? "skill の説明から作った例です。写したら、自分の作業に合わせて言葉を直して頼んでください。"
            : "このプラグインを作った人が書いた例です。写して、対象や材料を自分の作業に置き換えて頼んでください。"}
        </p>
        <ul className="guide-examples">
          {p.guide.examples.map((e, i) => (
            <Example key={`${i}:${e.prompt}`} prompt={e.prompt} skill={e.skill} />
          ))}
        </ul>
      </div>
    </section>
  );
}

function Example({ prompt, skill }: { prompt: string; skill?: string }) {
  const id = useId();
  return (
    <li className="guide-example">
      <span className="guide-example-main">
        <span className="guide-example-text" id={id} data-aidd-copy="value">
          {prompt}
        </span>
        {skill === undefined ? null : (
          <span className="sheet-row-sub" data-aidd-copy="value">
            使う skill: <code data-aidd-copy="value">{skill}</code>
          </span>
        )}
      </span>
      <CopyButton value={prompt} what="頼み方の例" describedBy={id} />
    </li>
  );
}

/** 先頭の PREVIEW 件だけを出し、残りは「すべて表示」にたたむ。 */
function Folded<T>({ items, keyOf, render }: { items: T[]; keyOf: (t: T) => string; render: (t: T) => ReactNode }) {
  const shown = items.slice(0, PREVIEW);
  const rest = items.slice(PREVIEW);
  return (
    <>
      <ul className="sheet-list">
        {shown.map((t) => (
          <li key={keyOf(t)} className="skill-row">
            {render(t)}
          </li>
        ))}
      </ul>
      {rest.length === 0 ? null : (
        <details className="disclosure">
          <summary>すべて表示 (ほか {formatInt(rest.length)}件)</summary>
          <div className="disclosure-body">
            <ul className="sheet-list">
              {rest.map((t) => (
                <li key={keyOf(t)} className="skill-row">
                  {render(t)}
                </li>
              ))}
            </ul>
          </div>
        </details>
      )}
    </>
  );
}

/** / で呼べるコマンド (MCP の prompt)。Claude Code の / の一覧に出る形を主に、打ち込む形を添える。 */
function Commands({ p }: { p: MyPluginDetail }) {
  const h = useId();
  const hasCommand = p.commands.some((c) => c.kind === "command");
  return (
    <section className="plugin-section" aria-labelledby={h}>
      <h2 className="section-heading" id={h}>
        / で呼べるコマンド
        <span className="count" data-aidd-copy="value">
          {formatInt(p.commands.length)}件
        </span>
      </h2>
      {p.commands.length === 0 ? (
        <EmptyState title="/ で呼べるコマンドはありません">
          <p data-aidd-copy="next_action">ふだんの言葉で頼むと、手元の Claude Code・Codex が必要な中身を読みに行きます。</p>
        </EmptyState>
      ) : (
        <div className="card card-pad">
          <p className="guide-note" data-aidd-copy="next_action">
            Claude Code で <kbd className="kbd" data-aidd-copy="value">/</kbd> を打つと「/{p.slug}:名前 (MCP)」の形で並びます。選ぶと手順が会話に入るので、続けて頼みたいことを書きます。
            {hasCommand
              ? " 「コマンド」の印があるものは、名前の後ろに空白を空けて引数を 1 語で書けます。長い指示は、選んだあとに会話で続けて書きます。"
              : ""}
          </p>
          <Folded items={p.commands} keyOf={(c) => `${c.kind}:${c.prompt}`} render={(c) => <CommandItem slug={p.slug} c={c} />} />
        </div>
      )}
    </section>
  );
}

function CommandItem({ slug, c }: { slug: string; c: MyPluginDetail["commands"][number] }) {
  return (
    <span className="sheet-row-main">
      <span className="sheet-row-title" data-aidd-copy="label">
        <code data-aidd-copy="value">
          /{slug}:{c.prompt}
        </code>
        {c.kind === "command" ? <Badge tone="tag">コマンド</Badge> : null}
      </span>
      {c.description === "" ? null : (
        <span className="sheet-row-sub cell-clamp" data-aidd-copy="value">
          {c.description}
        </span>
      )}
      {c.argumentHint === "" ? null : (
        <span className="sheet-row-sub" data-aidd-copy="value">
          引数: <code data-aidd-copy="value">{c.argumentHint}</code>
        </span>
      )}
      <span className="sheet-row-sub" data-aidd-copy="value">
        打ち込むとき: <code data-aidd-copy="value">{c.slash}</code>
      </span>
    </span>
  );
}

/**
 * サブエージェント。手元の client (Claude Code・Codex) が get_agent で定義を読み、subagent として動かす (入れなくても使える)。
 * runtime pack があれば、同意して入れると名前で呼べる (手順は LocalRuntime の節。文の正本は src/mcp/prep-text.ts)。
 */
function Agents({ p }: { p: MyPluginDetail }) {
  const h = useId();
  if (p.agents.length === 0) return null;
  return (
    <section className="plugin-section" aria-labelledby={h}>
      <h2 className="section-heading" id={h}>
        サブエージェント
        <span className="count" data-aidd-copy="value">
          {formatInt(p.agents.length)}件
        </span>
      </h2>
      <div className="card card-pad">
        <p className="guide-note" data-aidd-copy="next_action">
          {p.local.mode === "pack" ? "入れなくても、" : ""}
          手順の途中で要るときに、手元の Claude Code・Codex が定義を読んで、サブエージェントとして動かします。
          {p.local.mode === "pack" ? "入れると、名前で呼べます (下の「手元で動かすもの」)。" : ""}
          名前を挙げて「{p.agents[0]!.name} で確かめて」と頼むこともできます。
        </p>
        <Folded
          items={p.agents}
          keyOf={(a) => a.name}
          render={(a) => (
            <span className="sheet-row-main">
              <span className="sheet-row-title" data-aidd-copy="label">
                <code data-aidd-copy="value">{a.name}</code>
              </span>
              {a.description === "" ? null : (
                <span className="sheet-row-sub cell-clamp" data-aidd-copy="value">
                  {a.description}
                </span>
              )}
            </span>
          )}
        />
      </div>
    </section>
  );
}

/** 手元で動かす部品の内訳 (数の分かるフックとサブエージェントを先に、スクリプトを最後に)。 */
function localParts(hooks: number, agents: number): string {
  const counted = [
    hooks === 0 ? null : `フック ${formatInt(hooks)}件`,
    agents === 0 ? null : `サブエージェント ${formatInt(agents)}件`,
  ].filter((s) => s !== null);
  return counted.length === 0 ? "スクリプト" : `${counted.join("・")}とスクリプト`;
}

/**
 * 手元で動かすもの (script・hook・subagent)。prepare_runtime が手順を返し、手元の client (Claude Code・Codex) が利用者のパソコンに用意する。
 * 手順の文は web/components/local-runtime.tsx (使い方の全体と管理者のプラグインの仕様と同じ事実)。
 */
function LocalRuntime({ p }: { p: MyPluginDetail }) {
  const h = useId();
  const local = p.local;
  if (local.mode === "none") return null;
  return (
    <section className="plugin-section" aria-labelledby={h}>
      <h2 className="section-heading" id={h}>
        手元で動かすもの
      </h2>
      <div className="card card-pad guide-card">
        {local.mode === "off" ? (
          <p data-aidd-copy="value">
            このプラグインは、手元で動かす部品 (フックとスクリプト) を MCP では配っていません。{local.reason}
          </p>
        ) : (
          <>
            <p data-aidd-copy="value">
              このプラグインには、あなたのパソコンで動かす部品があります (
              {localParts(local.hooks.length, p.agents.length)}・
              {formatInt(local.files)}ファイル・{bytesToMb(local.bytes)}{"\u00a0MB"})。
            </p>
            <LocalRuntimeSteps plugin={{ slug: p.slug, spec: local, agents: p.agents.length }} />
          </>
        )}
      </div>
    </section>
  );
}

/** できること。AI が裏で呼ぶ tool を出す (利用者が打つものではない。何が届くかを知るため)。 */
function Abilities({ p }: { p: MyPluginDetail }) {
  const h = useId();
  return (
    <section className="plugin-section" aria-labelledby={h}>
      <h2 className="section-heading" id={h}>
        MCP で届くもの
      </h2>
      <div className="card card-pad">
        <dl className="def-list">
          <dt>このプラグイン</dt>
          <dd>{p.guide.summary === "" ? p.description : p.guide.summary}</dd>
          <dt>裏で呼ぶ操作</dt>
          <dd>
            <ul className="spec-list">
              {p.tools.map((t) => (
                <li key={t.name} data-aidd-copy="value">
                  {t.title} <code data-aidd-copy="value">{t.name}</code>
                </li>
              ))}
            </ul>
            手元の Claude Code・Codex が、必要なときに自分で呼びます。打ち込む必要はありません。
          </dd>
          <dt>接続先</dt>
          <dd className="spec-url">{p.url}</dd>
        </dl>
      </div>
    </section>
  );
}

/**
 * 届け方ごとに、利用者が次にすること。届け方の句そのもの (誰が何で動かすか) は見出しに出る src/catalog.ts の ROUTE_TEXT なので、
 * ここでは繰り返さず、画面のどこから使うかだけを書く。
 */
const VIA_NEXT: Record<ExcludedVia, string> = {
  prompt: "上の「/ で呼べるコマンド」から使えます。",
  agent: "上の「サブエージェント」から使えます。",
  pack: "手元の Claude Code・Codex が用意すると、あなたのパソコンで使えます (上の「手元で動かすもの」)。",
  none: "この MCP では使えません。要るときは、管理者に知らせてください。",
};

/**
 * この MCP で届かないもの。MCP の本文 (get_skill・get_reference) に入れていないファイルを、届け方ごとに出す。
 * 本文がこれらの名前を挙げていても get_reference では読めないので、打ち間違いか配っていないものかを、ここで見分けられるようにする。
 */
function Unreachable({ p }: { p: MyPluginDetail }) {
  const h = useId();
  const groups = groupExcluded(p.excluded);
  return (
    <section className="plugin-section" aria-labelledby={h}>
      <h2 className="section-heading" id={h}>
        この MCP で届かないもの
      </h2>
      {groups.length === 0 ? (
        <EmptyState title="届かないものはありません">
          <p data-aidd-copy="next_action">このプラグインのファイルは、すべて MCP の本文で読めます。</p>
        </EmptyState>
      ) : (
        <div className="card card-pad">
          <p className="guide-note" data-aidd-copy="next_action">
            MCP の本文 (skill の本文と参照) に入れていないファイルです。手元の Claude Code・Codex が本文の中でこれらの名前を見つけても、MCP の本文としては読めません。代わりの届け方があるものは、そちらで使えます。
          </p>
          {groups.map((g) => (
            <div key={g.via} className="unreachable-group" data-via={g.via}>
              <h3 className="sheet-row-title" data-aidd-copy="label">
                {viaLabel(g.via)}
                <span className="count" data-aidd-copy="value">
                  {formatInt(g.files)}ファイル
                </span>
              </h3>
              <p className="sheet-row-sub" data-aidd-copy="value">
                {g.kinds.map((k) => excludedFilesLabel(k.kind, k.files)).join("・")}
              </p>
              <p className="guide-note" data-aidd-copy="next_action">
                {VIA_NEXT[g.via]}
              </p>
              <Folded items={g.items} keyOf={(e) => e.path} render={(e) => <UnreachableItem e={e} />} />
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

function UnreachableItem({ e }: { e: ExcludedEntry }) {
  return (
    <span className="sheet-row-main">
      <span className="sheet-row-title" data-aidd-copy="label">
        <code data-aidd-copy="value">{e.path}</code>
      </span>
      <span className="sheet-row-sub" data-aidd-copy="value">
        {excludedKindLabel(e.kind)}
        {e.files === undefined ? "" : `・${formatInt(e.files)}ファイル`}・{e.reason}
      </span>
    </span>
  );
}
