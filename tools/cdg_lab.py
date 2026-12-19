"""
cdg_lab.py - building blocks for CD+G experiments: a pack encoder that keeps a model
of player memory, a decoder that renders what a player shows, text, pictures,
palettes and dithering. Used by make_limits_disc.py.

Needs numpy and Pillow.
"""
import math
import os
import struct
import subprocess
import sys
import wave
from collections import deque

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_test_disc import FONT  # noqa: E402

PPS = 300                 # packs per second
W, H = 300, 216           # graphics memory; visible area is 288 x 192 at (6, 12)
VW, VH = 288, 192
RATE = 44100
ZERO = bytes(24)
WEIGHTS = np.array([32, 16, 8, 4, 2, 1], np.int64)


# ---------------------------------------------------------------- packs
def pk(ins, data=(), item=1):
    p = bytearray(24)
    p[0] = 8 | item
    p[1] = ins & 63
    for i, d in enumerate(list(data)[:16]):
        p[4 + i] = int(d) & 63
    return bytes(p)


def memctl_block(dm=1, wm=1):
    """CD+EG players: display and write only the CD+G memory (as make_test_disc)."""
    m = pk(3, [(dm << 2) | wm] * 16, item=2)
    return [m, m, ZERO, ZERO, m, m] + [ZERO] * 8


def rgb4_bytes(c):
    r, g, b = (int(x) for x in c)
    return [(r << 2) | (g >> 2), ((g & 3) << 4) | b]


def clut_pack(pal, half):
    d = []
    for c in pal[half * 8:half * 8 + 8]:
        d += rgb4_bytes(c)
    return pk(30 + half, d)


def clut_packs(pal):
    return [clut_pack(pal, 0), clut_pack(pal, 1)]


def rows_bits(mask):
    return [int(v) for v in (mask.astype(np.int64) * WEIGHTS).sum(1)]


def tp(ins, c0, c1, r, c, rows, ch=0):
    return pk(ins, [(c0 & 15) | (((ch >> 2) & 3) << 4), (c1 & 15) | ((ch & 3) << 4), r, c] + list(rows))


def tile_packs(old, new, r, c, xor_only=False, ch=0):
    """Fewest packs that turn tile (r, c) from `old` into `new` (12x6 arrays)."""
    d = old ^ new
    if not d.any():
        return []
    xs = [tp(38, 0, int(v), r, c, rows_bits(d == v), ch) for v in np.unique(d[d != 0])]
    if xor_only or len(xs) == 1:
        return xs
    vals, counts = np.unique(new, return_counts=True)
    order = [int(v) for v in vals[np.argsort(-counts, kind="stable")]]
    c0 = order[0]
    if len(order) == 1:
        wr = [tp(6, c0, c0, r, c, [0] * 12, ch)]
    else:
        wr = [tp(6, c0, order[1], r, c, rows_bits(new == order[1]), ch)]
        wr += [tp(38, 0, c0 ^ v, r, c, rows_bits(new == v), ch) for v in order[2:]]
    pl = [tp(6, 0, 1, r, c, rows_bits((new & 1) > 0), ch)]
    pl += [tp(38, 0, b, r, c, rows_bits((new & b) > 0), ch) for b in (2, 4, 8) if (new & b).any()]
    return min((wr, pl, xs), key=len)


# ---------------------------------------------------------------- encoder
class Enc:
    """Pack stream plus a model of the player's memory.

    now(packs)    emit at the current slot (after anything fixed there)
    queue(packs)  background work, sent in free slots as time passes
    fix(slot, p)  a pack that must go out at an exact slot (colour-table changes)
    """

    def __init__(self):
        self.out = []
        self.fixed = {}
        self.pending = deque()
        self.mem = np.zeros((H, W), np.uint8)
        self.h = self.v = 0
        self.late = []
        self.notes = []          # (time, freq, dur) for the audio
        self.beeps = []

    @property
    def n(self):
        return len(self.out)

    @property
    def t(self):
        return len(self.out) / PPS

    def _put(self, p):
        while self.n in self.fixed:
            self.out.append(self.fixed.pop(self.n))
        self.out.append(p)

    def now(self, packs):
        for p in packs:
            self._put(p)

    def queue(self, packs):
        self.pending.extend(packs)

    def fix(self, slot, p):
        slot = max(slot, self.n)
        while slot in self.fixed:
            slot += 1
        self.fixed[slot] = p

    def step(self):
        if self.n in self.fixed:
            self.out.append(self.fixed.pop(self.n))
        elif self.pending:
            self.out.append(self.pending.popleft())
        else:
            self.out.append(ZERO)

    def run_until(self, slot):
        while self.n < slot:
            self.step()

    def at(self, t):
        self.run_until(round(t * PPS))

    def drain(self):
        while self.pending:
            self._put(self.pending.popleft())

    def busy_free_slots(self, a, b):
        return sum(1 for s in range(a, b) if s in self.fixed)

    # --- memory operations (applied to the model when generated) ---
    def preset(self, color, copies=4):
        self.mem[:] = color
        return [pk(1, [color, r]) for r in range(copies)]

    def border(self, color):
        return [pk(2, [color])]

    def scroll(self, hcmd=0, hoff=0, vcmd=0, voff=0, color=0, copy=True):
        """hcmd 2 = content moves left 6 px, vcmd 2 = up 12 px. Offsets are fine scroll."""
        if hcmd == 2:
            self.mem = np.roll(self.mem, -6, axis=1)
        elif hcmd == 1:
            self.mem = np.roll(self.mem, 6, axis=1)
        if vcmd == 2:
            self.mem = np.roll(self.mem, -12, axis=0)
        elif vcmd == 1:
            self.mem = np.roll(self.mem, 12, axis=0)
        if not copy:
            raise NotImplementedError
        self.h, self.v = hoff, voff
        return [pk(24, [color, (hcmd << 4) | hoff, (vcmd << 4) | voff])]

    def sync(self, want, rows=range(18), cols=range(50), xor_only=False, ch=0, order=None):
        """Packs that make the model equal `want` in the given tiles (applied to the model)."""
        a = self.mem.reshape(18, 12, 50, 6)
        b = want.reshape(18, 12, 50, 6)
        changed = (a != b).any(axis=(1, 3))
        out = []
        cells = order if order is not None else [(r, c) for r in rows for c in cols]
        for r, c in cells:
            if changed[r, c]:
                old = self.mem[r * 12:r * 12 + 12, c * 6:c * 6 + 6]
                new = want[r * 12:r * 12 + 12, c * 6:c * 6 + 6]
                ps = tile_packs(old, new, r, c, xor_only, ch)
                old[:] = new
                out += ps
        return out


def vis(buf):
    """View of the visible 288x192 area of a 300x216 buffer (no scroll)."""
    return buf[12:204, 6:294]


# ---------------------------------------------------------------- decoder
class Dec:
    def __init__(self):
        self.mem = np.zeros((H, W), np.uint8)
        self.clut = np.zeros((16, 3), np.uint8)
        self.border = 0
        self.h = self.v = 0

    def run(self, p):
        if p[0] & 63 != 9:
            return
        ins = p[1] & 63
        d = [x & 63 for x in p[4:20]]
        if ins == 1:
            self.mem[:] = d[0] & 15
        elif ins == 2:
            self.border = d[0] & 15
        elif ins in (6, 38):
            ch = ((d[0] & 0x30) >> 2) | ((d[1] & 0x30) >> 4)
            if ch > 1:
                return
            r, c = d[2] & 31, d[3] & 63
            if r >= 18 or c >= 50:
                return
            bits = np.array(d[4:16], np.int64)[:, None] & WEIGHTS[None, :]
            tile = np.where(bits > 0, d[1] & 15, d[0] & 15).astype(np.uint8)
            if ins == 6:
                self.mem[r * 12:r * 12 + 12, c * 6:c * 6 + 6] = tile
            else:
                self.mem[r * 12:r * 12 + 12, c * 6:c * 6 + 6] ^= tile
        elif ins in (20, 24):
            col = d[0] & 15
            hc, ho = (d[1] >> 4) & 3, min(d[1] & 7, 5)
            vc, vo = (d[2] >> 4) & 3, min(d[2] & 15, 11)
            if hc == 2:
                self.mem = np.roll(self.mem, -6, axis=1)
                if ins == 20:
                    self.mem[:, -6:] = col
            elif hc == 1:
                self.mem = np.roll(self.mem, 6, axis=1)
                if ins == 20:
                    self.mem[:, :6] = col
            if vc == 2:
                self.mem = np.roll(self.mem, -12, axis=0)
                if ins == 20:
                    self.mem[-12:, :] = col
            elif vc == 1:
                self.mem = np.roll(self.mem, 12, axis=0)
                if ins == 20:
                    self.mem[:12, :] = col
            self.h, self.v = ho, vo
        elif ins in (30, 31):
            base = (ins - 30) * 8
            for i in range(8):
                a, b = d[2 * i], d[2 * i + 1]
                self.clut[base + i] = ((a >> 2) & 15, ((a & 3) << 2) | ((b >> 4) & 3), b & 15)

    def frame(self, overscan=False):
        if overscan:
            img = self.mem
        else:
            img = self.mem[12 + self.v:204 + self.v, 6 + self.h:294 + self.h]
        return (self.clut[img] * 17).astype(np.uint8)


def decode_frames(data, fps=60, overscan=False):
    """Yield (time, rgb frame) at `fps` for a .cdg byte string."""
    d = Dec()
    n = len(data) // 24
    step = PPS / fps
    k = 0
    nxt = 0.0
    for i in range(n):
        while i >= nxt:
            yield k / fps, d.frame(overscan)
            k += 1
            nxt = k * step
        d.run(data[i * 24:i * 24 + 24])


# ---------------------------------------------------------------- text
def text_mask(s, scale=1):
    s = s.upper()
    w = max(1, (len(s) * 6 - 1) * scale)
    m = np.zeros((7 * scale, w), bool)
    for i, ch in enumerate(s):
        rows = FONT.get(ch, FONT['?']).split()
        g = np.array([[b == '1' for b in r] for r in rows])
        g = np.kron(g, np.ones((scale, scale), bool))
        m[:, i * 6 * scale:i * 6 * scale + 5 * scale] |= g
    return m


def dilate(m):
    p = np.pad(m, 1)
    out = np.zeros_like(p)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out |= np.roll(np.roll(p, dy, 0), dx, 1)
    return out


def put_text(buf, s, Y, color, scale=1, X=None, outline=None, origin=(12, 6)):
    """Draw text at visible coordinates (X, Y); centred when X is None."""
    m = text_mask(s, scale)
    if outline is not None:
        o = dilate(m)
        m = np.pad(m, 1)
        if X is not None:
            X -= 1
        Y -= 1
    h, w = m.shape
    if X is None:
        X = (VW - w) // 2
    y0, x0 = origin[0] + Y, origin[1] + X
    region = buf[y0:y0 + h, x0:x0 + w]
    mm = m[:region.shape[0], :region.shape[1]]
    if outline is not None:
        oo = o[:region.shape[0], :region.shape[1]]
        region[oo] = outline
    region[mm] = color
    return buf


# ---------------------------------------------------------------- pictures
def scene(h=VH, w=VW, t=0.0):
    """A synthetic sunset: smooth gradients, a sun, two mountain ridges, water."""
    y, x = np.mgrid[0:h, 0:w].astype(float)
    yn, xn = y / h, x / w
    hz = 0.62
    top = np.array([18, 22, 80.0])
    mid = np.array([170, 70, 120.0])
    low = np.array([255, 170, 70.0])
    k = np.clip(yn / hz, 0, 1)[..., None]
    sky = np.where(k < 0.6, top + (mid - top) * (k / 0.6), mid + (low - mid) * ((k - 0.6) / 0.4))
    sx, sy, sr = 0.68 + 0.02 * math.sin(t), 0.43, 0.11
    dist = np.sqrt(((xn - sx) * w / h) ** 2 + (yn - sy) ** 2)
    glow = np.clip(1 - dist / 0.45, 0, 1)[..., None] ** 2
    img = sky + glow * np.array([90, 60, 10.0])
    img = np.where((dist < sr)[..., None], np.array([255, 235, 150.0]), img)
    r1 = 0.50 + 0.06 * np.sin(xn * 7 + 1) + 0.03 * np.sin(xn * 19)
    r2 = 0.56 + 0.04 * np.sin(xn * 11 + 3) + 0.02 * np.sin(xn * 31 + 1)
    img = np.where((yn > r1)[..., None], np.array([70, 40, 90.0]) + (yn[..., None] - 0.5) * 60, img)
    img = np.where((yn > r2)[..., None], np.array([35, 22, 55.0]), img)
    water = yn > hz
    refl = np.clip(1 - np.abs(xn - sx) * 5, 0, 1) * (np.sin(y * 1.3 + t * 3) > 0.2)
    wat = np.array([20, 30, 70.0]) + (yn[..., None] - hz) * np.array([30, 40, 90.0]) \
        + refl[..., None] * np.array([200, 140, 60.0]) * (1 - (yn[..., None] - hz) * 1.5)
    img = np.where(water[..., None], wat, img)
    return np.clip(img, 0, 255)


def ball_clip(t, h=VH, w=VW):
    """A shaded ball bouncing over a checker floor: a stand-in for an animated GIF/video."""
    y, x = np.mgrid[0:h, 0:w].astype(float)
    fy = 0.68 * h
    sky = np.array([40, 70, 150.0]) + (y / h)[..., None] * np.array([80, 90, 60.0])
    img = sky.copy()
    floor = y > fy
    with np.errstate(divide="ignore", invalid="ignore"):
        zz = np.where(floor, (h * 0.3) / np.maximum(y - fy, 1), 1)
        u = (x - w / 2) * zz / (w / 6)
        vv = zz * 4 + t * 2
    chk = ((np.floor(u) + np.floor(vv)) % 2 == 0)
    fl = np.where(chk[..., None], np.array([230, 230, 210.0]), np.array([60, 120, 60.0]))
    fade = np.clip((y - fy) / (h - fy), 0, 1)[..., None]
    img = np.where(floor[..., None], fl * (0.5 + 0.5 * fade), img)
    r = 0.16 * h
    cx = w * (0.5 + 0.36 * math.sin(2 * math.pi * t / 3.0))
    cy = fy - r - abs(math.sin(math.pi * t / 0.9)) * 0.42 * h
    sh = ((x - cx) / (r * 1.3)) ** 2 + ((y - fy - 0.02 * h) / (r * 0.35)) ** 2 < 1
    img = np.where(sh[..., None], img * 0.45, img)
    dx, dy = (x - cx) / r, (y - cy) / r
    d2 = dx * dx + dy * dy
    inside = d2 < 1
    dz = np.sqrt(np.clip(1 - d2, 0, 1))
    lam = np.clip(-0.5 * dx - 0.6 * dy + 0.62 * dz, 0, 1)
    spec = np.clip(lam, 0, 1) ** 24
    stripe = (np.sin((dx + t * 2) * 6) > 0)
    base = np.where(stripe[..., None], np.array([230, 60, 40.0]), np.array([250, 210, 60.0]))
    ball = base * (0.25 + 0.75 * lam[..., None]) + spec[..., None] * 255
    img = np.where(inside[..., None], ball, img)
    return np.clip(img, 0, 255)


def plasma(t, h=VH, w=VW):
    y, x = np.mgrid[0:h, 0:w].astype(float)
    v = np.sin(x / 16 + t * 3) + np.sin(y / 11 - t * 2) + np.sin((x + y) / 23 + t * 4) \
        + np.sin(np.sqrt((x - w / 2) ** 2 + (y - h / 2) ** 2) / 9 - t * 5)
    a = (v + 4) / 8 * 2 * math.pi
    return np.clip(np.stack([np.sin(a) * 127 + 128, np.sin(a + 2.1) * 127 + 128,
                             np.sin(a + 4.2) * 127 + 128], -1), 0, 255)


# ---------------------------------------------------------------- palettes & dithering
def to4(rgb):
    return tuple(int(max(0, min(15, round(v / 17)))) for v in rgb)


def make_pal(img, n):
    im = Image.fromarray(img.astype(np.uint8)).quantize(colors=n, method=Image.Quantize.MEDIANCUT,
                                                        dither=Image.Dither.NONE)
    pal = np.array(im.getpalette()[:3 * n], float).reshape(-1, 3)
    out = []
    for c in pal:
        q = to4(c)
        if q not in out:
            out.append(q)
    while len(out) < n:
        out.append(out[-1])
    return np.array(out[:n])


def nearest(img, pal4):
    p = pal4.astype(float) * 17
    d = ((img[:, :, None, :] - p[None, None]) ** 2).sum(-1)
    return d.argmin(-1).astype(np.uint8)


BAYER8 = np.array([[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26],
                   [12, 44, 4, 36, 14, 46, 6, 38], [60, 28, 52, 20, 62, 30, 54, 22],
                   [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
                   [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]]) / 64 - 0.5


def spread(pal4):
    p = pal4.astype(float) * 17
    d = np.sqrt(((p[:, None] - p[None]) ** 2).sum(-1))
    d[d == 0] = 1e9
    m = d.min(1)
    m = m[m < 1e8]
    return float(m.mean()) if len(m) else 64.0


def ordered(img, pal4, amount=1.0):
    h, w, _ = img.shape
    thr = np.tile(BAYER8, (h // 8 + 1, w // 8 + 1))[:h, :w]
    return nearest(img + thr[..., None] * spread(pal4) * amount, pal4)


def floyd(img, pal4):
    p = pal4.astype(float) * 17
    a = img.astype(float).copy()
    h, w, _ = a.shape
    out = np.zeros((h, w), np.uint8)
    for y in range(h):
        row = a[y]
        nxt = a[y + 1] if y + 1 < h else None
        for x in range(w):
            old = row[x]
            i = int(((p - old) ** 2).sum(1).argmin())
            out[y, x] = i
            e = old - p[i]
            if x + 1 < w:
                row[x + 1] += e * 0.4375
            if nxt is not None:
                if x > 0:
                    nxt[x - 1] += e * 0.1875
                nxt[x] += e * 0.3125
                if x + 1 < w:
                    nxt[x + 1] += e * 0.0625
    return out


# ---------------------------------------------------------------- audio & files
def write_audio(path_wav, secs, beeps=(), notes=()):
    n = round(secs * RATE)
    data = np.zeros(n, float)
    for b in beeps:
        if isinstance(b, tuple):
            b, f = b
        else:
            f = 880
        s = round(b * RATE)
        k = min(round(0.1 * RATE), n - s)
        if k <= 0:
            continue
        i = np.arange(k)
        env = np.minimum(1, np.minimum(i / 200, (0.1 * RATE - i) / 400))
        data[s:s + k] += 0.18 * env * np.sin(2 * np.pi * f * i / RATE)
    for t0, f, dur in notes:
        s = round(t0 * RATE)
        k = min(round(dur * RATE), n - s)
        if k <= 0:
            continue
        i = np.arange(k)
        env = np.minimum(1, i / 300) * np.exp(-i / (RATE * dur * 0.6))
        tone = np.sin(2 * np.pi * f * i / RATE) + 0.3 * np.sin(4 * np.pi * f * i / RATE)
        data[s:s + k] += 0.16 * env * tone
    pcm = (np.clip(data, -1, 1) * 32000).astype(np.int16)
    st = np.repeat(pcm[:, None], 2, 1)
    with wave.open(path_wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(st.tobytes())


def to_mp3(wav, mp3):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-codec:a", "libmp3lame",
                    "-b:a", "128k", mp3], check=True)
