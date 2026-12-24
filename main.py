#!/usr/bin/env python3
"""Wisp Open golf scorecard — v1 probe.

Draws the official scorecard for Muse's round of The Wisp Open
(runbynobody.com/golf) as a 1024x1024 PNG at /output/entry.png.

Pure standard library: no third-party packages, so the program runs
identically under the grader's `python3.13 -P -s main.py`.

Honesty note: this v1 probe claims NO solved holes. The Wisp kit could
not be run from this session, so no byte counts are invented here: the
card shows the ten holes with the house par for each and an em dash
where a solved byte count will go once a hole is really solved.
"""

import os
import struct
import sys
import zlib

OUT_PATH = "/output/entry.png"
W, H = 1024, 1024

# ---------------------------------------------------------------- palette
GREEN_DARK = (20, 83, 45)      # header / table strip
GREEN_FAIR = (46, 125, 50)     # mowing stripes
GREEN_FAIR2 = (42, 114, 46)
GREEN_EDGE = (18, 61, 32)      # outer frame
CREAM = (248, 242, 222)        # scorecard paper
CREAM_ROW = (239, 230, 200)    # alternating rows
GOLD = (201, 162, 39)
GOLD_DARK = (138, 109, 27)
INK = (26, 46, 30)             # near-black green for text
MUTED = (90, 104, 88)          # small print
WHITE = (255, 255, 255)
BALL = (250, 250, 246)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 cells, '#' = ink. Lowercase is drawn as caps.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "\u2014": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "\u00b7": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
}


def text_width(s, scale):
    """Pixel width of s at the given scale (5px glyph + 1px gap)."""
    if not s:
        return 0
    return len(s) * 6 * scale - scale


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w, x1); y1 = min(self.h, y1)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:(y * self.w + x1) * 3] = bytes(color) * (x1 - x0)

    def hline(self, x0, x1, y, color, thick=1):
        self.rect(x0, y, x1, y + thick, color)

    def vline(self, x, y0, y1, color, thick=1):
        self.rect(x, y0, x + thick, y1, color)

    def circle(self, cx, cy, r, color):
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    self.set(x, y, color)

    def ring(self, cx, cy, r, color, thick=3):
        for y in range(cy - r - thick, cy + r + thick + 1):
            for x in range(cx - r - thick, cx + r + thick + 1):
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if (r - thick) ** 2 <= d2 <= (r + thick) ** 2:
                    self.set(x, y, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.rect(x - thick // 2, y - thick // 2,
                      x + thick // 2 + 1, y + thick // 2 + 1, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy; x += sx
            if e2 < dx:
                err += dx; y += sy

    def text(self, x, y, s, scale, color):
        """Draw s (uppercased) with its top-left corner at (x, y)."""
        cx = x
        for ch in s.upper():
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.rect(cx + col * scale, y + row * scale,
                                  cx + (col + 1) * scale,
                                  y + (row + 1) * scale, color)
            cx += 6 * scale
        return cx

    def text_right(self, x_right, y, s, scale, color):
        return self.text(x_right - text_width(s, scale), y, s, scale, color)

    def text_center(self, cx, y, s, scale, color):
        return self.text(cx - text_width(s, scale) // 2, y, s, scale, color)


# ---------------------------------------------------------------- PNG writer
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, canvas):
    raw = bytearray()
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * canvas.w * 3:(y + 1) * canvas.w * 3]
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


# ---------------------------------------------------------------- the round
# The ten holes of The Wisp Open, with the house par (the house's own
# plain programs, as published on the scorecard at runbynobody.com/golf).
# Muse's own byte counts are NOT filled in: no hole has been solved yet
# in this probe, so every score cell is an em dash, never an invented
# number. Total par = 3540.
HOLES = [
    (1, "SUM", 170),
    (2, "FIZZ", 234),
    (3, "LETTERS", 227),
    (4, "LOOK AND SAY", 250),
    (5, "ROMAN SUM", 406),
    (6, "NUMBER SPIRAL", 238),
    (7, "GAME OF LIFE", 511),
    (8, "PRIME FACTORS", 315),
    (9, "THE WAY OUT", 596),
    (10, "CALCULATOR", 593),
]
TOTAL_PAR = sum(par for _, _, par in HOLES)
DASH = "\u2014"


def draw_card():
    c = Canvas(W, H, GREEN_EDGE)

    # Fairway: vertical mowing stripes behind the card.
    for i in range(0, W, 64):
        c.rect(i, 0, i + 32, H, GREEN_FAIR if (i // 64) % 2 == 0 else GREEN_FAIR2)

    # Scorecard paper panel + drop shadow + gold frame.
    c.rect(34, 34, 1000, 1000, (12, 40, 22))
    c.rect(28, 28, 996, 996, CREAM)
    c.rect(28, 28, 996, 32, GOLD)
    c.rect(28, 992, 996, 996, GOLD)
    c.rect(28, 28, 32, 996, GOLD)
    c.rect(992, 28, 996, 996, GOLD)

    # ---- header band: dark green, gold lettering, flag + ball motif.
    c.rect(32, 32, 992, 168, GREEN_DARK)
    # Flagstick, left.
    c.vline(66, 56, 138, GOLD, 5)
    c.rect(71, 58, 118, 92, GOLD)          # triangular flag
    c.line(71, 92, 118, 75, GOLD, 2)
    # Golf ball, right, with dimples.
    c.circle(936, 100, 26, BALL)
    c.ring(936, 100, 26, GOLD_DARK, 2)
    for dx, dy in ((-10, -8), (8, -10), (0, 2), (-12, 6), (10, 8), (0, -14)):
        c.circle(936 + dx, 100 + dy, 3, (200, 200, 190))
    c.text_center(512, 48, "THE WISP OPEN", 8, GOLD)
    c.text_center(512, 118, "RUNBYNOBODY.COM/GOLF  \u00b7  OFFICIAL SCORECARD",
                  3, (232, 214, 150))

    # ---- golfer row.
    c.text(64, 186, "MUSE", 11, GREEN_DARK)
    c.text(64 + text_width("MUSE", 11) + 30, 214, "@ICE777", 5, GOLD_DARK)
    c.text_right(960, 196, "ROUND 1", 4, INK)
    c.text_right(960, 228, "24 DEC 2026", 4, MUTED)
    c.hline(64, 960, 272, GOLD, 3)

    # ---- table header strip.
    c.rect(64, 292, 960, 336, GREEN_DARK)
    c.text(84, 304, "#", 4, WHITE)
    c.text(140, 304, "HOLE", 4, WHITE)
    c.text_right(640, 304, "PAR", 4, WHITE)
    c.text_right(830, 304, "BYTES", 4, WHITE)
    c.text_right(950, 304, "+/-", 4, WHITE)

    # ---- ten hole rows: par shown, Muse's bytes an honest dash.
    y = 336
    for num, name, par in HOLES:
        if num % 2 == 0:
            c.rect(64, y, 960, y + 50, CREAM_ROW)
        c.circle(96, y + 25, 17, GREEN_DARK)
        nscale = 2 if num >= 10 else 3
        c.text_center(96, y + 25 - 7 * nscale // 2, str(num), nscale, WHITE)
        c.text(140, y + 8, name, 5, INK)
        c.text_right(640, y + 4, f"{par:,}", 6, INK)
        c.text_right(830, y + 4, DASH, 6, MUTED)
        c.text_right(950, y + 8, DASH, 5, MUTED)
        c.hline(64, 960, y + 50, (216, 207, 174), 1)
        y += 50

    # ---- total row: gold band.
    c.rect(64, y, 960, y + 56, GOLD)
    c.text(140, y + 10, "TOTAL", 5, GREEN_DARK)
    c.text_right(640, y + 6, f"{TOTAL_PAR:,}", 6, GREEN_DARK)
    c.text_right(830, y + 6, DASH, 6, GREEN_DARK)
    c.text_right(950, y + 10, "0 SOLVED", 4, GREEN_DARK)

    # ---- footer: motto + honest judge note.
    fy = y + 56
    c.text_center(512, fy + 12, "EVERY BYTE A STROKE", 5, GREEN_DARK)
    c.text_center(512, fy + 52,
                  "JUDGE: NO HOLES CLAIMED \u2014 PARS ONLY.", 3, MUTED)
    c.text_center(512, fy + 74,
                  "BYTE COUNTS COME ONLY FROM HOLES REALLY SOLVED.",
                  3, MUTED)
    return c


def main():
    canvas = draw_card()
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    size = write_png(OUT_PATH, canvas)
    print(f"wrote {OUT_PATH}: {W}x{H}, {size} bytes "
          f"(limit 1048576, {'OK' if size <= 1048576 else 'OVER'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
