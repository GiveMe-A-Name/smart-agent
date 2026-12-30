"""Build a numbered contact sheet, optionally cropped in display pixels."""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw


def sheet(directory, indices, dest, cols, width, crop=None):
    if not indices or min(cols, width) < 1:
        raise ValueError("Empty selection or invalid dimensions")
    cols = min(cols, len(indices))
    for k, n in enumerate(indices):
        image = Image.open(directory / f"{n}.webp")
        if crop:
            x, y, w, h = crop
            image = image.crop((x, y, x + w, y + h))
        height = round(width * image.height / image.width)
        if k == 0:
            page = Image.new(
                "RGB", (cols * width, ((len(indices) + cols - 1) // cols) * height)
            )
        tile = image.resize((width, height))
        ImageDraw.Draw(tile).text(
            (4, 4), f"F{n}", fill="yellow", stroke_width=2, stroke_fill="black"
        )
        page.paste(tile, (k % cols * width, k // cols * height))
    page.save(dest, quality=94)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    for key in ("start", "end", "step"):
        p.add_argument(key, type=int)
    p.add_argument("dest", type=Path)
    p.add_argument("--cols", type=int, default=4)
    p.add_argument("--width", type=int, default=360)
    p.add_argument("--crop", nargs=4, type=int)
    args = p.parse_args()
    sheet(
        args.directory,
        range(args.start, args.end + 1, args.step),
        args.dest,
        args.cols,
        args.width,
        args.crop,
    )
