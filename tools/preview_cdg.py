#!/usr/bin/env python3
"""
preview_cdg.py - render frames of a .cdg file to PNG, as a CD+G or a CD+EG player
would show them. Handy for checking test discs without burning one.

    python3 tools/preview_cdg.py FILE.cdg OUT_PREFIX [cdg|cdeg] TIME [TIME ...]

Writes OUT_PREFIX-<time>.png for each time in seconds. Follows the behaviour of
Adam Gashlin's cdg-decode (github.com/hcs64/cdg-decode) for the CD+EG parts.
"""
import struct
import sys
import zlib

PPS = 300


class Mem:
    def __init__(self):
        self.px = [[0] * 300 for _ in range(216)]   # stored, unscrolled
        self.border = 0
        self.fx = self.fy = self.ox = self.oy = 0
        self.clut = [(0, 0, 0)] * 16

    def preset(self, c):
        self.px = [[c] * 300 for _ in range(216)]
        self.fx = self.fy = 0

    def font(self, p, xor):
        c0, c1 = p[4] & 15, p[5] & 15
        ch = ((p[4] & 0x30) >> 2) | ((p[5] & 0x30) >> 4)
        if ch not in (0, 1):
            return
        row, col = p[6] & 31, p[7] & 63
        if row >= 18 or col >= 50:
            return
        row, col = (row + self.oy) % 18, (col + self.ox) % 50
        for y in range(12):
            bits = p[8 + y]
            line = self.px[row * 12 + y]
            for x in range(6):
                v = c1 if bits >> (5 - x) & 1 else c0
                if xor:
                    line[col * 6 + x] ^= v
                else:
                    line[col * 6 + x] = v

    def scroll(self, p, preset):
        c = p[4] & 15
        h, v = p[5] & 63, p[6] & 63
        dh = {1: 49, 2: 1}.get(h >> 4, 0)
        self.ox = (self.ox + dh) % 50
        if preset and dh:
            x = (self.ox + (0 if h >> 4 == 1 else 49)) % 50
            for yy in range(216):
                self.px[yy][x * 6:x * 6 + 6] = [c] * 6
        self.fx = min(h & 7, 5)
        dv = {1: 17, 2: 1}.get(v >> 4, 0)
        self.oy = (self.oy + dv) % 18
        if preset and dv:
            r = (self.oy + (0 if v >> 4 == 1 else 17)) % 18
            for yy in range(12):
                self.px[r * 12 + yy] = [c] * 300
        self.fy = min(v & 15, 11)

    def load(self, p, base):
        for i in range(8):
            a, b = p[4 + 2 * i], p[5 + 2 * i]
            self.clut[base + i] = ((a >> 2) & 15, ((a & 3) << 2) | ((b >> 4) & 3), b & 15)

    def exec(self, p):
        i = p[1]
        if i == 1: self.preset(p[4] & 15)
        elif i == 2: self.border = p[4] & 15
        elif i == 6: self.font(p, False)
        elif i == 38: self.font(p, True)
        elif i == 20: self.scroll(p, True)
        elif i == 24: self.scroll(p, False)
        elif i == 30: self.load(p, 0)
        elif i == 31: self.load(p, 8)

    def index(self, X, Y):
        """Index shown at visible pixel (X, Y), 0 <= X < 288, 0 <= Y < 192."""
        y = (self.oy + 1) * 12 + self.fy + Y
        x = (self.ox + 1) * 6 + self.fx + X
        return self.px[y % 216][x % 300]


class Player:
    def __init__(self, eg):
        self.eg = eg
        self.a, self.b = Mem(), Mem()
        self.wm, self.dm = 1, 1           # write primary, display primary
        self.big = [[0, 0, 0] for _ in range(256)]
        self.shown256 = [(0, 0, 0)] * 256

    def run(self, p):
        p = [x & 63 for x in p]
        if p[0] == 9:
            if self.dm == 0:
                if self.wm != 3:
                    return
                if p[1] in (30, 31):
                    base = (p[1] - 30) * 8
                    for i in range(8):
                        a, b = p[4 + 2 * i], p[5 + 2 * i]
                        hi = ((a >> 2) & 15, ((a & 3) << 2) | ((b >> 4) & 3), b & 15)
                        c = self.big[base + i]
                        for k in range(3):
                            c[k] = (c[k] & 3) | (hi[k] << 2)
                    return
                if p[1] in (1, 2, 6, 38, 20, 24):
                    self.a.exec(p)
                if p[1] == 1:
                    self.b.preset(0)
                elif p[1] == 2:
                    self.b.border = 0
                elif p[1] in (20, 24):
                    self.b.exec(p)
            else:
                if self.wm in (1, 3): self.a.exec(p)
                if self.wm in (2, 3): self.b.exec(p)
        elif p[0] == 10 and self.eg:
            i = p[1]
            if i == 3:
                wm, dm = p[4] & 3, (p[4] >> 2) & 3
                if dm == 0 and wm in (1, 2):
                    return
                self.wm, self.dm = wm, dm
                if wm == 3 and dm == 0:
                    self.shown256 = [tuple(c) for c in self.big]
                return
            if self.dm != 0 and i not in (16, 17):
                return
            if i == 6: self.b.font(p, False)
            elif i == 14: self.b.font(p, True)
            elif 16 <= i < 48:
                base = (i - 16) * 8
                if self.dm != 0:
                    if self.wm in (1, 3): self.a.load(p, base)
                    if self.wm in (2, 3): self.b.load(p, base)
                    return
                for k in range(8):
                    a, b = p[4 + 2 * k], p[5 + 2 * k]
                    hi = ((a >> 2) & 15, ((a & 3) << 2) | ((b >> 4) & 3), b & 15)
                    c = self.big[base + k]
                    for j in range(3):
                        c[j] = (c[j] & 3) | (hi[j] << 2)
            elif 48 <= i < 64:
                base = (i - 48) * 16
                for k in range(16):
                    v = p[4 + k]
                    lo = ((v >> 4) & 3, (v >> 2) & 3, v & 3)
                    c = self.big[base + k]
                    for j in range(3):
                        c[j] = (c[j] & 60) | lo[j]

    def frame(self):
        out = []
        if self.eg and self.dm == 0:
            for Y in range(192):
                out.append([tuple(v * 4 + 2 for v in self.shown256[self.a.index(X, Y) | self.b.index(X, Y) << 4]) for X in range(288)])
        else:
            m = self.b if (self.eg and self.dm == 2) else self.a
            for Y in range(192):
                out.append([tuple(v * 17 for v in m.clut[m.index(X, Y)]) for X in range(288)])
        return out


def write_png(path, rows):
    h, w = len(rows), len(rows[0])
    raw = b"".join(b"\0" + bytes(c for px in r for c in px) for r in rows)
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    data = open(sys.argv[1], "rb").read()
    prefix, eg = sys.argv[2], sys.argv[3] == "cdeg"
    times = sorted(float(t) for t in sys.argv[4:])
    pl = Player(eg)
    n = 0
    for t in times:
        end = min(len(data) // 24, round(t * PPS))
        while n < end:
            pl.run(data[n * 24:n * 24 + 24])
            n += 1
        write_png(f"{prefix}-{t:g}.png", pl.frame())


if __name__ == "__main__":
    main()
