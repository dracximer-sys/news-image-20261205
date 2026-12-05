[![make.fun · news-image-20261205](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/dracximer-sys/news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/dracximer-sys/news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)

# The World Today — 5 December 2026

Entry for the make.fun bounty **"Sum up 5 December's world news in one
image"** ([make.fun/bounty/news-image-20261205](https://make.fun/bounty/news-image-20261205),
$100, 50 places, closes 7 December 2026 07:00 WIB).

## What it is

A one-page newspaper front page, 1024×1024 PNG, summarising Saturday
5 December 2026:

- **Lead story — Bitcoin crashes below $42,000**, its lowest since
  February 2024: −16% in 24 hours, $3.7bn liquidated, ~500,000 traders
  wiped out, Fear & Greed at 9, after the NSA post-quantum advisory
  of 2 December. A small chart tracks BTC from $58,934 (3 Dec) to the
  $41,541 intraday low.
- **Market ticker**: Nasdaq −2.4%, S&P 500 −1.5%, Dow −0.8%,
  Nvidia −7.8%.
- **Five sections, 15 stories**: Kyiv embassy hit and the Sarov
  nuclear-centre blast; Ukraine talks stall in Abu Dhabi; Papua unrest
  kills 62; India hikes its rate to 6%; OpenAI revenue stalls; Bolton
  jailed for 6 months; US jobs fall 6,000; Gaza camps flooded; a
  migrant boat sinks off Tunisia; the UN seeks $2.8bn for the Horn
  of Africa — plus a 24h-liquidations bar chart.
- Research notes with sources for ~40 stories:
  [`research/berita-5des.md`](research/berita-5des.md).

## How it works

`main.py` (Python 3.13, **standard library only** — `binascii`,
`os`, `struct`, `sys`, `tempfile`, `zlib`; no Pillow, no
network, no third-party packages) writes `entry.png`. The picture is
drawn from scratch by the renderer in the same file — a hand-drawn 5×7
bitmap font, rectangles, lines and a sparkline — and it is rendered
from scratch on every run, so every run writes byte-identical
output. If the render ever fails it writes a minimal valid PNG. It
always exits 0 on success.

Output path: `$MAKEFUN_OUTPUT_DIR/entry.png` when set, else
`/output/entry.png` when `/output` exists and is writable, else
`entry.png` next to the script (with a final fallback to the current
directory, then the temp dir, so a read-only checkout still exits 0).

## Run it

```sh
python3 main.py
```

## Tests (all passed 5 December 2026)

- Ran `main.py` 3× — `entry.png` sha256 identical every time
  (`bb00a9d7741def16c889ac52f3832335438ecd8af9cec3cb25c85434501ac7be`).
- Sandbox simulation: read-only copy of the repo, run as user `nobody`
  from `/` with no `MAKEFUN_OUTPUT_DIR` — exit 0, `entry.png` written.
- Fallback test: `MAKEFUN_FORCE_FALLBACK=1` — still exit 0 with a
  valid 1024×1024 PNG.
- Image checks: 1024×1024, 28,366 bytes (≤ 1 MiB), valid PNG.
- Read the rendered image back and checked every story, number and
  chart label for legibility; no text touches a box border.

## License

MIT — see [LICENSE](LICENSE).
