// 同意画面などの小さな HTML。React を読み込まず Worker が直接返す (認可の途中で JS を要らないように)。

const ESC: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

export function escapeHtml(text: string): string {
  return text.replace(/[&<>"']/g, (c) => ESC[c]!);
}

/** 画面に埋め込んでよい値だけを `${}` で渡す。値は必ず escape される。 */
export function html(strings: TemplateStringsArray, ...values: (string | number | SafeHtml)[]): SafeHtml {
  let out = strings[0]!;
  values.forEach((v, i) => {
    out += v instanceof SafeHtml ? v.value : escapeHtml(String(v));
    out += strings[i + 1]!;
  });
  return new SafeHtml(out);
}

export class SafeHtml {
  constructor(readonly value: string) {}
}

export function join(parts: SafeHtml[]): SafeHtml {
  return new SafeHtml(parts.map((p) => p.value).join(""));
}

const STYLE = `
:root{color-scheme:light dark;--bg:#f7f7f5;--fg:#1d1d1b;--muted:#5f5f5a;--card:#fff;--line:#d9d9d4;--accent:#1f5fbf;--danger:#b3261e}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--fg:#ececea;--muted:#a3a39e;--card:#20201f;--line:#3a3a37;--accent:#7fb0ff;--danger:#ff8a80}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.7 system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif}
main{max-width:34rem;margin:0 auto;padding:2.5rem 1rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:1.5rem}
h1{font-size:1.25rem;margin:0 0 1rem}dl{display:grid;grid-template-columns:auto 1fr;gap:.35rem 1rem;margin:1rem 0}
dt{color:var(--muted)}dd{margin:0;overflow-wrap:anywhere}.warn{color:var(--danger)}.muted{color:var(--muted);font-size:.9rem}
.row{display:flex;gap:.75rem;flex-wrap:wrap;margin-top:1.25rem}
button,a.btn{font:inherit;padding:.6rem 1.2rem;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--fg);cursor:pointer;text-decoration:none}
button.primary{background:var(--accent);border-color:var(--accent);color:#fff}
`;

export const SECURITY_HEADERS: Record<string, string> = {
  "Content-Type": "text/html; charset=utf-8",
  "Cache-Control": "no-store",
  "X-Frame-Options": "DENY",
  "X-Content-Type-Options": "nosniff",
  // no-referrer にしない: ブラウザは no-referrer のページの form POST に `Origin: null` を付けるので
  // (Fetch 仕様)、Origin で CSRF を防ぐ同意画面の「許可する」が必ず 403 になる。same-origin なら
  // 同じ origin への POST には Origin が付き、client への戻り (別 origin) には Referer を送らない。
  "Referrer-Policy": "same-origin",
  // 外部の script・style は読まない。form-action は付けない: Chrome は form 送信後の redirect にも
  // form-action を当てるため、client (loopback など) への 303 が止まってしまう。CSRF は Origin で防ぐ。
  "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'",
};

export function page(title: string, body: SafeHtml, status = 200): Response {
  const doc = html`<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title}</title><style>${new SafeHtml(STYLE)}</style></head><body><main><div class="card">${body}</div></main></body></html>`;
  return new Response(doc.value, { status, headers: SECURITY_HEADERS });
}

/** 認可を続けられないときの画面。戻り先 (client への access_denied) があれば link を置く。 */
export function errorPage(title: string, message: string, status: number, backTo?: string): Response {
  const back = backTo ? html`<div class="row"><a class="btn" href="${backTo}">アプリに戻る</a></div>` : html``;
  return page(title, html`<h1>${title}</h1><p>${message}</p>${back}`, status);
}
