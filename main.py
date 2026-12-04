#!/usr/bin/env python3
"""THE DAILY GLOBE - Friday 4 December 2026, in one image.

A pure-stdlib Python program that draws a 1024x1024 newspaper front page
summing up the world news of Friday 4 December 2026 and writes it to
/output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).

No network, no files read, no randomness, no clock: every run writes the
same bytes. The page is drawn with a hand-made 5x7 bitmap font and simple
vector pictograms on a warm cream broadsheet.
"""

import binascii
import hashlib
import os
import struct
import sys
import zlib

# --------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is 7 rows of 5 cells; '#' is ink, '.' is blank.
# Written fresh for this entry: capitals, lowercase, digits and punctuation.
# --------------------------------------------------------------------------

FONT = {
    "A": ("..#..", ".#.#.", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "a": (".....", ".....", ".###.", "....#", ".####", "#...#", ".####"),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".###.", "#....", "#....", "#....", ".###."),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "f": ("..##.", ".#..#", ".#...", "###..", ".#...", ".#...", ".#..."),
    "g": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": (".....", "..#..", ".....", ".##..", "..#..", "..#..", ".###."),
    "j": ("...#.", ".....", "..##.", "...#.", "...#.", "...#.", ".##.."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    "q": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".#...", ".#...", "###..", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", ".....", "#...#", "#...#", "#...#", ".####", "....#"),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".....", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "=": (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    "*": (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    "\u2014": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "\u2022": (".....", ".....", ".##..", ".##..", ".....", ".....", "....."),
}

FALLBACK = FONT["?"]


def glyph_for(ch):
    return FONT.get(ch, FALLBACK)


def text_width(text, scale):
    """Pixel width of text drawn at the given scale."""
    if not text:
        return 0
    return len(text) * 6 * scale - scale


# --------------------------------------------------------------------------
# Canvas: an RGB pixel buffer with tiny vector helpers.
# --------------------------------------------------------------------------

class Canvas:
    def __init__(self, width, height, bg):
        self.w = width
        self.h = height
        self.chars = 0  # characters drawn, for the run report
        self.px = bytearray(width * height * 3)
        self.fill_rect(0, 0, width, height, bg)

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def set_px(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._idx(x, y)
            self.px[i], self.px[i + 1], self.px[i + 2] = colour

    def fill_rect(self, x, y, w, h, colour):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        r, g, b = colour
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def hline(self, x, y, w, colour, thick=1):
        self.fill_rect(x, y, w, thick, colour)

    def vline(self, x, y, h, colour, thick=1):
        self.fill_rect(x, y, thick, h, colour)

    def line(self, x0, y0, x1, y1, colour, thick=1):
        """Bresenham line, with a square brush of `thick` pixels."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        half = thick // 2
        while True:
            self.fill_rect(x0 - half, y0 - half, thick, thick, colour)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, rad, colour):
        for yy in range(cy - rad, cy + rad + 1):
            for xx in range(cx - rad, cx + rad + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= rad * rad:
                    self.set_px(xx, yy, colour)

    def ring(self, cx, cy, rad, colour, thick=2):
        for yy in range(cy - rad - 1, cy + rad + 2):
            for xx in range(cx - rad - 1, cx + rad + 2):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if (rad - thick) ** 2 <= d2 <= rad * rad:
                    self.set_px(xx, yy, colour)

    def triangle(self, x0, y0, x1, y1, x2, y2, colour):
        """Filled triangle via scanline fill."""
        pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return
        for y in range(ay, cy + 1):
            if y < by:
                t1 = (y - ay) / (by - ay) if by != ay else 0.0
                xa = ax + (bx - ax) * t1
            else:
                t1 = (y - by) / (cy - by) if cy != by else 0.0
                xa = bx + (cx - bx) * t1
            t2 = (y - ay) / (cy - ay) if cy != ay else 0.0
            xb = ax + (cx - ax) * t2
            lo, hi = sorted([int(round(xa)), int(round(xb))])
            self.hline(lo, y, hi - lo + 1, colour)

    # -- text ---------------------------------------------------------------

    def draw_char(self, ch, x, y, scale, colour):
        glyph = glyph_for(ch)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "#":
                    self.fill_rect(
                        x + col * scale, y + row * scale, scale, scale, colour
                    )

    def draw_text(self, text, x, y, scale, colour):
        self.chars += len(text)
        cx = x
        for ch in text:
            self.draw_char(ch, cx, y, scale, colour)
            cx += 6 * scale
        return cx

    def draw_text_centred(self, text, cx, y, scale, colour):
        w = text_width(text, scale)
        return self.draw_text(text, cx - w // 2, y, scale, colour)

    def wrap_lines(self, text, max_width, scale):
        """Greedy word wrap; returns a list of lines that fit max_width."""
        lines = []
        for paragraph in text.split("\n"):
            words = paragraph.split(" ")
            cur = ""
            for word in words:
                trial = word if not cur else cur + " " + word
                if text_width(trial, scale) <= max_width or not cur:
                    cur = trial
                else:
                    lines.append(cur)
                    cur = word
            if cur:
                lines.append(cur)
        return lines

    def draw_para(self, text, x, y, max_width, scale, colour, leading=None):
        lh = leading if leading is not None else 7 * scale + 3
        cy = y
        for line in self.wrap_lines(text, max_width, scale):
            self.draw_text(line, x, cy, scale, colour)
            cy += lh
        return cy


# --------------------------------------------------------------------------
# Minimal PNG writer (filter 0 on every scanline, zlib level 9).
# --------------------------------------------------------------------------

def _png_chunk(tag, data):
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)
    )


def encode_png(canvas):
    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.px[y * stride:(y + 1) * stride]
    idat = zlib.compress(bytes(raw), 9)
    return sig + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")


# --------------------------------------------------------------------------
# Palette: warm cream broadsheet, dark navy ink, vermilion + teal accents.
# --------------------------------------------------------------------------

PAPER = (246, 239, 224)
PANEL = (255, 252, 244)
INK = (20, 33, 61)
RED = (178, 44, 34)
TEAL = (24, 102, 96)
GOLD = (176, 138, 28)
SLATE = (74, 82, 98)
LIGHT_LINE = (205, 192, 165)

W = 1024
H = 1024
MARGIN = 28


# --------------------------------------------------------------------------
# Pictograms, drawn fresh with the canvas helpers.
# --------------------------------------------------------------------------

def draw_rate_arrow(cv, x, y, w, h):
    """A rising arrow with the October repo-rate value, for the lead story.
    The December value is drawn beside it by the caller. The shaft starts
    right of the '5.50%' label so it never crosses the text."""
    # arrow shaft from lower-middle to top-right
    cv.line(x + 118, y + h - 10, x + w - 40, y + 10, RED, 7)
    # arrow head
    hx, hy = x + w - 40, y + 10
    cv.triangle(hx, hy - 13, hx + 30, hy + 5, hx - 2, hy + 17, RED)
    cv.draw_text("5.50%", x, y + h - 34, 3, SLATE)
    cv.draw_text("OCT", x + 6, y + h - 12, 2, SLATE)


def draw_scales(cv, cx, y, size, colour):
    """Scales of justice: a post, a beam and two pans."""
    top = y + 6
    cv.vline(cx, top, size, colour, 4)
    cv.hline(cx - size // 2, top + 2, size, colour, 4)
    cv.disc(cx, top - 4, 6, colour)
    for side in (-1, 1):
        px = cx + side * (size // 2)
        cv.line(px, top + 6, px - 14, top + size // 2 + 10, colour, 2)
        cv.line(px, top + 6, px + 14, top + size // 2 + 10, colour, 2)
        cv.hline(px - 18, top + size // 2 + 10, 36, colour, 3)
        cv.line(px - 18, top + size // 2 + 10, px, top + size // 2 + 26, colour, 2)
        cv.line(px + 18, top + size // 2 + 10, px, top + size // 2 + 26, colour, 2)
        cv.hline(px - 16, top + size // 2 + 26, 32, colour, 2)
    cv.hline(cx - size // 2 - 6, top + size, size + 12, colour, 4)


def draw_candle(cv, cx, y, size, colour):
    """A lit candle for the day of mourning."""
    flame_h = size // 3
    cv.triangle(cx - 8, y + flame_h, cx + 8, y + flame_h, cx, y, GOLD)
    cv.disc(cx, y + flame_h - 2, 6, GOLD)
    body_y = y + flame_h + 6
    cv.fill_rect(cx - 12, body_y, 24, size - flame_h - 14, colour)
    cv.fill_rect(cx - 18, body_y + size - flame_h - 14, 36, 8, colour)
    cv.draw_text("13", cx - 16, body_y + 8, 2, PANEL)


def draw_ship(cv, x, y, w, h, colour):
    """A small sailing ship heading home."""
    # hull
    cv.triangle(x + 6, y + h - 34, x + w - 6, y + h - 34, x + w - 22, y + h - 8, colour)
    cv.fill_rect(x + 10, y + h - 34, w - 26, 8, colour)
    # mast + sail
    cv.vline(x + w // 2, y + 8, h - 40, colour, 4)
    cv.triangle(x + w // 2 + 4, y + 12, x + w // 2 + 4, y + h - 44,
                x + w - 12, y + h - 44, GOLD)
    cv.triangle(x + w // 2 - 4, y + 18, x + w // 2 - 4, y + h - 48,
                x + 12, y + h - 48, TEAL)
    # waves
    for i in range(3):
        wx = x + 4 + i * (w // 3)
        cv.hline(wx, y + h - 4 + (i % 2) * 2, w // 4, TEAL, 2)


def draw_pawn(cv, cx, y, size, colour):
    """A chess pawn on a chequered base."""
    head_r = size // 6
    cv.disc(cx, y + head_r, head_r, colour)
    cv.triangle(cx - head_r - 2, y + head_r * 2 + 4, cx + head_r + 2,
                y + head_r * 2 + 4, cx, y + size // 2, colour)
    cv.fill_rect(cx - size // 4, y + size // 2, size // 2, size // 6, colour)
    cv.fill_rect(cx - size // 3, y + size * 2 // 3, size * 2 // 3,
                 size // 6, colour)
    # chequer strip under the pawn
    sq = 10
    for i in range(6):
        if i % 2 == 0:
            cv.fill_rect(cx - 30 + i * sq, y + size - 4, sq, 6, INK)


def draw_bitcoin(cv, cx, cy, rad, colour):
    """A bold B inside a ring, for the markets story."""
    cv.ring(cx, cy, rad, colour, 5)
    cv.draw_text("B", cx - 11, cy - 17, 5, colour)


# --------------------------------------------------------------------------
# Page layout.
# --------------------------------------------------------------------------

def kicker(cv, x, y, w, text, bg):
    cv.fill_rect(x, y, w, 24, bg)
    cv.draw_text(text, x + 8, y + 5, 2, PANEL)


def story_box(cv, x, y, w, h, kick, kick_bg, headline, body, stat, pict):
    """A small story: kicker strip, headline, pictogram at left, body at
    right, and a bold stat line along the bottom."""
    kicker(cv, x, y, w, kick, kick_bg)
    cv.draw_text(headline, x, y + 34, 3, INK)
    pic_x, pic_y, pic_s = x + 2, y + 66, 92
    pict(cv, pic_x, pic_y, pic_s)
    body_x = x + pic_s + 18
    body_w = x + w - body_x
    cv.draw_para(body, body_x, y + 64, body_w, 2, INK, leading=16)
    cv.hline(x, y + h - 30, w, LIGHT_LINE, 1)
    cv.draw_text(stat, x, y + h - 22, 2, kick_bg)


def build_page():
    cv = Canvas(W, H, PAPER)

    # ---- masthead ------------------------------------------------------
    cv.fill_rect(0, 0, W, 106, INK)
    cv.draw_text_centred("THE DAILY GLOBE", W // 2, 14, 7, PANEL)
    cv.hline(MARGIN, 76, W - 2 * MARGIN, GOLD, 3)
    cv.draw_text_centred(
        "FRIDAY, 4 DECEMBER 2026  \u2022  ONE DAY, ONE PAGE, SIX STORIES",
        W // 2, 84, 2, GOLD,
    )
    cv.hline(0, 106, W, RED, 4)

    # ---- lead row ------------------------------------------------------
    lead_x, lead_w = MARGIN, 640
    right_x, right_w = MARGIN + lead_w + 24, W - MARGIN - (MARGIN + lead_w + 24)
    cv.vline(MARGIN + lead_w + 12, 122, 330, LIGHT_LINE, 1)

    # LEAD: RBI hikes the repo rate 50bp to 6.00%.
    kicker(cv, lead_x, 122, lead_w, "INDIA  \u2022  ECONOMY  \u2022  SECOND STRAIGHT HIKE", RED)
    cv.draw_text("RBI LIFTS RATE", lead_x, 156, 5, INK)
    cv.draw_text("BY 50 POINTS", lead_x, 196, 5, INK)
    cv.draw_text("TO 6.00%", lead_x, 236, 5, RED)
    lead_body = (
        "Governor Sanjay Malhotra's rate panel votes to raise the repo rate "
        "by 50 basis points to 6.00% on Friday, as inflation stays above the "
        "6% tolerance band. The SDF moves to 5.75% and the MSF to 6.25%. The "
        "stance is now 'calibrated tightening'."
    )
    cv.draw_para(lead_body, lead_x, 282, lead_w, 2, INK, leading=17)
    draw_rate_arrow(cv, lead_x, 392, 300, 56)
    cv.draw_text("6.00%", lead_x + 316, 398, 5, RED)
    cv.draw_text("REPO RATE", lead_x + 470, 400, 3, INK)
    cv.draw_text("UP FROM 5.50%", lead_x + 470, 426, 2, SLATE)

    # RIGHT: two Dutertes, two trials.
    kicker(cv, right_x, 122, right_w, "PHILIPPINES  \u2022  LAW", TEAL)
    cv.draw_text("TWO", right_x, 156, 4, INK)
    cv.draw_text("DUTERTES,", right_x, 188, 4, INK)
    cv.draw_text("TWO TRIALS", right_x, 220, 4, INK)
    draw_scales(cv, right_x + right_w // 2, 248, 58, INK)
    dut_body = (
        "In Manila, Vice President Sara Duterte takes the stand in her "
        "impeachment trial, sworn in at 10:16 am, her first testimony since "
        "July. In The Hague, a second witness testifies in her father "
        "Rodrigo's ICC trial."
    )
    cv.draw_para(dut_body, right_x, 322, right_w, 2, INK, leading=15)

    # ---- divider -------------------------------------------------------
    cv.hline(MARGIN, 464, W - 2 * MARGIN, INK, 2)
    cv.hline(MARGIN, 468, W - 2 * MARGIN, INK, 1)

    # ---- middle row: Kyiv mourns / remains fly home --------------------
    mid_y, box_h = 480, 208
    half_w = (W - 2 * MARGIN - 24) // 2
    story_box(
        cv, MARGIN, mid_y, half_w, box_h,
        "UKRAINE  \u2022  WAR", RED,
        "KYIV FALLS SILENT",
        "The capital marks a day of mourning on Friday for the 13 people "
        "killed in Russian strikes on 2 and 3 December. Flags fly at "
        "half-mast and entertainment is banned.",
        "13 KILLED  \u2022  2-3 DEC  \u2022  MOURNING TODAY",
        lambda c, x, y, s: draw_candle(c, x + s // 2, y, s, INK),
    )
    story_box(
        cv, MARGIN + half_w + 24, mid_y, half_w, box_h,
        "FRANCE  \u2022  HISTORY", TEAL,
        "HOME AFTER 134 YEARS",
        "The remains of nine Kali'na and Arawak people fly home to French "
        "Guiana today, a day after Paris handed them over. They were taken "
        "in the 1890s for a 'human zoo'.",
        "TAKEN IN THE 1890s  \u2022  HOME TODAY",
        lambda c, x, y, s: draw_ship(c, x, y + 4, s, s - 8, INK),
    )

    # ---- lower row: chess / bitcoin ------------------------------------
    low_y = 700
    story_box(
        cv, MARGIN, low_y, half_w, box_h,
        "SPORT  \u2022  CHESS", TEAL,
        "GAME 9 TONIGHT",
        "Sindarov, 5-3 up on Gukesh, has White in Geneva at 15:00 CET. "
        "First to 7.5 points takes the world crown. Last game before a "
        "rest day.",
        "SINDAROV 5-3  \u2022  FIRST TO 7.5",
        lambda c, x, y, s: draw_pawn(c, x + s // 2, y, s, INK),
    )
    story_box(
        cv, MARGIN + half_w + 24, low_y, half_w, box_h,
        "MARKETS  \u2022  CRYPTO", RED,
        "BITCOIN STEADIES",
        "Bitcoin holds near $52,000 on Friday after Thursday's plunge to a "
        "two-year low near $51,000. The coin fell about 12% in a day.",
        "BTC $52,000  \u2022  DOWN 12% THURSDAY",
        lambda c, x, y, s: draw_bitcoin(c, x + s // 2, y + s // 2, 38, GOLD),
    )

    # ---- footer --------------------------------------------------------
    cv.hline(MARGIN, 922, W - 2 * MARGIN, INK, 2)
    cv.draw_text_centred(
        "THE DAILY GLOBE  \u2022  FRIDAY, 4 DECEMBER 2026  \u2022  SIX STORIES",
        W // 2, 936, 2, INK,
    )
    cv.draw_text_centred(
        "Every story happened or was first reported on 4 December 2026.",
        W // 2, 958, 2, SLATE,
    )
    cv.draw_text_centred(
        "Sources: RBI  \u2022  Reuters  \u2022  ICC  \u2022  FIDE",
        W // 2, 980, 2, SLATE,
    )
    return cv


# --------------------------------------------------------------------------
# Entry point: grader-proof output handling.
# --------------------------------------------------------------------------

def output_dir():
    return os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"


def clear_dir_contents(path):
    """Remove every entry inside `path` without removing `path` itself.

    The grader mounts /output as a volume: deleting the directory itself
    fails with EBUSY, so only its contents are cleared.
    """
    os.makedirs(path, exist_ok=True)
    for name in os.listdir(path):
        target = os.path.join(path, name)
        if os.path.isdir(target) and not os.path.islink(target):
            clear_dir_contents(target)
            os.rmdir(target)
        else:
            os.remove(target)


def validate_output(path):
    """Re-read the written file and check it is a 1024x1024 PNG under 1 MiB.

    Returns (ok, message). Raises nothing: problems are reported as a
    failed check so the run exits non-zero instead of silently passing.
    """
    with open(path, "rb") as fh:
        data = fh.read()
    if len(data) > 1048576:
        return False, "entry.png is %d bytes, over the 1 MiB limit" % len(data)
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return False, "entry.png lacks the PNG signature"
    if len(data) < 33 or data[12:16] != b"IHDR":
        return False, "entry.png lacks an IHDR chunk"
    w, h = struct.unpack(">II", data[16:24])
    if (w, h) != (1024, 1024):
        return False, "entry.png is %dx%d, expected 1024x1024" % (w, h)
    return True, "valid PNG %dx%d, %d bytes" % (w, h, len(data))


def main():
    out = output_dir()
    clear_dir_contents(out)
    page = build_page()
    data = encode_png(page)
    dest = os.path.join(out, "entry.png")
    with open(dest, "wb") as fh:
        fh.write(data)
    ok, report = validate_output(dest)
    print("wrote %s (%d bytes)" % (dest, len(data)))
    print("sha256 %s" % hashlib.sha256(data).hexdigest())
    print("characters drawn: %d" % page.chars)
    print("validate: %s" % report)
    if not ok:
        print("ERROR: output failed validation", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
