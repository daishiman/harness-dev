"""生成契約 ID と章出力が同じ配布資産から決まることを、隔離した CLI 実行で確認する。"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


SKILL = Path(__file__).resolve().parents[1]
PLUGIN = SKILL.parents[1]
COMPILER = Path("skills/run-system-spec-compile/scripts/compile-spec-doc.py")
TEMPLATE = COMPILER.parents[1] / "references/chapter-template.md"
KNOWLEDGE = Path("skills/ref-system-design-knowledge/references")
RESOURCE_MAP = KNOWLEDGE / "resource-map.yaml"
CATALOG = KNOWLEDGE / "knowledge-catalog.json"
REGISTRY = KNOWLEDGE / "doctrine-anchor-registry.json"
GRAPH_ORDER = Path("scripts/validate-knowledge-graph.py")
HEADING_RULES = Path("scripts/_knowledge_input.py")
REFERENCE_GATE = Path("scripts/validate-design-knowledge-refs.py")
RESUME_RECEIPT = Path("skills/assign-system-spec-completeness-evaluator/scripts/build-resume-receipt.py")
CARD_CHAPTERS = {
    "api-design-patterns.md": "backend",
    "clean-architecture.md": "backend",
    "clean-code.md": "maintenance-ops",
    "cloud-architecture-patterns.md": "database",
    "continuous-delivery.md": "dev-workflow",
    "ddd.md": "backend",
    "design-patterns.md": "拡張点",
    "information-design.md": "ui-ux",
    "secure-by-design.md": "security",
    "site-reliability-engineering.md": "infrastructure",
    "test-strategy.md": "testing-qa",
    "usability-accessibility.md": "ui-ux",
}
CHAPTER_INPUTS = {
    COMPILER: "backend",
    RESOURCE_MAP: "maintenance-ops",
    CATALOG: "backend",
    GRAPH_ORDER: "backend",
    HEADING_RULES: "backend",
    REGISTRY: "security",
    **{KNOWLEDGE / card: chapter for card, chapter in CARD_CHAPTERS.items()},
}


def _write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


@pytest.fixture
def plugin(tmp_path):
    plugin = tmp_path / "plugins" / PLUGIN.name
    shutil.copytree(PLUGIN, plugin)
    spec = json.loads((SKILL / "fixtures/spec-state.json").read_text(encoding="utf-8"))
    reg_path = plugin / REGISTRY
    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    for category in ("dev-workflow", "testing-qa", "拡張点"):
        spec["categories"].append({"id": category, "label": category})
        spec["matrix"][category] = {}
        registry["pending_exceptions"].append({"category": category})
    _write_json(reg_path, registry)
    _write_json(tmp_path / "spec-state.json", spec)
    shutil.copyfile(SKILL / "fixtures/fetched-references.json", tmp_path / "fetched-references.json")
    return plugin


def _run(plugin, script, *args):
    result = subprocess.run(
        [sys.executable, "-I", "-B", str(plugin / script), *args],
        cwd=plugin.parents[1],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr or result.stdout
    return result.stdout.strip()


def _version(plugin):
    return _run(plugin, COMPILER, "source-version")


def _compile(plugin, dirname):
    root = plugin.parents[1]
    out = root / dirname
    _run(
        plugin, COMPILER, "compile", "--spec", "spec-state.json",
        "--references", "fetched-references.json", "--out-dir", dirname,
    )
    receipt = json.loads((out / "compile-provenance.json").read_text(encoding="utf-8"))
    return receipt["source_version"], {p.stem: p.read_bytes() for p in out.glob("*.md")}


def _change_asset(plugin, asset):
    path = plugin / asset
    text = path.read_text(encoding="utf-8")
    if asset == CATALOG:
        data = json.loads(text)
        cards = {entry["knowledge_id"]: entry for entry in data["entries"]}
        cards["ddd"]["depends_on"] = ["clean-code", "clean-architecture"]
        cards["clean-architecture"]["depends_on"] = ["design-patterns"]
        _write_json(path, data)
        return
    if asset == REGISTRY:
        data = json.loads(text)
        concern = next(item for item in data["concerns"] if item["concern_id"] == "security")
        concern["authority"] = "変更後の上流指針"
        _write_json(path, data)
        return
    if asset == COMPILER:
        changed = text.replace('f"# {label} ({cat_id})"', 'f"# {label} ({cat_id}) 改訂"')
    elif asset == HEADING_RULES:
        changed = text.replace("return next((match.group(2) for", 'return next((match.group(2) + " 改訂" for')
    elif asset == GRAPH_ORDER:
        changed = text.replace("topo = _topo_order(ids, depends_on)", "topo = _topo_order(ids, depends_on)[::-1]")
    elif asset == RESOURCE_MAP:
        changed = text.replace("maintenance-ops のコード規約", "frontend のコード規約")
    else:
        changed = re.sub(r"^# ", "# 改訂 ", text, count=1, flags=re.MULTILINE)
    assert changed != text
    path.write_text(changed, encoding="utf-8")


@pytest.mark.parametrize("asset,chapter", CHAPTER_INPUTS.items(), ids=[p.name for p in CHAPTER_INPUTS])
def test_chapter_asset_changes_output_and_source_version(plugin, asset, chapter):
    version, chapters = _compile(plugin, "before")
    _change_asset(plugin, asset)
    updated_version, updated_chapters = _compile(plugin, "after")
    assert updated_chapters[chapter] != chapters[chapter]
    assert updated_version == _version(plugin)
    assert updated_version != version


def test_resolved_chapter_inputs_match_the_mutation_cases(plugin):
    spec = importlib.util.spec_from_file_location("compiler_under_test", plugin / COMPILER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert set(module._ChapterSources()._texts) == {path.as_posix() for path in CHAPTER_INPUTS}


# 実在ゲート (別プロセス) の open を数える wrapper。開いたパスを字面のまま log へ書く。
_AUDITED_GATE = """
import os
import runpy
import sys
from pathlib import Path

log, script, *rest = sys.argv[1:]
opened = []

def record_open(event, arguments):
    if event == 'open' and isinstance(arguments[0], (str, bytes)):
        opened.append(os.fsdecode(arguments[0]))

sys.argv = [script, *rest]
sys.addaudithook(record_open)
try:
    runpy.run_path(script, run_name='__main__')
finally:
    Path(log).write_text('\\n'.join(opened), encoding='utf-8')
"""

_AUDITED_COMPILE = """
import collections
import importlib.util
import json
import os
from pathlib import Path
import sys

root, compiler, gate_audit, *args = sys.argv[1:]
root = Path(root).resolve()
project = root.parents[1]
out = project / args[args.index('--out-dir') + 1]
gate_log = project.parent / (project.name + '-gate-open.log')
spec = importlib.util.spec_from_file_location('compiler_under_audit', compiler)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

opened = collections.Counter()
project_opened = collections.Counter()
instances = []
rendered = []
gate_calls = []
original_init = module._ChapterSources.__init__
original_compile = module.compile_docset
original_run = module.subprocess.run

def audited_gate(command, *run_args, **run_kwargs):
    # 実在ゲートの起動だけを、同じ引数のまま open を数える wrapper へ通す。
    if str(module.KNOWLEDGE_REF_VALIDATOR) in command:
        gate_calls.append(command)
        script_index = command.index(str(module.KNOWLEDGE_REF_VALIDATOR))
        command = [command[0], '-I', '-B', '-c', gate_audit, str(gate_log), *command[script_index:]]
    return original_run(command, *run_args, **run_kwargs)

def counted_init(self, *init_args, **init_kwargs):
    instances.append(self)
    original_init(self, *init_args, **init_kwargs)

def observed_compile(spec, refs_data, *, sources):
    rendered.append(sources)
    return original_compile(spec, refs_data, sources=sources)

events = []
temporaries = set()

def record_open(event, arguments):
    if event == 'open' and isinstance(arguments[0], (str, bytes)):
        events.append(Path(os.fsdecode(arguments[0])).resolve())
    elif event == 'tempfile.mkstemp':
        temporaries.add(Path(os.fsdecode(arguments[0])).resolve())

module._ChapterSources.__init__ = counted_init
module.compile_docset = observed_compile
module.subprocess.run = audited_gate
sys.addaudithook(record_open)
assert module.main(args) == 0
# compile が書き先の外に書くのは、別の spec-state の隣の束ね記録だけ (その一時ファイルと、一時ファイルを
# 作るときに開く dir を含む)。入力ではないので数えない。
binding = module.binding_path(Path(args[args.index('--spec') + 1]).resolve())
written = {binding, *temporaries, *(path.parent for path in temporaries)}
for path in events:
    if path.is_relative_to(root):
        opened[path.relative_to(root).as_posix()] += 1
    elif path.is_relative_to(project) and not path.is_relative_to(out) and path not in written:
        project_opened[path.relative_to(project).as_posix()] += 1
assert len(instances) == 1 and rendered == instances, f'資産を読んだ回数: {len(instances)}'
versioned = set(rendered[0]._texts)
assert set(opened) == versioned, (f'版に含まれない読込: {set(opened) - versioned}; '
                                  f'開いていない資産: {versioned - set(opened)}')
assert set(opened.values()) == {1}, f'2 度以上読んだ資産: {[k for k, n in opened.items() if n > 1]}'
assert len(gate_calls) == 1, f'実在ゲートの起動回数: {len(gate_calls)}'
gate_opened = collections.Counter()
for raw in filter(None, gate_log.read_text(encoding='utf-8').split('\\n')):
    path = (project / raw).resolve()
    if path.is_relative_to(project) and not path.is_relative_to(root) and not path.is_relative_to(out):
        gate_opened[path.relative_to(project).as_posix()] += 1
provenance = json.loads((out / 'compile-provenance.json').read_text(encoding='utf-8'))
assert provenance['source_version'] == rendered[0].version()
spec_state = provenance['paths']['spec_state']
assert spec_state not in gate_opened, 'ゲートが spec-state を開き直した (compile が渡した bytes を判定していない)'
both = project_opened + gate_opened
assert set(provenance['inputs']) == set(both), (
    f'記録していない入力: {set(both) - set(provenance["inputs"])}; '
    f'開いていない記録: {set(provenance["inputs"]) - set(both)}')
assert set(both.values()) == {1}, (
    f'2 度以上開いた入力: compile={dict(project_opened)} gate={dict(gate_opened)}')
print(json.dumps({'compile': sorted(project_opened), 'gate': sorted(gate_opened)}))
"""


def _audited_compile(plugin, *args):
    return subprocess.run(
        [sys.executable, "-I", "-B", "-c", _AUDITED_COMPILE, str(plugin), str(plugin / COMPILER), _AUDITED_GATE,
         "compile", "--spec", "spec-state.json", "--references", "fetched-references.json", *args],
        cwd=plugin.parents[1], capture_output=True, text=True,
    )


def _audited_openers(result):
    return json.loads(result.stdout.splitlines()[-1])


def test_compile_opens_only_the_plugin_assets_captured_for_its_version(plugin):
    """CLI の 1 回の compile は、配布資産を 1 つのインスタンスで 1 度ずつ読み、描いたその資産の版を書く。

    project から読んだファイル (出力先を除く) は、生成証跡の inputs と一致する。監査フックの寿命は
    実際の compile 1 回に限る。参照の実在ゲートは別プロセスで走るので、wrapper で包んでその open も
    数え、compile とゲートを合わせて各入力が 1 度だけ開かれることを見る。ゲートは spec-state を
    開かず、compile が読んで描画に使う bytes を stdin で受ける。
    """
    result = _audited_compile(plugin, "--out-dir", "audited")
    assert result.returncode == 0, result.stderr or result.stdout
    assert _audited_openers(result) == {"compile": ["fetched-references.json", "spec-state.json"], "gate": []}


def test_the_audited_inputs_include_a_knowledge_ref_inside_the_project(plugin):
    """project の文書を引く knowledge_ref は入力に数え、plugin の card は版に任せて 2 度読まない。

    project の文書はゲートだけが開き、compile はゲートが確かめた digest を記録して開き直さない。
    """
    root = plugin.parents[1]
    (root / "docs").mkdir()
    (root / "docs" / "doctrine.md").write_text("# 原則\n\n## 境界\n\n本文。\n", encoding="utf-8")
    spec = json.loads((root / "spec-state.json").read_text(encoding="utf-8"))
    spec["qa_log"][0]["design_applications"] = [
        {
            "knowledge_ref": "docs/doctrine.md#境界",
            "principle": "境界",
            "applicability": "applied",
            "rationale": "読んだ入力の監査",
            "tradeoffs": ["境界の変更は章の作り直しを伴う"],
        },
        {
            "knowledge_ref": f"plugins/{PLUGIN.name}/{KNOWLEDGE.as_posix()}/clean-code.md",
            "principle": "読みやすさ",
            "applicability": "applied",
            "rationale": "plugin root の下の card は配布資産として版が受け持ち、入力には数えない",
            "tradeoffs": ["card の更新で章の作り直しを伴う"],
        },
    ]
    _write_json(root / "spec-state.json", spec)
    result = _audited_compile(plugin, "--out-dir", "audited")
    assert result.returncode == 0, result.stderr or result.stdout
    inputs = json.loads((root / "audited" / "compile-provenance.json").read_text(encoding="utf-8"))["inputs"]
    assert set(inputs) == {"spec-state.json", "fetched-references.json", "docs/doctrine.md"}
    assert inputs["docs/doctrine.md"] == hashlib.sha256((root / "docs" / "doctrine.md").read_bytes()).hexdigest()
    assert _audited_openers(result) == {
        "compile": ["fetched-references.json", "spec-state.json"],
        "gate": ["docs/doctrine.md"],
    }


README_HEADING = "Part 2 — 運用者向け技術詳細"
CARD_HEADING = "目的"


def _cite(root, *refs):
    spec = json.loads((root / "spec-state.json").read_text(encoding="utf-8"))
    spec["qa_log"][0]["design_applications"] = [
        {
            "knowledge_ref": ref,
            "principle": "引用",
            "applicability": "applied",
            "rationale": "compile が読んだ入力の記録",
            "tradeoffs": ["引用先の更新で章の作り直しを伴う"],
        }
        for ref in refs
    ]
    _write_json(root / "spec-state.json", spec)


def _compile_cli(plugin, project, out):
    return subprocess.run(
        [sys.executable, "-I", "-B", str(plugin / COMPILER), "compile", "--repo-root", str(project),
         "--spec", "spec-state.json", "--references", "fetched-references.json", "--out-dir", out],
        cwd=project, capture_output=True, text=True,
    )


def _docset_check(plugin, project, out):
    return subprocess.run(
        [sys.executable, "-I", "-B", str(plugin / COMPILER), "paths", "--docset", out, "--repo-root", str(project)],
        cwd=project, capture_output=True, text=True,
    )


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_a_plugin_file_outside_the_version_is_recorded_and_rechecked(plugin):
    """plugin root の下でも版に無いファイル (README.md) は入力として記録し、版の card は記録しない。

    書き換えた README.md は、評価の入口 (paths --docset) が compile の再実行を求めて止める。
    """
    root = plugin.parents[1]
    readme = f"plugins/{PLUGIN.name}/README.md"
    card = f"plugins/{PLUGIN.name}/{KNOWLEDGE.as_posix()}/clean-code.md"
    _cite(root, f"{readme}#{README_HEADING}", f"{card}#{CARD_HEADING}")
    result = _compile_cli(plugin, root, "recorded")
    assert result.returncode == 0, result.stderr or result.stdout
    inputs = json.loads((root / "recorded" / "compile-provenance.json").read_text(encoding="utf-8"))["inputs"]
    assert set(inputs) == {"spec-state.json", "fetched-references.json", readme}
    assert inputs[readme] == _sha(plugin / "README.md")
    assert _docset_check(plugin, root, "recorded").returncode == 0

    with (plugin / "README.md").open("a", encoding="utf-8") as stream:
        stream.write("\n追記した段落。\n")
    changed = _docset_check(plugin, root, "recorded")
    assert changed.returncode == 1
    assert f"{readme} (中身が違う)。compile を再実行する" in changed.stderr


def test_a_plugin_file_outside_the_project_and_the_version_stops_the_compile(plugin, tmp_path):
    """project の外へ install した plugin のファイルで版に無いものは、記録できないので compile を止める。

    版にも入力にも入らない参照先を残さない。版の card は project の外でも版が受け持つので通る。
    """
    project = tmp_path / "consumer"
    project.mkdir()
    for name in ("spec-state.json", "fetched-references.json"):
        shutil.copyfile(plugin.parents[1] / name, project / name)
    _cite(project, f"plugins/{PLUGIN.name}/README.md#{README_HEADING}")
    stopped = _compile_cli(plugin, project, "out")
    assert stopped.returncode == 1
    assert f"{(plugin / 'README.md')} (project の外) は章の生成資産 (版) にも無いため" in stopped.stderr
    assert "project の中の文書か C04 card を引く" in stopped.stderr
    assert not (project / "out").exists()

    _cite(project, f"plugins/{PLUGIN.name}/{KNOWLEDGE.as_posix()}/clean-code.md#{CARD_HEADING}")
    result = _compile_cli(plugin, project, "out")
    assert result.returncode == 0, result.stderr or result.stdout
    inputs = json.loads((project / "out" / "compile-provenance.json").read_text(encoding="utf-8"))["inputs"]
    assert set(inputs) == {"spec-state.json", "fetched-references.json"}


def _in_process_compiler(plugin):
    spec = importlib.util.spec_from_file_location("compiler_swapped_inputs", plugin / COMPILER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _around_gate(monkeypatch, before=None, after=None):
    """実在ゲート (別プロセス) の起動の直前と直後にファイルを書き換える。"""
    original = subprocess.run

    def run(command, *args, **kwargs):
        if before:
            before()
        try:
            return original(command, *args, **kwargs)
        finally:
            if after:
                after()

    monkeypatch.setattr(subprocess, "run", run)


def _main(module, root, out):
    return module.main(["compile", "--repo-root", str(root), "--spec", "spec-state.json",
                        "--references", "fetched-references.json", "--out-dir", out])


def test_a_spec_state_swapped_during_the_gate_is_judged_by_the_bytes_compile_renders(plugin, monkeypatch, capsys):
    """ゲートの間だけ spec-state を良い中身に替えても、ゲートは compile が読んだ bytes を判定して止める。"""
    root = plugin.parents[1]
    (root / "docs").mkdir()
    (root / "docs" / "doctrine.md").write_text("# 原則\n\n## 境界\n\n本文。\n", encoding="utf-8")
    _cite(root, "docs/doctrine.md#境界")
    good = (root / "spec-state.json").read_bytes()
    _cite(root, "docs/missing.md#境界")
    bad = (root / "spec-state.json").read_bytes()
    module = _in_process_compiler(plugin)
    _around_gate(
        monkeypatch,
        before=lambda: (root / "spec-state.json").write_bytes(good),
        after=lambda: (root / "spec-state.json").write_bytes(bad),
    )
    assert _main(module, root, "swapped") == 1
    err = capsys.readouterr().err
    assert "design knowledge_ref 実在ゲート失敗" in err
    assert "VIOLATION: qa_log[" in err and "参照先が実在しない: docs/missing.md" in err
    assert not (root / "swapped").exists()


def test_a_knowledge_ref_changed_after_the_gate_is_recorded_as_checked(plugin, monkeypatch, capsys):
    """compile は参照先を読み直さず、ゲートが確かめた bytes の digest を記録する。

    ゲートの後で書き換わった参照先は、評価の入口が今の中身との違いとして止める。
    """
    root = plugin.parents[1]
    doctrine = root / "docs" / "doctrine.md"
    doctrine.parent.mkdir()
    doctrine.write_text("# 原則\n\n## 境界\n\n本文。\n", encoding="utf-8")
    checked = _sha(doctrine)
    _cite(root, "docs/doctrine.md#境界")
    module = _in_process_compiler(plugin)
    _around_gate(monkeypatch, after=lambda: doctrine.write_text("# 原則\n\n## 境界\n\n書き換えた本文。\n", encoding="utf-8"))
    assert _main(module, root, "after-gate") == 0, capsys.readouterr().err
    inputs = json.loads((root / "after-gate" / "compile-provenance.json").read_text(encoding="utf-8"))["inputs"]
    assert inputs["docs/doctrine.md"] == checked != _sha(doctrine)
    stopped = _docset_check(plugin, root, "after-gate")
    assert stopped.returncode == 1
    assert "docs/doctrine.md (中身が違う)。compile を再実行する" in stopped.stderr


def test_a_card_changed_between_the_version_and_the_gate_stops_the_compile(plugin, monkeypatch, capsys):
    """版に読んだ card とゲートが確かめた card の中身が違えば、どちらで描いたか言えないので止める。"""
    root = plugin.parents[1]
    card = plugin / KNOWLEDGE / "clean-code.md"
    _cite(root, f"plugins/{PLUGIN.name}/{KNOWLEDGE.as_posix()}/clean-code.md#{CARD_HEADING}")
    module = _in_process_compiler(plugin)
    _around_gate(monkeypatch, before=lambda: card.write_text(card.read_text(encoding="utf-8") + "\n追記。\n", encoding="utf-8"))
    assert _main(module, root, "card-swapped") == 1
    err = capsys.readouterr().err
    assert "実在ゲートが確かめたものと章の生成資産として読んだもので違う" in err
    assert not (root / "card-swapped").exists()


def test_chapter_sources_reject_an_asset_added_after_initialization(plugin):
    spec = importlib.util.spec_from_file_location("compiler_frozen_sources", plugin / COMPILER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sources = module._ChapterSources()
    version = sources.version()
    assert sources._read(plugin / CATALOG) == sources._texts[CATALOG.as_posix()]
    with pytest.raises(module.CompileError, match="初期化時に登録されていない"):
        sources._read(plugin / KNOWLEDGE / "knowledge-card.schema.json")
    assert sources.version() == version


def test_same_plugin_assets_have_the_same_version_in_two_locations(plugin):
    other = plugin.parents[1] / "another-installation" / "plugins" / PLUGIN.name
    shutil.copytree(plugin, other)
    assert _version(plugin) == _version(other)


def test_category_matching_the_lifecycle_keyword_compiles(plugin):
    root = plugin.parents[1]
    spec_path = root / "spec-state.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    spec["categories"].append({"id": "stale", "label": "鮮度"})
    spec["matrix"]["stale"] = {}
    _write_json(spec_path, spec)
    registry = json.loads((plugin / REGISTRY).read_text(encoding="utf-8"))
    registry["pending_exceptions"].append({"category": "stale"})
    _write_json(plugin / REGISTRY, registry)

    _, chapters = _compile(plugin, "stale-category")
    assert "# 鮮度 (stale)" in chapters["stale"].decode("utf-8")
    assert b"open-world-knowledge-lifecycle.md" not in chapters["stale"]


def test_source_version_rejects_mapped_markdown_outside_the_plugin(plugin):
    (plugin.parent / "external-card.md").write_text("# 外部のカード\n", encoding="utf-8")
    outside = "../" * len(KNOWLEDGE.parts) + "../external-card.md"
    with (plugin / RESOURCE_MAP).open("a", encoding="utf-8") as stream:
        stream.write(f"  - file: {outside}\n    read_when: backend の設計を補足するとき\n")
    result = subprocess.run(
        [sys.executable, "-I", "-B", str(plugin / COMPILER), "source-version"],
        cwd=plugin.parents[1], capture_output=True, text=True,
    )
    assert result.returncode == 1
    assert "プラグイン外" in result.stderr


@pytest.mark.parametrize("kind", ["crlf", "bom"])
def test_encoding_variations_keep_chapters_and_version(plugin, kind):
    root = plugin.parents[1]
    spec_path = root / "spec-state.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    card = KNOWLEDGE / "clean-code.md"
    title = next(
        line[2:] for line in (plugin / card).read_text(encoding="utf-8").splitlines()
        if line.startswith("# ")
    )
    plugin_ref = Path("plugins") / PLUGIN.name
    spec["decisions"] = [{
        "id": "dec-version",
        "knowledge_refs": [
            f"{(plugin_ref / card).as_posix()}#{title}",
            (plugin_ref / KNOWLEDGE / "ddd.md").as_posix(),
        ],
    }]
    _write_json(spec_path, spec)
    before = _compile(plugin, "before")
    for asset in CHAPTER_INPUTS:
        path = plugin / asset
        text = path.read_text(encoding="utf-8")
        data = text.replace("\n", "\r\n").encode() if kind == "crlf" else text.encode("utf-8-sig")
        path.write_bytes(data)
    assert _compile(plugin, "after") == before
    assert _version(plugin) == before[0]


@pytest.mark.parametrize("asset", [
    TEMPLATE,
    REFERENCE_GATE,
    KNOWLEDGE / "system-category-taxonomy.json",
    KNOWLEDGE / "open-world-knowledge-lifecycle.md",
    KNOWLEDGE / "unmapped.md",
], ids=lambda path: path.name)
def test_non_rendered_asset_does_not_change_version(plugin, asset):
    path = plugin / asset
    if not path.exists():
        shutil.copyfile(plugin / KNOWLEDGE / "ddd.md", path)
    before = _compile(plugin, "before")
    if path.suffix == ".json":
        _write_json(path, {"categories": []})
    else:
        with path.open("a", encoding="utf-8") as stream:
            stream.write("\n# 描画に影響しない変更\n")
    assert _compile(plugin, "after") == before


@pytest.mark.parametrize("asset", [RESOURCE_MAP, CATALOG], ids=lambda path: path.name)
def test_missing_and_empty_assets_keep_fallback_but_have_distinct_versions(plugin, asset):
    path = plugin / asset
    path.unlink()
    missing_version, missing_chapters = _compile(plugin, "missing")
    path.touch()
    empty_version, empty_chapters = _compile(plugin, "empty")
    assert empty_chapters == missing_chapters
    assert empty_version != missing_version


def test_invalid_catalog_uses_resource_map_order(plugin):
    path = plugin / CATALOG
    path.unlink()
    missing_version, missing_chapters = _compile(plugin, "missing")
    path.write_text('{"entries": [', encoding="utf-8")
    invalid_version, invalid_chapters = _compile(plugin, "invalid")
    assert invalid_chapters == missing_chapters
    assert invalid_version != missing_version


def test_resource_map_adds_uncatalogued_card_to_generation_contract(plugin):
    card = KNOWLEDGE / "uncatalogued.md"
    shutil.copyfile(plugin / KNOWLEDGE / "clean-code.md", plugin / card)
    before_version, before_chapters = _compile(plugin, "before")
    with (plugin / RESOURCE_MAP).open("a", encoding="utf-8") as stream:
        stream.write("  - file: uncatalogued.md\n    read_when: maintenance-ops の設計を補足するとき\n")
    mapped_version, mapped_chapters = _compile(plugin, "mapped")
    assert mapped_version != before_version
    assert mapped_chapters["maintenance-ops"] != before_chapters["maintenance-ops"]
    _change_asset(plugin, card)
    changed_version, changed_chapters = _compile(plugin, "changed")
    assert changed_version != mapped_version
    assert changed_chapters["maintenance-ops"] != mapped_chapters["maintenance-ops"]


def test_resume_snapshot_requires_recompiling_after_a_card_changes(plugin):
    root = plugin.parents[1]
    # 既定の出力先へは既定の正本からだけ compile できる (別の spec-state からは compile の入口で止まる)。
    (root / "system-spec").mkdir()
    for name in ("spec-state.json", "fetched-references.json"):
        shutil.copyfile(root / name, root / "system-spec" / name)
    _run(
        plugin, COMPILER, "compile", "--spec", "system-spec/spec-state.json",
        "--references", "system-spec/fetched-references.json", "--out-dir", "system-spec",
    )
    args = ("--repo-root", str(root), "--print-artifact-snapshot")
    relative = "system-spec/compile-provenance.json"
    snapshot = json.loads(_run(plugin, RESUME_RECEIPT, *args))
    assert snapshot["artifacts"][relative] == hashlib.sha256((root / relative).read_bytes()).hexdigest()

    _change_asset(plugin, KNOWLEDGE / "clean-code.md")
    result = subprocess.run(
        [sys.executable, "-I", "-B", str(plugin / RESUME_RECEIPT), *args],
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "現在の生成契約" in json.loads(result.stdout)["error"]


@pytest.mark.parametrize("inside_install", [True, False], ids=["in-project", "external-install"])
@pytest.mark.parametrize("replace_with", ["another-link", "file", "link"])
def test_knowledge_reference_binds_the_name_to_its_original_target(plugin, inside_install, replace_with):
    root = plugin.parents[1]
    if not inside_install:
        consumer = root / "consumer"
        consumer.mkdir()
        for name in ("spec-state.json", "fetched-references.json"):
            shutil.copyfile(root / name, consumer / name)
        root = consumer
    key = KNOWLEDGE / "clean-code.md"
    card = plugin / key
    alias = root / "alias.md"
    copy = root / "copy.md"
    copy.write_bytes(card.read_bytes())
    if replace_with == "link":
        alias.write_bytes(card.read_bytes())
        expected = {"project": "alias.md"}
    else:
        alias.symlink_to(card)
        expected = {"asset": key.as_posix()}
    _cite(root, f"alias.md#{CARD_HEADING}")
    made = _compile_cli(plugin, root, "output")
    assert made.returncode == 0, made.stderr
    baseline = _docset_check(plugin, root, "output")
    assert baseline.returncode == 0, baseline.stderr
    record = json.loads((root / "output/compile-provenance.json").read_bytes())

    alias.unlink()
    if replace_with == "file":
        alias.write_bytes(copy.read_bytes())
    elif replace_with == "another-link":
        alias.symlink_to(copy)
    else:
        alias.symlink_to(card)
    rejected = _docset_check(plugin, root, "output")
    reason = "実パスが project の外" if replace_with == "link" and not inside_install else "行き先が記録と一致しない"
    assert rejected.returncode == 1 and reason in rejected.stderr
    assert record["knowledge_refs"] == {"alias.md": expected}


def _swap_gate_asset(plugin, asset):
    """実在ゲートだけが読むように、判定資産の中身を別の有効な中身に替える書き換えを返す。"""
    source = plugin / asset
    text = source.read_text(encoding="utf-8")
    if asset == GRAPH_ORDER:
        replacement = text.replace('"topo_order": topo}', '"topo_order": list(reversed(topo))}', 1)
    elif asset == HEADING_RULES:
        # レビューの再現 (rules/test_rules_swap.py): 正規化が見出しを 1 つ足す規則に替えると、
        # card に無い見出しを引いた参照がゲートを通る。catalog (JSON) は壊さず、見出しのある文書にだけ足す。
        old = 'return data.decode("utf-8-sig").replace("\\r\\n", "\\n").replace("\\r", "\\n")'
        assert old in text
        replacement = text.replace(
            old, old + ' + ("\\n## INJECTED-HEADING\\n" if b"\\n## " in data else "")', 1
        )
    else:
        catalog = json.loads(text)
        # ID を入れ替えた有効なカタログ。参照の辺も一緒に写し、同順位の ID 順が変わる。
        first, second = catalog["entries"][0]["knowledge_id"], catalog["entries"][1]["knowledge_id"]
        replacement = text.replace(f'"{first}"', '"fixture-order-id"').replace(
            f'"{second}"', f'"{first}"'
        ).replace('"fixture-order-id"', f'"{second}"')
    assert replacement != text
    return lambda: source.write_text(replacement, encoding="utf-8")


@pytest.mark.parametrize("with_decision_refs", [True, False], ids=["ordered", "unordered"])
@pytest.mark.parametrize("asset", [CATALOG, GRAPH_ORDER, HEADING_RULES], ids=["catalog", "algorithm", "rules"])
def test_the_gate_must_judge_with_the_assets_compile_uses(plugin, monkeypatch, capsys, asset, with_decision_refs):
    """ゲートだけが別の中身の判定資産を読むと、compile は書く前に止まる。

    照らす資産は手で選んだ並びではなく _knowledge_input.KNOWLEDGE_REF_GATE_ASSETS で決まるので、
    判定規則 (_knowledge_input.py) の差し替えも、decisions に knowledge_refs が無い spec-state でも止まる。
    """
    root = plugin.parents[1]
    market_ref = f"plugins/{PLUGIN.name}/{(KNOWLEDGE / 'clean-code.md').as_posix()}"
    if asset == HEADING_RULES:
        _cite(root, f"{market_ref}#INJECTED-HEADING")
    state = json.loads((root / "spec-state.json").read_bytes())
    if with_decision_refs:
        state["decisions"].append({"id": "fixture-order", "knowledge_refs": [market_ref]})
    _write_json(root / "spec-state.json", state)
    module = _in_process_compiler(plugin)
    _around_gate(monkeypatch, before=_swap_gate_asset(plugin, asset))
    assert _main(module, root, "asset-swapped") == 1
    err = capsys.readouterr().err
    assert "判定に使う資産の中身が違う" in err and asset.as_posix() in err
    assert not (root / "asset-swapped").exists()


# 実在ゲートを 1 回走らせ、open と import の監査 event で、判定のために読んだファイルと module を集める。
_GATE_READS = """
import json
import os
import runpy
import sys

script, *rest = sys.argv[1:]
opened, imported = [], []

def record(event, arguments):
    if event == 'open' and isinstance(arguments[0], (str, bytes)):
        opened.append(os.path.realpath(os.fsdecode(arguments[0])))
    elif event == 'import':
        imported.append(arguments[0])

sys.argv = [script, *rest]
sys.addaudithook(record)
stdout = sys.stdout
sys.stdout = open(os.devnull, 'w')
try:
    runpy.run_path(script, run_name='__main__')
except SystemExit as exc:
    code = exc.code
finally:
    sys.stdout.close()
    sys.stdout = stdout
modules = {name: getattr(sys.modules.get(name), '__file__', None) for name in imported}
print(json.dumps({'code': code, 'opened': opened, 'imported': modules}))
"""


def test_every_plugin_file_the_gate_reads_is_in_the_asset_data(plugin):
    """ゲートが判定のために読む plugin のファイルは、資産の集合のデータか参照先 (digests) に限る。

    監査 hook の open と import の event で 1 回の実行の読込を集める。参照先として読む card は参照ごとの
    digest で返り、それ以外の plugin のファイル (判定規則・位相順の実装と catalog・ゲート自身) は全部
    KNOWLEDGE_REF_GATE_ASSETS にあり、asset_digests がその全部の SHA-256 を判定に使った bytes から返す。
    """
    root = plugin.parents[1]
    market_ref = f"plugins/{PLUGIN.name}/{(KNOWLEDGE / 'clean-code.md').as_posix()}"
    _cite(root, f"{market_ref}#{CARD_HEADING}")
    state = json.loads((root / "spec-state.json").read_bytes())
    state["decisions"].append(
        {"id": "fixture-order", "knowledge_refs": [market_ref, f"plugins/{PLUGIN.name}/{(KNOWLEDGE / 'ddd.md').as_posix()}"]}
    )
    _write_json(root / "spec-state.json", state)
    args = ["--matrix", str(root / "spec-state.json"), "--repo-root", str(root), "--json"]
    audited = subprocess.run(
        [sys.executable, "-I", "-B", "-c", _GATE_READS, str(plugin / REFERENCE_GATE), *args],
        cwd=root, capture_output=True, text=True,
    )
    assert audited.returncode == 0, audited.stderr
    reads = json.loads(audited.stdout.splitlines()[-1])
    assert reads["code"] == 0
    payload = json.loads(_run(plugin, REFERENCE_GATE, *args))
    compiler = _in_process_compiler(plugin)
    sources = compiler._ChapterSources()
    data = sources.knowledge_rules.KNOWLEDGE_REF_GATE_ASSETS
    assert HEADING_RULES.as_posix() in data and REFERENCE_GATE.as_posix() in data
    real_plugin = plugin.resolve()
    allowed = {str((real_plugin / key).resolve()) for key in data} | set(payload["digests"])
    plugin_reads = {path for path in reads["opened"] if Path(path).is_relative_to(real_plugin)}
    assert plugin_reads - allowed == set(), f"資産の集合に無い plugin の読込: {plugin_reads - allowed}"
    # データにある判定資産は、全部ゲートが実際に読んでいる (参照先は digests の側)。
    assert {str((real_plugin / key).resolve()) for key in data} <= plugin_reads
    plugin_modules = {
        name: path for name, path in reads["imported"].items()
        if path and Path(path).resolve().is_relative_to(real_plugin)
    }
    assert plugin_modules == {}, f"plugin のファイルを import で読んだ (digest と別の読込): {plugin_modules}"
    assert payload["asset_digests"] == {
        key: hashlib.sha256((plugin / key).read_bytes()).hexdigest() for key in data
    }
    assert set(payload["asset_digests"]) == set(sources.gate_assets)
    assert all(payload["asset_digests"][key] == digest for key, digest in sources.gate_digests.items())


@pytest.mark.parametrize("data", [b"# title\r## clause", b"\xef\xbb\xbf# title\r\n## clause\rtext\n",
                                  b"# title\n", b"\xef\xbb\xbf# title"])
def test_drawing_uses_the_shared_knowledge_text_normalizer(plugin, data):
    card = plugin / KNOWLEDGE / "clean-code.md"
    card.write_bytes(data)
    compiler = _in_process_compiler(plugin)
    sources = compiler._ChapterSources()
    assert sources.cards[card.name] == sources.knowledge_rules.knowledge_text(data)
    assert "\r" not in sources.cards[card.name] and not sources.cards[card.name].startswith("\ufeff")
