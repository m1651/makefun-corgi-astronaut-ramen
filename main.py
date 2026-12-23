#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity.

Pure-stdlib procedural illustration: a hand-built raster canvas with
span-filled ellipses / polygons / thick strokes, encoded as PNG with
zlib + struct. No third-party packages, no network, deterministic.
Writes /output/entry.png (falls back to ./entry.png if /output is
not writable).
"""

import math
import os
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- palette
NAVY_DARK = (10, 20, 42)
INK = (24, 32, 58)            # outlines
WALL_TOP = (43, 72, 116)
WALL_BOT = (18, 34, 66)
PANEL = (52, 84, 130)
PANEL_LINE = (28, 50, 88)
METAL = (148, 168, 196)
METAL_DARK = (84, 102, 134)
SPACE = (6, 14, 36)
EARTH = (42, 116, 214)
EARTH_DEEP = (24, 78, 176)
LAND = (74, 184, 110)
LAND_DRY = (214, 190, 110)
CLOUD = (245, 250, 255)
SUIT = (248, 249, 252)
SUIT_SHADE = (205, 216, 235)
ORANGE = (244, 138, 44)
ORANGE_DARK = (214, 102, 26)
CORGI = (238, 150, 62)
CORGI_DARK = (206, 112, 38)
CREAM = (255, 244, 222)
PINK = (250, 160, 168)
BLUSH = (252, 150, 140)
NOSE = (74, 42, 48)
MOUTH = (128, 44, 52)
TONGUE = (248, 128, 144)
RED = (220, 62, 52)
RED_DARK = (176, 40, 40)
BROTH = (250, 196, 96)
NOODLE = (252, 214, 110)
NOODLE_DARK = (232, 176, 70)
CHOP = (146, 92, 48)
GREEN = (84, 196, 96)
YOLK = (252, 172, 40)
GLASS = (178, 226, 252)
WHITE = (255, 255, 255)
BLACK = (22, 24, 38)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    # -- low level -----------------------------------------------------
    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.buf[i:i + n * 3] = bytes(color) * n

    def blend_span(self, y, x0, x1, color, alpha):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        inv = 1.0 - alpha
        for x in range(x0, x1 + 1):
            i = (y * self.w + x) * 3
            self.buf[i] = int(self.buf[i] * inv + color[0] * alpha)
            self.buf[i + 1] = int(self.buf[i + 1] * inv + color[1] * alpha)
            self.buf[i + 2] = int(self.buf[i + 2] * inv + color[2] * alpha)

    # -- shapes --------------------------------------------------------
    def vgradient(self, top, bottom):
        for y in range(self.h):
            self.span(y, 0, self.w - 1, lerp(top, bottom, y / (self.h - 1)))

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, color)

    def rounded_rect(self, x0, y0, x1, y1, r, color):
        for y in range(int(y0), int(y1) + 1):
            dy = 0
            if y < y0 + r:
                dy = (y0 + r) - y
            elif y > y1 - r:
                dy = y - (y1 - r)
            inset = 0
            if dy:
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            self.span(y, x0 + inset, x1 - inset, color)

    def ellipse(self, cx, cy, rx, ry, color, clip=None, alpha=None):
        """Filled ellipse; clip is an optional (ccx, ccy, cr) circle."""
        y0 = max(0, int(cy - ry))
        y1 = min(self.h - 1, int(cy + ry))
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            xa, xb = cx - dx, cx + dx
            if clip is not None:
                ccx, ccy, cr = clip
                ct = (y - ccy) / cr
                if abs(ct) > 1:
                    continue
                cdx = cr * math.sqrt(1 - ct * ct)
                xa = max(xa, ccx - cdx)
                xb = min(xb, ccx + cdx)
            if alpha is None:
                self.span(y, xa, xb, color)
            else:
                self.blend_span(y, xa, xb, color, alpha)

    def ellipse_soft(self, cx, cy, rx, ry, color, max_alpha):
        """Ellipse with a feathered edge (glow / blush / glass)."""
        y0 = max(0, int(cy - ry))
        y1 = min(self.h - 1, int(cy + ry))
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            xa, xb = int(cx - dx), int(cx + dx)
            for x in range(max(0, xa), min(self.w - 1, xb) + 1):
                d = math.sqrt(((x - cx) / rx) ** 2 + t * t)
                a = max_alpha * max(0.0, 1.0 - d * d)
                if a <= 0.01:
                    continue
                i = (y * self.w + x) * 3
                inv = 1.0 - a
                self.buf[i] = int(self.buf[i] * inv + color[0] * a)
                self.buf[i + 1] = int(self.buf[i + 1] * inv + color[1] * a)
                self.buf[i + 2] = int(self.buf[i + 2] * inv + color[2] * a)

    def ring(self, cx, cy, rx, ry, width, color, clip=None):
        """Ellipse outline of given width (outer span minus inner span)."""
        irx, iry = rx - width, ry - width
        y0 = max(0, int(cy - ry))
        y1 = min(self.h - 1, int(cy + ry))
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            xa, xb = cx - dx, cx + dx
            if clip is not None:
                ccx, ccy, cr = clip
                ct = (y - ccy) / cr
                if abs(ct) > 1:
                    continue
                cdx = cr * math.sqrt(1 - ct * ct)
                xa = max(xa, ccx - cdx)
                xb = min(xb, ccx + cdx)
            it = (y - cy) / iry if iry > 0 else 2
            if abs(it) <= 1:
                idx = irx * math.sqrt(1 - it * it)
                self.span(y, xa, cx - idx, color)
                self.span(y, cx + idx, xb, color)
            else:
                self.span(y, xa, xb, color)

    def poly(self, pts, color, clip=None):
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)))
        n = len(pts)
        for y in range(y0, y1 + 1):
            nodes = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                    nodes.append(x1 + (y - yy1) / (yy2 - yy1) * (x2 - x1))
            nodes.sort()
            xa_clip, xb_clip = 0, self.w - 1
            if clip is not None:
                ccx, ccy, cr = clip
                ct = (y - ccy) / cr
                if abs(ct) > 1:
                    continue
                cdx = cr * math.sqrt(1 - ct * ct)
                xa_clip, xb_clip = ccx - cdx, ccx + cdx
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, max(nodes[i], xa_clip),
                          min(nodes[i + 1], xb_clip), color)

    def thick_line(self, pts, width, color):
        r = width / 2.0
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            dist = math.hypot(x2 - x1, y2 - y1)
            steps = max(1, int(dist / max(1.5, r * 0.55)))
            for s in range(steps + 1):
                t = s / steps
                self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                             r, r, color)

    def arc(self, cx, cy, r, a0, a1, width, color, ry=None, clip=None):
        ry = r if ry is None else ry
        pts = []
        steps = max(8, int(abs(a1 - a0) * r / 6))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            x = cx + r * math.cos(a)
            y = cy + ry * math.sin(a)
            if clip is not None:
                ccx, ccy, cr = clip
                if math.hypot(x - ccx, y - ccy) > cr:
                    if pts:
                        self.thick_line(pts, width, color)
                        pts = []
                    continue
            pts.append((x, y))
        if len(pts) > 1:
            self.thick_line(pts, width, color)

    def sparkle(self, cx, cy, r, color):
        pts = []
        for i in range(8):
            ang = i * math.pi / 4
            rad = r if i % 2 == 0 else r * 0.32
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        self.poly(pts, color)


# ------------------------------------------------------------------- font
FONT = {
    'S': ["01110", "10001", "10000", "01110", "00001", "10001", "01110"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    '-': ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
    '1': ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    ' ': ["00000"] * 7,
}


def draw_text(cv, text, cx, cy, scale, color):
    w = len(text) * 6 * scale - scale
    x = cx - w / 2
    y = cy - 7 * scale / 2
    for ch in text:
        glyph = FONT.get(ch, FONT[' '])
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == '1':
                    for ox in (0, max(1, scale // 3)):
                        cv.rounded_rect(x + col * scale + ox, y + row * scale,
                                        x + (col + 1) * scale - 1 + ox,
                                        y + (row + 1) * scale - 1,
                                        scale * 0.32, color)
        x += 6 * scale


# ------------------------------------------------------------------ scene
def draw(cv):
    # cabin wall
    cv.vgradient(WALL_TOP, WALL_BOT)
    for x in (86, 512, 938):
        cv.rect(x, 0, x + 5, H - 1, PANEL_LINE)
    cv.rect(0, 884, W - 1, 889, PANEL_LINE)
    for (px, py) in [(40, 40), (472, 40), (552, 40), (978, 40),
                     (40, 840), (978, 840), (40, 972), (978, 972)]:
        cv.ellipse(px, py, 9, 9, METAL_DARK)
        cv.ellipse(px - 2, py - 2, 3, 3, METAL)
    # warm cabin glow behind the corgi
    cv.ellipse_soft(420, 560, 470, 470, (255, 190, 110), 0.20)
    cv.ellipse_soft(760, 250, 380, 380, (120, 190, 255), 0.12)

    # ---------------------------------------------------------- window
    wx, wy, wr = 706, 332, 288          # outer frame
    ix, iy, ir = wx, wy, 254            # glass
    cv.ellipse(wx, wy + 10, wr, wr, (12, 24, 48))          # drop shadow
    cv.ellipse(wx, wy, wr, wr, METAL_DARK)
    cv.ellipse(wx, wy, wr - 16, wr - 16, METAL)
    cv.ellipse(wx, wy, wr - 30, wr - 30, (196, 212, 232))
    cv.ellipse(ix, iy, ir, ir, SPACE)
    clip = (ix, iy, ir)

    # stars (deterministic LCG)
    seed = 1234567
    for _ in range(150):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sx = ix - ir + (seed % (2 * ir))
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sy = iy - ir + (seed % (2 * ir))
        if math.hypot(sx - ix, sy - iy) < ir - 8:
            r = 1.6 + (seed % 3)
            cv.ellipse(sx, sy, r, r, (220, 235, 255))
    cv.sparkle(560, 150, 15, WHITE)
    cv.sparkle(905, 215, 12, (200, 228, 255))
    cv.sparkle(640, 105, 10, (255, 240, 200))
    # little moon
    cv.ellipse(872, 128, 34, 34, (238, 240, 228), clip=clip)
    cv.ellipse(860, 118, 8, 8, (206, 208, 196), clip=clip)
    cv.ellipse(884, 142, 6, 6, (206, 208, 196), clip=clip)

    # Earth: big sphere whose limb arcs across the lower window
    ex, ey, er = 706, 668, 330
    cv.ellipse(ex, ey, er, er, EARTH_DEEP, clip=clip)
    cv.ellipse(ex - 40, ey - 30, er - 60, er - 60, EARTH, clip=clip)
    # continents
    for (cx, cy, rx, ry, col) in [
            (575, 465, 78, 44, LAND), (640, 500, 58, 52, LAND),
            (600, 545, 66, 42, LAND), (700, 545, 44, 34, LAND_DRY),
            (825, 470, 88, 50, LAND), (885, 525, 58, 46, LAND),
            (800, 555, 70, 40, LAND_DRY), (520, 520, 42, 34, LAND_DRY)]:
        cv.ellipse(cx, cy, rx, ry, col, clip=clip)
    # clouds
    for (cx, cy, rx, ry) in [(600, 432, 66, 15), (795, 420, 80, 16),
                             (685, 488, 62, 13), (885, 492, 52, 12),
                             (555, 500, 44, 11), (765, 540, 70, 13),
                             (640, 575, 58, 12)]:
        cv.ellipse(cx, cy, rx, ry, CLOUD, clip=clip, alpha=0.78)
    # atmosphere rim along the limb
    cv.arc(ex, ey, er - 4, math.pi * 1.08, math.pi * 1.92, 13,
           (140, 210, 255), clip=clip)
    cv.arc(ex, ey, er - 16, math.pi * 1.15, math.pi * 1.85, 7,
           (205, 240, 255), clip=clip)
    # glass sheen
    cv.ellipse_soft(590, 190, 150, 90, WHITE, 0.16)
    # frame bolts
    for i in range(10):
        a = i * math.pi / 5 + 0.31
        bx, by = wx + (wr - 23) * math.cos(a), wy + (wr - 23) * math.sin(a)
        cv.ellipse(bx, by, 10, 10, METAL_DARK)
        cv.ellipse(bx - 3, by - 3, 3.5, 3.5, (220, 232, 248))

    # wall details: control strip + name plate
    cv.rounded_rect(28, 700, 128, 852, 14, PANEL)
    cv.rounded_rect(28, 700, 128, 852, 14, PANEL)
    for i, col in enumerate([RED, YOLK, GREEN, (90, 180, 255)]):
        cv.ellipse(78, 738 + i * 34, 11, 11, col)
        cv.ellipse(74, 734 + i * 34, 3.5, 3.5, WHITE)
    cv.rounded_rect(796, 928, 996, 982, 12, (30, 54, 96))
    draw_text(cv, "CORGI-1", 896, 956, 4, (190, 220, 255))

    # ------------------------------------------------------- backpack
    cv.rounded_rect(128, 566, 268, 820, 42, INK)
    cv.rounded_rect(136, 574, 260, 812, 38, (226, 232, 244))
    cv.rounded_rect(156, 596, 240, 680, 20, ORANGE)
    cv.ellipse(198, 724, 30, 30, (90, 180, 255))
    cv.ellipse(198, 724, 19, 19, (190, 230, 255))
    cv.rounded_rect(164, 766, 232, 788, 10, METAL)
    # air hose curving to the chest
    hose = [(250, 640), (310, 610), (360, 640), (392, 700), (398, 748)]
    cv.thick_line(hose, 30, INK)
    cv.thick_line(hose, 20, (120, 200, 235))
    cv.thick_line(hose, 8, (200, 240, 255))

    # ------------------------------------------------------------ legs
    for (hip, boot) in [((330, 856), (238, 946)), ((492, 856), (588, 940))]:
        cv.thick_line([hip, boot], 104, INK)
        cv.thick_line([hip, boot], 90, SUIT)
        cv.thick_line([hip, boot], 90, SUIT)
    # boots (chunky orange, toes pointing out)
    for (bx, by, flip) in [(222, 952, -1), (604, 946, 1)]:
        cv.ellipse(bx, by, 66, 46, INK)
        cv.ellipse(bx, by - 4, 60, 41, ORANGE)
        cv.ellipse(bx + flip * 34, by + 8, 34, 30, ORANGE_DARK)
        cv.ellipse(bx - flip * 18, by - 22, 26, 13, (255, 190, 120))

    # ------------------------------------------------------------ body
    cv.ellipse(412, 748, 216, 196, INK)
    cv.ellipse(412, 742, 208, 188, SUIT)
    cv.ellipse(412, 800, 168, 128, SUIT_SHADE)          # belly shading
    cv.ellipse(412, 782, 158, 118, (238, 243, 252))
    # suit stripes + belt
    cv.arc(412, 742, 196, math.pi * 0.18, math.pi * 0.82, 16, ORANGE, ry=176)
    cv.rounded_rect(300, 852, 524, 884, 14, METAL_DARK)
    cv.rounded_rect(384, 856, 440, 880, 8, YOLK)
    # chest control panel
    cv.rounded_rect(330, 688, 494, 796, 22, INK)
    cv.rounded_rect(338, 696, 486, 788, 18, (214, 226, 242))
    cv.rounded_rect(356, 712, 468, 744, 8, (24, 60, 96))
    cv.thick_line([(366, 736), (392, 720), (414, 732), (440, 716), (460, 728)],
                  5, (110, 255, 190))
    for i, col in enumerate([RED, YOLK, GREEN]):
        cv.ellipse(372 + i * 40, 768, 13, 13, col)
        cv.ellipse(368 + i * 40, 764, 4, 4, WHITE)
    # mission patch: paw print
    cv.ellipse(272, 806, 40, 40, INK)
    cv.ellipse(272, 806, 35, 35, (38, 84, 160))
    cv.ellipse(272, 818, 15, 12, CREAM)
    for (tx, ty) in [(252, 798), (266, 790), (280, 790), (293, 798)]:
        cv.ellipse(tx, ty, 6.5, 8, CREAM)

    # ------------------------------------------------------------ arms
    # left arm waving up
    cv.thick_line([(268, 692), (196, 620), (152, 540)], 96, INK)
    cv.thick_line([(268, 692), (196, 620), (152, 540)], 82, SUIT)
    cv.thick_line([(168, 574), (196, 600)], 88, ORANGE)  # cuff stripe
    cv.thick_line([(178, 556), (206, 582)], 82, SUIT)
    # right arm reaching toward the cup / chopsticks
    cv.thick_line([(548, 700), (592, 626), (612, 566)], 96, INK)
    cv.thick_line([(548, 700), (592, 626), (612, 566)], 82, SUIT)

    # ------------------------------------------------------------ head
    # pointy corgi ears (inside the helmet)
    for (base, tip, inner) in [((300, 360), (270, 222), (292, 330)),
                               ((520, 360), (554, 222), (530, 330))]:
        cv.poly([(base[0] - 62, base[1] + 30), tip,
                 (base[0] + 66, base[1] + 16)], INK)
        cv.poly([(base[0] - 52, base[1] + 24), (tip[0], tip[1] + 16),
                 (base[0] + 56, base[1] + 12)], CORGI)
        cv.poly([(inner[0] - 30, inner[1] + 16),
                 (tip[0] + (6 if tip[0] < 412 else -6), tip[1] + 74),
                 (inner[0] + 30, inner[1] + 8)], PINK)
    # face
    cv.ellipse(412, 442, 176, 158, INK)
    cv.ellipse(412, 438, 168, 150, CORGI)
    cv.ellipse(412, 380, 150, 96, (246, 170, 84))       # forehead light
    # white blaze + muzzle
    cv.poly([(398, 298), (426, 298), (444, 400), (452, 472), (372, 472), (380, 400)], CREAM)
    cv.ellipse(412, 512, 118, 84, CREAM)
    cv.ellipse(316, 500, 52, 58, CREAM)
    cv.ellipse(508, 500, 52, 58, CREAM)
    # blush
    cv.ellipse_soft(300, 512, 46, 30, BLUSH, 0.55)
    cv.ellipse_soft(524, 512, 46, 30, BLUSH, 0.55)
    # happy raised brows
    cv.arc(340, 402, 42, math.pi * 1.12, math.pi * 1.78, 11, CORGI_DARK, ry=30)
    cv.arc(484, 402, 42, math.pi * 1.22, math.pi * 1.88, 11, CORGI_DARK, ry=30)
    # big shiny eyes, glancing down-right at the noodles
    for exx in (340, 484):
        cv.ellipse(exx, 448, 30, 38, BLACK)
        cv.ellipse(exx + 9, 460, 17, 22, (52, 36, 30))
        cv.ellipse(exx + 11, 434, 10, 13, WHITE)
        cv.ellipse(exx - 8, 466, 5, 6, (200, 225, 255))
    # nose
    cv.ellipse(412, 498, 34, 24, NOSE)
    cv.ellipse(400, 490, 12, 7, (150, 110, 116))
    # slurping mouth: open O shifted toward the noodles
    cv.ellipse(466, 552, 34, 30, INK)
    cv.ellipse(466, 552, 29, 25, MOUTH)
    cv.ellipse(466, 566, 18, 11, TONGUE)
    # happy cheek crease
    cv.arc(352, 540, 34, math.pi * 0.15, math.pi * 0.75, 7, CORGI_DARK, ry=26)

    # ---------------------------------------------------------- helmet
    hx, hy, hr = 412, 428, 238
    cv.ellipse(hx, hy, hr, hr, GLASS, alpha=0.10)
    cv.ring(hx, hy, hr, hr, 15, (196, 232, 252))
    cv.ring(hx, hy, hr, hr, 5, WHITE)
    # glass highlights
    cv.arc(hx, hy, hr - 34, math.pi * 1.08, math.pi * 1.52, 20, WHITE)
    cv.arc(hx, hy, hr - 34, math.pi * 1.58, math.pi * 1.70, 12, WHITE)
    cv.ellipse(596, 300, 10, 16, WHITE)
    # collar ring where helmet meets suit
    cv.ellipse(412, 654, 156, 34, INK)
    cv.ellipse(412, 650, 148, 28, METAL)
    cv.ellipse(412, 644, 140, 22, (206, 220, 238))
    cv.arc(412, 650, 148, math.pi * 0.12, math.pi * 0.88, 9, ORANGE, ry=28)
    for bx in (316, 364, 412, 460, 508):
        cv.ellipse(bx, 650, 7, 7, METAL_DARK)

    # left glove (waving paw) over the arm end
    cv.ellipse(146, 516, 52, 56, INK)
    cv.ellipse(146, 512, 46, 50, ORANGE)
    for (fx, fy) in [(112, 478), (140, 466), (168, 474)]:
        cv.ellipse(fx, fy, 15, 20, INK)
        cv.ellipse(fx, fy - 2, 12, 17, ORANGE)
    cv.ellipse(146, 524, 20, 15, CREAM)                 # paw pad
    for (tx, ty) in [(124, 500), (146, 494), (168, 500)]:
        cv.ellipse(tx, ty, 7, 9, CREAM)

    # ------------------------------------------------------------- cup
    cupx, cupy = 716, 764
    # floating shadow-glow under cup
    cv.ellipse_soft(cupx, cupy + 150, 150, 40, (255, 170, 90), 0.18)
    # cup body (trapezoid) with outline
    cv.poly([(cupx - 142, cupy - 78), (cupx + 142, cupy - 78),
             (cupx + 104, cupy + 128), (cupx - 104, cupy + 128)], INK)
    cv.poly([(cupx - 134, cupy - 72), (cupx + 134, cupy - 72),
             (cupx + 98, cupy + 120), (cupx - 98, cupy + 120)], RED)
    cv.poly([(cupx - 122, cupy - 6), (cupx + 122, cupy - 6),
             (cupx + 112, cupy + 62), (cupx - 112, cupy + 62)], CREAM)
    cv.poly([(cupx - 134, cupy - 72), (cupx - 84, cupy - 72),
             (cupx - 70, cupy + 120), (cupx - 98, cupy + 120)],
            (240, 110, 92))                              # side light
    draw_text(cv, "RAMEN", cupx, cupy + 28, 7, RED_DARK)
    # broth surface + noodle squiggles
    cv.ellipse(cupx, cupy - 78, 142, 42, INK)
    cv.ellipse(cupx, cupy - 80, 134, 37, BROTH)
    for row in range(3):
        pts = []
        for i in range(25):
            t = i / 24
            pts.append((cupx - 104 + 208 * t,
                        cupy - 92 + row * 16 + 7 * math.sin(t * 18 + row * 2)))
        cv.thick_line(pts, 9, NOODLE)
    # toppings: egg, fish cake, spring onion
    cv.ellipse(cupx - 72, cupy - 88, 34, 20, WHITE)
    cv.ellipse(cupx - 72, cupy - 90, 16, 12, YOLK)
    cv.ellipse(cupx + 78, cupy - 84, 26, 17, WHITE)
    cv.arc(cupx + 78, cupy - 84, 11, 0, math.pi * 1.7, 6, PINK, ry=8)
    for (gx, gy) in [(cupx + 18, cupy - 98), (cupx + 44, cupy - 78),
                     (cupx - 22, cupy - 72), (cupx + 96, cupy - 96)]:
        cv.ring(gx, gy, 9, 7, 4, GREEN)
    # peeled lid floating away, noodle stuck to it
    cv.ellipse(892, 612, 62, 25, INK)
    cv.ellipse(892, 608, 56, 21, (240, 244, 250))
    cv.ellipse(892, 606, 38, 13, RED)
    cv.thick_line([(874, 626), (866, 656), (880, 680), (872, 704)], 8, NOODLE)

    # ------------------------------------------- chopsticks + noodles
    # bundle hanging from chopstick tips into the cup
    for k in range(5):
        pts = []
        for i in range(17):
            t = i / 16
            pts.append((688 + k * 13 + 10 * math.sin(t * 9 + k),
                        606 + 84 * t))
        cv.thick_line(pts, 8, NOODLE_DARK)
        cv.thick_line([(x, y - 2) for (x, y) in pts], 5, NOODLE)
    # the great slurp: strands from cup surface up to the mouth
    for k, off in enumerate([-14, 0, 14]):
        pts = []
        for i in range(33):
            t = i / 32
            x = 660 + (472 - 660) * t + off * (1 - t * 0.6)
            y = 676 + (556 - 676) * t + 34 * math.sin(t * math.pi) \
                + 6 * math.sin(t * 22 + k * 2)
            pts.append((x, y))
        cv.thick_line(pts, 9, NOODLE_DARK)
        cv.thick_line([(x, y - 2) for (x, y) in pts], 6, NOODLE)
    # chopsticks (drawn over noodles, under the glove)
    cv.thick_line([(588, 516), (712, 630)], 13, CHOP)
    cv.thick_line([(618, 500), (740, 612)], 13, (172, 112, 60))
    cv.thick_line([(588, 516), (712, 630)], 5, (196, 142, 84))
    # right glove gripping the sticks
    cv.ellipse(612, 548, 50, 46, INK)
    cv.ellipse(612, 544, 44, 40, ORANGE)
    for (fx, fy) in [(584, 522), (610, 514), (636, 522)]:
        cv.ellipse(fx, fy, 14, 17, INK)
        cv.ellipse(fx, fy - 2, 11, 14, ORANGE)
    cv.arc(612, 552, 26, math.pi * 0.1, math.pi * 0.9, 6, ORANGE_DARK, ry=20)

    # ------------------------------------------ zero-g floating extras
    # broth droplets drifting around the slurp
    for (dx, dy, r) in [(560, 620, 13), (606, 588, 9), (520, 586, 8),
                        (800, 640, 11), (842, 700, 8), (648, 742, 9),
                        (500, 646, 7), (768, 560, 8)]:
        cv.ellipse(dx, dy, r, r, (250, 178, 84))
        cv.ellipse(dx - r * 0.35, dy - r * 0.35, r * 0.32, r * 0.32, WHITE)
    # escaped noodle loop + fish cake + onion rings, top right of helmet
    loop = []
    for i in range(41):
        a = i / 40 * math.pi * 2
        loop.append((912 + 40 * math.cos(a), 756 + 28 * math.sin(a)))
    cv.thick_line(loop, 8, NOODLE_DARK)
    cv.thick_line([(x, y - 2) for (x, y) in loop], 5, NOODLE)
    loop2 = [(x + 3, y + 9) for (x, y) in loop]
    cv.thick_line(loop2, 7, NOODLE_DARK)
    cv.thick_line([(x, y - 2) for (x, y) in loop2], 4, NOODLE)
    cv.ellipse(928, 668, 28, 28, INK)
    cv.ellipse(928, 668, 24, 24, WHITE)
    cv.arc(928, 668, 12, 0, math.pi * 1.7, 7, PINK)
    for (gx, gy) in [(872, 824), (948, 842)]:
        cv.ring(gx, gy, 13, 13, 6, GREEN)
    # steam spheres rising (sideways!) from the cup
    for (sx, sy, r, a) in [(640, 640, 16, 0.35), (596, 668, 12, 0.28),
                           (812, 618, 13, 0.30), (852, 648, 10, 0.24)]:
        cv.ellipse_soft(sx, sy, r, r, WHITE, a)
    # float motion arcs + sparkles in the cabin
    cv.sparkle(120, 330, 16, (255, 226, 150))
    cv.sparkle(930, 800, 14, (255, 226, 150))
    cv.sparkle(150, 920, 12, (190, 225, 255))

    # ------------------------------------------------------ speech bubble
    cv.poly([(196, 168), (300, 262), (150, 196)], INK)
    cv.poly([(192, 162), (288, 252), (152, 190)], WHITE)
    cv.ellipse(192, 116, 166, 74, INK)
    cv.ellipse(192, 112, 158, 67, WHITE)
    draw_text(cv, "SLURP!", 190, 112, 8, INK)


# ------------------------------------------------------------------- PNG
def encode_png(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    cv = Canvas(W, H)
    draw(cv)
    data = encode_png(cv)
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as fh:
            fh.write(data)
    except OSError:
        with open("entry.png", "wb") as fh:
            fh.write(data)


if __name__ == "__main__":
    main()
