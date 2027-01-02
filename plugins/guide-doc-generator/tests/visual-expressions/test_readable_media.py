"""単純KPIと専用図表の表示経路を、元データを失わず確認する。"""
import base64
import importlib.util
import html
import json
from pathlib import Path
import urllib.parse

import pytest

ROOT = Path(__file__).resolve().parents[2]


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def painter():
    module = load("render-handout")
    return module.Renderer({"diagram_module": load("render-diagram-svg"), "diagrams": 0,
                            "section_heading": "確認", "doc_title": "資料", "assets": {}, "embedded_bytes": 0})


def metric():
    return {"type": "diagram", "id": "metric", "pattern": "bignumber", "title": "回答までの時間",
            "value": "3", "unit": "分", "caption": "回答までの時間", "sub": "表現確認用の例"}


def test_metric_is_responsive_html_and_keeps_source_markers():
    output = painter().diagram(metric(), [("data-hb-part", "DIAGRAM")])
    assert 'data-hb-diagram-renderer="html"' in output
    assert 'class="diagram-metric-value"' in output
    assert 'class="diagram-metric-unit"' in output
    assert 'class="diagram-metric-caption"' in output
    assert 'data-hb-diagram-data=' in output
    assert '<svg' not in output


def test_html_metric_is_real_content_and_empty_or_tampered_metric_is_rejected():
    checker = load("verify-handout-selfcontained")
    output = painter().diagram(metric(), [("data-hb-part", "DIAGRAM")])
    _, errors = checker._detect_sc09(checker.Document(output))
    assert not errors
    for changed in [output.replace('>3</span>', '></span>'),
                    output.replace('>3</span>', '>4</span>'),
                    output.replace('>分</span>', '>時間</span>'),
                    '<figure data-hb-part="DIAGRAM" data-hb-diagram-renderer="html"><p>図</p></figure>']:
        _, errors = checker._detect_sc09(checker.Document(changed))
        assert errors


def test_metric_description_reaches_accessibility_without_visible_duplication():
    checker = load("verify-handout-selfcontained")
    spec = dict(metric(), unit="営業日", caption="回答まで",
                description='土日祝を除く「受付日」の翌日から数える。<翌日> & "受付"を確認。')
    output = painter().diagram(spec, [("data-hb-part", "DIAGRAM")])
    doc = checker.Document(output)
    figure = next(node for node in doc.elements if node.tag == "figure")
    assert figure.attrs.get("aria-description") == spec["description"]
    assert spec["description"] not in figure.visible_text()
    _, errors = checker._detect_sc09(doc)
    assert not errors
    encoded = html.escape(spec["description"], quote=True)
    for changed in [output.replace(' aria-description="'+encoded+'"', ''),
                    output.replace('aria-description="'+encoded+'"', 'aria-description="暦日で数える"')]:
        _, errors = checker._detect_sc09(checker.Document(changed))
        assert errors


@pytest.mark.parametrize("description", [None, "", "   "])
def test_metric_without_description_does_not_invent_aria_text(description):
    checker = load("verify-handout-selfcontained")
    spec = metric()
    if description is not None:
        spec["description"] = description
    output = painter().diagram(spec, [("data-hb-part", "DIAGRAM")])
    assert "aria-description=" not in output
    _, errors = checker._detect_sc09(checker.Document(output))
    assert not errors
    invented = output.replace('<figure ', '<figure aria-description="元データにない説明" ', 1)
    _, errors = checker._detect_sc09(checker.Document(invented))
    assert errors


def test_specialized_figure_uses_shared_keyboard_zoom_without_changing_photo():
    renderer = painter()
    uri = 'data:image/svg+xml,%3Csvg%20viewBox%3D%220%200%201200%20700%22%3E%3C%2Fsvg%3E'
    renderer.ctx["assets"]["chart"] = {"data_uri": uri, "role": "figure", "alt": "担当の関係", "caption": "担当の受け渡し"}
    chart = renderer.image({"asset_id": "chart"}, [])
    assert 'asset--figure' in chart and 'diagram-viewport' in chart
    assert 'class="diagram-expand"' in chart and 'tabindex="0"' in chart
    assert 'width: 1200px' in chart
    disabled = renderer.image({"asset_id": "chart", "lightbox": False}, [])
    assert 'diagram-viewport' in disabled and 'diagram-expand' not in disabled
    renderer.ctx["assets"]["chart"]["role"] = "photo"
    photo = renderer.image({"asset_id": "chart"}, [])
    assert 'asset--figure' not in photo and 'diagram-expand' not in photo


def test_native_svg_diagram_remains_the_same_format():
    output = painter().diagram({"type": "diagram", "id": "flow", "pattern": "flow", "title": "依頼の順序",
                                "steps": [{"label": "依頼"}, {"label": "結果"}]}, [])
    assert '<svg' in output and 'diagram-viewport' in output


def test_qr_svg_uses_display_width_instead_of_module_count():
    """QRのviewBoxはセル数であり、CSSの表示幅ではない。"""
    renderer = painter()
    for size in ('140', '200px'):
        source = '<svg xmlns="http://www.w3.org/2000/svg" width="{}" viewBox="0 0 37 37"/>'.format(size)
        uri = 'data:image/svg+xml;base64,' + base64.b64encode(source.encode()).decode()
        renderer.ctx['assets']['qr'] = {'data_uri': uri, 'role': 'figure', 'alt': '申し込み用QR'}
        output = renderer.image({'asset_id': 'qr'}, [])
        assert 'width: {}px'.format(size.replace('px', '')) in output
        assert 'width: 37px' not in output


def test_figure_zoom_keeps_natural_width_and_keyboard_focus(tmp_path, chromium):
    render = load("render-handout")
    renderer = painter()
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 400"><rect width="1200" height="400" fill="white"/><text x="20" y="40" font-size="16">担当間の受け渡し</text></svg>'
    renderer.ctx["assets"]["chart"] = {"data_uri": "data:image/svg+xml," + urllib.parse.quote(svg),
                                        "role": "figure", "alt": "担当間の受け渡し", "caption": "受け渡しの流れ"}
    output = renderer.image({"asset_id": "chart"}, [])
    html = ('<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<style>'+render.build_css(render.load_theme_tokens("pop"))+'</style><body><main class="wrap">'+output+
            '</main><script>'+render.build_script()+'</script></body></html>')
    path = tmp_path / "figure.html"; path.write_text(html, encoding="utf-8")
    page = chromium.new_page(viewport={"width": 375, "height": 900}); page.goto(path.as_uri())
    assert page.locator('.diagram-image').evaluate("el=>el.getBoundingClientRect().width") == 1200
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    button = page.locator('.diagram-expand'); button.focus(); page.keyboard.press('Enter')
    assert page.locator('dialog[open]').count() == 1
    assert page.locator('dialog .diagram-image').evaluate("el=>el.getBoundingClientRect().width") == 1200
    assert page.locator('dialog .diagram-viewport').evaluate("el=>el.scrollWidth>el.clientWidth")
    page.keyboard.press('Escape')
    assert page.locator('dialog[open]').count() == 0
    assert button.evaluate("el=>el===document.activeElement")
    page.close()


SCENE = {"type": "image", "part_id": "IMG", "id": "scene", "asset_id": "scene"}
CHART = {"type": "image", "part_id": "IMG", "id": "chart", "asset_id": "chart"}
FLOW = {"type": "diagram", "part_id": "DIAGRAM", "id": "flow", "pattern": "flow", "title": "受け渡し",
        "steps": [{"label": "依頼"}, {"label": "結果"}]}
CARDS = {"type": "features", "part_id": "B07", "id": "cards",
         "cards": [{"title": "依頼", "body": "条件を渡す"}]}


@pytest.mark.parametrize("blocks,beside,below", [
    ([SCENE, FLOW], [], ["flow"]),
    ([SCENE, CARDS, FLOW], ["cards"], ["flow"]),
    ([SCENE, FLOW, CARDS], [], ["flow", "cards"]),
    ([SCENE, CARDS, CHART], ["cards"], ["chart"]),
], ids=["scene-diagram", "scene-form-diagram", "scene-diagram-form", "scene-form-chart"])
def test_wide_figures_go_below_the_scene_and_judgment_stays_last(blocks, beside, below):
    """文字を読ませる図は舞台の外 (全幅)。どの並びでも判断軸は最後の部品の後ろ。"""
    render, language = load("render-handout"), load("verify-handout-language")
    uri = "data:image/png;base64,iVBORw0KGgo="
    renderer = painter()
    renderer.ctx.update(
        phases={}, chrome_icons={}, blocks_by_type={}, part_by_type=render.part_id_by_block_type(),
        assets={"scene": {"role": "illustration", "alt": "場面", "data_uri": uri},
                "chart": {"role": "figure", "alt": "図表", "data_uri": uri}})
    text = render.build_section(renderer, {
        "id": "s", "heading": "受け渡し", "goal": "流れを示す", "lead_line": "依頼は条件と渡す。",
        "judgment_axis": "先に条件を書く。", "blocks": blocks}, 0)
    vocab = language.Vocabulary()
    collector = language.Collector()
    collector.feed(text)
    sections = language.collect_sections(collector.root)
    stage = next(n for n in collector.root.descendants() if n.attrs.get("class", "").startswith("stage"))

    def part_names(node):
        return [("chart" if n.attrs.get("data-hb-asset-role") == "figure" else
                 {"DIAGRAM": "flow", CARDS["part_id"]: "cards"}.get(n.attrs["data-hb-part"], "scene"))
                for n in node.descendants() if n.attrs.get("data-hb-part")]
    assert part_names(stage) == ["scene"] + beside
    assert part_names(sections[0])[:1 + len(beside + below)] == ["scene"] + beside + below
    assert sections and not language.analyse_sections(text, sections, vocab)[2].violations
