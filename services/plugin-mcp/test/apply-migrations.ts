// 各試験ファイルの前に、空の D1 へ migration を当てる (applyD1Migrations は冪等)。
import { applyD1Migrations } from "cloudflare:test";
import { env } from "cloudflare:workers";

await applyD1Migrations(env.DB, env.TEST_MIGRATIONS ?? []);
