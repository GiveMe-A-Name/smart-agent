"""Smoke-test rendered frames and controls, save visual evidence for review."""

import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def verify(path, out):
    out.mkdir(exist_ok=True, parents=True)
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL", "chrome"))
        page = browser.new_page(viewport={"width": 1280, "height": 940})
        page.set_default_timeout(10000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(path.resolve().as_uri(), timeout=60000)
        page.wait_for_selector("#film[data-frame]")

        def ready():
            page.wait_for_function("+film.dataset.frame===n && +seek.value===n")

        def check(expr):
            if not page.evaluate(expr):
                raise RuntimeError(expr)

        for i, topic in enumerate(page.locator("#topics button").all()):
            topic.click()
            ready()
            for j, row in enumerate(page.locator(".stage").all()):
                buttons = row.locator("button").all()
                for k, btn in enumerate(buttons[1:]):
                    btn.click()
                    ready()
                    check(
                        f"ti==={i} && ci==={j} && phase==={k} && n===clip.phases[phase][0]"
                    )
                    check(
                        "Boolean(clip.guideTracks?.length) === !$('idealPanel').hidden"
                    )
                    if k == len(buttons[1:]) // 2:
                        page.evaluate(
                            "document.querySelector('article').scrollIntoView()"
                        )
                        page.screenshot(path=out / f"topic-{i + 1}-{j + 1}.jpg")
                page.click("#prev")
                ready()
                check("n===clip.phases.at(-1)[0]-1")
                page.click("#next")
                ready()
                check("n===clip.phases.at(-1)[0]")
                if page.is_enabled("#swap"):
                    page.click("#swap")
                    ready()
                    check(f"ci!=={j} && n===clip.phases.at(-1)[0]")
                buttons[0].click()
                page.wait_for_function(
                    "playing && +film.dataset.frame>lo && +film.dataset.frame<=hi"
                )
                page.click("#play")
                check("!playing")
        page.click("#marks")
        page.click("#all")
        ready()
        check("!clip && hi===frames.length-1 && !$('marks').checked")
        page.click("#all")
        page.click("#marks")
        ready()
        page.set_viewport_size({"width": 375, "height": 810})
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=out / "mobile.jpg")
        check("document.body.scrollWidth<=375")
        browser.close()
    if errors:
        raise RuntimeError(errors)
    print("Playback and topic checks passed. Inspect screenshots in", out)


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
