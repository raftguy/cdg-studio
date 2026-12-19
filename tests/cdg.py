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
        self.fx = self.fy = 0     # fine scroll offsets

    def apply(self, p):
        if not is_graphics(p):
            return
        ins, d = p[1] & 63, [b & 63 for b in p[4:20]]
        if ins == MEMORY_PRESET:
            self.px[:] = bytes([d[0] & 15]) * (W * H)
            self.fx = self.fy = 0
        elif ins in (SCROLL_PRESET, SCROLL_COPY):
            # Fine offsets move the picture area by up to 5 / 11 pixels; a coarse step of 12 rows
            # up (2) or down (1) moves the whole memory, the uncovered rows filled or wrapped round.
            c, self.fx, self.fy, v = d[0] & 15, d[1] & 7, d[2] & 15, d[2] >> 4 & 3
            if v in (1, 2):
                old, band = bytes(self.px), 12 * W
                if v == 2:
                    self.px[:] = old[band:] + (bytes([c]) * band if ins == SCROLL_PRESET else old[:band])
                else:
                    self.px[:] = (bytes([c]) * band if ins == SCROLL_PRESET else old[-band:]) + old[:-band]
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

    def view(self):
        """The 288x192 picture area as the player shows it, fine scroll offsets applied."""
        return [[self.px[(y + self.fy) * W + x + self.fx] for x in range(6, 294)] for y in range(12, 204)]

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


def _same_tile(p, q):
    return p[6] & 31 == q[6] & 31 and p[7] & 63 == q[7] & 63


def screen_at(data, seconds):
    """The screen as a CD+G player shows it SECONDS into the track.

    A tile with more than two colors takes a tile packet and XOR packets in a row. If SECONDS falls
    among them, the tile is finished first: the screen as it looks once that tile is drawn."""
    s = Screen()
    end = min(len(data), int(seconds * PER_SECOND) * PACKET)
    for i in range(0, end, PACKET):
        s.apply(data[i:i + PACKET])
    # Back up to the tile packet that starts the run in progress, if any, and finish the run.
    j = end - PACKET
    while j >= 0 and is_graphics(data[j:j + PACKET]) and data[j + 1] & 63 == TILE_XOR and _same_tile(data[j:j + PACKET], data[end - PACKET:end]):
        j -= PACKET
    if j >= 0 and end > 0 and is_graphics(data[j:j + PACKET]) and data[j + 1] & 63 == TILE and _same_tile(data[j:j + PACKET], data[end - PACKET:end]):
        last = data[end - PACKET:end]
        while end + PACKET <= len(data) and is_graphics(data[end:end + PACKET]) and data[end + 1] & 63 == TILE_XOR and _same_tile(data[end:end + PACKET], last):
            s.apply(data[end:end + PACKET])
            end += PACKET
    return s


def hex_to_cdg(color):
    """'#0000aa' -> (0, 0, 10): the 4-bit-per-channel color CD+G can show."""
    return tuple(round(int(color[i:i + 2], 16) / 17) for i in (1, 3, 5))


# The R-W sub-code's check bytes, from the parity-check matrices of the CD standard (IEC 60908):
# GF(64) with x^6 + x + 1. Q: bytes 0-3 times [1 1 1 1; a^3 a^2 a 1] give 0. P: all 24 bytes times
# rows a^(j*(23-i)) for j = 0..3 give 0.
_EXP, _LOG = [0] * 63, [0] * 64
_v = 1
for _i in range(63):
    _EXP[_i], _LOG[_v] = _v, _i
    _v <<= 1
    if _v & 64:
        _v ^= 0b1000011


def _syndromes(symbols, rows):
    n = len(symbols)
    out = []
    for j in range(rows):
        s = 0
        for i, v in enumerate(symbols):
            if v:
                s ^= _EXP[(_LOG[v] + j * (n - 1 - i)) % 63]
        out.append(s)
    return out


def check_bytes_ok(p):
    s = [b & 63 for b in p]
    return not any(_syndromes(s[:4], 2)) and not any(_syndromes(s, 4))
