#!/usr/bin/env python3
"""One image: a cat who definitely didn't touch the sofa.

Draws a flat comic scene with pure Python stdlib only (own PNG encoder
via zlib/struct, own raster primitives, 2x supersampling) and writes
/output/entry.png. Deterministic: same bytes on every run.
"""

import math
import os
import struct
import zlib

W, H = 1024, 768
SS = 2  # supersampling factor for smooth edges


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w * SS, h * SS
        self.buf = bytearray(self.w * self.h * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        row = y * self.w * 3
        self.buf[row + x0 * 3: row + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        x0, y0 = round(x * SS), round(y * SS)
        x1, y1 = round((x + w) * SS) - 1, round((y + h) * SS) - 1
        for yy in range(y0, y1 + 1):
            self._span(yy, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(math.ceil(cy - ry), math.floor(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, math.ceil(cx - dx), math.floor(cx + dx), color)

    def polygon(self, pts, color):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(math.ceil(min(ys)), math.floor(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, math.ceil(nodes[i]), math.floor(nodes[i + 1]), color)

    def rounded_rect(self, x, y, w, h, r, color):
        for yy in range(math.ceil(y * SS), math.floor((y + h) * SS)):
            fy = yy / SS
            inset = 0.0
            if fy < y + r:
                d = (y + r) - fy
                inset = r - math.sqrt(max(0.0, r * r - d * d))
            elif fy > y + h - r:
                d = fy - (y + h - r)
                inset = r - math.sqrt(max(0.0, r * r - d * d))
            self._span(yy, math.ceil((x + inset) * SS),
                       math.floor((x + w - inset) * SS), color)

    def line(self, x0, y0, x1, y1, width, color):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist * SS / 2))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                         width / 2, width / 2, color)

    def polyline(self, pts, width, color):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, tilt=0.0):
        pts = []
        steps = 64
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            px, py = rx * math.cos(a), ry * math.sin(a)
            ct, st = math.cos(tilt), math.sin(tilt)
            pts.append((cx + px * ct - py * st, cy + px * st + py * ct))
        self.polyline(pts, width, color)

    def downscale(self):
        out = bytearray(W * H * 3)
        sw = self.w * 3
        for y in range(H):
            r0 = (2 * y) * sw
            r1 = r0 + sw
            orow = y * W * 3
            for x in range(W):
                i = x * 6
                o = orow + x * 3
                for c in range(3):
                    out[o + c] = (self.buf[r0 + i + c] + self.buf[r0 + i + 3 + c]
                                  + self.buf[r1 + i + c] + self.buf[r1 + i + 3 + c]) // 4
        return bytes(out)


def write_png(path, pixels):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


# Palette
WALL = (243, 226, 199)
WALL_D = (232, 211, 178)
FLOOR = (176, 122, 79)
FLOOR_D = (150, 100, 62)
INK = (74, 48, 36)
SOFA = (38, 116, 130)
SOFA_L = (56, 140, 154)
SOFA_D = (27, 88, 100)
SOFA_XD = (18, 64, 74)
CREAM = (250, 240, 214)
STUFF = (255, 252, 240)
STUFF_D = (214, 205, 184)
CAT = (240, 146, 52)
CAT_D = (203, 105, 32)
CAT_XD = (160, 76, 26)
PINK = (244, 150, 150)
GOLD = (250, 196, 60)
RUG = (178, 74, 66)
RUG_D = (146, 54, 50)
MUSTARD = (232, 176, 66)


def stuffing_puff(c, cx, cy, r):
    # irregular cluster of small blobs so it reads as cotton wadding,
    # not as a smooth ball
    blobs = ((0, 0.18, 0.72), (-0.52, 0.05, 0.5), (0.52, 0.02, 0.52),
             (-0.28, -0.34, 0.48), (0.3, -0.36, 0.5), (0, -0.12, 0.55))
    for dx, dy, rr in blobs:
        c.ellipse(cx + dx * r, cy + dy * r + 3, rr * r, rr * r * 0.8, STUFF_D)
    for dx, dy, rr in blobs:
        c.ellipse(cx + dx * r, cy + dy * r, rr * r, rr * r * 0.8, STUFF)
    c.arc(cx - r * 0.2, cy + r * 0.05, r * 0.34, r * 0.24,
          math.radians(20), math.radians(160), 2.5, STUFF_D)
    c.arc(cx + r * 0.34, cy - r * 0.18, r * 0.26, r * 0.18,
          math.radians(20), math.radians(160), 2.5, STUFF_D)


def fur_tuft(c, cx, cy, s, color=CAT):
    # wispy hairs fanning up and out from one base point, like a small
    # clump of shed fur caught mid-drift
    for dx, dy, bend in ((-1.0, -0.55, -0.3), (-0.55, -1.0, -0.2),
                         (0.0, -1.15, 0.05), (0.55, -0.95, 0.25),
                         (1.0, -0.5, 0.35), (0.75, 0.25, 0.3)):
        c.polyline([(cx, cy),
                    (cx + dx * s * 0.55, cy + dy * s * 0.6),
                    (cx + (dx + bend) * s, cy + dy * s)], 2.6, color)


def claw_slash(c, x, y, length, angle_deg):
    # a tapered, slightly jagged tear: dark slit with pale frayed edges,
    # widest in the middle, pointed at both ends
    a = math.radians(angle_deg)
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux
    pts_l, pts_r = [], []
    for i in range(7):
        t = i / 6
        wdt = 6.5 * math.sin(math.pi * t) + (1.5 if i % 2 else -1.0)
        mx, my = x + length * t * ux, y + length * t * uy
        pts_l.append((mx + px * wdt, my + py * wdt))
        pts_r.append((mx - px * wdt, my - py * wdt))
    c.polygon(pts_l + pts_r[::-1], CREAM)
    c.line(x + 6 * ux, y + 6 * uy, x + (length - 6) * ux,
           y + (length - 6) * uy, 3.5, SOFA_XD)
    # frayed threads at the end of the tear
    x1, y1 = x + length * ux, y + length * uy
    for d in (-16, 0, 16):
        aa = a + math.radians(d)
        c.line(x1, y1, x1 + 13 * math.cos(aa), y1 + 13 * math.sin(aa), 2.2, CREAM)


def paw_print(c, cx, cy, s, angle):
    ca, sa = math.cos(angle), math.sin(angle)
    def rot(dx, dy):
        return cx + dx * ca - dy * sa, cy + dx * sa + dy * ca
    px, py = rot(0, 4 * s)
    c.ellipse(px, py, 11 * s, 8 * s, (210, 170, 128))
    for dx in (-13, -4.5, 4.5, 13):
        px, py = rot(dx * s, -8 * s)
        c.ellipse(px, py, 4.4 * s, 5.6 * s, (210, 170, 128))


def draw():
    c = Canvas(W, H)

    # --- room ---
    c.rect(0, 0, W, 545, WALL)
    for i in range(9):  # soft wallpaper stripes
        if i % 2 == 0:
            c.rect(i * 128, 0, 64, 545, WALL_D)
    c.rect(0, 545, W, H - 545, FLOOR)
    for i in range(5):
        c.line(0, 585 + i * 46, W, 585 + i * 46, 3, FLOOR_D)
    for x in (140, 420, 700, 920):
        c.line(x, 545, x - 60, H, 3, FLOOR_D)
    c.rect(0, 528, W, 18, (250, 244, 228))  # baseboard
    c.line(0, 528, W, 528, 3, (205, 188, 158))

    # crooked picture frame, knocked askew
    frame = [(96, 84), (272, 62), (286, 186), (110, 208)]
    c.polygon([(x + 5, y + 7) for x, y in frame], (120, 92, 60))
    c.polygon(frame, (146, 104, 62))
    inner = [(112, 98), (258, 78), (270, 172), (124, 192)]
    c.polygon(inner, (168, 205, 220))
    c.ellipse(222, 112, 20, 20, GOLD)                      # sun in the picture
    c.polygon([(118, 188), (180, 128), (238, 182), (268, 168), (266, 190)],
              (110, 168, 110))                              # hills

    # rug
    c.ellipse(470, 690, 450, 74, RUG_D)
    c.ellipse(470, 688, 428, 66, RUG)
    c.ellipse(470, 688, 368, 52, (196, 96, 84))

    # --- sofa ---
    c.ellipse(385, 648, 340, 34, (140, 92, 58))            # shadow
    for lx in (105, 620):                                  # legs
        c.polygon([(lx, 600), (lx + 26, 600), (lx + 20, 648), (lx + 4, 648)],
                  (110, 74, 44))
    c.rounded_rect(66, 248, 578, 312, 48, INK)             # outline
    c.rounded_rect(72, 254, 566, 300, 44, SOFA)            # back
    # back cushions
    c.rounded_rect(112, 284, 232, 196, 30, SOFA_D)
    c.rounded_rect(118, 290, 220, 184, 27, SOFA_L)
    c.rounded_rect(364, 284, 232, 196, 30, SOFA_D)
    c.rounded_rect(370, 290, 220, 184, 27, SOFA_L)
    c.ellipse(150, 330, 8, 8, SOFA_D)                      # one surviving tuft button
    # seat base + cushions
    c.rounded_rect(72, 498, 566, 108, 26, SOFA)
    c.rounded_rect(108, 466, 240, 74, 22, SOFA_D)
    c.rounded_rect(114, 472, 228, 62, 19, SOFA_L)
    c.rounded_rect(364, 466, 240, 74, 22, SOFA_D)
    c.rounded_rect(370, 472, 228, 62, 19, SOFA_L)
    # arms
    c.rounded_rect(40, 372, 104, 238, 36, INK)
    c.rounded_rect(46, 378, 92, 226, 32, SOFA)
    c.ellipse(92, 392, 46, 26, SOFA_L)
    c.rounded_rect(572, 372, 116, 238, 36, INK)
    c.rounded_rect(578, 378, 104, 226, 32, SOFA)
    c.ellipse(630, 392, 52, 26, SOFA_L)

    # cat-shaped dent pressed into the left back cushion, full of fur:
    # a darker sitting-cat silhouette sunk into the upholstery
    dent = SOFA_D
    c.ellipse(228, 418, 56, 58, dent)                      # body
    c.ellipse(228, 348, 42, 38, dent)                      # head
    c.polygon([(196, 330), (200, 296), (222, 322)], dent)  # ears
    c.polygon([(260, 330), (256, 296), (234, 322)], dent)
    c.arc(228, 462, 62, 20, math.radians(15), math.radians(165), 15, dent)
    c.ellipse(228, 506, 78, 22, dent)                      # seat hollow too
    fur_tuft(c, 204, 396, 14)
    fur_tuft(c, 248, 440, 13)
    fur_tuft(c, 226, 500, 12)

    # the big tear in the right back cushion: stuffing bursting out
    tear = [(428, 338), (462, 316), (492, 340), (530, 330), (548, 376),
            (524, 402), (540, 436), (486, 452), (452, 434), (418, 446),
            (410, 398), (396, 368)]
    c.polygon(tear, SOFA_XD)
    for cx, cy, r in ((452, 352, 34), (508, 340, 30), (486, 396, 38),
                      (440, 412, 28), (528, 402, 26), (478, 448, 24)):
        stuffing_puff(c, cx, cy, r)
    # claw slashes across cushion and right armrest
    for i in range(4):
        claw_slash(c, 396 + i * 24, 456 - i * 5, 78, -36)
    for i in range(4):
        claw_slash(c, 600 + i * 19, 452, 96, 72)
    stuffing_puff(c, 640, 448, 20)
    stuffing_puff(c, 612, 560, 16)
    # hanging loose threads
    c.polyline([(548, 420), (560, 462), (550, 498)], 3, CREAM)
    c.polyline([(660, 520), (676, 556), (664, 590)], 3, CREAM)
    # fur all over the sofa
    for cx, cy, s in ((160, 330, 14), (300, 440, 12), (396, 300, 12),
                      (92, 470, 13), (520, 512, 13), (150, 520, 11)):
        fur_tuft(c, cx, cy, s)

    # toppled cushion on the floor, torn, stuffing spilling: a plump
    # rotated superellipse so it reads as a cushion, not a board
    def cushion_pts(cx, cy, rx, ry, tilt, scale=1.0):
        pts = []
        for i in range(40):
            a = 2 * math.pi * i / 40
            ca, sa = math.cos(a), math.sin(a)
            px = rx * scale * math.copysign(abs(ca) ** 0.55, ca)
            py = ry * scale * math.copysign(abs(sa) ** 0.55, sa)
            ct, st = math.cos(tilt), math.sin(tilt)
            pts.append((cx + px * ct - py * st, cy + px * st + py * ct))
        return pts

    tilt = math.radians(-13)
    c.polygon(cushion_pts(258, 690, 112, 58, tilt), INK)
    c.polygon(cushion_pts(258, 686, 108, 55, tilt), (198, 140, 44))
    c.polygon(cushion_pts(258, 674, 108, 55, tilt), MUSTARD)
    c.polyline(cushion_pts(258, 674, 90, 42, tilt) +
               [cushion_pts(258, 674, 90, 42, tilt)[0]], 4, (198, 140, 44))
    c.ellipse(258, 674, 9, 7, (198, 140, 44))              # cushion button
    for i in range(3):
        claw_slash(c, 196 + i * 36, 706 - i * 10, 62, -28)
    stuffing_puff(c, 330, 700, 24)
    stuffing_puff(c, 368, 716, 18)
    stuffing_puff(c, 292, 722, 15)
    fur_tuft(c, 240, 652, 14)

    # dusty paw prints leading away from the sofa toward the cat
    paw_print(c, 520, 700, 1.0, 0.5)
    paw_print(c, 596, 726, 1.0, 0.9)
    paw_print(c, 676, 706, 1.0, 0.4)
    # drifting fur in the air
    for cx, cy, s in ((330, 220, 13), (540, 196, 11), (660, 268, 12),
                      (452, 150, 10), (716, 150, 11)):
        fur_tuft(c, cx, cy, s, CAT_D)

    # --- the cat, sitting primly beside the wreckage ---
    cx = 828
    c.ellipse(cx, 716, 128, 26, (140, 92, 58))             # shadow
    # body
    c.ellipse(cx, 588, 112, 138, INK)
    c.ellipse(cx, 586, 106, 132, CAT)
    c.ellipse(cx - 84, 664, 44, 52, INK)                   # haunches
    c.ellipse(cx - 82, 662, 39, 47, CAT)
    c.ellipse(cx + 84, 664, 44, 52, INK)
    c.ellipse(cx + 82, 662, 39, 47, CAT)
    c.ellipse(cx, 606, 60, 92, CREAM)                      # chest bib
    for i in range(3):                                     # flank stripes
        c.line(cx - 96, 540 + i * 34, cx - 66, 552 + i * 34, 9, CAT_D)
        c.line(cx + 96, 540 + i * 34, cx + 66, 552 + i * 34, 9, CAT_D)
    # tail curled neatly around the front of the haunches, tip cream
    c.arc(cx, 672, 122, 42, math.radians(160), math.radians(385), 32, INK)
    c.arc(cx, 672, 122, 42, math.radians(160), math.radians(385), 25, CAT)
    for a in (205, 245, 285, 325):
        t = math.radians(a)
        px, py = cx + 122 * math.cos(t), 672 + 42 * math.sin(t)
        c.line(px, py - 9, px, py + 9, 8, CAT_D)
    tip_a = math.radians(383)
    c.ellipse(cx + 122 * math.cos(tip_a), 672 + 42 * math.sin(tip_a),
              19, 14, CREAM)
    # both front legs straight, paws together: the picture of innocence
    for lx in (cx - 58, cx + 16):
        c.rounded_rect(lx, 566, 42, 128, 20, INK)
        c.rounded_rect(lx + 4, 570, 34, 120, 17, CAT)
        c.ellipse(lx + 21, 696, 30, 17, INK)
        c.ellipse(lx + 21, 694, 26, 14, CREAM)
        c.line(lx + 12, 686, lx + 12, 700, 3, CAT_XD)
        c.line(lx + 28, 686, lx + 28, 700, 3, CAT_XD)
    # except the left paw still has sofa stuffing stuck all over it
    stuffing_puff(c, cx - 44, 678, 17)
    stuffing_puff(c, cx - 66, 692, 12)
    c.polyline([(cx - 52, 690), (cx - 64, 712), (cx - 54, 728)], 2.5, CREAM)

    # ears
    c.polygon([(cx - 96, 338), (cx - 82, 232), (cx - 18, 302)], INK)
    c.polygon([(cx - 88, 330), (cx - 78, 248), (cx - 28, 300)], CAT)
    c.polygon([(cx - 76, 318), (cx - 70, 270), (cx - 42, 300)], PINK)
    c.polygon([(cx + 96, 338), (cx + 82, 232), (cx + 18, 302)], INK)
    c.polygon([(cx + 88, 330), (cx + 78, 248), (cx + 28, 300)], CAT)
    c.polygon([(cx + 76, 318), (cx + 70, 270), (cx + 42, 300)], PINK)
    # head
    c.ellipse(cx, 388, 122, 106, INK)
    c.ellipse(cx, 386, 116, 100, CAT)
    c.ellipse(cx, 428, 62, 46, CREAM)                      # muzzle
    for dx in (-34, 0, 34):                                # forehead stripes
        c.line(cx + dx, 300, cx + dx, 332, 9, CAT_D)
    c.line(cx - 108, 372, cx - 82, 380, 8, CAT_D)          # cheek stripes
    c.line(cx + 108, 372, cx + 82, 380, 8, CAT_D)
    # huge innocent eyes, straight at the viewer
    for ex in (cx - 48, cx + 48):
        c.ellipse(ex, 384, 31, 40, INK)
        c.ellipse(ex, 384, 28, 37, (255, 255, 255))
        c.ellipse(ex, 390, 19, 27, (64, 140, 92))
        c.ellipse(ex, 392, 12, 20, (30, 24, 20))
        c.ellipse(ex - 7, 376, 7, 9, (255, 255, 255))
        c.ellipse(ex + 6, 400, 4, 5, (255, 255, 255))
    # raised brows: who, me?
    c.arc(cx - 48, 344, 30, 14, math.radians(200), math.radians(340), 6, CAT_XD)
    c.arc(cx + 48, 344, 30, 14, math.radians(200), math.radians(340), 6, CAT_XD)
    # nose and tiny innocent mouth
    c.polygon([(cx - 11, 422), (cx + 11, 422), (cx, 436)], (226, 110, 120))
    c.arc(cx - 12, 436, 12, 9, math.radians(15), math.radians(165), 4, INK)
    c.arc(cx + 12, 436, 12, 9, math.radians(15), math.radians(165), 4, INK)
    c.ellipse(cx - 82, 424, 20, 12, PINK)                  # blush
    c.ellipse(cx + 82, 424, 20, 12, PINK)
    for sgn in (-1, 1):                                    # whiskers
        for dy, tilt in ((-8, -14), (2, 0), (12, 14)):
            c.line(cx + sgn * 52, 424 + dy, cx + sgn * 128, 424 + dy + tilt,
                   3, (120, 92, 70))
    # a tuft of sofa stuffing perched on the head, unnoticed
    stuffing_puff(c, cx + 60, 294, 13)
    # halo, slightly tilted, sparkles around it
    c.arc(cx, 196, 80, 20, 0, math.radians(360), 13, (196, 140, 30),
          tilt=math.radians(-6))
    c.arc(cx, 196, 80, 20, 0, math.radians(360), 9, GOLD,
          tilt=math.radians(-6))
    for sx, sy, s in ((cx - 118, 168, 15), (cx + 122, 150, 12),
                      (cx + 96, 226, 10)):
        c.polygon([(sx, sy - s), (sx + s * 0.28, sy - s * 0.28), (sx + s, sy),
                   (sx + s * 0.28, sy + s * 0.28), (sx, sy + s),
                   (sx - s * 0.28, sy + s * 0.28), (sx - s, sy),
                   (sx - s * 0.28, sy - s * 0.28)], GOLD)

    return c


def main():
    canvas = draw()
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png", canvas.downscale())


if __name__ == "__main__":
    main()
