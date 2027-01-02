// Better Auth の表の DDL を、導入済みの better-auth の版から生成して migrations/0002_better_auth.sql に書く。
// 認証の表を記憶で手書きしないための script。better-auth を更新したら再実行する。
import { writeFileSync } from "node:fs";
import path from "node:path";
import { DatabaseSync } from "node:sqlite";
import { getMigrations } from "better-auth/db/migration";
import { authOptions } from "../src/auth/options.ts";

const out = path.join(import.meta.dirname, "..", "migrations", "0002_better_auth.sql");
const options = authOptions({
  database: new DatabaseSync(":memory:"),
  secret: "schema-generation-only-0123456789abcdef",
  baseURL: "http://localhost:5173",
  allowPassword: true,
  google: { clientId: "schema-only", clientSecret: "schema-only" },
  isAllowed: async () => true,
  markMfa: async () => {},
});
// rateLimit の表も作らせるため、生成時だけ有効にする。
const { compileMigrations } = await getMigrations({
  ...options,
  rateLimit: { enabled: true, storage: "database" },
});
const sql = (await compileMigrations()).trim();
writeFileSync(
  out,
  `-- 生成物: pnpm tsx scripts/gen-auth-schema.ts (better-auth の版に合わせて再生成する)\n${sql}\n`,
);
console.log(`wrote ${path.relative(process.cwd(), out)}`);
