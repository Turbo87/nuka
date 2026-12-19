"""Build the Telegram stickers, GIFs and MP4 videos from the Lottie sources in animations/."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import gzip
import json
import math
from pathlib import Path
import subprocess

from PIL import Image
from rlottie_python import LottieAnimation

ROOT = Path(__file__).resolve().parent
CANVAS = 512
FPS = 60
TGS_SIZE_LIMIT = 65536
GIF_SIZE = 384
GIF_FPS = 25
GIF_COLORS = 255
MP4_SIZE = 512
MP4_BACKGROUND = "#b9dcef"


def slug(source):
    return source.stem.partition("-")[2]


def build_tgs(source):
    animation = json.loads(source.read_text(encoding="utf-8"))
    frames = animation["op"] - animation["ip"]
    if (animation["w"], animation["h"], animation["fr"]) != (CANVAS, CANVAS, FPS):
        raise ValueError(f"{source.name} needs a 512 × 512 canvas and 60 fps")
    if not 0 < frames <= 180 or animation.get("tgs") != 1:
        raise ValueError(f"{source.name} needs a Telegram animation of up to three seconds")
    payload = json.dumps(animation, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    compressed = gzip.compress(payload.encode("utf-8"), compresslevel=9, mtime=0)
    if len(compressed) > TGS_SIZE_LIMIT:
        raise ValueError(f"{source.name} exceeds Telegram's 64 KB limit")
    return compressed


def framing(animation, count):
    """Return the square that contains every frame with a small margin."""
    boxes = [animation.render_pillow_frame(frame).getbbox() for frame in range(count)]
    lefts, tops, rights, bottoms = zip(*filter(None, boxes))
    left, top, right, bottom = min(lefts), min(tops), max(rights), max(bottoms)
    side = math.ceil(max(right - left, bottom - top) / 0.94)
    x, y = (left + right - side) // 2, (top + bottom - side) // 2
    return x, y, x + side, y + side


def render_frames(animation, count):
    """Yield the cropped frames at twice the canvas size, with premultiplied alpha."""
    crop = tuple(2 * value for value in framing(animation, count))
    for frame in range(count):
        surface = animation.render_pillow_frame(frame, width=2 * CANVAS, height=2 * CANVAS).crop(crop)
        # rlottie returns premultiplied color channels in its BGRA surface.
        yield Image.frombytes("RGBa", surface.size, surface.tobytes())


def resize(frame, size):
    return frame.resize((size, size), Image.Resampling.LANCZOS).convert("RGBA")


def write_gif(path, frames):
    # A single palette for the loop keeps colors stable as the pose changes.
    atlas = Image.new("RGB", (96, 96 * len(frames)))
    for i, frame in enumerate(frames):
        atlas.paste(frame.resize((96, 96), Image.Resampling.BOX).convert("RGB"), (0, i * 96))
    # Median cut would lose the colors of small areas, such as the tongue.
    palette = atlas.quantize(colors=GIF_COLORS, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE)
    swatches = bytes(palette.getpalette())
    transparent = len(swatches) // 3
    colors = swatches + bytes((255, 0, 255))
    indexed = []
    for frame in frames:
        image = frame.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE)
        image.putpalette(colors)
        image.paste(transparent, mask=frame.getchannel("A").point(lambda alpha: 255 if alpha < 116 else 0))
        image.info["transparency"] = transparent
        indexed.append(image)
    indexed[0].save(path, format="GIF", save_all=True, append_images=indexed[1:],
                    loop=0, duration=1000 // GIF_FPS, transparency=transparent,
                    background=transparent, disposal=2, optimize=False, palette=colors)


def write_mp4(path, frames):
    command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
        "-s", f"{MP4_SIZE}x{MP4_SIZE}", "-framerate", str(FPS), "-i", "pipe:0",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-preset", "fast", "-crf", "12", "-threads", "2", "-movflags", "+faststart",
        "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "iec61966-2-1",
        str(path),
    ]
    background = Image.new("RGBA", (MP4_SIZE, MP4_SIZE), MP4_BACKGROUND)
    video = b"".join(Image.alpha_composite(background, frame).tobytes() for frame in frames)
    subprocess.run(command, input=video, check=True)


def build(output, source):
    tgs = build_tgs(source)
    data = gzip.decompress(tgs).decode("utf-8")
    doc = json.loads(data)
    # The frame count of rlottie includes the end frame, which would repeat the start of the loop.
    count = doc["op"] - doc["ip"]
    gif_count = round(count * GIF_FPS / FPS)
    gif_samples = {i * count // gif_count for i in range(gif_count)}
    gif_frames, mp4_frames = [], []
    with LottieAnimation.from_data(data=data) as animation:
        for index, frame in enumerate(render_frames(animation, count)):
            mp4_frames.append(resize(frame, MP4_SIZE))
            if index in gif_samples:
                gif_frames.append(resize(frame, GIF_SIZE))
    (output / "tgs" / f"{source.stem}.tgs").write_bytes(tgs)
    write_gif(output / "gif" / f"nuka-{slug(source)}.gif", gif_frames)
    write_mp4(output / "mp4" / f"nuka-{slug(source)}.mp4", mp4_frames)
    return source.stem


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", metavar="SLUG", action="append", help="build a named sticker, e.g. waving")
    args = parser.parse_args()
    sources = {slug(source): source for source in sorted((ROOT / "animations").glob("*.json"))}
    if unknown := set(args.only or ()) - sources.keys():
        parser.error("Unknown sticker: " + ", ".join(sorted(unknown)))
    selected = [source for name, source in sources.items() if not args.only or name in args.only]
    output = ROOT / "dist"
    for folder in ("tgs", "gif", "mp4"):
        (output / folder).mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor() as pool:
        try:
            for stem in pool.map(partial(build, output), selected):
                print(stem, flush=True)
        except ValueError as exc:
            parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
