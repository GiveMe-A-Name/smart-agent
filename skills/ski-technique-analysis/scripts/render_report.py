"""Validate analysis data and stream the local WebP sequence into one HTML."""

import argparse
import base64
import json
import re
from pathlib import Path


def check(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, names):
    for key in names.split():
        check(isinstance(obj.get(key), str) and obj[key].strip(), f"Missing {key}")


def validate_tracks(tracks, a, b, w, h, allow_dash=False):
    allowed = ("ring", "line", "arrow")
    if allow_dash:
        allowed = allowed + ("dash-ring", "dash-line", "dash-arrow")
    for kind, color, label, keys in tracks:
        check(
            re.fullmatch(r"#[0-9a-fA-F]{6}", color) and label and len(keys) >= 2,
            label,
        )
        base_kind = kind.removeprefix("dash-")
        length = len(keys[0])
        check(
            kind in allowed
            and length % 2
            and (
                length == 3
                if base_kind == "ring"
                else length == 5
                if base_kind == "arrow"
                else length >= 5
            ),
            label,
        )
        last = a - 1
        for n, *points in keys:
            check(
                isinstance(n, int) and last < n <= b and len(points) + 1 == length,
                f"{label} F{n}",
            )
            check(
                all(0 <= v <= (w if j % 2 == 0 else h) for j, v in enumerate(points)),
                f"{label} F{n}",
            )
            last = n


ASSETS = Path(__file__).resolve().parents[1] / "assets"
BUILTINS = {"ski_lag", "hips_back", "hand_swing"}


def validate_comparison(c, a, b, actions):
    fields(c, "action turn evidence")
    check(c["action"] in actions, f"Unregistered action: {c['action']}")
    check(c["turn"] in ("left", "right", "straight"), "Invalid turn")
    check(c["evidence"] in ("observed", "hypothesis", "example"), "Invalid evidence")
    if "side" in c or c["action"] in ("ski_lag", "hand_swing"):
        check(c.get("side") in ("left", "right"), "Specify skier side")
    for key in ("legend", "cue"):
        if key in c:
            fields(c, key)
    start, peak, end = c["timing"]
    check(
        all(type(f) is int for f in (start, peak, end))
        and a <= start < peak < end <= b,
        f"Invalid comparison timing {c['timing']} for {a}..{b}",
    )

    if c["action"] == "ski_lag" and "flatFrames" in c:
        frames = c["flatFrames"]
        check(
            c["turn"] == c["side"]
            and isinstance(frames, list)
            and len(frames) == 2
            and all(type(f) is int for f in frames)
            and start < frames[0] < peak < frames[1] < end,
            "ski_lag flatFrames must straddle the peak inside timing for an inside ski",
        )


def validate(data, meta, actions=BUILTINS):
    fields(data, "title goal priority keep relation limits")
    check(data["topics"], "No topics")
    for name, url in data["sources"]:
        check(name and url.startswith(("https://", "http://")), "Invalid source")
    w, h = meta["width"], meta["height"]
    for frame, label in data.get("timeline", []):
        check(
            type(frame) is int
            and 0 <= frame < meta["count"]
            and isinstance(label, str)
            and label.strip(),
            "Invalid timeline",
        )
    for topic in data["topics"]:
        fields(topic, "name finding mechanism exercise test")
        check(topic["clips"], topic["name"])
        for clip in topic["clips"]:
            fields(clip, "name")
            a, b = clip["start"], clip["end"]
            check(
                isinstance(a, int)
                and isinstance(b, int)
                and 0 <= a < b < meta["count"],
                clip["name"],
            )
            if "comparison" in clip:
                check(
                    not clip.get("guideTracks"),
                    "Choose either comparison or guideTracks",
                )
                validate_comparison(clip["comparison"], a, b, actions)
            if "crops" in clip:
                check(len(clip["crops"]) == b - a + 1, "One crop per frame")
                for x, y, width, height in clip["crops"]:
                    check(
                        0 <= x < x + width <= w and 0 <= y < y + height <= h,
                        "Crop outside frame",
                    )
            phases = clip["phases"]
            check(
                len(phases) >= 3 and len(phases) == len(topic["clips"][0]["phases"]),
                "Match phases",
            )
            last = a - 1
            for item in phases:
                check(5 <= len(item) <= 7, f"Phase columns {item[:2]}")
                n, label, note, sync, (x, y, width, height) = item[:5]
                check(
                    isinstance(n, int) and last < n <= b and label and note and sync,
                    f"Phase {n}",
                )
                check(0 <= x < x + width <= w and 0 <= y < y + height <= h, f"Crop {n}")
                if len(item) >= 6:
                    check(isinstance(item[5], str), f"Guide note {n}")
                if len(item) == 7:
                    check(isinstance(item[6], bool), f"Phase ok flag {n}")
                last = n
            check(clip["tracks"], f"Missing annotation for {clip['name']}")
            validate_tracks(clip["tracks"], a, b, w, h, allow_dash=False)
            if "guideTracks" in clip and clip["guideTracks"] is not None:
                check(
                    isinstance(clip["guideTracks"], list),
                    f"Invalid guideTracks for {clip['name']}",
                )
                validate_tracks(clip["guideTracks"], a, b, w, h, allow_dash=True)


def render(folder, analysis, target, motions=()):
    meta = json.loads((folder / "meta.json").read_text())
    data = json.loads(analysis.read_text(encoding="utf-8"))
    # Never resolve executable files from analysis JSON or the video directory.
    actions = BUILTINS.copy()
    scripts = [(ASSETS / "movement-library.js").read_text(encoding="utf-8")]
    for path in motions:
        source = path.read_text(encoding="utf-8")
        names = re.findall(r"""Ski3D\.register\(\s*["']([a-z][a-z0-9_]*)["']""", source)
        check(
            names and not re.search(r"</script", source, re.IGNORECASE),
            f"Invalid motion file: {path}",
        )
        for name in names:
            check(name not in actions, f"Duplicate action: {name}")
            actions.add(name)
        scripts.append("(()=>{\n" + source + "\n})();")
    validate(data, meta, actions)
    template = (ASSETS / "report.html").read_text(encoding="utf-8")
    head, tail = template.split("/*FRAMES*/")
    payload = json.dumps([meta, data], ensure_ascii=False, allow_nan=False).replace(
        "<", "\\u003c"
    )
    head = head.replace(
        "/*ENGINE*/", (ASSETS / "skier-3d.js").read_text(encoding="utf-8")
    )
    head = head.replace("/*DATA*/", payload).replace(
        "/*MOVEMENTS*/", "\n".join(scripts), 1
    )
    with target.open("w", encoding="utf-8") as out:
        out.write(head)
        for n in range(meta["count"]):
            out.write(
                '"'
                + base64.b64encode((folder / f"{n}.webp").read_bytes()).decode()
                + '",'
            )
        out.write(tail)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("analysis", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument(
        "--motion",
        action="append",
        default=[],
        type=Path,
        help="Trusted, locally authored JavaScript file. Repeat for additional motions.",
    )
    args = parser.parse_args()
    render(args.folder, args.analysis, args.target, args.motion)
