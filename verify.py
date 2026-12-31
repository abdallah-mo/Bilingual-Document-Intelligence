"""Run from the workspace root. One watched process tree for all acceptance checks."""
import json
import re
import sys
import tempfile
from pathlib import Path

from limits import Watch
from offline import restrict_network

OUT = Path("evidence")
GOLD = Path("fixtures/gold.json")


def browser_checks(cache, result):
    from playwright.sync_api import sync_playwright
    from app import build, launch

    ui = build(cache)
    port = 7863
    origin = f"http://127.0.0.1:{port}"
    try:
        launch(ui, port)
        with sync_playwright() as pw:
            chrome = pw.chromium.launch(
                channel="chrome", headless=True, chromium_sandbox=True,
                args=["--disable-background-networking", "--disable-gpu",
                      "--disable-component-update", "--disable-sync",
                      "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"],
            )
            try:
                context = chrome.new_context(service_workers="block",
                                             viewport={"width": 1320, "height": 850})

                def intercept(route):
                    url = route.request.url
                    if url.startswith((origin + "/", "blob:", "data:")):
                        route.continue_()
                    else:
                        result["external_browser"].append(url.split("?")[0])
                        route.abort()

                context.route("**/*", intercept)
                page = context.new_page()
                result["chrome"] = chrome.version
                page.emulate_media(reduced_motion="reduce")
                page.on("pageerror", lambda e: result["page_errors"].append(str(e)))
                page.goto(origin)
                for index, (name, pages) in enumerate(json.loads(GOLD.read_text("utf8")).items()):
                    if index:
                        page.reload()
                    page.add_style_tag(content="* {transition:none!important;animation:none!important}")
                    page.locator('input[type="file"]').first.set_input_files(
                        Path("fixtures") / f"{name}.pdf")
                    labels = page.locator("#evidence label").filter(has=page.locator("input"))
                    expected = [(p, text) for p, lines in enumerate(pages, 1) for text in lines]
                    labels.nth(len(expected) - 1).wait_for()
                    assert labels.count() == len(expected)
                    for i, (number, text) in enumerate(expected):
                        label = labels.nth(i)
                        assert text in label.inner_text(), (text, label.inner_text())
                        if re.match(r"[\u0600-\u06ff]", text) and re.search("[A-Z]", text):
                            # The Latin identifier must sit left of the Arabic label.
                            assert label.evaluate("""(el, text) => {
                              const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
                              let n;
                              while ((n = walker.nextNode())) {
                                const start = n.data.indexOf(text);
                                if (start === -1) continue;
                                const x = offset => {
                                  const r = new Range();
                                  r.setStart(n, start+offset); r.setEnd(n, start+offset+1);
                                  return r.getBoundingClientRect().x;
                                };
                                return x(text.search(/[A-Z]/)) < x(0);
                              }
                              return false;
                            }""", text)
                            result["mixed_rtl_checks"] += 1
                        img = page.locator("#preview img")
                        previous = img.get_attribute("src") if img.count() else None
                        label.click()
                        page.wait_for_function("""prev => {
                            const image = document.querySelector('#preview img');
                            return image && image.complete && image.naturalWidth > 0 &&
                                image.src !== prev;
                        }""", arg=previous)
                        assert img.get_attribute("alt") == f"Highlighted page {number}"
                        result["clicks"] += 1
                        if text == pages[number-1][-1]:
                            page.screenshot(path=OUT / f"{name}-p{number}.png", full_page=True,
                                            animations="disabled")
                assert not result["external_browser"] and not result["page_errors"], result
            finally:
                chrome.close()
    finally:
        ui.close()


def main():
    report = dict(python=sys.version, external_python=[], external_browser=[],
                  page_errors=[], clicks=0, mixed_rtl_checks=0, passed=False)
    restrict_network(report["external_python"])
    with Watch(OUT / "memory.csv"):
        try:
            import pytest

            rc = pytest.main(["-q", "-s", "--tb=short", "tests/ingestion", "--junitxml=evidence/tests.xml"])
            # JUnit includes the Windows computer name by default.
            xml = OUT / "tests.xml"
            if xml.exists():
                xml.write_bytes(re.sub(rb' hostname="[^"]*"', b"", xml.read_bytes()))
            if rc:
                return int(rc)
            with tempfile.TemporaryDirectory(dir=".") as temp:
                browser_checks(Path(temp).resolve(), report)
            assert not report["external_python"], report
            report["passed"] = True
        finally:
            (OUT / "browser.json").write_text(json.dumps(report, indent=2), "utf8")
            print(report, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
