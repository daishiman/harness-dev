// 稼働状況 (T08)。毎日の Cron が作る usage_daily だけを読む (この画面を開いても集計は走らない)。
//
// 日付は UTC で数える (Cloudflare の無料枠が UTC の 0 時で戻るため)。
// 警告は Worker が「上限の 7 割を超えた項目」として作る。画面は読むだけで、判定し直さない。
// 期間で変わるのは「日ごとの記録」の行の数だけ (最新の日の数字は期間に関係しない) なので、期間の選択はその見出しの横に置く。

import { useId, useState } from "react";
import type { ReactNode } from "react";
import { api } from "../api.ts";
import type { UsageRow } from "../api.ts";
import { bytesToMb, formatDateTime, formatInt, formatUtcDay, parseWarning } from "../format.ts";
import { Badge, EmptyState, Facts, LoadFailed, Loading, ResponsiveList, useLoad } from "../ui.tsx";
import type { ScreenProps } from "../ui.tsx";

const PERIODS = [7, 30, 90] as const;
type Period = (typeof PERIODS)[number];

export function Usage(_: ScreenProps) {
  const id = useId();
  const [days, setDays] = useState<Period>(30);
  const { load, reload } = useLoad(() => api.usage(days), [days]);
  return (
    <section data-aidd-screen="usage">
      <h1 className="page-title">稼働状況</h1>
      <p data-aidd-copy="next_action">
        毎日 UTC 0:05 (日本時間 9:05) に前の日の分を集計します。7 割を超えた項目があれば、ここに警告が出ます。
      </p>
      {load.state === "loading" ? <Loading /> : null}
      {load.state === "failed" ? <LoadFailed error={load.error} onRetry={reload} /> : null}
      {load.state === "ready" ? (
        <UsageBody
          rows={load.data.days}
          period={
            <div className="field usage-period">
              <label htmlFor={id}>表示する期間</label>
              <select id={id} value={days} onChange={(e) => setDays(Number(e.target.value) as Period)}>
                {PERIODS.map((p) => (
                  <option key={p} value={p}>
                    直近 {p} 日
                  </option>
                ))}
              </select>
            </div>
          }
        />
      ) : null}
    </section>
  );
}

/** period は期間の選択。読み直しの間も前の値を出したまま (useLoad は届くまで ready を保つ) なので、選んだ欄は消えない。 */
function UsageBody({ rows, period }: { rows: UsageRow[]; period: ReactNode }) {
  const latest = rows[0];
  if (latest === undefined) {
    // 短い期間を選んで 0 件になったときも、期間を選び直せるように欄を残す
    return (
      <>
        {period}
        <EmptyState title="まだ集計がありません">
          <p data-aidd-copy="next_action">集計は毎日 UTC 0:05 (日本時間 9:05) に作られます。次の集計の後に、もう一度開いてください。</p>
        </EmptyState>
      </>
    );
  }
  const warnings = latest.warnings.map(parseWarning);

  const table = () => (
    <table className="table-nowrap table-head-wrap" aria-label="日ごとの稼働状況">
      <thead>
        <tr>
          <th scope="col">日付 (UTC)</th>
          <th scope="col" className="col-num">
            呼び出し (回)
          </th>
          <th scope="col" className="col-num">
            拒否 (回)
          </th>
          <th scope="col" className="col-num">
            D1&nbsp;書込み (行)
          </th>
          <th scope="col" className="col-num">
            KV&nbsp;書込み<wbr />見込み (回)
          </th>
          <th scope="col" className="col-num">
            D1&nbsp;容量 (MB)
          </th>
          <th scope="col" className="col-num">
            消し残り (件)
          </th>
          <th scope="col">警告</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.day}>
            <th scope="row">{formatUtcDay(r.day)}</th>
            <td className="col-num">{formatInt(r.calls)}</td>
            <td className="col-num">{formatInt(r.denied)}</td>
            <td className="col-num">{formatInt(r.d1RowsWritten)}</td>
            <td className="col-num">{formatInt(r.kvWritesEst)}</td>
            <td className="col-num">{bytesToMb(r.dbSizeBytes)}</td>
            <td className="col-num">{formatInt(r.purgeBacklog)}</td>
            <td>{r.warnings.length === 0 ? "なし" : <Badge tone="warning">! {formatInt(r.warnings.length)}件</Badge>}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );

  const cards = () =>
    rows.map((r) => (
      <div className="deal-card" key={r.day}>
        <div className="dc-main">
          <span className="dc-title" data-aidd-copy="label">
            {formatUtcDay(r.day)}
          </span>
          <span className="dc-sub" data-aidd-copy="value">
            <Facts
              items={[
                `呼び出し ${formatInt(r.calls)}回`,
                `拒否 ${formatInt(r.denied)}回`,
                `D1 の書込み ${formatInt(r.d1RowsWritten)}行`,
                `KV の書込みの見込み ${formatInt(r.kvWritesEst)}回`,
                `D1 の容量 ${bytesToMb(r.dbSizeBytes)} MB`,
                `消し残り ${formatInt(r.purgeBacklog)}件`,
              ]}
            />
          </span>
        </div>
        <div className="dc-right">
          {r.warnings.length === 0 ? null : <Badge tone="warning">! 警告 {formatInt(r.warnings.length)}件</Badge>}
        </div>
      </div>
    ));

  return (
    <>
      <h2 className="section-heading">
        最新の日
        <span className="count" data-aidd-copy="value">
          {formatUtcDay(latest.day)} (UTC)
        </span>
      </h2>
      <div className="kpi-strip">
        <div className="kpi">
          <div className="kpi-label" data-aidd-copy="label">
            呼び出し
          </div>
          <div className="kpi-value" data-aidd-copy="value">
            {formatInt(latest.calls)}
            <span className="unit">回</span>
          </div>
        </div>
        <div className="kpi">
          <div className="kpi-label" data-aidd-copy="label">
            そのうち拒否
          </div>
          <div className="kpi-value" data-aidd-copy="value">
            {formatInt(latest.denied)}
            <span className="unit">回</span>
          </div>
        </div>
        <div className="kpi">
          <div className="kpi-label" data-aidd-copy="label">
            D1 の容量
          </div>
          <div className="kpi-value" data-aidd-copy="value">
            {bytesToMb(latest.dbSizeBytes)} MB
          </div>
        </div>
      </div>
      <div className="usage-warnings">
        {warnings.length === 0 ? (
          <Badge tone="success">✓ 7割を超えた項目はありません</Badge>
        ) : (
          <div className="caution-panel" role="status">
            <p data-aidd-copy="heading">無料枠の 7 割を超えた項目があります</p>
            <ul className="usage-warning-list">
              {warnings.map((w, i) => (
                <li key={`${w.key}-${i}`} data-aidd-copy="status">
                  {w.text}
                </li>
              ))}
            </ul>
            <p data-aidd-copy="next_action">
              呼び出しが続けて多いときは、使っていない人の権限を取り消すか、プラグインを非公開にしてください。
            </p>
          </div>
        )}
      </div>
      <p className="usage-computed" data-aidd-copy="status">
        最後に集計した日時: {formatDateTime(latest.computedAt)}
      </p>
      <div className="usage-table-head">
        <h2 className="section-heading">
          日ごとの記録
          <span className="count" data-aidd-copy="value">
            {formatInt(rows.length)}日分
          </span>
        </h2>
        {period}
      </div>
      <div className="card">
        <ResponsiveList table={table} cards={cards} />
      </div>
    </>
  );
}
