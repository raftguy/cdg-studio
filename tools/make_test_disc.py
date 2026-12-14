#!/usr/bin/env python3
"""
make_test_disc.py - build a 3-track test disc that shows what your karaoke
player can do beyond plain CD+G drawing.

    python3 tools/make_test_disc.py OUTPUT_DIR

Writes three .cdg + .wav pairs (standard library only, no downloads):

  1 CD+EG check.     A CD+G-only player shows "CD+G ONLY" and 16 color bars.
                     A CD+EG player (Sega Saturn, Victor VS-G2/G3, Sony CDP-K2EG
                     and a few others) shows "CD+EG WORKS" and 224 color squares.
  2 Instant flips.   A new page every 1.5 seconds, on the beep. Each page is drawn
                     out of sight first, then shown with one color-table change.
                     It should snap in whole. If it draws in, or flickers, your
                     player applies color changes late.
  3 Smooth scroll.   Lines glide up one pixel at a time. If they jump 12 pixels
                     at a time, the player ignores fine scrolling.

All three are made of standard CD+G instructions (track 1 adds the CD+EG ones,
which CD+G players skip), so nothing here can upset a player.

To burn: convert the .wav files to .mp3 (or use them as they are with
mp3g2toc.py, which reads anything ffmpeg can), keep each .cdg next to its audio
with the same name, and burn like any other songs.
"""
import math
import os
import struct
import sys
import wave

PPS = 300                 # CD+G packs per second (75 sectors x 4)
W, H = 300, 216           # full graphics memory; 288 x 192 of it is visible
RATE = 44100

# ---------- 5x7 font (just the characters the test screens use) ----------
FONT = {
 'A':"01110 10001 10001 11111 10001 10001 10001", 'B':"11110 10001 10001 11110 10001 10001 11110",
 'C':"01110 10001 10000 10000 10000 10001 01110", 'D':"11110 10001 10001 10001 10001 10001 11110",
 'E':"11111 10000 10000 11110 10000 10000 11111", 'F':"11111 10000 10000 11110 10000 10000 10000",
 'G':"01110 10001 10000 10111 10001 10001 01111", 'H':"10001 10001 10001 11111 10001 10001 10001",
 'I':"01110 00100 00100 00100 00100 00100 01110", 'J':"00111 00010 00010 00010 00010 10010 01100",
 'K':"10001 10010 10100 11000 10100 10010 10001", 'L':"10000 10000 10000 10000 10000 10000 11111",
 'M':"10001 11011 10101 10101 10001 10001 10001", 'N':"10001 11001 10101 10011 10001 10001 10001",
 'O':"01110 10001 10001 10001 10001 10001 01110", 'P':"11110 10001 10001 11110 10000 10000 10000",
 'Q':"01110 10001 10001 10001 10101 10010 01101", 'R':"11110 10001 10001 11110 10100 10010 10001",
 'S':"01111 10000 10000 01110 00001 00001 11110", 'T':"11111 00100 00100 00100 00100 00100 00100",
 'U':"10001 10001 10001 10001 10001 10001 01110", 'V':"10001 10001 10001 10001 10001 01010 00100",
 'W':"10001 10001 10001 10101 10101 10101 01010", 'X':"10001 10001 01010 00100 01010 10001 10001",
 'Y':"10001 10001 01010 00100 00100 00100 00100", 'Z':"11111 00001 00010 00100 01000 10000 11111",
 '0':"01110 10001 10011 10101 11001 10001 01110", '1':"00100 01100 00100 00100 00100 00100 01110",
 '2':"01110 10001 00001 00010 00100 01000 11111", '3':"11111 00010 00100 00010 00001 10001 01110",
 '4':"00010 00110 01010 10010 11111 00010 00010", '5':"11111 10000 11110 00001 00001 10001 01110",
 '6':"00110 01000 10000 11110 10001 10001 01110", '7':"11111 00001 00010 00100 01000 01000 01000",
 '8':"01110 10001 10001 01110 10001 10001 01110", '9':"01110 10001 10001 01111 00001 00010 01100",
 ' ':"00000 00000 00000 00000 00000 00000 00000", '!':"00100 00100 00100 00100 00100 00000 00100",
 '.':"00000 00000 00000 00000 00000 01100 01100", ',':"00000 00000 00000 00000 01100 00100 01000",
 '+':"00000 00100 00100 11111 00100 00100 00000", '-':"00000 00000 00000 11111 00000 00000 00000",
 ':':"00000 01100 01100 00000 01100 01100 00000", "'":"00100 00100 01000 00000 00000 00000 00000",
 '(':"00010 00100 01000 01000 01000 00100 00010", ')':"01000 00100 00010 00010 00010 00100 01000",
 '/':"00001 00010 00010 00100 01000 01000 10000", '?':"01110 10001 00001 00010 00100 00000 00100",
}


def text_width(s, scale):
    return (len(s) * 6 - 1) * scale


def draw_text(buf, s, y, color, scale=1, x=None):
    """Draw text into a W*H index buffer; centered when x is None."""
    if x is None:
        x = (W - text_width(s, scale)) // 2
    for ch in s.upper():
        rows = FONT[ch].split()
        for gy, row in enumerate(rows):
            for gx, bit in enumerate(row):
                if bit == '1':
                    for dy in range(scale):
                        for dx in range(scale):
                            px, py = x + gx * scale + dx, y + gy * scale + dy
                            if 0 <= px < W and 0 <= py < H:
                                buf[py * W + px] = color
        x += 6 * scale


# ---------- packs ----------
def pack(item, ins, data=()):
    p = bytearray(24)
    p[0] = 8 | item            # mode 1 (graphics), item 1 = CD+G, item 2 = CD+EG
    p[1] = ins & 63
    for i, d in enumerate(data[:16]):
        p[4 + i] = d & 63
    return bytes(p)


ZERO = bytes(24)


def rgb4(c):
    r, g, b = c
    return [(r << 2) | (g >> 2), ((g & 3) << 4) | b]


def clut16(colors):
    """Two ITEM-1 packs (instructions 30, 31): sixteen 4-bit-per-channel colors."""
    out = []
    for half in (0, 1):
        d = []
        for c in colors[half * 8:half * 8 + 8]:
            d += rgb4(c)
        out.append(pack(1, 30 + half, d))
    return out


def clut256(colors6):
    """48 ITEM-2 packs: 32 'main' (upper 4 bits) then 16 'additional' (lower 2 bits)."""
    out = []
    for g in range(32):
        d = []
        for r, gg, b in colors6[g * 8:g * 8 + 8]:
            d += rgb4((r >> 2, gg >> 2, b >> 2))
        out.append(pack(2, 16 + g, d))
    for g in range(16):
        d = [((r & 3) << 4) | ((gg & 3) << 2) | (b & 3) for r, gg, b in colors6[g * 16:g * 16 + 16]]
        out.append(pack(2, 48 + g, d))
    return out


def memctl(dm, wm):
    """CD+EG memory control (ITEM-2, instruction 3). Every data symbol carries the
    mode, because players read different ones (the Saturn reads symbol 4)."""
    return pack(2, 3, [(dm << 2) | wm] * 16)


def memctl_block(dm, wm):
    m = memctl(dm, wm)
    return [m, m, ZERO, ZERO, m, m] + [ZERO] * 8


def preset(color):
    return [pack(1, 1, [color, r]) for r in range(16)]


def tile_rows(buf, row, col, color):
    rows = []
    for y in range(12):
        v = 0
        o = (row * 12 + y) * W + col * 6
        for x in range(6):
            v = (v << 1) | (1 if buf[o + x] == color else 0)
        rows.append(v)
    return rows


def tile_packs(new, old, row, col, item=1):
    """Packs that turn tile (row, col) from `old` into `new`: one write with the two
    most common colors, then one XOR per remaining color. None if unchanged."""
    px = [new[(row * 12 + y) * W + col * 6 + x] for y in range(12) for x in range(6)]
    if old is not None and px == [old[(row * 12 + y) * W + col * 6 + x] for y in range(12) for x in range(6)]:
        return []
    counts = {}
    for v in px:
        counts[v] = counts.get(v, 0) + 1
    cs = sorted(counts, key=lambda c: -counts[c])
    c0 = cs[0]
    c1 = cs[1] if len(cs) > 1 else c0
    write_ins, xor_ins = (6, 38) if item == 1 else (6, 14)
    out = [pack(item, write_ins, [c0, c1, row, col] + (tile_rows(new, row, col, c1) if len(cs) > 1 else [0] * 12))]
    for c in cs[2:]:
        out.append(pack(item, xor_ins, [0, c0 ^ c, row, col] + tile_rows(new, row, col, c)))
    return out


def xor_packs(new, old, row, col):
    """Packs that change tile (row, col) from `old` to `new` with XOR only, one per
    distinct change. Bits that are the same in old and new are never touched, so a
    plane that is on screen does not flicker while a hidden plane is drawn."""
    deltas = {}
    for y in range(12):
        for x in range(6):
            i = (row * 12 + y) * W + col * 6 + x
            d = old[i] ^ new[i]
            if d:
                deltas.setdefault(d, [0] * 12)[y] |= 1 << (5 - x)
    return [pack(1, 38, [0, d, row, col] + rows) for d, rows in sorted(deltas.items())]


class Stream:
    def __init__(self):
        self.packs = []

    @property
    def t(self):
        return len(self.packs) / PPS

    def put(self, packs):
        self.packs.extend(packs)

    def fill(self, t, queue):
        """Send waiting packs from `queue` in the free slots before time t."""
        n = round(t * PPS)
        while queue and len(self.packs) < n:
            self.packs.append(queue.pop(0))
        self.until(t)

    def until(self, t):
        n = round(t * PPS)
        if len(self.packs) > n:
            raise RuntimeError(f"ran {len(self.packs) - n} packs past {t:.2f}s")
        self.packs.extend([ZERO] * (n - len(self.packs)))

    def bytes(self):
        return b"".join(self.packs)


def hsv(h, s, v):
    i = int(h * 6) % 6
    f = h * 6 - int(h * 6)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    return [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i]


def to_bits(c, bits):
    m = (1 << bits) - 1
    return tuple(max(0, min(m, round(x * m))) for x in c)


# ---------- track 1: CD+EG check ----------
def track_cdeg(secs=30):
    s = Stream()
    # CD+G layer (primary memory): 0 = navy, 1 = white, 2-15 = rainbow
    pal16 = [(0, 0, 6), (15, 15, 15)] + [to_bits(hsv(i / 14, 1, 1), 4) for i in range(14)]
    # CD+EG palette: index = primary | secondary << 4
    BG_EG = (10, 0, 22)          # deep purple, so the two modes are easy to tell apart
    pal256 = []
    for idx in range(256):
        p, q = idx & 15, idx >> 4
        if q == 0:
            pal256.append(BG_EG)                   # hides the CD+G-only message
        elif q == 15:
            pal256.append((63, 63, 63))            # the CD+EG message
        else:
            pal256.append(to_bits(hsv(p / 16, 1 - max(0, q - 9) / 6, 0.2 + 0.8 * min(q, 9) / 9), 6))

    prim = [0] * (W * H)
    sec = [0] * (W * H)
    # Primary: message and 16 color bars (3 tiles wide each) in tile rows 10-16.
    draw_text(prim, "CD+G ONLY", 30, 1, 4)
    draw_text(prim, "THIS PLAYER SHOWS 16 COLORS", 78, 1, 1)
    draw_text(prim, "AND SKIPS CD+EG", 92, 1, 1)
    # Secondary: the CD+EG message in the same place, and swatch rows.
    draw_text(sec, "CD+EG WORKS", 30, 15, 3)
    draw_text(sec, "224 DIFFERENT COLORS BELOW", 72, 15, 1)
    draw_text(sec, "(16 ON A CD+G PLAYER)", 86, 15, 1)
    for y in range(120, 204):
        for x in range(6, 294):
            prim[y * W + x] = (x - 6) // 18
            sec[y * W + x] = 1 + (y - 120) // 6

    def header():
        out = memctl_block(0, 3)                   # 256-color display, write both memories
        out += [pack(1, 24, [0, 0, 0])]            # scroll reset
        out += clut16(pal16)
        out += [pack(1, 2, [0])]
        out += preset(0)
        out += clut256(pal256)
        out += [memctl(0, 3), memctl(0, 3)]        # makes the new 256-color table take effect
        return out

    s.put(tone_marker())
    s.put(header())
    for row in range(1, 17):
        for col in range(1, 49):
            s.put(tile_packs(prim, [0] * (W * H), row, col, 1))
            s.put(tile_packs(sec, [0] * (W * H), row, col, 2))
    # Repeat the palettes and mode every 5 s, so a player that joins late still shows it.
    t = 5
    while t < secs - 1:
        s.until(t)
        s.put(clut16(pal16) + clut256(pal256) + [memctl(0, 3), memctl(0, 3)])
        t += 5
    s.until(secs)
    return s, [0.0]


def tone_marker():
    return []   # graphics side of the start marker: nothing to draw


# ---------- track 2: instant page flips ----------
def track_flips(pages=18, every=1.5, lead=3.0):
    s = Stream()
    colors = [(0, 0, 7), (15, 15, 15), (15, 13, 0), (0, 0, 0)]   # bg, text, gold, black
    show = {0: [colors[i >> 2] for i in range(16)],              # plane A = bits 2-3
            1: [colors[i & 3] for i in range(16)]}               # plane B = bits 0-1

    def page(n):
        b = [0] * (W * H)
        draw_text(b, f"PAGE {n}", 40, 2, 5)
        draw_text(b, "EACH PAGE SHOULD SNAP IN WHOLE", 110, 1, 1)
        draw_text(b, "ON THE BEEP, WITH NO DRAWING IN", 124, 1, 1)
        for k in range(pages):        # a row of dots, one lit per page
            x0 = 150 - pages * 7 + k * 14
            for y in range(160, 170):
                for x in range(x0, x0 + 10):
                    b[y * W + x] = 2 if k < n else 1
        return b

    s.put(memctl_block(1, 1))         # CD+EG players: show and write only the CD+G memory
    s.put([pack(1, 24, [0, 0, 0])])
    s.put(clut16(show[1]) + [pack(1, 2, [0])] + preset(0))   # start on the empty plane
    model = [0] * (W * H)
    flips = []
    for n in range(1, pages + 1):
        plane = (n - 1) % 2           # page 1 goes in plane A, page 2 in B, ...
        img = page(n)
        target = model[:]
        for i in range(W * H):
            if plane == 0:
                target[i] = (img[i] << 2) | (model[i] & 3)
            else:
                target[i] = (model[i] & 12) | img[i]
        for row in range(1, 17):
            for col in range(1, 49):
                s.put(xor_packs(target, model, row, col))
        model = target
        t = lead + (n - 1) * every
        s.until(t)                     # raises if drawing a page ran past its flip
        s.put(clut16(show[plane]))
        flips.append(t)
    s.until(lead + pages * every + 2)
    return s, flips


# ---------- track 3: smooth scroll ----------
def track_scroll(px_per_sec=24):
    s = Stream()
    pal = [(0, 0, 0), (15, 15, 15), (6, 14, 15)] + [(0, 0, 0)] * 13
    lines = ["SMOOTH SCROLL TEST", "", "THESE LINES SHOULD", "GLIDE UP ONE PIXEL",
             "AT A TIME.", "", "IF THEY JUMP 12 PIXELS", "AT A TIME, THIS PLAYER",
             "SKIPS FINE SCROLLING.", ""] + [f"LINE {i}" for i in range(1, 9)] + ["END OF TEST"]
    rows = []                          # the text as a stream of 12-pixel tile rows
    for k, ln in enumerate(lines):
        b = [0] * (W * 24)
        if ln:
            x = (W - text_width(ln, 2)) // 2
            for ch in ln:
                for gy, r in enumerate(FONT[ch].split()):
                    for gx, bit in enumerate(r):
                        if bit == '1':
                            for dy in range(2):
                                for dx in range(2):
                                    b[(5 + gy * 2 + dy) * W + x + gx * 2 + dx] = 2 if k == 0 else 1
                x += 12
        rows += [b[:W * 12], b[W * 12:]]

    s.put(memctl_block(1, 1))
    s.put([pack(1, 24, [0, 0, 0])])
    s.put(clut16(pal) + [pack(1, 2, [0])] + preset(0))
    row_secs = 12 / px_per_sec
    # Long enough for every line to scroll off the top, so the track ends on a clear screen.
    secs = 1.0 + (len(rows) + 17) * row_secs + 2
    blank = [0] * (W * 12)
    disp = [blank] * 18               # what each tile row on screen holds, top to bottom

    def draw_row0(content):
        """Packs that put `content` in tile row 0, which is always above the visible area."""
        buf = [0] * (W * H)
        old = [0] * (W * H)
        buf[:W * 12] = content
        old[:W * 12] = disp[0]
        disp[0] = content
        out = []
        for col in range(1, 49):
            out += tile_packs(buf, old, 0, col, 1)
        return out

    t = 1.0
    s.put(draw_row0(rows[0]))
    k = 0
    while t + row_secs < secs - 1:
        # One coarse scroll (1 pack) moves every row up 12 pixels, and row 0 wraps round
        # to row 17 just below the visible area. Fine scroll then slides it into view a pixel
        # at a time while the next text row is drawn into the new row 0, out of sight.
        s.until(t)
        s.put([pack(1, 24, [0, 0, 2 << 4])])
        disp = disp[1:] + disp[:1]
        k += 1
        queue = draw_row0(rows[k] if k < len(rows) else blank)
        for f in range(1, 12):         # fine scroll: 1 pack moves the whole screen 1 pixel
            s.fill(t + f * row_secs / 12, queue)
            s.put([pack(1, 24, [0, 0, f])])
        s.fill(t + row_secs - 1 / PPS, queue)
        if queue:
            raise RuntimeError("text row not drawn in time")
        t += row_secs
    s.until(secs)
    return s, [1.0]


# ---------- audio ----------
def write_wav(path, secs, beeps):
    n = round(secs * RATE)
    data = bytearray(n * 4)
    for b in beeps:
        start = round(b * RATE)
        for i in range(min(round(0.12 * RATE), n - start)):
            env = min(1, i / 200, (0.12 * RATE - i) / 400)
            v = int(6000 * env * math.sin(2 * math.pi * 880 * i / RATE))
            struct.pack_into("<hh", data, (start + i) * 4, v, v)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(bytes(data))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, make in [("1 CD+EG check", track_cdeg), ("2 Instant page flips", track_flips),
                       ("3 Smooth scroll", track_scroll)]:
        st, beeps = make()
        data = st.bytes()
        secs = len(st.packs) / PPS
        with open(os.path.join(out, name + ".cdg"), "wb") as f:
            f.write(data)
        write_wav(os.path.join(out, name + ".wav"), secs, beeps)
        busy = sum(1 for p in st.packs if p != ZERO)
        print(f"{name}: {secs:.1f}s, {busy} packs used of {len(st.packs)}")


if __name__ == "__main__":
    main()
