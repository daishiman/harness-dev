// プラグイン (T08 の管理者のホーム)。
//
// 中心の名詞はプラグイン。権限を付けるときの問いは「このプラグインは何をするもので、付けた人の手元に何が届くか。
// それを、誰に使わせるか」なので、その順に読める形にする:
//   一覧で選ぶ → 詳細で中身 (できること・MCP としての仕様) と使える人を読む → 「使える人を編集」で sheet を開く。
// 格子 (人 × プラグイン) は列が増えるほど横に送るしかなく、何を付けているのかも読めなかったので使わない。
//
// 広い画面 (この画面の幅が 720px 以上) は一覧と詳細を横に並べ、選ぶと URL だけを置き換える (履歴を増やさない)。
// 狭い画面は一覧か詳細の片方だけを出し、詳細は URL を積む (ブラウザの「戻る」で一覧へ戻れる)。
// 仕様 (GET /api/plugins/:slug) は目録から作る固定の値なので、開いている間は module の Map に持ち、選び直しで読み直さない。

import { useEffect, useId, useLayoutEffect, useMemo, useRef, useState } from "react";
import type { MouseEvent, RefObject } from "react";
import { api } from "../api.ts";
import type { GrantsView, PluginRow, PluginSpec, UserRow } from "../api.ts";
import { bytesToMb, excludedFilesLabel, formatDate, formatInt } from "../format.ts";
import { grantSet, gridKey, matchesQuery, personLabel, pluginPath, pluginSlugFromPath, sortUsers } from "../logic.ts";
import { LocalRuntimeSummary } from "../components/local-runtime.tsx";
import { RevokedPermissionText } from "../components/prep-text.tsx";
import { Badge, CopyField, EmptyState, Facts, LoadFailed, Loading, useLoad, useToast } from "../ui.tsx";
import type { Load, ScreenProps } from "../ui.tsx";
import { AccessSheet } from "./AccessSheet.tsx";
import type { SheetFocus } from "./AccessSheet.tsx";

/** 一覧と詳細を横に並べる、この画面の幅の下限 */
const WIDE_MIN = 720;
/** 詳細に出す「使える人」と「できること」の数 (残りは数だけ、またはたたむ) */
const PREVIEW = 5;

const COLLATOR = new Intl.Collator("ja");

export function PluginsHome({ path, navigate }: ScreenProps) {
  const { load, reload } = useLoad(api.grants);
  const slug = pluginSlugFromPath(path);
  const [sheet, setSheet] = useState<SheetFocus | null>(null);
  const [ref, wide] = useWide<HTMLElement>();

  // 狭い画面で詳細を開いたら見出しへ、一覧へ戻ったら元の行へ focus を移す (読み上げで今いる場所が分かるように)
  const headingRef = useRef<HTMLHeadingElement | null>(null);
  const prevSlug = useRef<string | null>(slug);
  useEffect(() => {
    const before = prevSlug.current;
    prevSlug.current = slug;
    if (wide || before === slug) return;
    if (slug !== null) headingRef.current?.focus();
    else if (before !== null) document.querySelector<HTMLElement>(`a[data-slug="${CSS.escape(before)}"]`)?.focus();
  }, [slug, wide]);

  // 広い画面で一覧の下の方から選んだとき、詳細の頭が画面の上 (ヘッダーの裏) へ流れていれば、頭が見える所まで戻す。
  // 詳細は一覧と同じページの scroll で読む (詳細の中に別の scroll を持たない)
  const detailRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    if (!wide || slug === null) return;
    const top = detailRef.current?.getBoundingClientRect().top;
    if (top === undefined) return;
    const headerBottom = document.querySelector(".app-header")?.getBoundingClientRect().bottom ?? 0;
    if (top < headerBottom) scrollTo({ top: scrollY + top - headerBottom - 12 });
  }, [slug, wide]);

  const pick = (s: string) => navigate(pluginPath(s), wide ? { replace: true, keepScroll: true } : {});
  const showList = wide || slug === null;
  const showDetail = wide || slug !== null;

  return (
    <section data-aidd-screen="plugins" ref={ref}>
      <h1 className="page-title">プラグイン</h1>
      {showList ? (
        <p data-aidd-copy="next_action">
          プラグインを選ぶと、何をするものか・MCP として何が届くか・誰が使えるかが分かります。中身を確かめてから、使える人を選んでください。
        </p>
      ) : null}
      {load.state === "loading" ? <Loading /> : null}
      {load.state === "failed" ? <LoadFailed error={load.error} onRetry={reload} /> : null}
      {load.state === "ready" ? (
        <div className={wide ? "plugins-home is-wide" : "plugins-home"}>
          {showList ? <PluginList view={load.data} current={slug} onPick={pick} /> : null}
          {showDetail ? (
            <div className="plugins-detail" ref={detailRef}>
              {!wide ? (
                <div className="demo-row">
                  <button type="button" className="btn btn-tertiary" onClick={() => navigate(pluginPath(null))}>
                    ← プラグイン一覧
                  </button>
                </div>
              ) : null}
              <DetailOrPrompt
                view={load.data}
                slug={slug}
                headingRef={headingRef}
                reload={reload}
                onEdit={(s) => setSheet({ kind: "plugin", slug: s })}
              />
            </div>
          ) : null}
        </div>
      ) : null}
      {sheet !== null && load.state === "ready" ? (
        <AccessSheet view={load.data} focus={sheet} onClose={() => setSheet(null)} onChanged={reload} />
      ) : null}
    </section>
  );
}

/**
 * この画面の幅が WIDE_MIN 以上か。最初の描画の前 (layout effect) に 1 回測り、片方だけを描いた後にもう片方へ
 * 切り替わるちらつきを避ける。その後は ResizeObserver で追う。
 */
function useWide<T extends HTMLElement>(): [RefObject<T | null>, boolean] {
  const ref = useRef<T | null>(null);
  const [wide, setWide] = useState(false);
  useLayoutEffect(() => {
    const el = ref.current;
    if (el === null) return;
    setWide(el.getBoundingClientRect().width >= WIDE_MIN);
    if (typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver((entries) => {
      const w = entries[0]?.contentRect.width;
      if (w !== undefined) setWide(w >= WIDE_MIN);
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return [ref, wide];
}

function holdersOf(view: GrantsView): Map<string, number> {
  const m = new Map<string, number>();
  for (const g of view.grants) m.set(g.slug, (m.get(g.slug) ?? 0) + 1);
  return m;
}

function statusBadge(p: PluginRow) {
  if (!p.inCatalog) return <Badge tone="warning">! 一覧に無い</Badge>;
  return p.published ? <Badge tone="success">✓ 公開中</Badge> : <Badge tone="closed">非公開</Badge>;
}

// --- 一覧 ----------------------------------------------------------------------------------

function PluginList({ view, current, onPick }: { view: GrantsView; current: string | null; onPick: (slug: string) => void }) {
  const searchId = useId();
  const [query, setQuery] = useState("");
  const holders = useMemo(() => holdersOf(view), [view]);
  // 一覧から外れたもの (Worker に同梱していない) は後ろへ。その中は名前の順
  const rows = useMemo(
    () =>
      [...view.plugins].sort((a, b) =>
        a.inCatalog === b.inCatalog ? COLLATOR.compare(a.name, b.name) : a.inCatalog ? -1 : 1,
      ),
    [view.plugins],
  );
  const visible = rows.filter((p) => matchesQuery([p.name, p.slug, p.description], query));
  const inCatalog = rows.filter((p) => p.inCatalog);
  const published = inCatalog.filter((p) => p.published).length;

  // 修飾キー付き (新しいタブで開くなど) はブラウザに任せる。ふつうに押したときだけ画面の中で移る
  const onClick = (e: MouseEvent<HTMLAnchorElement>, slug: string) => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    onPick(slug);
  };

  if (rows.length === 0) {
    return (
      <div className="plugins-list">
        <EmptyState title="プラグインがありません">
          <p data-aidd-copy="next_action">Worker に同梱する一覧を作り直してから、もう一度開いてください。</p>
        </EmptyState>
        <SkippedPlugins list={view.skippedPlugins} />
      </div>
    );
  }

  return (
    <div className="plugins-list">
      <h2 className="section-heading">
        一覧
        <span className="count" data-aidd-copy="value">
          公開中 {formatInt(published)} / {formatInt(inCatalog.length)}件
        </span>
      </h2>
      <div className="field">
        <label htmlFor={searchId}>プラグインを探す</label>
        <input
          id={searchId}
          type="search"
          value={query}
          placeholder="名前・説明の一部"
          autoComplete="off"
          onChange={(e) => setQuery(e.currentTarget.value)}
        />
      </div>
      {visible.length === 0 ? (
        <EmptyState title="当てはまるプラグインがありません">
          <p data-aidd-copy="next_action">語を変えるか、消してからもう一度探してください。</p>
        </EmptyState>
      ) : (
        <ul className="plugin-list card" aria-label="プラグインの一覧">
          {visible.map((p) => (
            <li key={p.slug}>
              <a
                href={pluginPath(p.slug)}
                data-slug={p.slug}
                className="plugin-item"
                aria-current={p.slug === current ? "page" : undefined}
                onClick={(e) => onClick(e, p.slug)}
              >
                {/* 1 件を 3 行に収める: 名前と状態 / 説明 (1 行で切る。全文は詳細に出す) / スキルの数と使える人数 */}
                <span className="plugin-item-head">
                  <span className="plugin-item-title" data-aidd-copy="label">
                    {p.name}
                  </span>
                  <span className="plugin-item-badge">{statusBadge(p)}</span>
                </span>
                {p.description === "" ? null : (
                  <span className="plugin-item-desc" data-aidd-copy="value">
                    {p.description}
                  </span>
                )}
                <span className="plugin-item-sub" data-aidd-copy="value">
                  <Facts items={[`スキル ${formatInt(p.skills)}`, `${formatInt(holders.get(p.slug) ?? 0)}人が使える`]} />
                </span>
              </a>
            </li>
          ))}
        </ul>
      )}
      <SkippedPlugins list={view.skippedPlugins} />
    </div>
  );
}

/**
 * 目録を作るときに MCP の経路から外したプラグイン (目録の skippedPlugins)。権限は付けられないので、選べる行にはせず、
 * 一覧の末尾に slug と理由だけを出す。理由の文は目録のもので、画面は持たない。0 件なら節ごと出さない。
 */
function SkippedPlugins({ list }: { list: GrantsView["skippedPlugins"] }) {
  const h = useId();
  if (list.length === 0) return null;
  return (
    <section className="plugins-skipped" aria-labelledby={h}>
      <h3 className="section-heading" id={h}>
        MCP に載せていないプラグイン
        <span className="count" data-aidd-copy="value">
          {formatInt(list.length)}件
        </span>
      </h3>
      <p data-aidd-copy="value">目録を作るときに MCP の経路から外したプラグインです。権限は付けられません。</p>
      <ul className="sheet-list card card-pad">
        {list.map((s) => (
          <li key={s.slug} className="sheet-row">
            <span className="sheet-row-main">
              <code className="sheet-row-title" data-aidd-copy="value">
                {s.slug}
              </code>
              <span className="sheet-row-sub" data-aidd-copy="value">
                {s.reason}
              </span>
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

// --- 詳細 ----------------------------------------------------------------------------------

interface DetailProps {
  view: GrantsView;
  slug: string | null;
  headingRef: RefObject<HTMLHeadingElement | null>;
  reload: () => void;
  onEdit: (slug: string) => void;
}

function DetailOrPrompt({ view, slug, headingRef, reload, onEdit }: DetailProps) {
  if (slug === null) {
    return (
      <EmptyState title="プラグインを選んでください">
        <p data-aidd-copy="next_action">左の一覧から選ぶと、中身と使える人がここに出ます。</p>
      </EmptyState>
    );
  }
  const plugin = view.plugins.find((p) => p.slug === slug);
  if (plugin === undefined) {
    return (
      <EmptyState title="このプラグインは見つかりません">
        <p data-aidd-copy="next_action">名前が変わったか、一覧から外れた可能性があります。一覧から選び直してください。</p>
      </EmptyState>
    );
  }
  // key で選び直すたびに作り直す (前のプラグインの仕様や送信中の状態を持ち越さない)
  return <PluginDetail key={slug} view={view} plugin={plugin} headingRef={headingRef} reload={reload} onEdit={onEdit} />;
}

function PluginDetail({
  view,
  plugin,
  headingRef,
  reload,
  onEdit,
}: Omit<DetailProps, "slug"> & { plugin: PluginRow }) {
  const holders = useMemo(() => {
    const keys = grantSet(view.grants);
    return sortUsers(view.users).filter((u) => keys.has(gridKey(u.id, plugin.slug)));
  }, [view, plugin.slug]);

  return (
    <article className="plugin-detail" aria-labelledby={`plugin-${plugin.slug}`}>
      <header className="plugin-detail-head">
        <h2 id={`plugin-${plugin.slug}`} ref={headingRef} tabIndex={-1} className="plugin-detail-title">
          {plugin.name}
        </h2>
        <p className="plugin-detail-meta" data-aidd-copy="value">
          <Facts
            items={[
              plugin.version === "" ? "版の記録なし" : `版 ${plugin.version}`,
              plugin.slug,
              `更新 ${formatDate(plugin.updatedAt)}`,
            ]}
          />
        </p>
        {plugin.description === "" ? null : (
          <p className="plugin-detail-desc" data-aidd-copy="value">
            {plugin.description}
          </p>
        )}
      </header>

      {!plugin.inCatalog ? (
        <div className="caution-panel" role="note">
          <p>
            このプラグインは、Worker に同梱した一覧にありません。MCP としては届かないので、公開や使える人は変えられません。
            一覧を作り直して同梱すると、また選べるようになります。
          </p>
        </div>
      ) : (
        <>
          <PublishSwitch plugin={plugin} holders={holders.length} reload={reload} />
          <Holders plugin={plugin} holders={holders} onEdit={() => onEdit(plugin.slug)} />
          <SpecSections slug={plugin.slug} />
        </>
      )}
    </article>
  );
}

/**
 * 公開・非公開の切り替え。元に戻せる操作なので確認を挟まず、その場で反映して toast に「元に戻す」を置く。
 * 状態は文で言い切る (切り替えの見た目だけに頼らない)。
 */
function PublishSwitch({ plugin, holders, reload }: { plugin: PluginRow; holders: number; reload: () => void }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const descId = useId();

  const toggle = async (next: boolean, withUndo: boolean) => {
    setBusy(true);
    try {
      await api.setPublished(plugin.slug, next);
      const undo = withUndo ? { label: "元に戻す", run: () => void toggle(!next, false) } : undefined;
      toast.show(
        next
          ? { tone: "success", message: `${plugin.name} を公開しました`, sub: "使える人が、次の呼び出しから使えます。", action: undo }
          : { tone: "success", message: `${plugin.name} を非公開にしました`, sub: "非公開の間は、使える人も MCP を使えません。", action: undo },
      );
    } catch (e) {
      toast.fail(e);
    } finally {
      setBusy(false);
      reload();
    }
  };

  const state = plugin.published
    ? `公開中です。使える人 ${formatInt(holders)}人が、MCP で使えます。`
    : `非公開です。使える人 (${formatInt(holders)}人) も、MCP では使えません。`;

  return (
    <div className="card card-pad plugin-publish">
      <label className="sheet-row">
        <input
          type="checkbox"
          role="switch"
          checked={plugin.published}
          disabled={busy}
          aria-describedby={descId}
          onChange={(e) => void toggle(e.currentTarget.checked, true)}
        />
        <span className="sheet-row-main">
          <span className="sheet-row-title" data-aidd-copy="label">
            公開する
          </span>
          <span className="sheet-row-sub" id={descId} data-aidd-copy="status">
            {state}
          </span>
        </span>
        {busy ? <span className="spinner" aria-hidden="true" /> : null}
      </label>
    </div>
  );
}

function personFacts(u: UserRow): (string | null)[] {
  return u.name === null ? [u.org ?? "名前と所属が未登録"] : [u.org ?? "所属が未登録", u.email];
}

/** 使える人の上位 (所属 → 名前の順)。編集は sheet で行い、ここは読むだけ。 */
function Holders({ plugin, holders, onEdit }: { plugin: PluginRow; holders: UserRow[]; onEdit: () => void }) {
  const shown = holders.slice(0, PREVIEW);
  const rest = holders.length - shown.length;
  return (
    <section className="plugin-section" aria-labelledby={`holders-${plugin.slug}`}>
      <h3 className="section-heading" id={`holders-${plugin.slug}`}>
        使える人
        <span className="count" data-aidd-copy="value">
          {formatInt(holders.length)}人
        </span>
      </h3>
      {holders.length === 0 ? (
        <EmptyState title="まだ誰も使えません">
          <p data-aidd-copy="next_action">下の中身を確かめてから、使ってよい人を選んでください。</p>
          <div className="demo-row">
            <button type="button" className="btn btn-primary" onClick={onEdit}>
              使える人を選ぶ
            </button>
          </div>
        </EmptyState>
      ) : (
        <div className="card card-pad plugin-holders">
          <ul className="sheet-list">
            {shown.map((u) => (
              <li key={u.id} className="holder-row">
                <span className="sheet-row-main">
                  <span className="sheet-row-title" data-aidd-copy="label">
                    {personLabel(u)}
                  </span>
                  <span className="sheet-row-sub" data-aidd-copy="value">
                    <Facts items={personFacts(u)} />
                  </span>
                </span>
                <span className="sheet-row-badges">
                  {u.role === "admin" ? <Badge tone="tag">管理者</Badge> : null}
                  {u.status === "suspended" ? <Badge tone="warning">! 停止中</Badge> : null}
                </span>
              </li>
            ))}
          </ul>
          {rest > 0 ? (
            <p className="plugin-holders-rest" data-aidd-copy="value">
              ほか {formatInt(rest)}人
            </p>
          ) : null}
          <div className="demo-row">
            <button type="button" className="btn btn-primary" onClick={onEdit}>
              使える人を編集
            </button>
          </div>
        </div>
      )}
    </section>
  );
}

// --- 中身と MCP としての仕様 ---------------------------------------------------------------

const specCache = new Map<string, PluginSpec>();

/** 仕様を読む。読めたものは Map に持ち、同じプラグインを選び直したときは読み直さない (目録から作る固定の値)。 */
function useSpec(slug: string): { load: Load<PluginSpec>; retry: () => void } {
  const [load, setLoad] = useState<Load<PluginSpec>>(() => {
    const hit = specCache.get(slug);
    return hit === undefined ? { state: "loading" } : { state: "ready", data: hit };
  });
  const [tick, setTick] = useState(0);
  useEffect(() => {
    if (specCache.has(slug)) return;
    let alive = true;
    setLoad({ state: "loading" });
    api.pluginSpec(slug).then(
      (data) => {
        specCache.set(slug, data);
        if (alive) setLoad({ state: "ready", data });
      },
      (error: unknown) => {
        if (alive) setLoad({ state: "failed", error });
      },
    );
    return () => {
      alive = false;
    };
  }, [slug, tick]);
  return { load, retry: () => setTick((n) => n + 1) };
}

function SpecSections({ slug }: { slug: string }) {
  const { load, retry } = useSpec(slug);
  if (load.state === "loading") return <Loading label="中身を読み込んでいます" />;
  if (load.state === "failed") return <LoadFailed error={load.error} onRetry={retry} />;
  const spec = load.data;
  return (
    <>
      <Skills spec={spec} />
      <GuideSpec spec={spec} />
      <McpSpec spec={spec} />
    </>
  );
}

function SkillItem({ s }: { s: PluginSpec["skills"][number] }) {
  return (
    <li className="skill-row">
      <span className="sheet-row-main">
        <span className="sheet-row-title" data-aidd-copy="label">
          {s.name}
        </span>
        {s.description === "" ? null : (
          <span className="sheet-row-sub cell-clamp" data-aidd-copy="value">
            {s.description}
          </span>
        )}
      </span>
      {s.userInvocable ? (
        <span className="sheet-row-badges">
          <Badge tone="tag">/ で呼べる</Badge>
        </span>
      ) : null}
    </li>
  );
}

/** できること (skill)。上位だけを出し、残りはたたむ (開くと全部が読める)。 */
function Skills({ spec }: { spec: PluginSpec }) {
  const shown = spec.skills.slice(0, PREVIEW);
  const rest = spec.skills.slice(PREVIEW);
  return (
    <section className="plugin-section" aria-labelledby={`skills-${spec.slug}`}>
      <h3 className="section-heading" id={`skills-${spec.slug}`}>
        できること
        <span className="count" data-aidd-copy="value">
          スキル {formatInt(spec.skills.length)}
        </span>
      </h3>
      {spec.skills.length === 0 ? (
        <EmptyState title="スキルがありません">
          <p data-aidd-copy="next_action">MCP では、読めるファイルと検査だけが届きます。</p>
        </EmptyState>
      ) : (
        <div className="card card-pad">
          <ul className="sheet-list">
            {shown.map((s) => (
              <SkillItem key={s.id} s={s} />
            ))}
          </ul>
          {rest.length === 0 ? null : (
            <details className="disclosure">
              <summary>すべて表示 (ほか {formatInt(rest.length)}件)</summary>
              <div className="disclosure-body">
                <ul className="sheet-list">
                  {rest.map((s) => (
                    <SkillItem key={s.id} s={s} />
                  ))}
                </ul>
              </div>
            </details>
          )}
        </div>
      )}
    </section>
  );
}

/**
 * 利用者に見える使い方 (頼み方の例)。権限のある人の「自分のプラグイン」→「使い方と頼み方を見る」に出るものと同じ。
 * 書いた人の例 (contract) が無いときは skill の説明から作った例 (derived) なので、置き換え方を添える。
 */
function GuideSpec({ spec }: { spec: PluginSpec }) {
  const derived = spec.guide.source === "derived";
  return (
    <section className="plugin-section" aria-labelledby={`guide-${spec.slug}`}>
      <h3 className="section-heading" id={`guide-${spec.slug}`}>
        利用者に見える使い方
        {derived ? <Badge tone="tag">skill の説明から作った例</Badge> : <Badge tone="tag">作った人が書いた例</Badge>}
      </h3>
      <div className="card card-pad">
        {spec.guide.summary === "" ? null : <p data-aidd-copy="value">{spec.guide.summary}</p>}
        <ul className="spec-list">
          {spec.guide.examples.map((e, i) => (
            <li key={`${i}:${e.prompt}`} data-aidd-copy="value">
              {e.prompt}
              {e.skill === undefined ? null : (
                <>
                  {" "}
                  <code data-aidd-copy="value">{e.skill}</code>
                </>
              )}
            </li>
          ))}
        </ul>
        <p className="guide-note" data-aidd-copy="next_action">
          {derived ? (
            <>
              plugins/{spec.slug}/references/package-contract.json の <code data-aidd-copy="value">mcp_distribution.guide</code>{" "}
              に書くと、この例と置き換わります。
            </>
          ) : (
            "plugins/" + spec.slug + "/references/package-contract.json の mcp_distribution.guide に書いた例です。"
          )}
          権限のある人は「自分のプラグイン」の「使い方と頼み方を見る」から見られます。
        </p>
      </div>
    </section>
  );
}

/** 一覧の名前を、たたまずに出す件数 (残りは「すべて表示」で開く)。 */
const SPEC_PREVIEW = 6;

/** 名前の一覧。SPEC_PREVIEW 件より多ければ、残りをたたむ。 */
function NameList({ names }: { names: readonly string[] }) {
  const item = (n: string) => (
    <li key={n} data-aidd-copy="value">
      <code data-aidd-copy="value">{n}</code>
    </li>
  );
  const rest = names.slice(SPEC_PREVIEW);
  return (
    <>
      <ul className="spec-list">{names.slice(0, SPEC_PREVIEW).map(item)}</ul>
      {rest.length === 0 ? null : (
        <details className="disclosure">
          <summary>すべて表示 (ほか {formatInt(rest.length)}件)</summary>
          <div className="disclosure-body">
            <ul className="spec-list">{rest.map(item)}</ul>
          </div>
        </details>
      )}
    </>
  );
}

/**
 * MCP としての仕様。付けた人の手元に何が届き、何を手元で動かし、何を配らないか、取り消したら何が起きるかを言い切る。
 * 値は Worker の MCP の登録と同じ関数から作る (食い違わないことは test/mcp/plugin-spec.test.ts が確かめる)。
 */
function McpSpec({ spec }: { spec: PluginSpec }) {
  const skillPrompts = spec.prompts - spec.commands.length;
  const packed = spec.excluded.filter((e) => e.via === "pack");
  const notShipped = spec.excluded.filter((e) => e.via === "none");
  const local = spec.local;
  return (
    <section className="plugin-section" aria-labelledby={`mcp-${spec.slug}`}>
      <h3 className="section-heading" id={`mcp-${spec.slug}`}>
        MCP としての仕様
      </h3>
      <div className="card card-pad plugin-spec">
        <dl className="def-list">
          <dt>接続先</dt>
          <dd className="spec-url">{spec.url}</dd>

          <dt>使える人</dt>
          <dd>
            この管理画面の許可リストにいて、確認コードまで済ませた本人だけが OAuth で接続できます。
            呼び出すたびに「停止されていない・権限がある・公開中」の 3 つを確かめます。
          </dd>

          <dt>届く操作</dt>
          <dd>
            <ul className="spec-list">
              {spec.tools.map((t) => (
                <li key={t.name} data-aidd-copy="value">
                  {t.title} <code data-aidd-copy="value">{t.name}</code>
                </li>
              ))}
            </ul>
          </dd>

          <dt>読めるもの</dt>
          <dd>
            / で呼べるもの {formatInt(spec.prompts)}件 (スキル {formatInt(skillPrompts)}件
            {spec.commands.length === 0 ? "" : `・コマンド ${formatInt(spec.commands.length)}件`})・読めるファイル{" "}
            {formatInt(spec.resources)}件
            {spec.commands.length === 0 ? null : (
              <ul className="spec-list">
                {spec.commands.map((c) => (
                  <li key={c.name} data-aidd-copy="value">
                    <code data-aidd-copy="value">
                      /{spec.slug}:{c.name}
                    </code>
                    {c.argumentHint === "" ? null : <span data-aidd-copy="value"> 引数: {c.argumentHint}</span>}
                  </li>
                ))}
              </ul>
            )}
          </dd>

          <dt>サブエージェント</dt>
          <dd>
            {spec.agents.length === 0 ? (
              "ありません"
            ) : (
              <>
                {formatInt(spec.agents.length)}件。定義を <code data-aidd-copy="value">get_agent</code>{" "}
                で渡し、使う人の手元の Claude Code・Codex がサブエージェントとして動かします。定義にある使える道具 (tools) と model
                は案内として渡すだけで、MCP からは強制できません。
                <NameList names={spec.agents.map((a) => a.name)} />
              </>
            )}
          </dd>

          <dt>検査</dt>
          <dd>
            {spec.scripts.length === 0 ? (
              "ありません"
            ) : (
              <>
                <ul className="spec-list">
                  {spec.scripts.map((s) => (
                    <li key={s.id} data-aidd-copy="value">
                      {s.title}
                    </li>
                  ))}
                </ul>
                Worker の中で動かします。Worker は推論をしません (考える部分は、使う人の手元の Claude Code・Codex が受け持ちます)。
              </>
            )}
          </dd>

          <dt>手元で動かすもの</dt>
          <dd>
            {local.mode === "none" ? (
              "ありません"
            ) : local.mode === "off" ? (
              <>配っていません ({local.reason})。フックとスクリプトは、マーケットプレイスから入れたときだけ動きます。</>
            ) : (
              <>
                スクリプト・フック・サブエージェントを含むプラグインの木を、1 つの束 (runtime pack・{formatInt(local.files)}ファイル・
                {bytesToMb(local.bytes)}
                {"\u00a0MB"}) にして配ります。
                <ul className="spec-list">
                  {packed.map((e) => (
                    <li key={`${e.kind}/${e.via}`} data-aidd-copy="value">
                      {excludedFilesLabel(e.kind, e.files)}
                    </li>
                  ))}
                </ul>
                {/* 取りに来る流れ・フック・要るコマンド・片付けは、利用者の画面と同じ部品から出す (文を写さない) */}
                <LocalRuntimeSummary slug={spec.slug} spec={local} agents={spec.agents.length} />
              </>
            )}
          </dd>

          <dt>配らないもの</dt>
          <dd>
            {notShipped.length === 0 ? (
              "ありません"
            ) : (
              <>
                <ul className="spec-list">
                  {notShipped.map((e) => (
                    <li key={`${e.kind}/${e.via}`}>
                      <span data-aidd-copy="value">{excludedFilesLabel(e.kind, e.files)}</span>
                      {/* なぜ配らないか (目録を作るときに部品ごとに付けた理由。同じ理由は 1 回だけ) */}
                      {e.reasons.length === 0 ? null : (
                        <ul className="spec-reasons">
                          {e.reasons.map((r) => (
                            <li key={r} data-aidd-copy="value">
                              {r}
                            </li>
                          ))}
                        </ul>
                      )}
                    </li>
                  ))}
                </ul>
                {/* 理由は上の一覧に部品ごとに出る。ここでは、手元の部品を配らない設定のときに増える分だけを言う */}
                {local.mode === "off" ? "手元の部品を配らない設定なので、フックとスクリプトもここに入ります。" : null}
              </>
            )}
          </dd>

          <dt>取り消したら</dt>
          <dd>
            <RevokedPermissionText />
            {local.mode === "pack" ? "使う人の手元に残る部品と片付け方は、上の「手元で動かすもの」の最後にあります。" : null}
          </dd>
        </dl>
        <CopyField label="Claude Code に登録するコマンド" value={spec.claudeCommand} hint="使う人が、自分の端末で 1 回だけ実行します。" />
      </div>
    </section>
  );
}
