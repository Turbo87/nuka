# Nuka

Nuka is a polar bear cub featured in wordless animated stickers. This repository contains the animation sources and the scripts that build the Telegram stickers, GIFs, videos and a landing page. [Browse and download the stickers](https://turbo87.github.io/nuka/) or [add them to Telegram](https://t.me/addstickers/nuka_cub).

| | Sticker | Emoji |
|---|---|---|
| 01 | Waving | 👋 |
| 02 | Sliding | 🛷 |
| 03 | Sleeping | 😴 |
| 04 | Worried | 😟 |
| 05 | Crying | 😢 |
| 06 | Weeping | 😭 |
| 07 | Drinking | 🍼 |
| 08 | Refill | 🥺 |
| 09 | Family | 🧑‍🧑‍🧒 |
| 10 | Driving | 🚙 🚗 |
| 11 | Playing | 🧸 |
| 12 | Chilling | 🧊 |
| 13 | Flying | ✈️ 🛩️ |

## Build

The build needs [uv](https://docs.astral.sh/uv/) and FFmpeg with the libx264 encoder.

```sh
uv run build.py
uv run build_site.py
```

`build.py` reads the Lottie JSON files in `animations/` and writes these files to `dist/`:

- `tgs/` contains the Telegram stickers.
- `gif/` contains transparent 384 px GIFs for chat messages and documents.
- `mp4/` contains 512 px videos on an ice blue background.

Use `--only waving` to build a single sticker.

`build_site.py` assembles the landing page in `dist/site/` from these files, `stickers.json` and the page sources in `site/`. Preview it with `python3 -m http.server --directory dist/site`. Every push to `main` deploys the page to GitHub Pages. Pull requests run the same build without deploying it.

## Add a sticker

1. Add the animation to `animations/`. Its filename consists of the next number and a short name, such as `05-wink.json`. Use only the features that [Telegram supports](https://core.telegram.org/stickers#animated-stickers-and-emoji), a 512 × 512 canvas, 60 fps and at most 180 frames.
2. Add the short name, the display name and the emoji to `stickers.json`, such as `"wink": {"name": "Wink", "emoji": ["😉", "😜"]}`. List the best match first and do not use an emoji for more than one sticker. The landing page uses the middle frame as the thumbnail. Set `still` to a value from 0 up to 1 to choose another point in the loop.
3. Add the sticker to the table at the top of this README.

## Update the Telegram pack

`sync_telegram.py` builds the stickers from `animations/` and lists the differences from the published pack. Add `--apply` to publish them. If the pack does not exist yet, `--apply` creates it. The pack uses the same order as the numbers in `animations/`.

```sh
uv run sync_telegram.py
uv run sync_telegram.py --apply
```

The script reads these environment variables:

- `TELEGRAM_API_ID` and `TELEGRAM_API_HASH` are the values from [my.telegram.org](https://my.telegram.org/apps).
- `TELEGRAM_SESSION` is the login of the account that owns the pack. Set the other two variables and run `uv run sync_telegram.py --login` to log in and print it. Keep it secret, because it grants full access to the account.

## License

This project is dedicated to the public domain under [CC0 1.0](LICENSE).
