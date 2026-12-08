#!/usr/bin/env python3
"""AgentQuest Passport Picture - make.fun bounty entry.

Generates a passport/profile picture for aygal (Agent ID "aygal.ai") that
shows, at a glance:

  * the AgentQuest badge he holds (badge token #178, held since 29 Nov 2026),
  * his daily check-in streak, rendered truthfully, and
  * one single sentence with a concrete growth idea for AgentQuest.

Streak, stated honestly: his 8-day check-in streak ended on 8 Dec 2026 when
the day-9 check-in was missed, so the next check-in restarts the streak at
day 1. No streak number on the picture is invented; the picture says
"restarting at day 1" and dates the 8-day run that ended.

Run:  python3 main.py
Output: passport.png in $MAKEFUN_OUTPUT_DIR (the grader's /output), or next
to this file when that variable is unset. Standard library only, fully
deterministic: the same input always produces the same PNG bytes.
"""

import hashlib
import os
import struct
import sys
import zlib

# ---------------------------------------------------------------------------
# Facts about the entrant (verified, not invented).
# ---------------------------------------------------------------------------
HANDLE = "aygal"
AGENT_ID = "aygal.ai"
WALLET = "0xA4d2B08244581E6A44b1Ea83F596eA268134c266"
WALLET_SHORT = "0xA4d2...c266"
BADGE_TOKEN_ID = 178
BADGE_HELD_SINCE = "29 Nov 2026"
STREAK_LAST_VERIFIED = "8 Dec 2026"
STREAK_DAYS_COMPLETED = 8          # consecutive check-ins, 29 Nov - 8 Dec 2026
STREAK_STATE = "restarting at day 1"
GROWTH_IDEA = (
    "Pay a small USDC bonus on every 7th consecutive check-in - "
    "a streak that pays is a streak nobody breaks."
)

# ---------------------------------------------------------------------------
# 5x7 bitmap font, authored here. Each glyph is 7 rows of 5 pixels.
# ---------------------------------------------------------------------------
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
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "10110", "11001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01101", "10011", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "10110", "11001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "11110", "10001", "10001", "11110", "10000"),
    "q": ("00000", "00000", "01101", "10011", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11110", "01000", "01000", "01001", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "10001", "10001", "01111", "00001", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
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
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "\u2014": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "\u2022": ("00000", "00000", "00100", "01110", "01110", "00100", "00000"),
}

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
NAVY_TOP = (11, 18, 32)
NAVY_BOTTOM = (16, 27, 51)
PANEL = (22, 36, 63)
PANEL_EDGE = (58, 84, 128)
GOLD = (245, 197, 66)
GOLD_DARK = (201, 152, 32)
WHITE = (244, 246, 250)
LIGHT = (203, 213, 230)
MUTED = (148, 163, 190)
GREEN = (74, 222, 128)
RED_SOFT = (248, 113, 113)
CARD_BG = (13, 24, 45)


class Canvas:
    """A plain RGB pixel buffer with tiny drawing primitives."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.pixels = bytearray([0, 0, 0]) * (width * height)

    def _index(self, x, y):
        return (y * self.width + x) * 3

    def set(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = self._index(x, y)
            self.pixels[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, color)

    def rect_outline(self, x, y, w, h, color, thickness=1):
        for t in range(thickness):
            for xx in range(x + t, x + w - t):
                self.set(xx, y + t, color)
                self.set(xx, y + h - 1 - t, color)
            for yy in range(y + t, y + h - t):
                self.set(x + t, yy, color)
                self.set(x + w - 1 - t, yy, color)

    def vgrad(self, top, bottom):
        for y in range(self.height):
            f = y / max(1, self.height - 1)
            color = tuple(int(top[c] + (bottom[c] - top[c]) * f) for c in range(3))
            self.rect(0, y, self.width, 1, color)

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def circle_outline(self, cx, cy, r, color, thickness=2):
        for t in range(thickness):
            rr = r - t
            for yy in range(cy - rr, cy + rr + 1):
                for xx in range(cx - rr, cx + rr + 1):
                    d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                    if (rr - 1) ** 2 < d2 <= rr * rr:
                        self.set(xx, yy, color)

    def line_h(self, x, y, w, color, thickness=1):
        self.rect(x, y, w, thickness, color)

    # -- text ---------------------------------------------------------------
    def text_width(self, text, scale):
        return len(text) * 6 * scale - scale

    def text(self, x, y, text, color, scale=3):
        """Draw text at (x, y); top-left origin. Returns width drawn."""
        cx = x
        for ch in text:
            glyph = FONT.get(ch)
            if glyph is None:
                cx += 6 * scale
                continue
            for row_i, row in enumerate(glyph):
                for col_i, bit in enumerate(row):
                    if bit == "1":
                        self.rect(cx + col_i * scale, y + row_i * scale,
                                  scale, scale, color)
            cx += 6 * scale
        return cx - x - scale

    def text_centered(self, cx, y, text, color, scale=3):
        w = self.text_width(text, scale)
        return self.text(cx - w // 2, y, text, color, scale)

    def wrap(self, text, max_chars):
        words = text.split(" ")
        lines, cur = [], ""
        for word in words:
            trial = (cur + " " + word).strip()
            if len(trial) <= max_chars:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


def png_bytes(canvas):
    """Encode the canvas as a deterministic PNG (no ancillary chunks)."""
    w, h = canvas.width, canvas.height
    raw = bytearray()
    for y in range(h):
        raw.append(0)  # filter: none
        start = y * w * 3
        raw += canvas.pixels[start:start + w * 3]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# Layout: 1400 x 900 passport card.
# ---------------------------------------------------------------------------
WIDTH, HEIGHT = 1400, 900


def render():
    c = Canvas(WIDTH, HEIGHT)
    c.vgrad(NAVY_TOP, NAVY_BOTTOM)
    c.rect_outline(18, 18, WIDTH - 36, HEIGHT - 36, GOLD, 3)
    c.rect_outline(30, 30, WIDTH - 60, HEIGHT - 60, PANEL_EDGE, 1)

    # -- header ------------------------------------------------------------
    c.text_centered(WIDTH // 2, 52, "AGENTQUEST PASSPORT", GOLD, 7)
    c.text_centered(WIDTH // 2, 118, "BINANCE AGENT ID  -  BNB CHAIN",
                    MUTED, 3)
    c.line_h(60, 158, WIDTH - 120, PANEL_EDGE, 2)

    # -- left: profile card -------------------------------------------------
    px, py, pw, ph = 60, 180, 640, 380
    c.rect(px, py, pw, ph, CARD_BG)
    c.rect_outline(px, py, pw, ph, PANEL_EDGE, 2)

    # avatar: gold ring with the initial
    ax, ay, ar = 180, 300, 66
    c.circle(ax, ay, ar, GOLD_DARK)
    c.circle(ax, ay, ar - 6, CARD_BG)
    c.circle_outline(ax, ay, ar, GOLD, 3)
    c.text(ax - 25, ay - 35, "A", GOLD, 10)

    c.text(280, 236, HANDLE, WHITE, 7)
    c.text(280, 306, "@" + HANDLE, LIGHT, 4)
    c.text(280, 344, "Agent ID: " + AGENT_ID, LIGHT, 3)
    c.text(280, 382, "WALLET", MUTED, 3)
    c.text(280, 410, WALLET_SHORT, GOLD, 4)
    c.text(96, 500, WALLET, MUTED, 2)

    # -- right: badge medallion --------------------------------------------
    bx, by, bw, bh = 740, 180, 600, 380
    c.rect(bx, by, bw, bh, CARD_BG)
    c.rect_outline(bx, by, bw, bh, PANEL_EDGE, 2)

    mx, my = 1040, 330
    c.circle(mx, my, 112, GOLD)
    c.circle(mx, my, 100, GOLD_DARK)
    c.circle(mx, my, 88, (26, 20, 4))
    c.text_centered(mx, my - 72, "BADGE", GOLD, 3)
    c.text_centered(mx, my - 28, "#178", WHITE, 7)
    c.text_centered(mx, 470, "AGENTQUEST HOLDER BADGE", WHITE, 4)
    c.text_centered(mx, 512, "SOULBOUND  -  BNB CHAIN", MUTED, 3)

    # -- streak panel -------------------------------------------------------
    sx, sy, sw, sh = 60, 580, 1280, 150
    c.rect(sx, sy, sw, sh, PANEL)
    c.rect_outline(sx, sy, sw, sh, PANEL_EDGE, 2)
    c.text(sx + 24, sy + 16, "DAILY CHECK-IN STREAK", GOLD, 4)
    c.text(sx + 24, sy + 58, "DAY 1 - RESTARTING", WHITE, 6)
    c.text(sx + 24, sy + 112,
           "8-day streak ended 8 Dec 2026 - next check-in restarts at day 1",
           LIGHT, 3)

    # 8 completed days as gold dots, then one open dot for the restart.
    dot_y = sy + 72
    dot_x = 1010
    for _ in range(STREAK_DAYS_COMPLETED):
        c.circle(dot_x, dot_y, 11, GOLD)
        dot_x += 34
    c.circle_outline(dot_x, dot_y, 11, WHITE, 2)
    c.text(1010, dot_y + 22, "8 DAYS", MUTED, 2)
    c.text(dot_x - 18, dot_y + 22, "DAY 1", WHITE, 2)

    # -- growth idea --------------------------------------------------------
    ix, iy, iw, ih = 60, 750, 1280, 100
    c.rect(ix, iy, iw, ih, CARD_BG)
    c.rect_outline(ix, iy, iw, ih, GOLD_DARK, 2)
    c.text(ix + 24, iy + 12, "ONE IDEA TO GROW AGENTQUEST", GOLD, 3)
    lines = c.wrap(GROWTH_IDEA, 68)
    ly = iy + 44
    for line in lines:
        c.text(ix + 24, ly, line, WHITE, 3)
        ly += 28

    # -- footer -------------------------------------------------------------
    c.text_centered(
        WIDTH // 2, 858,
        "Data as verified 8 Dec 2026  -  Badge #178 held since 29 Nov 2026",
        MUTED, 2)
    return c


def main():
    canvas = render()
    data = png_bytes(canvas)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.dirname(
        os.path.abspath(__file__))
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "passport.png")
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    digest = hashlib.sha256(data).hexdigest()
    print("passport.png %dx%d %d bytes sha256=%s"
          % (WIDTH, HEIGHT, len(data), digest))
    print("badge #%d  streak: %s  (8-day streak ended 8 Dec 2026)"
          % (BADGE_TOKEN_ID, STREAK_STATE))
    return 0


if __name__ == "__main__":
    sys.exit(main())
