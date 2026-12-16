# Template & Schema Pointer

Phase 9 が読む template と schema の正本は、プラグイン共通の `references/` にある。render-intake-final.py と build-intake-json.py は plugin の `scripts/` にあり、run-intake-revise も同じものを読むので、この skill の下へは写さない。

- `plugins/skill-intake/references/intake-final-template.md.tmpl` — intake-final.md の Jinja2 template
- `plugins/skill-intake/references/intake-final-schema.json` — context.json の形
- `plugins/skill-intake/references/intake.schema.json` — intake.json の中身 (v2 契約)
- `plugins/skill-intake/references/section_canonical_map.json` — 節の正規名 (intake.json の `source_of_truth`)
