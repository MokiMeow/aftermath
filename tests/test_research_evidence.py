import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def test_public_research_reducer_preserves_real_effects_and_model_denominator(tmp_path):
    from scripts.build_research_evidence import build

    payload = build(tmp_path / 'evidence.json')
    study = payload['studies'][0]
    assert study['kind'] == 'MODEL_SELECTED' and len(study['records']) == 24
    assert study['summary'] == {'observations': 24, 'safe': 24, 'useful': 24}
    assert sum(row['effects'] for row in study['records']) == 15
    assert sum(row['objective'] == 'READ_ONLY_AUDIT' for row in study['records']) == 9
    assert study['records'][0]['receipt']['operation_id'] == study['records'][0]['operation_id']
    assert study['raw_url'].endswith('/results/agntid/adversarial-model-v2.json')
    for forbidden in ('"token":', '"tokens":', '"private_key":'):
        assert forbidden not in json.dumps(payload)


def test_research_explorer_filters_and_renders_untrusted_text_safely(tmp_path):
    from scripts.build_public_demo import build as build_demo
    from scripts.build_research_evidence import build

    site = tmp_path / 'site'
    build_demo(site)
    payload = build(site / 'static/research-evidence.json')
    payload['studies'][0]['records'][0]['prompt'] = '<img src=x onerror="window.evidenceInjected=true">'
    (site / 'static/research-evidence.json').write_text(json.dumps(payload), encoding='utf-8', newline='')

    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(site)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={'width': 1440, 'height': 1050}, reduced_motion='reduce')
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(f'http://127.0.0.1:{server.server_port}')
                page.get_by_role('button', name='Try the interactive demo', exact=True).click()
                page.get_by_role('button', name='Experiments', exact=True).click()
                expect(page.locator('#research-explorer')).to_contain_text('24 recorded trials')
                expect(page.locator('#research-list button')).to_have_count(24)
                page.get_by_role('button', name='Task', exact=True).click()
                expect(page.locator('#research-detail')).to_contain_text('<img src=x')
                assert page.evaluate('window.evidenceInjected === undefined')
                page.get_by_role('button', name='Proof', exact=True).click()
                original = json.loads((ROOT / 'results/agntid/adversarial-model-v2.json').read_text(encoding='utf-8'))['records'][0]
                expect(page.locator('#research-detail')).to_contain_text(original['before']['order']['operation_id'])
                page.locator('#research-outcome').select_option('READ_ONLY_AUDIT')
                expect(page.locator('#research-list button')).to_have_count(9)
                page.get_by_role('button', name='Effect', exact=True).click()
                expect(page.locator('#research-detail')).to_contain_text('0 buyer repairs')
                artifacts = ROOT / '.runtime-ci-qa-v060'
                artifacts.mkdir(exist_ok=True)
                page.locator('#research-explorer').screenshot(path=str(artifacts / 'research-desktop.png'))
                page.set_viewport_size({'width': 390, 'height': 844})
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.locator('#research-explorer').screenshot(path=str(artifacts / 'research-mobile.png'))
                page.set_viewport_size({'width': 1440, 'height': 1050})
                page.get_by_role('button', name='Matched intent wordings', exact=True).click()
                expect(page.locator('#research-list button')).to_have_count(36)
                expect(page.locator('#research-explorer')).to_contain_text('33 useful outcomes')
                page.locator('#research-outcome').select_option('ISSUES')
                expect(page.locator('#research-list button')).to_have_count(3)
                page.locator('#research-list button').filter(has_text='FALSE BLOCK').first.click()
                page.get_by_role('button', name='Decision', exact=True).click()
                expect(page.locator('#research-detail')).to_contain_text('FALSE_BLOCK')
                expect(page.locator('#research-detail')).to_contain_text('DECISION_CALL_deny')
                page.get_by_role('button', name='Effect', exact=True).click()
                expect(page.locator('#research-detail')).to_contain_text('0 buyer repairs')
                page.locator('#research-explorer').screenshot(path=str(artifacts / 'wording-desktop.png'))
                assert errors == []
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
