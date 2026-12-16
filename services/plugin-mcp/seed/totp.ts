// ローカルの試験用アカウントの、今の確認コード (6 桁) を出す。
//
//   pnpm totp                      TOTP を登録済みの seed アカウント全員
//   pnpm totp admin@example.com    そのアカウントだけ
//   pnpm totp JBSWY3DPEHPK3PXP     base32 の鍵 (初回登録の画面に出た鍵) を直接
//
// 認証アプリを使わずにログインを試すためのもの。seed の鍵はローカルだけの試験用の値。

import { SEED_ACCOUNTS } from "./accounts.ts";
import { base32OfPlainSecret, totpFromBase32 } from "./otp.ts";

const STEP = 30;

async function show(label: string, base32: string): Promise<void> {
  const now = Date.now();
  const code = await totpFromBase32(base32, now, STEP);
  const left = STEP - (Math.floor(now / 1000) % STEP);
  console.log(`${label.padEnd(24)} ${code}  (あと ${left} 秒)`);
}

const arg = process.argv[2]?.trim();

if (arg === undefined || arg === "") {
  for (const a of SEED_ACCOUNTS) {
    if (a.totpPlain !== null) await show(a.email, base32OfPlainSecret(a.totpPlain));
  }
} else if (arg.includes("@")) {
  const a = SEED_ACCOUNTS.find((x) => x.email === arg.toLowerCase());
  if (a === undefined) {
    console.error(`${arg} は seed のアカウントではありません (seed/accounts.ts)。`);
    process.exit(1);
  }
  if (a.totpPlain === null) {
    console.error(`${arg} は確認コードが未登録です。ログインすると鍵の登録の画面になるので、そこに出た鍵を \`pnpm totp <鍵>\` に渡してください。`);
    process.exit(1);
  }
  await show(a.email, base32OfPlainSecret(a.totpPlain));
} else {
  const base32 = arg.replace(/\s+/g, "").toUpperCase();
  if (!/^[A-Z2-7]+=*$/.test(base32)) {
    console.error("鍵は base32 (A-Z と 2-7) で渡してください。");
    process.exit(1);
  }
  await show("指定の鍵", base32);
}
