"""Validate analysis data and stream the local WebP sequence into one HTML."""

import base64
import json
import re
import sys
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
        base_kind = kind[5:] if kind.startswith("dash-") else kind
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
                all(
                    0 <= v <= (w if j % 2 == 0 else h)
                    for j, v in enumerate(points)
                ),
                f"{label} F{n}",
            )
            last = n


def validate(data, meta):
    fields(data, "title goal priority keep relation limits")
    check(data["topics"], "No topics")
    for name, url in data["sources"]:
        check(name and url.startswith(("https://", "http://")), "Invalid source")
    w, h = meta["width"], meta["height"]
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


def render(folder, analysis, target):
    meta = json.loads((folder / "meta.json").read_text())
    data = json.loads(analysis.read_text(encoding="utf-8"))
    validate(data, meta)
    template = (Path(__file__).resolve().parents[1] / "assets/report.html").read_text(
        encoding="utf-8"
    )
    head, tail = template.split("/*FRAMES*/")
    payload = json.dumps([meta, data], ensure_ascii=False, allow_nan=False).replace(
        "<", "\\u003c"
    )
    with target.open("w", encoding="utf-8") as out:
        out.write(head.replace("/*DATA*/", payload))
        for n in range(meta["count"]):
            out.write(
                '"'
                + base64.b64encode((folder / f"{n}.webp").read_bytes()).decode()
                + '",'
            )
        out.write(tail)


if __name__ == "__main__":
    render(*map(Path, sys.argv[1:]))
