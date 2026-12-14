"""A small CD+G decoder for checking what the editor exports.

It is written from the CD+G format, separately from the editor's own encoder and decoder,
so the tests don't just check the editor against itself.
"""
PACKET = 24
PER_SECOND = 300          # 75 sectors a second, 4 packets each
W, H = 300, 216           # the whole screen, in pixels
TILE_W, TILE_H = 6, 12

MEMORY_PRESET, BORDER_PRESET, TILE, SCROLL_PRESET, SCROLL_COPY = 1, 2, 6, 20, 24
TRANSPARENT, LOAD_LOW, LOAD_HIGH, TILE_XOR = 28, 30, 31, 38
KNOWN = {MEMORY_PRESET, BORDER_PRESET, TILE, SCROLL_PRESET, SCROLL_COPY, TRANSPARENT, LOAD_LOW, LOAD_HIGH, TILE_XOR}


def packets(data):
    for i in range(0, len(data), PACKET):
        yield data[i:i + PACKET]


def is_graphics(p):
    return p[0] & 63 == 9


class Screen:
    def __init__(self):
        self.px = bytearray(W * H)
        self.palette = [(0, 0, 0)] * 16
        self.border = 0

    def apply(self, p):
        if not is_graphics(p):
            return
        ins, d = p[1] & 63, [b & 63 for b in p[4:20]]
        if ins == MEMORY_PRESET:
            self.px[:] = bytes([d[0] & 15]) * (W * H)
        elif ins == BORDER_PRESET:
            self.border = c = d[0] & 15
            for y in range(H):
                for x in range(W):
                    if x < 6 or x >= 294 or y < 12 or y >= 204:
                        self.px[y * W + x] = c
        elif ins in (TILE, TILE_XOR):
            c0, c1, row, col = d[0] & 15, d[1] & 15, d[2] & 31, d[3] & 63
            if row >= 18 or col >= 50:
                return
            for y in range(TILE_H):
                bits = d[4 + y]
                for x in range(TILE_W):
                    i = (row * TILE_H + y) * W + col * TILE_W + x
                    c = c1 if bits >> (5 - x) & 1 else c0
                    self.px[i] = self.px[i] ^ c if ins == TILE_XOR else c
        elif ins in (LOAD_LOW, LOAD_HIGH):
            base = 0 if ins == LOAD_LOW else 8
            for k in range(8):
                a, b = d[2 * k], d[2 * k + 1]
                self.palette[base + k] = (a >> 2 & 15, (a & 3) << 2 | b >> 4 & 3, b & 15)

    def count(self, colors, y0=0, y1=H):
        colors = set(colors)
        return sum(1 for y in range(y0, y1) for x in range(W) if self.px[y * W + x] in colors)

    def bands(self, colors):
        """(first y, last y + 1) of each run of pixel rows holding any of COLORS."""
        colors, out, start = set(colors), [], None
        for y in range(H + 1):
            hit = y < H and any(self.px[y * W + x] in colors for x in range(W))
            if hit and start is None:
                start = y
            elif not hit and start is not None:
                out.append((start, y))
                start = None
        return out


def screen_at(data, seconds):
    """The screen as a CD+G player shows it SECONDS into the track."""
    s = Screen()
    end = min(len(data), int(seconds * PER_SECOND) * PACKET)
    for i in range(0, end, PACKET):
        s.apply(data[i:i + PACKET])
    return s


def hex_to_cdg(color):
    """'#0000aa' -> (0, 0, 10): the 4-bit-per-channel color CD+G can show."""
    return tuple(round(int(color[i:i + 2], 16) / 17) for i in (1, 3, 5))
