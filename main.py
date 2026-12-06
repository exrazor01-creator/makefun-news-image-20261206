#!/usr/bin/env python3
"""The Daily World - Sunday 6 December 2026.

Draws a one-page newspaper front page summing up the world news of
Sunday 6 December 2026 and writes it to /output/entry.png.

Pure standard library only. Deterministic: no clock, no randomness,
no network. Every run writes byte-identical output.

Stories (all first reported on, or the lead news of, 6 December 2026):
  - Pakistan: gunmen storm Barrick's Reko Diq mine; 8 killed,
    7 gunmen killed, 1,251 workers rescued. (AP / CNN / TBS)
  - China: 26 killed in a truck-tyre fire in the Jikeng tunnel,
    Fujian; most of the dead were bus passengers. (CCTV / AFP)
  - Britain: MI6 chief Blaise Metreweli warns of AI-amplified
    Russian disinformation at the Doha Forum. (Reuters, 6 Dec)
  - Gaza: winter rains flood tent camps housing about 1.4 million
    displaced people. (Vocemundi, 6 Dec)
  - Chess: Game 10 in Geneva today; Gukesh, trailing Sindarov
    3.5-5.5, has White and must win. (FIDE / Chess.com)
  - In brief: Fort Hood shooter Nidal Hasan executed by firing
    squad; Trump names Mike Waltz press secretary; Saudi-led
    coalition answers Houthi threats to Riyadh; henna joins
    UNESCO's heritage list; F-16 pilot rescued near Hormuz.
"""

import os
import struct
import zlib

W, H = 1024, 1024

# Palette: classic newsprint.
PAPER = (246, 241, 229)
INK = (20, 20, 20)
RED = (163, 22, 33)
BLUE = (29, 53, 87)
GREY = (107, 107, 96)
LIGHT = (226, 219, 200)
GOLD = (176, 132, 52)

# ---------------------------------------------------------------- font
# Hand-drawn 5x7 bitmap font. Each glyph is one line: seven 5-char
# rows joined by spaces, '#' = ink, '.' = blank. Uppercase, digits
# and punctuation only; text is uppercased before drawing.

FONT_SRC = """
A .###. #...# #...# ##### #...# #...# #...#
B ####. #...# #...# ####. #...# #...# ####.
C .#### #.... #.... #.... #.... #.... .####
D ####. #...# #...# #...# #...# #...# ####.
E ##### #.... #.... ####. #.... #.... #####
F ##### #.... #.... ####. #.... #.... #....
G .#### #.... #.... #.### #...# #...# .###.
H #...# #...# #...# ##### #...# #...# #...#
I .###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.
J ..### ...#. ...#. ...#. ...#. #..#. .##..
K #...# #..#. #.#.. ##... #.#.. #..#. #...#
L #.... #.... #.... #.... #.... #.... #####
M #...# ##.## #.#.# #.#.# #...# #...# #...#
N #...# ##..# #.#.# #..## #...# #...# #...#
O .###. #...# #...# #...# #...# #...# .###.
P ####. #...# #...# ####. #.... #.... #....
Q .###. #...# #...# #...# #.#.# #..#. .##.#
R ####. #...# #...# ####. #.#.. #..#. #...#
S .#### #.... #.... .###. ....# ....# ####.
T ##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..
U #...# #...# #...# #...# #...# #...# .###.
V #...# #...# #...# #...# #...# .#.#. ..#..
W #...# #...# #...# #.#.# #.#.# ##.## #...#
X #...# #...# .#.#. ..#.. .#.#. #...# #...#
Y #...# #...# .#.#. ..#.. ..#.. ..#.. ..#..
Z ##### ....# ...#. ..#.. .#... #.... #####
0 .###. #...# #..## #.#.# ##..# #...# .###.
1 ..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.
2 .###. #...# ....# ...#. ..#.. .#... #####
3 ####. ....# ....# .###. ....# ....# ####.
4 ...#. ..##. .#.#. #..#. ##### ...#. ...#.
5 ##### #.... ####. ....# ....# #...# .###.
6 .###. #.... #.... ####. #...# #...# .###.
7 ##### ....# ...#. ..#.. .#... .#... .#...
8 .###. #...# #...# .###. #...# #...# .###.
9 .###. #...# #...# .#### ....# ....# .###.
  ..... ..... ..... ..... ..... ..... .....
. ..... ..... ..... ..... ..... ..#.. ..#..
, ..... ..... ..... ..... ..#.. ..#.. .#...
: ..... ..#.. ..... ..... ..#.. ..... .....
; ..... ..#.. ..... ..... ..#.. ..#.. .#...
' ..#.. ..#.. ..... ..... ..... ..... .....
- ..... ..... ..... ##### ..... ..... .....
( ...#. ..#.. .#... .#... .#... ..#.. ...#.
) .#... ..#.. ...#. ...#. ...#. ..#.. .#...
/ ....# ...#. ...#. ..#.. .#... .#... #....
& .##.. #..#. #.#.. .#... #.#.# #..#. .##.#
% #...# #..#. ...#. ..#.. .#... #..#. #...#
! ..#.. ..#.. ..#.. ..#.. ..#.. ..... ..#..
? .###. #...# ....# ...#. ..#.. ..... ..#..
$ ..#.. .#### #.#.. .###. ..#.# ####. ..#..
+ ..... ..#.. ..#.. .###. ..#.. ..#.. .....
= ..... ..... ##### ..... ##### ..... .....
* ..... #...# .###. ##### .###. #...# .....
# .#.#. .#.#. ##### .#.#. ##### .#.#. .#.#.
"""

FONT = {}
for _line in FONT_SRC.strip().splitlines():
    _ch, _rows = _line[0], _line[2:].split(" ")
    FONT[_ch] = tuple(_rows)

CHAR_W = 6  # 5 glyph columns + 1 column of spacing


def text_width(s, scale):
    return len(s) * CHAR_W * scale


def wrap_text(s, max_chars):
    """Greedy word wrap to lines of at most max_chars characters."""
    lines, cur = [], ""
    for word in s.split(" "):
        if cur and len(cur) + 1 + len(word) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word) if cur else word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        for yy in range(max(y, 0), min(y + h, self.h)):
            base = (yy * self.w + max(x, 0)) * 3
            for xx in range(max(x, 0), min(x + w, self.w)):
                i = base + (xx - max(x, 0)) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.rect(x0 - t // 2, y0 - t // 2, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            if abs(yy - cy) > r:
                continue
            half = int((r * r - (yy - cy) ** 2) ** 0.5)
            self.rect(cx - half, yy, 2 * half + 1, 1, c)

    def ring(self, cx, cy, r, c, t=2):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - t < d <= r:
                    self.set(xx, yy, c)

    def poly(self, pts, c):
        """Scanline fill of a simple polygon."""
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.rect(int(xs[j]), y, int(xs[j + 1]) - int(xs[j]) + 1, 1, c)

    def text(self, s, x, y, scale, c):
        s = s.upper()
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT['?'])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == '#':
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, c)
            cx += CHAR_W * scale
        return cx - x

    def text_center(self, s, cx, y, scale, c):
        return self.text(s, cx - text_width(s, scale) // 2, y, scale, c)

    def block(self, s, x, y, scale, max_w, c, leading=None):
        """Wrapped paragraph; returns the y just below the last line."""
        max_chars = max(1, max_w // (CHAR_W * scale))
        lh = leading if leading is not None else 9 * scale
        for line in wrap_text(s, max_chars):
            self.text(line, x, y, scale, c)
            y += lh
        return y


# ---------------------------------------------------------------- PNG

def png_chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += png_chunk(b"IHDR", ihdr)
    png += png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += png_chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ------------------------------------------------------- illustrations

def mine_siege(cv, x0, y0, x1, y1):
    """Desert hills and a mine headframe behind a fence: Reko Diq.
    Fills a wide box (about 508 x 240)."""
    cv.rect(x0, y0, x1 - x0, y1 - y0, LIGHT)
    base = y1 - 4
    w = x1 - x0
    # sun and sky band
    cv.circle(x0 + w - 70, y0 + 46, 26, GOLD)
    # desert hills, low so the headframe and ore pile stay visible
    cv.poly([(x0, base), (x0 + 90, base - 44), (x0 + 210, base),
             (x0 + 300, base - 28), (x0 + w, base - 58),
             (x0 + w, base)], INK)
    # mine headframe: two legs, cross braces, top wheel
    hx = x0 + 320
    cv.line(hx - 34, base, hx - 8, y0 + 52, INK, 5)
    cv.line(hx + 34, base, hx + 8, y0 + 52, INK, 5)
    cv.line(hx - 26, base - 46, hx + 26, base - 46, INK, 4)
    cv.line(hx - 30, base - 92, hx + 30, base - 92, INK, 4)
    cv.ring(hx, y0 + 44, 16, INK, 3)
    cv.line(hx, y0 + 44, hx + 60, y0 + 70, INK, 3)
    # ore pile and fence posts in front
    cv.poly([(x0 + 60, base), (x0 + 110, base - 34),
             (x0 + 160, base)], GOLD)
    for fx in range(x0 + 12, x1 - 8, 44):
        cv.vline(fx, base - 26, 26, INK, 3)
    cv.hline(x0 + 8, base - 22, w - 16, INK, 2)


def tunnel_fire(cv, x0, y0, x1, y1):
    """A tunnel mouth with flame and smoke: the Jikeng tunnel fire.
    Drawn to fit a short strip (about 46 px tall)."""
    cv.rect(x0, y0, x1 - x0, y1 - y0, LIGHT)
    base = y1 - 3
    w = x1 - x0
    # tunnel mouth: dark block on the left
    cx = x0 + 84
    cv.rect(cx - 58, y0 + 6, 116, base - y0 - 6, INK)
    # flame inside the mouth
    cv.poly([(cx - 16, base), (cx - 4, base - 26), (cx + 8, base - 12),
             (cx + 18, base - 30), (cx + 26, base)], RED)
    # smoke curling out, top right of the mouth
    cv.circle(cx + 44, y0 + 10, 8, GREY)
    cv.circle(cx + 62, y0 + 6, 6, GREY)
    cv.circle(cx + 78, y0 + 10, 5, GREY)
    # road and a small bus silhouette to the right
    cv.hline(x0, base - 2, w, INK, 2)
    bx = x0 + w - 150
    cv.rect(bx, base - 22, 118, 18, BLUE)
    for wx in range(bx + 10, bx + 108, 24):
        cv.rect(wx, base - 18, 14, 8, PAPER)
    cv.circle(bx + 24, base - 2, 5, INK)
    cv.circle(bx + 94, base - 2, 5, INK)


def mi6_podium(cv, x0, y0, x1, y1):
    """A podium with microphones and a warning triangle: the MI6
    disinformation warning. Drawn to fit a short strip."""
    cv.rect(x0, y0, x1 - x0, y1 - y0, LIGHT)
    base = y1 - 3
    w = x1 - x0
    cx = x0 + w // 2 - 90
    # podium
    cv.rect(cx, base - 26, 120, 26, INK)
    cv.rect(cx + 14, base - 18, 92, 4, PAPER)
    # two microphones
    for mx in (cx + 36, cx + 84):
        cv.line(mx, base - 26, mx, base - 40, INK, 3)
        cv.circle(mx, base - 42, 5, INK)
    # warning triangle on the right: solid gold, black "!"
    tx = x0 + w - 110
    cv.poly([(tx, base - 4), (tx + 34, base - 42),
             (tx + 68, base - 4)], GOLD)
    cv.text("!", tx + 28, base - 32, 2, INK)
    # crossed-out fake document on the left
    dx = x0 + 26
    cv.rect(dx, y0 + 6, 66, 34, PAPER)
    cv.rect(dx, y0 + 6, 66, 34, INK)
    for ly in (y0 + 14, y0 + 22, y0 + 30):
        cv.hline(dx + 8, ly, 50, INK, 2)
    cv.line(dx - 2, y0 + 4, dx + 68, y0 + 42, RED, 3)
    cv.line(dx + 68, y0 + 4, dx - 2, y0 + 42, RED, 3)


def gaza_rain(cv, x0, y0, x1, y1):
    """Rain clouds over tents: the flooded Gaza camps.
    Drawn to fit a short strip (about 46 px tall)."""
    cv.rect(x0, y0, x1 - x0, y1 - y0, LIGHT)
    # two dark clouds
    for ccx, ccy in ((x0 + 60, y0 + 9), (x0 + 190, y0 + 7)):
        cv.circle(ccx, ccy, 8, BLUE)
        cv.circle(ccx - 9, ccy + 3, 6, BLUE)
        cv.circle(ccx + 9, ccy + 3, 6, BLUE)
        cv.rect(ccx - 15, ccy, 30, 6, BLUE)
    # diagonal rain streaks
    for rx in range(x0 + 12, x1 - 8, 26):
        cv.line(rx, y0 + 22, rx - 6, y0 + 30, BLUE, 2)
    # tents below, one half-flooded
    base = y1 - 3
    for tx in (x0 + 16, x0 + 116, x0 + 216):
        cv.poly([(tx, base), (tx + 34, base - 13), (tx + 68, base)], INK)
        cv.poly([(tx + 28, base), (tx + 34, base - 7), (tx + 40, base)],
                PAPER)
    # flood water line
    cv.hline(x0, base - 6, x1 - x0, BLUE, 3)


def chessboard(cv, x0, y0, x1, y1):
    """A chessboard band with two kings facing off: Gukesh-Sindarov.
    Drawn to fit a short strip (about 46 px tall)."""
    cv.rect(x0, y0, x1 - x0, y1 - y0, LIGHT)
    sq = 22
    bw, bh = 8 * sq, 2 * sq
    bx = x0 + (x1 - x0 - bw) // 2
    by = y0 + (y1 - y0 - bh) // 2
    for r in range(2):
        for c in range(8):
            if (r + c) % 2 == 0:
                cv.rect(bx + c * sq, by + r * sq, sq, sq, INK)
    # white king (left) and red king (right) as discs on the board
    kx, ky = bx + sq, by + bh // 2
    cv.circle(kx, ky, 8, PAPER)
    cv.ring(kx, ky, 8, INK, 2)
    kx2, ky2 = bx + 6 * sq + sq // 2, by + bh // 2
    cv.circle(kx2, ky2, 8, RED)
    cv.ring(kx2, ky2, 8, INK, 2)


def us_flag(cv, x0, y0, x1, y1):
    """A waving US flag on a pole: the Fort Hood execution.
    Drawn to fit a short strip (about 46 px tall)."""
    cv.rect(x0, y0, x1 - x0, y1 - y0, LIGHT)
    base = y1 - 3
    # pole
    cv.vline(x0 + 18, y0 + 4, base - y0 - 4, INK, 3)
    cv.circle(x0 + 18, y0 + 4, 4, GOLD)
    # flag: red and white stripes
    fx, fy = x0 + 22, y0 + 6
    fw, fh = x1 - x0 - 48, 32
    for i in range(7):
        c = RED if i % 2 == 0 else PAPER
        cv.rect(fx, fy + i * (fh // 7), fw, fh // 7 + 1, c)
    # blue canton with a few stars
    cv.rect(fx, fy, fw // 2, fh * 4 // 7, BLUE)
    for sx in range(fx + 8, fx + fw // 2 - 6, 16):
        for sy in range(fy + 5, fy + fh * 4 // 7 - 4, 9):
            cv.set(sx, sy, PAPER)
            cv.set(sx + 1, sy, PAPER)
            cv.set(sx, sy + 1, PAPER)
            cv.set(sx + 1, sy + 1, PAPER)


# ------------------------------------------------------- layout helpers

def kicker(cv, s, x, y):
    cv.text(s, x, y, 2, RED)


def headline(cv, lines, x, y, scale=3):
    for ln in lines:
        cv.text(ln, x, y, scale, INK)
        y += 9 * scale
    return y


def rule(cv, y, x0=28, x1=996, t=2, c=INK):
    cv.hline(x0, y, x1 - x0, c, t)


def column(cv, x, w, kick, head_lines, body, illo, y_top, y_bot):
    kicker(cv, kick, x, y_top)
    y = headline(cv, head_lines, x, y_top + 24)
    y = cv.block(body, x, y + 8, 2, w, INK, leading=16)
    illo_y0 = y_bot - 46
    if y <= illo_y0:
        illo(cv, x, illo_y0, x + w, y_bot)
    return y


# ------------------------------------------------------- page

def build():
    cv = Canvas(W, H, PAPER)
    # double outer border
    cv.hline(8, 8, 1008, INK, 3)
    cv.hline(8, 1013, 1008, INK, 3)
    cv.vline(8, 8, 1008, INK, 3)
    cv.vline(1013, 8, 1008, INK, 3)
    cv.hline(16, 16, 992, INK, 1)
    cv.hline(16, 1007, 992, INK, 1)
    cv.vline(16, 16, 992, INK, 1)
    cv.vline(1007, 16, 992, INK, 1)

    # ---- nameplate
    cv.text_center("THE DAILY WORLD", 512, 34, 7, INK)
    cv.hline(28, 92, 968, RED, 3)
    cv.hline(28, 97, 968, INK, 1)
    cv.text("SUNDAY 6 DECEMBER 2026", 28, 106, 2, RED)
    right = "ONE DAY, ONE PAGE, THE WORLD"
    cv.text(right, 996 - text_width(right, 2), 106, 2, INK)
    rule(cv, 130)

    # ---- lead story: Reko Diq mine siege
    kicker(cv, "PAKISTAN", 28, 148)
    y = headline(cv, ["MINE SIEGE:", "8 KILLED"], 28, 170, scale=6)
    y = cv.block("GUNMEN STORMED BARRICK'S REKO DIQ MINE IN "
                 "BALOCHISTAN, KILLING 8 PEOPLE, INCLUDING 1 "
                 "AUSTRALIAN AND 2 SOUTH AFRICANS.",
                 28, y + 8, 2, 440, INK, leading=18)
    y = cv.block("SECURITY FORCES KILLED ALL 7 GUNMEN AND RESCUED "
                 "1,251 WORKERS.",
                 28, y + 4, 2, 440, INK, leading=18)
    mine_siege(cv, 488, 148, 996, 388)

    rule(cv, 400)

    # ---- row 2: China tunnel fire / MI6 warning
    column(cv, 28, 472, "CHINA",
           ["26 KILLED IN", "TUNNEL FIRE"],
           "A TRUCK TYRE FIRE IN THE JIKENG TUNNEL IN FUJIAN "
           "TRAPPED A BUS BEHIND IT. MOST OF THE DEAD WERE "
           "PASSENGERS. THE DEADLIEST TUNNEL FIRE IN YEARS.",
           tunnel_fire, 412, 608)
    cv.vline(512, 412, 196, INK, 1)
    column(cv, 524, 472, "BRITAIN - RUSSIA",
           ["SPY CHIEF WARNS", "OF AI LIES"],
           "MI6 CHIEF BLAISE METREWELI WARNS OF AI-AMPLIFIED "
           "RUSSIAN DISINFORMATION. MOSCOW'S BUDGET HAS ESCALATED; "
           "A LEAKED TRANSCRIPT IS COMPLETELY FAKE.",
           mi6_podium, 412, 608)

    rule(cv, 620)

    # ---- row 3: Gaza / Chess / Fort Hood
    column(cv, 28, 310, "GAZA",
           ["RAINS FLOOD", "GAZA CAMPS"],
           "WINTER RAINS FLOODED GAZA TENT CAMPS. 1.4 MILLION "
           "DISPLACED PEOPLE FACE COLD AND DISEASE.",
           gaza_rain, 632, 832)
    cv.vline(345, 632, 200, INK, 1)
    column(cv, 352, 310, "CHESS - GENEVA",
           ["GAME 10:", "GUKESH MUST WIN"],
           "THE CHAMPION, DOWN 3.5-5.5, HAS WHITE IN GAME 10 "
           "TODAY. FIVE GAMES REMAIN.",
           chessboard, 632, 832)
    cv.vline(669, 632, 200, INK, 1)
    column(cv, 676, 320, "UNITED STATES",
           ["FORT HOOD", "SHOOTER EXECUTED"],
           "NIDAL HASAN, WHO KILLED 13 IN 2009, WAS EXECUTED BY "
           "FIRING SQUAD AT FORT HOOD.",
           us_flag, 632, 832)

    rule(cv, 844)

    # ---- row 4: in brief
    kicker(cv, "IN BRIEF", 28, 858)
    briefs = [
        ("WALTZ NAMED PRESS SECRETARY: TRUMP PICKS UN AMBASSADOR "
         "MIKE WALTZ. HE STARTS ON 1 JANUARY."),
        ("HOUTHIS THREATEN RIYADH: THE SAUDI-LED COALITION "
         "LAUNCHES ITS RESPONSE."),
        ("HENNA JOINS UNESCO'S HERITAGE LIST, INDIA'S 17TH "
         "INSCRIPTION."),
        ("F-16 PILOT RESCUED AFTER HIS JET GOES DOWN NEAR THE "
         "STRAIT OF HORMUZ."),
    ]
    by = 884
    for b in briefs:
        by = cv.block("- " + b, 28, by, 2, 968, INK, leading=16)

    rule(cv, 972, t=1)
    cv.text_center(
        "THE DAILY WORLD - SUNDAY 6 DECEMBER 2026 - "
        "SOURCES: REUTERS, AP, CNN, CCTV, FIDE",
        512, 982, 1, GREY)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    cv = build()
    size = write_png(cv, path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, W, H))


if __name__ == "__main__":
    main()
