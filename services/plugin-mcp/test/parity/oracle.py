"""validate-json-schema-subset の照合用ドライバ (T10)。移植元の Python を読み込み、正解を JSON で返す。

使い方 (scripts/gen-parity-fixtures.ts と scripts/parity-fuzz.ts が呼ぶ):
    python3 -I test/parity/oracle.py <validate-json-schema-subset.py の path>  < request.json

request.json:
    {"fuzz": {"seed": int, "count": int}, "cases": [{"name": str, "instance": str, "schema": str}]}
出力 (stdout):
    {"python": "3.11.4", "fuzz": [{"instance", "schema", "result"}], "cases": [{"name", "instance", "schema", "result"}]}
result は {"ok": [違反の文字列...]} か {"error": "例外の型の名前"}。

本番と同じく、instance と schema は JSON の文字列から json.loads で読み直してから検証する
(json.loads の NaN は 1 つの共有 object なので、`value != schema["const"]` の identity の近道が効く)。
"""
from __future__ import annotations

import importlib.util
import json
import random
import sys


def load_validator(path: str):
    spec = importlib.util.spec_from_file_location("validate_json_schema_subset", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"読み込めません: {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def judge(mod, instance_text: str, schema_text: str) -> dict:
    instance = json.loads(instance_text)
    schema = json.loads(schema_text)
    try:
        return {"ok": mod.schema_violations(instance, schema)}
    except Exception as e:  # noqa: BLE001 — 元が例外で止まる入力も「両方 error」で照合する
        return {"error": type(e).__name__}


# ---- 乱数で schema と instance を作る (移植元が受け付ける形の外側も含めて、動的な挙動を突く) ----

KEYS = ["a", "b", "c", "~x", "a/b", "é", "😀", "$ref"]


class Fuzz:
    def __init__(self, seed: int) -> None:
        self.r = random.Random(seed)

    def scalar(self):
        return self.r.choice([
            None, True, False, 0, 1, -1, 2, 1.0, 0.5, -0.0, 2**60, 2**53 + 1, float(2**53),
            "a", "ab", "", "é", "😀x", "2024-01-01T00:00:00Z", "2024-01-01T00:00:00", "x" * 5,
            float("nan"), float("inf"),
        ])

    def inst(self, d: int = 0):
        k = self.r.random()
        if d > 3 or k < 0.45:
            return self.scalar()
        if k < 0.72:
            return [self.inst(d + 1) for _ in range(self.r.randint(0, 4))]
        return {self.r.choice(KEYS): self.inst(d + 1) for _ in range(self.r.randint(0, 4))}

    def weird(self):
        return self.r.choice([None, 5, "abc", "", [], {}, [1], {"a": 1}, True, 1.5, "$ref"])

    def sch(self, d: int = 0, defs: bool = True):
        R = self.r
        s: dict = {}
        if d > 3:
            return R.choice([{}, {"type": "string"}, {"type": "integer"}])
        for _ in range(R.randint(0, 5)):
            k = R.random()
            if k < 0.03:
                s["$ref"] = R.choice(["#/$defs/x", "#/$defs/y", "#/nope", "x", "#/$defs", 5,
                                      "#/$defs/x/properties/a", "#/$defs/z~1q"])
            elif k < 0.15:
                s["type"] = R.choice(["string", "integer", "number", "boolean", "null", "object", "array",
                                      ["string", "null"], ["integer", [1]], [[1], "string"], "bogus", 5,
                                      {"a": 1}, None, ["number", "array"]])
            elif k < 0.2:
                s["const"] = self.inst(2)
            elif k < 0.26:
                s["enum"] = R.choice([[self.inst(3) for _ in range(R.randint(0, 3))], "abc", {"a": 1}, 5,
                                      [1, 1.0, True], ["a", [1]], None])
            elif k < 0.32:
                s[R.choice(["minLength", "maxLength", "minimum", "maximum", "minItems", "maxItems",
                            "minProperties", "maxProperties"])] = R.choice(
                    [0, 1, 2, 1.5, -1, True, float("nan"), 2**60, "x", None])
            elif k < 0.36:
                s["pattern"] = R.choice(["^a", "b$", "é", "^$", "\\d", "[", 5, "(?i)A", "^.{2}$", "\\w+"])
            elif k < 0.39:
                s["format"] = R.choice(["date-time", "date", None])
            elif k < 0.48:
                s["required"] = R.choice([[R.choice(KEYS + [1, None]) for _ in range(R.randint(0, 3))],
                                          "ab", {"a": 1}, 5, [[1]], None])
            elif k < 0.58:
                s["properties"] = R.choice([{R.choice(KEYS): self.sch(d + 1) for _ in range(R.randint(0, 3))},
                                            [], "x", None, {"a": self.weird()}])
            elif k < 0.64:
                s["additionalProperties"] = R.choice([False, True, 0, self.sch(d + 1), None, []])
            elif k < 0.67:
                s["uniqueItems"] = R.choice([True, False, 1, "yes", [], 0])
            elif k < 0.73:
                s["prefixItems"] = R.choice([[self.sch(d + 1) for _ in range(R.randint(0, 3))], [], "ab", "",
                                             {"a": 1}, None, 5, [self.weird()]])
            elif k < 0.8:
                s["items"] = R.choice([False, True, self.sch(d + 1), None, [], 0])
            elif k < 0.87:
                s["allOf"] = R.choice([[self.sch(d + 1) for _ in range(R.randint(0, 3))], {}, "", "ab", None,
                                       [self.weird()]])
            else:
                s["if"] = R.choice([self.sch(d + 1), self.sch(d + 1), None, [], "x"])
                if R.random() < 0.8:
                    s["then"] = R.choice([self.sch(d + 1), self.sch(d + 1), None, 5])
        if d == 0 and defs and R.random() < 0.4:
            s["$defs"] = {"x": self.sch(d + 2, False), "y": R.choice([self.sch(d + 2, False), 5, []]),
                          "z/q": self.sch(d + 2, False)}
        return s


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -I oracle.py <validate-json-schema-subset.py>")
    mod = load_validator(sys.argv[1])
    req = json.load(sys.stdin)
    out: dict = {"python": sys.version.split()[0], "fuzz": [], "cases": []}

    fuzz = req.get("fuzz")
    if fuzz:
        f = Fuzz(int(fuzz["seed"]))
        for _ in range(int(fuzz["count"])):
            schema_text = json.dumps(f.sch())
            instance_text = json.dumps(f.inst())
            out["fuzz"].append({"instance": instance_text, "schema": schema_text,
                                "result": judge(mod, instance_text, schema_text)})

    for case in req.get("cases", []):
        out["cases"].append({**case, "result": judge(mod, case["instance"], case["schema"])})

    json.dump(out, sys.stdout, ensure_ascii=True)


if __name__ == "__main__":
    main()
