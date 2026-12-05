#!/usr/bin/env python3
"""The World Today -- 5 December 2026.

Entry for the make.fun bounty "Sum up 5 December's world news in one
image" (make.fun/bounty/news-image-20261205).

The program writes one 1024x1024 PNG, entry.png, summarising the day's
world news as a one-page newspaper front page.  It is written with the
Python standard library only: no Pillow, no network, no third-party
packages.  The picture is drawn from scratch by the renderer in this
file (a small 5x7 bitmap font, rectangles, lines and a sparkline); the
program renders the picture from scratch on every run, so it writes
byte-identical output each time.  If the render ever fails, it writes
a minimal valid PNG instead -- it always exits 0 on success.

Output: $MAKEFUN_OUTPUT_DIR/entry.png when set, else /output/entry.png
when /output exists and is writable, else entry.png next to this file
(with a final fallback to the current directory, then the temp dir,
so a read-only checkout still exits 0).
"""

import binascii
import os
import struct
import sys
import tempfile
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------------------
# Colours
# ---------------------------------------------------------------------------
PAPER = (247, 243, 232)   # warm newsprint
INK = (20, 20, 20)       # near-black text
GRAY = (107, 107, 107)   # secondary text
RED = (179, 32, 44)      # lead-story accent
BLUE = (31, 58, 95)      # war & diplomacy
TEAL = (14, 107, 79)     # asia
PURPLE = (91, 45, 142)   # tech & ai
DARKBLUE = (39, 68, 114)  # world
DARK = (34, 34, 34)      # in-numbers box
WHITE = (255, 255, 255)
RULE = (200, 192, 175)   # light hairline

# ---------------------------------------------------------------------------
# 5x7 bitmap font.  Each glyph is 7 rows of 5 cells; '#' is ink, '.' is
# blank.  Hand-drawn for this entry.
# ---------------------------------------------------------------------------
FONT = {
    'A': ("..#..",
          ".#.#.",
          "#...#",
          "#####",
          "#...#",
          "#...#",
          "#...#"),
    'B': ("####.",
          "#...#",
          "#...#",
          "####.",
          "#...#",
          "#...#",
          "####."),
    'C': (".####",
          "#....",
          "#....",
          "#....",
          "#....",
          "#....",
          ".####"),
    'D': ("####.",
          "#...#",
          "#...#",
          "#...#",
          "#...#",
          "#...#",
          "####."),
    'E': ("#####",
          "#....",
          "#....",
          "####.",
          "#....",
          "#....",
          "#####"),
    'F': ("#####",
          "#....",
          "#....",
          "####.",
          "#....",
          "#....",
          "#...."),
    'G': (".####",
          "#....",
          "#....",
          "#.###",
          "#...#",
          "#...#",
          ".###."),
    'H': ("#...#",
          "#...#",
          "#...#",
          "#####",
          "#...#",
          "#...#",
          "#...#"),
    'I': ("#####",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          "#####"),
    'J': ("..###",
          "...#.",
          "...#.",
          "...#.",
          "...#.",
          "#..#.",
          ".##.."),
    'K': ("#...#",
          "#..#.",
          "#.#..",
          "##...",
          "#.#..",
          "#..#.",
          "#...#"),
    'L': ("#....",
          "#....",
          "#....",
          "#....",
          "#....",
          "#....",
          "#####"),
    'M': ("#...#",
          "##.##",
          "#.#.#",
          "#.#.#",
          "#...#",
          "#...#",
          "#...#"),
    'N': ("#...#",
          "##..#",
          "##..#",
          "#.#.#",
          "#..##",
          "#..##",
          "#...#"),
    'O': (".###.",
          "#...#",
          "#...#",
          "#...#",
          "#...#",
          "#...#",
          ".###."),
    'P': ("####.",
          "#...#",
          "#...#",
          "####.",
          "#....",
          "#....",
          "#...."),
    'Q': (".###.",
          "#...#",
          "#...#",
          "#...#",
          "#.#.#",
          "#..#.",
          ".##.#"),
    'R': ("####.",
          "#...#",
          "#...#",
          "####.",
          "#.#..",
          "#..#.",
          "#...#"),
    'S': (".####",
          "#....",
          "#....",
          ".###.",
          "....#",
          "....#",
          "####."),
    'T': ("#####",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#.."),
    'U': ("#...#",
          "#...#",
          "#...#",
          "#...#",
          "#...#",
          "#...#",
          ".###."),
    'V': ("#...#",
          "#...#",
          "#...#",
          "#...#",
          "#...#",
          ".#.#.",
          "..#.."),
    'W': ("#...#",
          "#...#",
          "#...#",
          "#.#.#",
          "#.#.#",
          "##.##",
          "#...#"),
    'X': ("#...#",
          "#...#",
          ".#.#.",
          "..#..",
          ".#.#.",
          "#...#",
          "#...#"),
    'Y': ("#...#",
          "#...#",
          ".#.#.",
          "..#..",
          "..#..",
          "..#..",
          "..#.."),
    'Z': ("#####",
          "....#",
          "...#.",
          "..#..",
          ".#...",
          "#....",
          "#####"),
    'a': (".....",
          ".....",
          ".###.",
          "....#",
          ".####",
          "#...#",
          ".####"),
    'b': ("#....",
          "#....",
          "####.",
          "#...#",
          "#...#",
          "#...#",
          "####."),
    'c': (".....",
          ".....",
          ".####",
          "#....",
          "#....",
          "#....",
          ".####"),
    'd': ("....#",
          "....#",
          ".####",
          "#...#",
          "#...#",
          "#...#",
          ".####"),
    'e': (".....",
          ".....",
          ".###.",
          "#...#",
          "#####",
          "#....",
          ".###."),
    'f': ("..##.",
          ".#..#",
          ".#...",
          "###..",
          ".#...",
          ".#...",
          ".#..."),
    'g': (".....",
          ".....",
          ".####",
          "#...#",
          "#...#",
          ".####",
          "....#",
          ".###."),
    'h': ("#....",
          "#....",
          "####.",
          "#...#",
          "#...#",
          "#...#",
          "#...#"),
    'i': ("..#..",
          ".....",
          ".##..",
          "..#..",
          "..#..",
          "..#..",
          ".###."),
    'j': ("...#.",
          ".....",
          "..##.",
          "...#.",
          "...#.",
          "...#.",
          "...#.",
          ".##.."),
    'k': ("#....",
          "#....",
          "#..#.",
          "#.#..",
          "##...",
          "#.#..",
          "#..#."),
    'l': (".##..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          ".###."),
    'm': (".....",
          ".....",
          "##.#.",
          "#.#.#",
          "#.#.#",
          "#.#.#",
          "#.#.#"),
    'n': (".....",
          ".....",
          "####.",
          "#...#",
          "#...#",
          "#...#",
          "#...#"),
    'o': (".....",
          ".....",
          ".###.",
          "#...#",
          "#...#",
          "#...#",
          ".###."),
    'p': (".....",
          ".....",
          "####.",
          "#...#",
          "#...#",
          "####.",
          "#....",
          "#...."),
    'q': (".....",
          ".....",
          ".####",
          "#...#",
          "#...#",
          ".####",
          "....#",
          "....#"),
    'r': (".....",
          ".....",
          "#.##.",
          "##..#",
          "#....",
          "#....",
          "#...."),
    's': (".....",
          ".....",
          ".####",
          "#....",
          ".###.",
          "....#",
          "####."),
    't': (".#...",
          ".#...",
          "###..",
          ".#...",
          ".#...",
          ".#..#",
          "..##."),
    'u': (".....",
          ".....",
          "#...#",
          "#...#",
          "#...#",
          "#..##",
          ".##.#"),
    'v': (".....",
          ".....",
          "#...#",
          "#...#",
          "#...#",
          ".#.#.",
          "..#.."),
    'w': (".....",
          ".....",
          "#...#",
          "#.#.#",
          "#.#.#",
          "#.#.#",
          ".#.#."),
    'x': (".....",
          ".....",
          "#...#",
          ".#.#.",
          "..#..",
          ".#.#.",
          "#...#"),
    'y': (".....",
          ".....",
          "#...#",
          "#...#",
          ".####",
          "....#",
          ".###."),
    'z': (".....",
          ".....",
          "#####",
          "...#.",
          "..#..",
          ".#...",
          "#####"),
    '0': (".###.",
          "#..##",
          "#.#.#",
          "##..#",
          "#...#",
          "#...#",
          ".###."),
    '1': ("..#..",
          ".##..",
          "#.#..",
          "..#..",
          "..#..",
          "..#..",
          ".###."),
    '2': (".###.",
          "#...#",
          "....#",
          "...#.",
          "..#..",
          ".#...",
          "#####"),
    '3': ("####.",
          "....#",
          "....#",
          ".###.",
          "....#",
          "....#",
          "####."),
    '4': ("...#.",
          "..##.",
          ".#.#.",
          "#..#.",
          "#####",
          "...#.",
          "...#."),
    '5': ("#####",
          "#....",
          "####.",
          "....#",
          "....#",
          "#...#",
          ".###."),
    '6': (".###.",
          "#....",
          "#....",
          "####.",
          "#...#",
          "#...#",
          ".###."),
    '7': ("#####",
          "....#",
          "...#.",
          "..#..",
          "..#..",
          "..#..",
          "..#.."),
    '8': (".###.",
          "#...#",
          "#...#",
          ".###.",
          "#...#",
          "#...#",
          ".###."),
    '9': (".###.",
          "#...#",
          "#...#",
          ".####",
          "....#",
          "....#",
          ".###."),
    ' ': (".....",
          ".....",
          ".....",
          ".....",
          ".....",
          ".....",
          "....."),
    '.': (".....",
          ".....",
          ".....",
          ".....",
          ".....",
          ".##..",
          ".##.."),
    ',': (".....",
          ".....",
          ".....",
          ".....",
          ".##..",
          ".##..",
          ".#..."),
    ':': (".....",
          ".##..",
          ".##..",
          ".....",
          ".##..",
          ".##..",
          "....."),
    ';': (".....",
          ".##..",
          ".##..",
          ".....",
          ".##..",
          ".##..",
          ".#..."),
    '!': ("..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          ".....",
          "..#.."),
    '?': (".###.",
          "#...#",
          "....#",
          "...#.",
          "..#..",
          ".....",
          "..#.."),
    "'": ("..#..",
          "..#..",
          ".#...",
          ".....",
          ".....",
          ".....",
          "....."),
    '"': (".#.#.",
          ".#.#.",
          ".#.#.",
          ".....",
          ".....",
          ".....",
          "....."),
    '(': ("...#.",
          "..#..",
          ".#...",
          ".#...",
          ".#...",
          "..#..",
          "...#."),
    ')': (".#...",
          "..#..",
          "...#.",
          "...#.",
          "...#.",
          "..#..",
          ".#..."),
    '-': (".....",
          ".....",
          ".....",
          ".###.",
          ".....",
          ".....",
          "....."),
    '\u2013': (".....",
          ".....",
          ".....",
          "####.",
          ".....",
          ".....",
          "....."),
    '\u2014': (".....",
          ".....",
          ".....",
          "#####",
          ".....",
          ".....",
          "....."),
    '%': ("##..#",
          "##.#.",
          "...#.",
          "..#..",
          ".#...",
          "#.##.",
          "#..##"),
    '$': ("..#..",
          ".####",
          "#.#..",
          ".###.",
          "..#.#",
          "####.",
          "..#.."),
    '&': (".##..",
          "#..#.",
          "#.#..",
          ".#...",
          "#.#.#",
          "#..#.",
          ".##.#"),
    '/': ("....#",
          "....#",
          "...#.",
          "..#..",
          ".#...",
          "#....",
          "#...."),
    '+': (".....",
          "..#..",
          "..#..",
          ".###.",
          "..#..",
          "..#..",
          "....."),
    '=': (".....",
          ".....",
          ".###.",
          ".....",
          ".###.",
          ".....",
          "....."),
    '\u2022': (".....",
          ".....",
          ".###.",
          ".###.",
          ".###.",
          ".....",
          "....."),
    '\u00b7': (".....",
          ".....",
          ".....",
          ".##..",
          ".##..",
          ".....",
          "....."),
    '_': (".....",
          ".....",
          ".....",
          ".....",
          ".....",
          ".....",
          "#####"),
    '#': (".#.#.",
          ".#.#.",
          "#####",
          ".#.#.",
          "#####",
          ".#.#.",
          ".#.#."),
    '*': (".....",
          ".#.#.",
          ".###.",
          "#####",
          ".###.",
          ".#.#.",
          "....."),
    '@': (".###.",
          "#...#",
          "#.###",
          "#.#.#",
          "#.###",
          "#....",
          ".###."),
    '<': ("...#.",
          "..#..",
          ".#...",
          "#....",
          ".#...",
          "..#..",
          "...#."),
    '>': (".#...",
          "..#..",
          "...#.",
          "....#",
          "...#.",
          "..#..",
          ".#..."),
    '[': (".###.",
          ".#...",
          ".#...",
          ".#...",
          ".#...",
          ".#...",
          ".###."),
    ']': (".###.",
          "...#.",
          "...#.",
          "...#.",
          "...#.",
          "...#.",
          ".###."),
    '|': ("..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#.."),
}

_UNKNOWN = ("#####",
            "#...#",
            "#...#",
            "#...#",
            "#...#",
            "#...#",
            "#####")


def text_width(text, scale):
    """Pixel width of text at the given scale (no trailing space)."""
    if not text:
        return 0
    return len(text) * 6 * scale - scale


# ---------------------------------------------------------------------------
# Canvas: an RGB pixel buffer with tiny drawing primitives.
# ---------------------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)
        self.fill(0, 0, w, h, bg)

    def px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def fill(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i] = color[0]
                self.buf[i + 1] = color[1]
                self.buf[i + 2] = color[2]

    def border(self, x, y, w, h, color, t=1):
        self.fill(x, y, w, t, color)
        self.fill(x, y + h - t, w, t, color)
        self.fill(x, y, t, h, color)
        self.fill(x + w - t, y, t, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.px(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def polyline(self, points, color):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            self.line(x0, y0, x1, y1, color)

    def glyph(self, ch, x, y, scale, color):
        rows = FONT.get(ch, _UNKNOWN)
        for ry, row in enumerate(rows):
            for rx, cell in enumerate(row):
                if cell == '#':
                    self.fill(x + rx * scale, y + ry * scale,
                              scale, scale, color)

    def text(self, s, x, y, scale, color, max_x=None):
        cx = x
        for ch in s:
            if max_x is not None and cx + 5 * scale > max_x:
                break
            self.glyph(ch, cx, y, scale, color)
            cx += 6 * scale
        return cx

    def text_centred(self, s, cx, y, scale, color):
        self.text(s, cx - text_width(s, scale) // 2, y, scale, color)


def png_bytes(canvas):
    """Encode the canvas as PNG bytes (stdlib zlib only). Deterministic."""
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", binascii.crc32(kind + data) & 0xffffffff)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp)
            + chunk(b"IEND", b""))

# ---------------------------------------------------------------------------
# The day's news.  Each story is (headline, [body line 1, body line 2]).
# Body lines are kept to 37 characters so they fit a 448 px column at
# scale 2.  Figures as reported 4-5 December 2026; full research notes
# with sources live in research/berita-5des.md.
# ---------------------------------------------------------------------------
SECTIONS = [
    ("WAR & DIPLOMACY", BLUE, [
        ("KYIV EMBASSY HIT IN DRONE RAID",
         ["Russian drones damage the German",
          "embassy and National Opera; 8+ killed."]),
        ("BLAST AT SAROV NUCLEAR CENTRE",
         ["Gunpowder blast kills 5 at Russia's",
          "top nuclear-weapons lab; no radiation."]),
        ("UKRAINE TALKS END IN STALEMATE",
         ["Abu Dhabi talks close with no deal;",
          "US envoys head to Moscow and Dublin."]),
    ]),
    ("ASIA", TEAL, [
        ("PAPUA UNREST KILLS 62",
         ["Police: 69 injured, 11,111 displaced",
          "after Dec 1 rallies; Wamena worst hit."]),
        ("INDIA HIKES RATE TO 6%",
         ["RBI lifts repo rate 50 bps, its",
          "second hike in a row, as prices surge."]),
        ("CHEETAH CUBS LIFT INDIA'S COUNT",
         ["Four cubs born at Kuno; total now 66.",
          "Gukesh draws Game 9 in chess final."]),
    ]),
    ("TECH & AI", PURPLE, [
        ("OPENAI REVENUE STALLS",
         ["WSJ: annual revenue stuck at $50bn,",
          "~20% below target; AI stocks plunge."]),
        ("NVIDIA SINKS 7.8% ON FILING FEARS",
         ["Chip giant delays 10-Q, cites weak",
          "controls; shares close at $138.81."]),
        ("KING CHARLES WARNS ON AI RISK",
         ["King and tech leaders set out AI",
          "safety principles; Tesla FSD in China."]),
    ]),
    ("AMERICA", RED, [
        ("BOLTON JAILED FOR 6 MONTHS",
         ["Ex-Trump adviser sentenced over",
          "mishandled classified information."]),
        ("US JOBS FALL BY 6,000",
         ["November payrolls shrink, missing",
          "+90,000 forecast; jobless rate 4%."]),
        ("TRUMP REJECTS IRAN DEAL",
         ["'US needs no deal,' he says; Vance",
          "sent to probe Democratic-led cities."]),
    ]),
    ("WORLD", DARKBLUE, [
        ("GAZA CAMPS FLOODED BY RAINS",
         ["Winter storms swamp displacement",
          "camps; aid agencies warn of crisis."]),
        ("BOAT SINKS OFF TUNISIA: 23 DEAD",
         ["At least 23 African migrants drown",
          "in the latest Mediterranean tragedy."]),
        ("UN SEEKS $2.8BN FOR HORN OF AFRICA",
         ["Appeal to fight hunger and famine",
          "risk; Syria refuses Assad-era debts."]),
    ]),
]

# 24h liquidations by asset, CoinGlass, 5 Dec 09:00 Beijing time.
LIQUIDATIONS = [
    ("BTC", 2.14, "$2.14bn"),
    ("ETH", 0.59, "$0.59bn"),
    ("SOL", 0.15, "$0.15bn"),
    ("XRP", 0.08, "$0.08bn"),
]

TICKER = ("BTC -16% | NASDAQ -2.4% | S&P 500 -1.5% | DOW -0.8% | "
          "NVIDIA -7.8% | F&G 9")


def draw_story_box(cv, x, y, w, h, title, color, stories):
    cv.border(x, y, w, h, INK, 1)
    cv.fill(x, y, w, 26, color)
    cv.text(title, x + 12, y + 6, 2, WHITE)
    sy = y + 32
    for headline, body in stories:
        cv.text(headline, x + 12, sy, 2, INK, max_x=x + w - 12)
        cv.text(body[0], x + 12, sy + 16, 2, GRAY, max_x=x + w - 12)
        cv.text(body[1], x + 12, sy + 31, 2, GRAY, max_x=x + w - 12)
        sy += 55


def draw_numbers_box(cv, x, y, w, h):
    cv.border(x, y, w, h, INK, 1)
    cv.fill(x, y, w, 26, DARK)
    cv.text("IN NUMBERS \u2014 24H LIQUIDATIONS", x + 12, y + 6, 2, WHITE)
    by = y + 40
    for label, value, shown in LIQUIDATIONS:
        cv.text(label, x + 12, by, 2, INK)
        bar_w = max(8, int(value * 130))
        cv.fill(x + 64, by + 1, bar_w, 12, RED)
        cv.text(shown, x + 64 + bar_w + 8, by, 2, INK)
        by += 24
    cv.text("500,000 traders liquidated in 24h;",
            x + 12, y + 140, 2, GRAY)
    cv.text("$200m margin call hits Trump Media.",
            x + 12, y + 156, 2, GRAY)
    cv.text("Source: CoinGlass, 5 Dec 09:00 Beijing",
            x + 12, y + 174, 2, GRAY)


def draw_lead_chart(cv, x, y, w, h):
    """Bitcoin price, 3-5 December: 58,934 -> 50,855 -> 47,500 ->
    41,541 -> 44,000.  Chart area with $60k/$50k/$40k gridlines."""
    cv.border(x, y, w, h, INK, 1)
    cv.text("BITCOIN, 3\u20135 DECEMBER", x + 16, y + 10, 2, INK)
    cv.text("$41,541", x + 16, y + 34, 3, RED)
    cv.text("INTRADAY LOW \u2014 5 DECEMBER", x + 16, y + 58, 2, GRAY)
    top = y + 84
    bottom = y + h - 8
    lo, hi = 40000.0, 60000.0

    def py(price):
        return bottom - int((price - lo) / (hi - lo) * (bottom - top))

    for price, tag, ly in ((60000, "$60k", py(60000) - 7),
                           (50000, "$50k", py(50000) - 7),
                           (40000, "$40k", py(40000) - 7)):
        gy = py(price)
        cv.line(x + 70, gy, x + w - 16, gy, RULE)
        bh = min(18, (y + h - 1) - (ly - 2))
        cv.fill(x + 14, ly - 2, 50, bh, PAPER)
        cv.text(tag, x + 16, ly, 2, GRAY)
    prices = [58934, 50855, 47500, 41541, 44000]
    xs = [x + 70 + i * (w - 90) // 4 for i in range(5)]
    pts = [(xs[i], py(p)) for i, p in enumerate(prices)]
    cv.polyline(pts, RED)
    for px, py_ in pts:
        cv.fill(px - 2, py_ - 2, 5, 5, RED)


def render():
    cv = Canvas(W, H, PAPER)

    # Masthead.
    cv.text_centred("THE WORLD TODAY", W // 2, 28, 5, INK)
    cv.text_centred(
        "SATURDAY, 5 DECEMBER 2026 \u2022 WORLD SOIL DAY "
        "\u2022 INTERNATIONAL VOLUNTEER DAY",
        W // 2, 72, 2, GRAY)
    cv.fill(26, 96, W - 52, 4, INK)
    cv.fill(26, 104, W - 52, 1, INK)

    # Lead story.
    cv.text("LEAD STORY \u2014 MARKETS", 28, 116, 2, RED)
    cv.text("BITCOIN CRASHES", 28, 140, 4, INK)
    cv.text("BELOW $42,000", 28, 172, 4, INK)
    cv.text("Lowest since February 2024 \u2014 quantum fears,",
            28, 210, 2, INK)
    cv.text("a tech rout and forced selling collide.",
            28, 228, 2, INK)
    cv.text("-16% in 24h \u2022 $3.7bn liquidated \u2022 500k traders",
            28, 252, 2, INK)
    cv.text("NSA quantum warning sparked the slide.",
            28, 270, 2, INK)

    draw_lead_chart(cv, 640, 116, 356, 184)

    # Market ticker.
    cv.fill(26, 312, W - 52, 28, INK)
    cv.text_centred(TICKER, W // 2, 320, 2, WHITE)

    # Story grid: 2 columns x 3 rows.
    box_w, box_h = 472, 190
    xs = (28, 524)
    ys = (350, 548, 746)
    for row, (title, color, stories) in enumerate(SECTIONS):
        x = xs[row % 2]
        y = ys[row // 2]
        draw_story_box(cv, x, y, box_w, box_h, title, color, stories)
    draw_numbers_box(cv, 524, 746, box_w, box_h)

    # Footer.
    cv.fill(26, 946, W - 52, 1, INK)
    cv.text_centred(
        "Sources: Bloomberg, CoinDesk, CoinGlass, AP, Reuters, WSJ, "
        "PTI, ISW.",
        W // 2, 954, 2, GRAY)
    cv.text_centred("All figures as reported 4\u20135 December 2026.",
                    W // 2, 972, 2, GRAY)

    return png_bytes(cv)


def fallback_png():
    """Minimal valid PNG: newsprint background, masthead and date only."""
    cv = Canvas(W, H, PAPER)
    cv.text_centred("THE WORLD TODAY", W // 2, 28, 5, INK)
    cv.text_centred("SATURDAY, 5 DECEMBER 2026", W // 2, 72, 2, GRAY)
    cv.fill(26, 96, W - 52, 4, INK)
    cv.text_centred("IMAGE UNAVAILABLE", W // 2, 480, 3, RED)
    return png_bytes(cv)


def output_path():
    """Pick where entry.png goes, in the order the bounty expects."""
    env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env:
        return os.path.join(env, "entry.png")
    if os.path.isdir("/output") and os.access("/output", os.W_OK):
        return os.path.join("/output", "entry.png")
    here = os.path.dirname(os.path.abspath(__file__))
    if os.access(here, os.W_OK):
        return os.path.join(here, "entry.png")
    cwd = os.getcwd()
    if os.access(cwd, os.W_OK):
        return os.path.join(cwd, "entry.png")
    return os.path.join(tempfile.gettempdir(), "entry.png")


def load_image_bytes():
    """Render the picture from scratch, else a minimal PNG.

    With MAKEFUN_FORCE_FALLBACK=1 the render is skipped and the
    minimal PNG is returned directly.
    """
    if os.environ.get("MAKEFUN_FORCE_FALLBACK") == "1":
        return fallback_png()
    try:
        return render()
    except Exception:
        return fallback_png()


def main():
    path = output_path()
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    except Exception:
        pass
    try:
        with open(path, "wb") as f:
            f.write(load_image_bytes())
    except OSError:
        alt = os.path.join(tempfile.gettempdir(), "entry.png")
        with open(alt, "wb") as f:
            f.write(load_image_bytes())
    return 0


if __name__ == "__main__":
    sys.exit(main())
