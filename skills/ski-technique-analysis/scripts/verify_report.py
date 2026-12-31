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
        page.set_default_timeout(30000)
        page.context.set_offline(True)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(path.resolve().as_uri(), timeout=60000)
        page.wait_for_selector("#film[data-frame]")

        def wait_until(expr):
            # Keep the report CSP intact. The driver's wait_for_function uses eval.
            page.evaluate(
                """() => new Promise((resolve, reject) => {
                const start = performance.now()
                function poll(){
                    if ("""
                + expr
                + """) return resolve(true)
                    if (performance.now()-start>10000) return reject(Error("Frame not ready"))
                    requestAnimationFrame(poll)
                }
                poll()
            })"""
            )

        def ready():
            wait_until("+film.dataset.frame===n && +seek.value===n")

        def check(expr):
            if not page.evaluate(expr):
                raise RuntimeError(expr)

        def check_projection(azimuth):
            # Measure the lines actually painted, not just the camera variable.
            # Undo the fixed downward tilt in the orthographic projection.
            page.evaluate(
                """degrees => {
              if (overhead || angle!==degrees) throw Error("View changed at frame "+n);
              const pair=Ski3D.lesson(clip,n,meta.times);
              const pose=mode==="error" ? pair.error : pair.good;
              const lines=$("rig").querySelectorAll(".ski-axis polyline");
              if (lines.length!==2) throw Error("Missing ski axes");
              lines.forEach((line,i)=>{
                const [a,b]=line.points;
                const dx=b.x-a.x, dz=(a.y-b.y)/Math.sin(.217);
                const expected=degrees*Math.PI/180+pose.legs[i].skiYaw;
                const length=Math.hypot(dx,dz);
                // SVG coordinates are rounded to hundredths of a pixel.
                if (!(length>0 && Math.hypot(dx/length-Math.sin(expected),
                    dz/length-Math.cos(expected)) < .001))
                  throw Error("Rendered ski rotated at frame "+n+" in "+mode);
              });
            }""",
                azimuth,
            )

        def drag_view():
            rig = page.locator("#rig")
            rig.scroll_into_view_if_needed()
            box = rig.bounding_box()
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(x + box["width"] / 5, y, steps=4)
            page.mouse.up()

        tested_drag = False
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
                        "Boolean(clip.comparison || clip.guideTracks?.length) === !$('idealPanel').hidden"
                    )
                    if page.evaluate("!!clip.comparison"):
                        check_projection(0)
                    if k == len(buttons[1:]) // 2:
                        page.evaluate(
                            "document.querySelector('article').scrollIntoView()"
                        )
                        page.screenshot(path=out / f"topic-{i + 1}-{j + 1}.jpg")
                dragged_angle = None
                if page.evaluate("!!clip.comparison"):
                    page.click("#focusJump")
                    ready()
                    check(
                        "n===clip.comparison.timing[1] && +$('rig').dataset.frame===n"
                    )
                    # Validate both poses on the source clock, including interpolated frames.
                    page.evaluate("""() => {
                      for(let f=lo;f<=hi;f++){
                        const pair=Ski3D.lesson(clip,f,meta.times);
                        for (const p of [pair.good,pair.error]) {
                          for (const [i,l] of p.legs.entries()) {
                            if (p.snow) {
                              const trace=p.snow.traces[i].at(-1)
                              if (!(Math.hypot(trace[0]-l.tail[0],trace[2]-l.tail[2])<1e-6))
                                throw Error("Track detached from tail at frame "+f)
                            }
                            if (l.bank!==undefined) {
                              const [x,,z]=l.axis
                              const lateral=v=>v[0]*z-v[2]*x
                              const angle=Math.atan2(lateral(l.knee)-lateral(l.ankle),l.knee[1]-l.ankle[1])
                              if (!(Math.abs(angle-l.bank)<1e-6))
                                throw Error("Shin and boot disagree at frame "+f)
                            }
                            for (const [a,b,length] of [[l.ankle,l.knee,.43],[l.knee,l.hip,.44],
                              [l.shoulder,l.elbow,.295],[l.elbow,l.wrist,.274],
                              [l.tip,l.tail,1.64],[l.grip,l.poleEnd,1.155]]) {
                              const d=Math.hypot(...a.map((v,i)=>v-b[i]))
                              if(!(Math.abs(d-length)<1e-6))throw Error("Invalid rig at frame "+f)
                            }
                          }
                        }
                        const c=clip.comparison
                        if(c.action==="ski_lag" && c.side===c.turn) {
                          const dir=pair.context.turn
                          const [left,right]=pair.good.legs
                          const [inside,outside]=dir<0 ? pair.error.legs : [...pair.error.legs].reverse()
                          const gap=k=>Math.hypot(...inside[k].map((v,i)=>v-outside[k][i]))
                          if(left.bank!==right.bank || left.axis[0]!==0 || right.axis[0]!==0 || outside.bank!==left.bank)
                            throw Error("Uncoordinated reference at frame "+f)
                          if(f===c.timing[1] && !(dir*inside.bank<0 && dir*outside.bank>0 &&
                              gap("tail")>gap("tip") && dir*pair.good.heading>0 && dir*inside.axis[0]<0))
                            throw Error("Expected delayed edge change and wider tails at peak "+f)
                          if((f===c.flatFrames?.[0] && left.bank!==0) ||
                             (f===c.flatFrames?.[1] && inside.bank!==0))
                            throw Error("Wrong flat-ski timing at frame "+f)
                        }
                        if(f===clip.comparison.timing[1] && JSON.stringify(pair.good)===JSON.stringify(pair.error))
                          throw Error("No pose difference at peak "+f)
                      }
                    }""")
                    views = set()
                    for mode in ("error", "good", "both"):
                        page.click(f'#modes [data-mode="{mode}"]')
                        check(
                            f"mode==='{mode}' && !/NaN|Infinity/.test($('rig').innerHTML)"
                        )
                        check_projection(0)
                        views.add(page.locator("#rig").inner_html())
                    if len(views) != 3:
                        raise RuntimeError("Comparison modes look identical")
                    for view in (90, 180, 0):
                        page.click(f'#views [data-angle="{view}"]')
                        check_projection(view)
                    page.locator("#compare").screenshot(
                        path=out / f"peak-{i + 1}-{j + 1}.png"
                    )
                    page.click("#plan")
                    check("overhead && !$('rig').innerHTML.includes('NaN')")
                    page.click('#views [data-angle="0"]')
                    page.click("#bones")
                    check("!$('bones').checked")
                    page.click("#bones")
                    if not tested_drag:
                        drag_view()
                        dragged_angle = page.evaluate("angle")
                        check("!overhead && angle > 0 && angle < 90")
                        for mode in ("error", "good", "both"):
                            page.click(f'#modes [data-mode="{mode}"]')
                            check_projection(dragged_angle)
                        tested_drag = True
                    buttons[-1].click()
                    ready()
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
                    if dragged_angle is not None and page.evaluate("!!clip.comparison"):
                        check_projection(dragged_angle)
                buttons[0].click()
                wait_until(
                    "playing && +film.dataset.frame>lo && +film.dataset.frame<=hi"
                )
                page.click("#play")
                ready()
                check("!playing && (!clip.comparison || +$('rig').dataset.frame===n)")
                if dragged_angle is not None:
                    check_projection(dragged_angle)
                    page.click('#views [data-angle="0"]')
        page.locator("summary").first.click()
        page.locator("#timeline button").first.click()
        ready()
        check("!clip && hi===frames.length-1")
        page.click("#all")
        ready()
        check("!!clip")
        page.click("#marks")
        page.click("#all")
        ready()
        check("!clip && hi===frames.length-1 && !$('marks').checked")
        page.click("#all")
        page.click("#marks")
        ready()
        page.set_viewport_size({"width": 375, "height": 810})
        page.locator("#compare").screenshot(path=out / "mobile-compare.png")
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=out / "mobile.jpg")
        check("document.body.scrollWidth<=375")
        # A preset of zero would hide a reset on topic changes. Exercise the
        # manual 3D and detail views with nonzero angles after taking screenshots.
        if tested_drag:
            held = None
            for topic in page.locator("#topics button").all():
                topic.click()
                ready()
                if not page.evaluate("!!clip.comparison"):
                    continue
                if held is None:
                    drag_view()
                    held = page.evaluate("angle")
                    check("angle > 0 && angle < 90")
                check_projection(held)
                page.locator("#seek").press("Home")
                ready()
                check("n===lo")
                check_projection(held)
                page.click("#focusJump")
                ready()
                check_projection(held)
            if held is not None:
                page.click("#plan")
                drag_view()
                detail = page.evaluate("planAngle")
                check("overhead && planAngle>0")
                page.click('#views [data-angle="90"]')
                page.click("#plan")
                check(f"overhead && planAngle==={detail}")
        browser.close()
    if errors:
        raise RuntimeError(errors)
    print("Playback and topic checks passed. Inspect screenshots in", out)


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
