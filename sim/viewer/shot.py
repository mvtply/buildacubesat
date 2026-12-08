# SPDX-License-Identifier: Apache-2.0
"""Opens the viewer in headless Chromium (SwiftShader WebGL), saves screenshots and prints the console.
Usage: python shot.py <url> /v/shots [quick]"""

import sys

from playwright.sync_api import sync_playwright


def main():
    url, out = sys.argv[1], sys.argv[2]
    quick = len(sys.argv) > 3
    msgs = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = b.new_page(viewport={"width": 1480, "height": 1000})
        pg.on("console", lambda m: msgs.append(f"{m.type}: {m.text}"))
        pg.on("pageerror", lambda e: msgs.append(f"pageerror: {e}"))
        pg.on("requestfailed", lambda r: msgs.append(f"requestfailed: {r.url} {r.failure}"))
        try:
            pg.goto(url)
            pg.wait_for_timeout(30000)
            pg.screenshot(path=f"{out}/01_top.png")
            if not quick:
                pg.evaluate("() => { window.__goto(window.__firstPass(40)); }")
                pg.wait_for_timeout(8000)
                pg.screenshot(path=f"{out}/02_pass.png")
                pg.evaluate("() => { const s = document.getElementById('win'); s.value = '21600'; s.dispatchEvent(new Event('change')); }")
                pg.wait_for_timeout(3000)
                pg.locator("#charts").screenshot(path=f"{out}/03_charts.png", timeout=90000)
                if pg.locator("#fswCard").is_visible():
                    pg.locator("#fswCard").screenshot(path=f"{out}/05_fsw.png", timeout=90000)
                pg.evaluate("() => { document.getElementById('theme').click(); }")
                pg.wait_for_timeout(4000)
                pg.screenshot(path=f"{out}/04_dark.png", timeout=90000)
        except Exception as exc:  # noqa: BLE001
            msgs.append(f"shot: {exc}")
        finally:
            b.close()
    print("CONSOLE", len(msgs))
    for m in msgs[:60]:
        print(m[:300])
    print("SHOT END")


if __name__ == "__main__":
    main()
