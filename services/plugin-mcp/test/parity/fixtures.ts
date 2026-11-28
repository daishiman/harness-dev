// 照合の正解 (fixtures.json) を読む。1MB の JSON を型付きで import すると tsc が重くなるので、
// 文字列で読んで JSON.parse し、ここで型を付ける。
import raw from "./fixtures.json?raw";
import type { SchemaCase, TitleCase } from "./compare.ts";

export interface Fixtures {
  note: string;
  python: string;
  node: string;
  fuzz: { seed: number; count: number };
  /** repo の根からの path → fixture を作ったときの sha256。 */
  sources: Record<string, string>;
  schema: (SchemaCase & { name: string })[];
  title: TitleCase[];
}

export const fixtures: Fixtures = JSON.parse(raw) as Fixtures;

/** fuzz で作った case (名前が "fuzz#<n>")。1 件ずつの試験にすると多すぎるのでまとめて流す。 */
export const isFuzzCase = (c: { name: string }) => /^fuzz#\d+$/.test(c.name);
