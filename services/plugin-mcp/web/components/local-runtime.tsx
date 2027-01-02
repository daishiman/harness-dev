// 手元で動かす部品 (script・hook・subagent・依存) の説明。使い方 (全体)・1 つのプラグインの使い方・管理者のプラグインの仕様の 3 つが使う。
//
// 事実は 1 か所 (下の runtimeFacts) に書き、画面ごとに違うのは主語 (あなた / 使う人) と並べ方だけにする。
// 事実の正本は prepare_runtime の応答 (src/mcp/local.ts の composeRuntime)。次の文は、応答と同じ文を src/mcp/prep-text.ts の
// PREP_TEXT から読む (画面に写しを持たない。prep-text.ts は import の無い pure な module なので、画面の bundle に入れてよい):
//   - hook の書き先: Claude Code は <project>/.claude/settings.local.json、Codex は <git の根>/.codex/hooks.json と /hooks での trust
//   - subagent の書き先: .claude/agents/<name>.md と .codex/agents/<name>.toml
//   - 依存の段は --ignore-scripts で入れる (install script は動かない)
//   - 取り消しの後: 手元の pack と入れた hook・agent は残る (片付け方。web/components/prep-text.tsx の CleanupText)
// 画面だけの文 (段の見出しと、つなぎの 1 文) は、ここに書く。取りに来る流れ (期限つきの URL・SHA-256 の照合・同じ版は取り直さない) も同じ。
// URL の期限の長さは書かない (長さは PREP_TEXT.revokeConnection の文にだけある)。

import { Fragment } from "react";
import type { ReactNode } from "react";
import { PREP_TEXT, RUNTIME_BASE_NEEDS } from "../../src/mcp/prep-text.ts";
import type { LocalRuntimeSpec } from "../api.ts";
import { HookList } from "../ui.tsx";
import { CleanupText, PrepText } from "./prep-text.tsx";

type PackSpec = Extract<LocalRuntimeSpec, { mode: "pack" }>;
type Audience = "member" | "admin";

/**
 * 手順を出すプラグイン。agents はサブエージェントの数 (渡さなければ分からないものとして、ある場合の文で出す)。
 * 依存 (runtime.setup) の有無は LocalRuntimeSpec に無いので、依存の段はいつも「ある場合」の文で出す。
 */
interface PluginParts {
  slug: string;
  spec: PackSpec;
  agents?: number | undefined;
}

interface Fact {
  key: string;
  /** 利用者の画面の手順の見出し。 */
  title: string;
  body: ReactNode;
  /** 本文の後に置く一覧 (書き先・フックの登録など)。 */
  extra?: ReactNode;
}

const C = ({ children }: { children: string }) => <code data-aidd-copy="value">{children}</code>;

/** 書き先の一覧 (Claude Code と Codex)。文は PREP_TEXT のもの。 */
function Targets({ texts }: { texts: readonly string[] }) {
  return (
    <ul className="spec-list">
      {texts.map((t) => (
        <li key={t} data-aidd-copy="value">
          <PrepText text={t} />
        </li>
      ))}
    </ul>
  );
}

/** 「sha256sum か shasum」のような選べるものは、名前ごとに code にする。 */
function Need({ name }: { name: string }) {
  const alts = name.split(" か ");
  return (
    <>
      {alts.map((a, i) => (
        <Fragment key={a}>
          {i === 0 ? "" : " か "}
          <C>{a}</C>
        </Fragment>
      ))}
    </>
  );
}

/** 要るコマンド。プラグインが決まっていないとき (使い方の全体) は、プラグインによって増えるものを言う。 */
function Needs({ needs }: { needs: readonly string[] | null }) {
  const names = [...RUNTIME_BASE_NEEDS, ...(needs ?? [])];
  return (
    <>
      {names.map((n, i) => (
        <span key={n} data-aidd-copy="value">
          {i === 0 ? "" : "・"}
          <Need name={n} />
        </span>
      ))}
      {needs === null ? (
        <>
          。プラグインによって <C>python3</C>・<C>node</C>・<C>bash</C> も要ります (各プラグインの使い方にあります)。
        </>
      ) : null}
    </>
  );
}

/**
 * 手元の部品の事実を、出す順に並べる。plugin が null なら、どのプラグインにも言えることだけを書く。
 * hook の無いプラグインでは hook の段を、サブエージェントが無いと分かっているプラグインでは subagent の段を出さない。
 */
function runtimeFacts(audience: Audience, plugin: PluginParts | null): Fact[] {
  const who = audience === "member" ? "あなた" : "使う人";
  const hooks = plugin === null ? null : plugin.spec.hooks;
  const agents = plugin?.agents;
  const facts: Fact[] = [
    {
      key: "fetch",
      title: "最初に使うとき、手元の Claude Code・Codex が用意する",
      body: (
        <>
          手元の Claude Code か Codex が <C>prepare_runtime</C> を呼び、期限の短い URL から部品を取りに来て、
          <C>~/.cache/plugin-mcp</C> に置きます。届いた中身は一覧の値 (SHA-256) と照らしてから広げるので、途中で変わっていれば使いません。同じ版がもうあれば、取り直しません。
          {audience === "admin" ? "取りに来るたびに 3 つの確かめをし、監査ログに「手元の部品の取得」と残ります。" : ""}
        </>
      ),
    },
  ];
  // 書き先の守り (writeScope) は hook と subagent の両方の install に効く。両方の段が出るときは hook の段で 1 度だけ言う。
  const hooksShown = hooks === null || hooks.length > 0;
  if (hooksShown) {
    facts.push({
      key: "hooks",
      title: `フックは、${who}が同意したときだけ入れる`,
      body: (
        <>
          フックは、Claude Code や Codex が作業の前後に自動で動かす検査です。入れる前に、いつ何を動かすかの一覧が会話に出ます。
          <PrepText text={PREP_TEXT.writeScope} />
          同意したときだけ、次の場所に書き足します。
        </>
      ),
      extra: (
        <>
          <Targets texts={[PREP_TEXT.claudeHooks, PREP_TEXT.codexHooks]} />
          {hooks === null ? null : <HookList hooks={hooks} />}
        </>
      ),
    });
  }
  if (agents === undefined || agents > 0) {
    facts.push({
      key: "agents",
      title: `サブエージェントも、${who}が同意したときだけ入れる`,
      body: (
        <>
          {agents === undefined ? "サブエージェントのあるプラグインでは、" : ""}
          入れると、名前を挙げてサブエージェントを呼べます (入れなくても、手元の Claude Code・Codex が定義を読んで動かします)。
          {PREP_TEXT.noOverwrite}
          {hooksShown ? null : <PrepText text={PREP_TEXT.writeScope} />}
        </>
      ),
      extra: <Targets texts={[PREP_TEXT.claudeAgents, PREP_TEXT.codexAgents]} />,
    });
  }
  facts.push(
    {
      key: "setup",
      title: "依存は、部品の置き場の中にだけ入れる",
      body: (
        <>
          依存 (npm の package など) のあるプラグインでは、{PREP_TEXT.setupWhere}
          <PrepText text={PREP_TEXT.setupSkipped} />
        </>
      ),
    },
    {
      key: "needs",
      title: "使う前に、要るコマンドを入れておく",
      body: <Needs needs={plugin === null ? null : plugin.spec.needs} />,
    },
    {
      key: "cleanup",
      title: "使わなくなったら、片付けを頼む",
      body: <CleanupText slug={plugin === null ? null : plugin.slug} />,
    },
  );
  return facts;
}

/**
 * 利用者の画面の手順 (番号付き)。plugin を渡さないと、どのプラグインにも共通の説明になる (使い方の全体)。
 */
export function LocalRuntimeSteps({ plugin }: { plugin?: PluginParts }) {
  return (
    <ol className="guide-steps">
      {runtimeFacts("member", plugin ?? null).map((f) => (
        <li key={f.key}>
          <span className="guide-step-title" data-aidd-copy="label">
            {f.title}
          </span>
          <span className="guide-step-body" data-aidd-copy="next_action">
            {f.body}
          </span>
          {f.extra}
        </li>
      ))}
    </ol>
  );
}

/** 管理者のプラグインの仕様に置く短い形 (見出しを付けず、事実だけを並べる)。 */
export function LocalRuntimeSummary({ slug, spec, agents }: PluginParts) {
  return (
    <ul className="spec-list">
      {runtimeFacts("admin", { slug, spec, agents }).map((f) => (
        <li key={f.key}>
          <span data-aidd-copy="value">{f.body}</span>
          {f.extra}
        </li>
      ))}
    </ul>
  );
}
