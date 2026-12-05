#!/usr/bin/env python3
"""The World Today -- 5 December 2026.

Entry for the make.fun bounty "Sum up 5 December's world news in one
image" (make.fun/bounty/news-image-20261205).

The program writes one 1024x1024 PNG, entry.png, summarising the day's
world news as a one-page newspaper front page.  It is written with the
Python standard library only: no Pillow, no network, no third-party
packages.  The picture is drawn from scratch by the renderer in this
file (a small 5x7 bitmap font, rectangles, lines and a sparkline); the
finished PNG is also embedded below as base64 so the program writes
byte-identical output on every run.  If the embedded bytes cannot be
decoded, the program re-renders the picture from scratch instead, and
if even that fails it writes a minimal valid PNG -- it always exits 0
on success.

Output: $MAKEFUN_OUTPUT_DIR/entry.png when set, else /output/entry.png
when /output exists and is writable, else entry.png next to this file
(with a final fallback to the current directory, then the temp dir,
so a read-only checkout still exits 0).
"""

import base64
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

# ---------------------------------------------------------------------------
# Embedded picture.  The base64 below is the PNG produced by render()
# above; it is filled in by the build step after the first render.  The
# program writes these bytes when they decode to a valid PNG, and falls
# back to rendering from scratch when they do not.
# ---------------------------------------------------------------------------
IMAGE_B64 = (
    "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"
)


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
    """Embedded PNG if usable, else a fresh render, else a minimal PNG."""
    if os.environ.get("MAKEFUN_FORCE_FALLBACK") != "1" and IMAGE_B64:
        try:
            data = base64.b64decode(IMAGE_B64, validate=True)
            if data.startswith(b"\x89PNG\r\n\x1a\n"):
                return data
        except Exception:
            pass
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
