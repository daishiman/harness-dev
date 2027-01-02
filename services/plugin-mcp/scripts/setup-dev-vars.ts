// .dev.vars が無いときだけ、.dev.vars.example から作り、Secret を乱数で埋める。
// 値は画面に出さない。既にあれば何も変えない (利用者が入れた Google の値を守る)。
import { randomBytes } from "node:crypto";
import { chmodSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";

const root = path.join(import.meta.dirname, "..");
const target = path.join(root, ".dev.vars");
const example = path.join(root, ".dev.vars.example");

if (existsSync(target)) {
  console.log(".dev.vars は既にあるので変更しません。");
  process.exit(0);
}

const secret = () => randomBytes(32).toString("base64url");
const body = readFileSync(example, "utf8")
  .replace("BETTER_AUTH_SECRET=<32 bytes 以上の乱数>", `BETTER_AUTH_SECRET=${secret()}`)
  .replace("CONTINUATION_SECRET=<32 bytes 以上の乱数>", `CONTINUATION_SECRET=${secret()}`);
if (body.includes("<32 bytes")) throw new Error(".dev.vars.example の placeholder が想定と違います。");

writeFileSync(target, body, { mode: 0o600 });
chmodSync(target, 0o600);
console.log(".dev.vars を作りました (Secret は乱数で埋め、値は表示しません)。");
