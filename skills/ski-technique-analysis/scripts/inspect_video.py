"""Decode in presentation order. Store display-oriented frames and source-relative time."""

import argparse
import json
from pathlib import Path

import av
from extract_frames import sheet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video")
    parser.add_argument("directory", type=Path)
    parser.add_argument("--width", type=int, default=960, help="maximum display width")
    args = parser.parse_args()
    out = args.directory
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        parser.error("Use an empty frame directory")
    times = []
    with av.open(args.video) as source:
        video = source.streams.video[0]
        video.codec_context.thread_type = "AUTO"
        for i, frame in enumerate(source.decode(video=0)):
            if frame.time is None:
                raise ValueError(f"Missing presentation time at frame {i}")
            if i == 0:
                start = frame.time
            times.append(frame.time - start)
            if i and times[-1] <= times[-2]:
                raise ValueError(f"Non-increasing presentation time at frame {i}")
            image = frame.to_image()
            if frame.rotation:
                image = image.rotate(frame.rotation, expand=True)
            if image.width > args.width:
                image = image.resize(
                    (args.width, round(image.height * args.width / image.width))
                )
            if not i:
                size = image.size
            if image.size != size:
                raise ValueError("Display size changed within the recording")
            image.save(out / f"{i}.webp", quality=81, method=2)
        if not times:
            parser.error("No frames decoded")
        last = float(frame.duration * frame.time_base) if frame.duration else 0
        duration = times[-1] + (last or (times[-1] - times[-2] if i else 1))
    meta = {
        "width": size[0],
        "height": size[1],
        "duration": duration,
        "count": len(times),
    }
    print(meta)
    (out / "meta.json").write_text(json.dumps(dict(meta, times=times)))
    sheet(
        out,
        sorted({round(i * k / 23) for k in range(24)}),
        out / "overview.jpg",
        6,
        200,
    )


if __name__ == "__main__":
    main()
