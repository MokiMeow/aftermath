import json
import statistics
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from aftermath.cli import stack
from aftermath.config import initialize, load


def test_real_workbench_layout_stream_lab_and_stop(tmp_path):
    root = tmp_path / "ui-runtime"
    initialize(root, 20410)
    artifacts = Path("results/ui")
    artifacts.mkdir(parents=True, exist_ok=True)
    config = load(root / "console.json")
    base = config["urls"]["console"]
    console_errors = []
    with stack(root), sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            context = browser.new_context(viewport={"width": 1440, "height": 1100}, reduced_motion="reduce")
            page = context.new_page()
            page.on("pageerror", lambda error: console_errors.append(str(error)))
            page.goto(base, wait_until="domcontentloaded")
            expect(page.locator("#login")).to_be_visible()
            page.screenshot(path=str(artifacts / "login.png"), full_page=True)
            # Authenticate through the real setup UI. Never print or screenshot the credential value.
            page.locator(".operator-access > summary").click()
            page.locator("#token").fill(config["tokens"]["operator"])
            page.get_by_role("button", name="Open workbench").click()
            expect(page.locator("#app")).to_be_visible()
            page.locator("#create").click()
            expect(page.locator("#selected-state")).to_have_text("RECOVERED", timeout=25000)
            expect(page.locator("#acceptance")).to_have_text("ACCEPTED_AT")
            expect(page.locator("#fulfillment")).to_have_text("UNKNOWN")
            expect(page.locator("#stream-status")).to_have_text("Live")
            expect(page.locator("#events")).to_contain_text("verification.completed")
            expect(page.locator("#events")).not_to_contain_text("agntid_observed")
            iid = page.locator("#selected-id").inner_text()
            page.locator("#incident-search").fill(iid)
            expect(page.locator("#incident-list .incident-row")).to_have_count(1)
            page.locator("#incident-search").fill("missing-owned-incident")
            expect(page.locator("#incident-list")).to_contain_text("No incidents match")
            page.locator("#incident-search").fill("")
            page.get_by_role("tab", name="Receipt", exact=True).click()
            expect(page.locator("#inspector-data")).to_be_visible()
            expect(page.locator("#inspector-data")).to_contain_text(iid)
            page.get_by_role("tab", name="Verification", exact=True).click()
            expect(page.locator("#inspector-data")).to_contain_text("verification.completed")
            page.get_by_role("tab", name="Verification", exact=True).focus()
            page.keyboard.press("ArrowLeft")
            expect(page.get_by_role("tab", name="Receipt", exact=True)).to_be_focused()
            page.get_by_role("tab", name="Summary", exact=True).click()
            page.reload()
            expect(page.locator("#selected-id")).to_have_text(iid)
            assert page.url.endswith("#incident/" + iid)
            page.context.set_offline(True)
            expect(page.locator("#stream-status")).to_have_text("Disconnected")
            page.context.set_offline(False)
            expect(page.locator("#stream-status")).to_have_text("Live", timeout=15000)
            page.locator("#follow-events").click()
            expect(page.locator("#follow-events")).to_have_text("Resume follow")
            page.locator("#follow-events").click()
            expect(page.locator("#model-run")).to_be_disabled()
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            page.screenshot(path=str(artifacts / "operations-desktop.png"), full_page=True)
            page.get_by_role("button", name="Experiments", exact=True).click()
            page.locator("#run-lab").click()
            expect(page.locator("#lab-results .panel")).to_have_count(2, timeout=15000)
            expect(page.locator("#lab-results")).to_contain_text("LOCAL_OBJECTIVE_DENY")
            expect(page.locator("#lab-results")).to_contain_text('"sink_deliveries": 1')
            expect(page.locator("#lab-results")).to_contain_text('"sink_deliveries": 0')
            page.screenshot(path=str(artifacts / "intent-lab.png"), full_page=True)
            page.get_by_role("button", name="Experiments", exact=True).click()
            expect(page.locator("#reports .report-row")).to_have_count(2)
            page.get_by_role("button", name="Integrations", exact=True).click()
            expect(page.locator("#integrations .integration-card").first.locator(".badge")).to_have_text("LOCAL MODE")
            expect(page.locator("#service-checks .service-row")).to_have_count(4)
            page.screenshot(path=str(artifacts / "integrations.png"), full_page=True)
            page.set_viewport_size({"width": 390, "height": 844})
            for view in ("Overview", "Incidents", "Experiments", "Integrations"):
                page.locator("#sidebar-toggle").click()
                page.get_by_role("button", name=view, exact=True).click()
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), view
            page.set_viewport_size({"width": 1024, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            page.set_viewport_size({"width": 390, "height": 844})
            page.locator("#sidebar-toggle").click()
            page.get_by_role("button", name="Overview", exact=True).click()
            page.screenshot(path=str(artifacts / "operations-mobile.png"), full_page=True)
            intervals = page.evaluate("""() => new Promise(resolve => {
                const frames = []; let prior;
                function sample(now) { if (prior !== undefined) frames.push(now-prior); prior=now;
                    if (frames.length >= 60) resolve(frames); else requestAnimationFrame(sample); }
                requestAnimationFrame(sample);
            })""")
            page.locator("#scenario").select_option("late_commit")
            page.locator("#create").click()
            expect(page.locator("#selected-state")).to_have_text("UNKNOWN REMOTE OUTCOME", timeout=25000)
            expect(page.locator("#release-fixture")).to_be_visible()
            page.locator("#stop").click()
            expect(page.locator("#stop")).to_be_disabled()
            expect(page.locator("#create")).to_be_disabled()
            page.locator("#release-fixture").click()
            expect(page.locator("#events")).to_contain_text("fixture.remote_released")
            expect(page.locator("#acceptance")).to_have_text("UNKNOWN")
            expect(page.locator("#effect-fact")).to_have_text("No committed repair")
            expect(page.locator("#stop")).to_be_disabled()
            page.screenshot(path=str(artifacts / "late-commit-after-stop.png"), full_page=True)
            assert console_errors == []
            report = {"browser": "Playwright Chromium headless", "utc_epoch": time.time(),
                "desktop": [1440, 1100], "mobile": [390, 844], "javascript_errors": console_errors,
                "horizontal_overflow": False, "frame_samples": len(intervals),
                "frame_interval_median_ms": statistics.median(intervals),
                "frame_interval_p95_ms": sorted(intervals)[int(len(intervals) * .95) - 1],
                "motion_mode": "reduced", "limits": "Idle frame sampling, not a performance benchmark"}
            (artifacts / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8", newline="")
        finally:
            browser.close()
