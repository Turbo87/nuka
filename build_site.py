"""Build the landing page in dist/site/ from the other exports, stickers.json and the sources in site/."""

import gzip
import json
from pathlib import Path
import shutil
import sys

from rlottie_python import LottieAnimation

from build import ROOT, framing, slug

DIST = ROOT / "dist"
OUTPUT = DIST / "site"


def load_stickers():
    details = json.loads((ROOT / "stickers.json").read_text(encoding="utf-8"))
    sources = {slug(source): source for source in sorted((ROOT / "animations").glob("*.json"))}
    if missing := sources.keys() - details.keys():
        raise ValueError("Add these stickers to stickers.json: " + ", ".join(sorted(missing)))
    if unknown := details.keys() - sources.keys():
        raise ValueError("stickers.json lists stickers without an animation: " + ", ".join(sorted(unknown)))
    return [(name, source.stem, details[name]) for name, source in sources.items()]


def add_sticker(name, stem, details):
    data = gzip.decompress((DIST / "tgs" / f"{stem}.tgs").read_bytes()).decode("utf-8")
    doc = json.loads(data)
    count = doc["op"] - doc["ip"]
    with LottieAnimation.from_data(data=data) as animation:
        left, top, right, bottom = framing(animation, count)
    (OUTPUT / "vector" / f"{name}.json").write_text(data, encoding="utf-8")
    size = {}
    for extension in ("gif", "mp4"):
        file = shutil.copy(DIST / extension / f"nuka-{name}.{extension}", OUTPUT / extension)
        size[extension] = Path(file).stat().st_size
    return {
        "slug": name,
        "name": details["name"],
        "stillFrame": int(count * details.get("still", 0.5)),
        "viewBox": [left, top, right - left, bottom - top],
        "size": size,
    }


def main():
    try:
        sources = load_stickers()
    except ValueError as exc:
        sys.exit(str(exc))
    shutil.copytree(ROOT / "site", OUTPUT, dirs_exist_ok=True)
    for folder in ("vector", "gif", "mp4"):
        (OUTPUT / folder).mkdir(exist_ok=True)
    stickers = [add_sticker(*source) for source in sources]
    data = json.dumps(stickers, ensure_ascii=False, indent=2)
    (OUTPUT / "stickers.js").write_text(f"const STICKERS = {data};\n", encoding="utf-8")
    print(f"Wrote {len(stickers)} stickers to {OUTPUT}")


if __name__ == "__main__":
    main()
