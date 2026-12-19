#!/usr/bin/env python3
"""
make_limits_disc.py - build the "CD+G limits" test tracks: motion, video, dithering,
colours per region, lyric page strategies and edges of the spec.

    python3 tools/make_limits_disc.py OUTPUT_DIR [FIRST_TRACK_NUMBER] [only=NAME,...]

Writes NN Name.cdg + NN Name.mp3 pairs, a stats.txt with what each track measured,
and nothing else. Needs numpy, Pillow and ffmpeg.
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cdg_lab import (H, PPS, VH, VW, W, Enc, ball_clip, clut_pack, clut_packs, floyd,  # noqa: E402
                     make_pal, memctl_block, nearest, ordered, pk, plasma, put_text, scene,
                     to4, tp, write_audio, to_mp3)
from make_test_disc import FONT, hsv  # noqa: E402

CARD = [(0, 0, 5), (15, 15, 15), (15, 13, 0), (9, 9, 10)] + [(0, 0, 0)] * 12
STATS = {}


def stat(name, text):
    STATS.setdefault(name, []).append(text)
    print(f"   {text}")


def blank():
    return np.zeros((H, W), np.uint8)


def pad16(pal):
    pal = [tuple(int(v) for v in c) for c in pal]
    return (pal + [pal[-1]] * 16)[:16]


def start(e):
    e.now(memctl_block())
    e.now(e.border(0))
    e.now(e.scroll(0, 0, 0, 0))


def wrap(lines, width=47):
    paras, cur = [], []
    for ln in lines:
        if ln == "":
            paras.append(" ".join(cur))
            paras.append("")
            cur = []
        else:
            cur.append(ln)
    if cur:
        paras.append(" ".join(cur))
    out = []
    for ln in paras:
        cur = ""
        for w in ln.split(" "):
            if cur and len(cur) + 1 + len(w) > width:
                out.append(cur)
                cur = w
            else:
                cur = (cur + " " + w) if cur else w
        out.append(cur)
    return out


def card(e, title, lines, secs=5.0):
    """Clear to a navy title card: big yellow title, white notes."""
    e.drain()
    s0 = e.n
    e.now(e.scroll(0, 0, 0, 0))
    e.now(e.preset(0))
    e.now(clut_packs(CARD))
    assert len(title) <= 23, title
    lines = wrap(lines)
    assert len(lines) <= 12, (title, len(lines))
    for ln in lines:
        assert all(c in FONT for c in ln.upper()), ln
    assert all(c in FONT for c in title.upper()), title
    want = blank()
    put_text(want, title, 14, 2, 2)
    for i, ln in enumerate(lines):
        put_text(want, ln, 44 + i * 12, 1, 1)
    e.queue(e.sync(want))
    e.beeps.append((e.t, 660))
    e.run_until(s0 + round(secs * PPS))
    e.drain()


def label(e, want, text, color, bg, rows=(1, 2), scale=2):
    want[rows[0] * 12:(rows[-1] + 1) * 12, :] = bg
    put_text(want, text, (rows[0] - 1) * 12 + 5, color, scale)
    return e.sync(want, rows=rows)


def animate(e, secs, target_fn, rows=range(1, 17), cols=range(1, 49), xor_only=False):
    """Draw the newest frame as fast as the packs allow; returns frames started."""
    end = e.n + round(secs * PPS)
    frames = 0
    while e.n < end:
        if not e.pending:
            ps = e.sync(target_fn(e.t), rows, cols, xor_only)
            if ps:
                e.queue(ps)
                frames += 1
        e.step()
    return frames


# ======================================================================= motion
def t_cycle():
    e = Enc()
    start(e)
    card(e, "COLOR CYCLING", [
        "WARNING: FAST FLASHING COLORS.",
        "",
        "A SPIRAL MOVES ONLY BY CHANGING THE COLOR TABLE.",
        "NO PIXELS ARE REDRAWN, SO IT COSTS 1 PACK A STEP",
        "AT ANY SIZE, EVEN FULL SCREEN.",
        "",
        "THE TOP LINE SAYS HOW MANY STEPS A SECOND.",
        "IT GETS FASTER EVERY 3 SECONDS, UP TO 300.",
        "A 60 HZ TV CAN ONLY SHOW 60: WATCH WHERE IT",
        "STOPS GETTING SMOOTHER, OR STARTS STROBING."])
    hues = [to4(np.array(hsv(i / 8, 1, 1)) * 255) for i in range(8)]
    base = [(0, 0, 0), (15, 15, 15), (15, 13, 0)] + [(0, 0, 0)] * 5
    e.now(e.preset(0))
    e.now(clut_packs(base + hues))
    want = blank()
    yy, xx = np.mgrid[0:168, 0:288].astype(float)
    r = np.hypot(xx - 144, yy - 84)
    a = np.arctan2(yy - 84, xx - 144)
    want[36:204, 6:294] = 8 + (np.floor(r / 11 + a / (2 * math.pi) * 8) % 8).astype(np.uint8)
    e.queue(label(e, want, "LOADING", 1, 0))
    t0 = e.t
    e.queue(e.sync(want, rows=range(3, 17)))
    e.drain()
    stat("cycle", f"full-screen spiral drawn in {e.t - t0:.1f}s")
    phase = 0
    for rate in (5, 10, 15, 20, 30, 60, 75, 100, 150, 300):
        e.queue(label(e, want, f"{rate} STEPS A SECOND", 1, 0))
        e.drain()
        e.run_until(e.n + 60)
        s0 = e.n
        e.beeps.append(e.t)
        steps = int(3 * rate)
        for k in range(steps):
            phase += 1
            e.fix(s0 + round(k * PPS / rate), clut_pack(base + hues[phase % 8:] + hues[:phase % 8], 1))
        e.run_until(s0 + 3 * PPS)
    e.run_until(e.n + PPS)
    return e


def t_flipbook():
    e = Enc()
    start(e)
    card(e, "FLIPBOOK IN 4 BITS", [
        "WARNING: FAST FLASHING.",
        "",
        "4 FRAMES OF A 1-BIT ANIMATION ARE STORED AT ONCE,",
        "ONE IN EACH BIT OF EVERY PIXEL. THE COLOR TABLE",
        "PICKS WHICH FRAME SHOWS: 2 PACKS PER FRAME.",
        "",
        "THE SQUARE SHOULD TURN SMOOTHLY. IT SPEEDS UP",
        "EVERY 3 SECONDS: 4, 8, 15, 30, 60 FRAMES A SECOND.",
        "AT 60 IT LOOKS LIKE A BLUR OR A STAR: THAT MEANS",
        "THE PLAYER REALLY SHOWS EVERY FRAME."])
    bg, fg = (0, 0, 6), (15, 15, 15)
    hidden = [bg] * 16
    e.now(e.preset(0))
    e.now(clut_packs(hidden))
    want = blank()
    yy, xx = np.mgrid[0:168, 0:288].astype(float)
    for k in range(4):
        th = math.radians(22.5 * k)
        u = (xx - 144) * math.cos(th) + (yy - 84) * math.sin(th)
        v = -(xx - 144) * math.sin(th) + (yy - 84) * math.cos(th)
        sq = (np.abs(u) < 62) & (np.abs(v) < 62) & ~((np.abs(u) < 30) & (np.abs(v) < 30))
        dot = (u - 46) ** 2 + (v + 46) ** 2 < 100
        m = sq & ~dot
        want[36:204, 6:294] |= (m.astype(np.uint8) << k)
    t0 = e.t
    e.queue(e.sync(want, rows=range(3, 17)))
    e.queue(label(e, want, "LOADING 4 FRAMES", 15, 0))
    e.drain()
    stat("flipbook", f"4 full-screen 1-bit frames loaded in {e.t - t0:.1f}s")
    show = [[fg if (i >> k) & 1 else bg for i in range(16)] for k in range(4)]
    for k in range(4):
        show[k][15] = fg
    f = 0
    for fps in (4, 8, 15, 30, 60):
        e.queue(label(e, want, f"{fps} FRAMES A SECOND", 15, 0))
        e.drain()
        e.run_until(e.n + 60)
        s0 = e.n
        e.beeps.append(e.t)
        for k in range(3 * fps):
            f += 1
            sl = s0 + round(k * PPS / fps)
            e.fix(sl, clut_pack(show[f % 4], 0))
            e.fix(sl + 1, clut_pack(show[f % 4], 1))
        e.run_until(s0 + 3 * PPS)
    e.run_until(e.n + PPS)
    return e


def skyline(width, colors, seed=3):
    """Index strip 192 x width: a night skyline. colors = number of colours (2, 4 or 16)."""
    rng = np.random.default_rng(seed)
    if colors == 16:
        img = scene(192, width)
        pal = make_pal(img, 16)
        return ordered(img, pal), pal
    s = np.zeros((192, width), np.uint8)
    x = 0
    while x < width:
        bw = int(rng.integers(18, 48))
        bh = int(rng.integers(50, 160))
        s[192 - bh:, x:x + bw - 3] = 1
        for wy in range(192 - bh + 8, 186, 12):
            for wx in range(x + 4, x + bw - 8, 8):
                if rng.random() < 0.55:
                    s[wy:wy + 5, wx:wx + 4] = 2 if colors == 4 else 0
        x += bw
    for i in range(0, width, 120):
        txt = np.zeros((192, width), np.uint8)
        put_text(txt, str(i // 120 + 1), 10, 1, 3, X=i + 40, origin=(0, 0))
        s[txt > 0] = 3 if colors == 4 else 1
    if colors == 4:
        pal = np.array([(1, 1, 4), (5, 5, 8), (15, 13, 5), (15, 15, 15)])
    else:
        pal = np.array([(0, 0, 3), (14, 14, 15)])
    return s, pal


def tall_strip(h=1400):
    rng = np.random.default_rng(7)
    s = np.zeros((h, 288), np.uint8)
    for y in range(0, h, 16):
        x = 0
        while x < 288:
            w = int(rng.integers(10, 60))
            if rng.random() < 0.35:
                s[y + 2:y + 13, x:x + w - 2] = 1
            x += w
    for y in range(0, h, 96):
        s[y + 20:y + 60, 70:218] = 0
        put_text(s, f"ROW {y // 96 + 1}", y + 26, 1, 4, origin=(0, 0))
    return s


def pan_h(e, strip, segs):
    hs, ws = strip.shape

    def cols(x0, n):
        return strip[:, np.arange(x0, x0 + n) % ws]

    e.drain()
    e.now(e.scroll(0, 0, 0, 0))
    want = e.mem.copy()
    want[12:204, 6:300] = cols(0, 294)
    t0 = e.t
    e.queue(e.sync(want))
    e.drain()
    load = e.t - t0
    k = 0
    pos = 0.0
    want = e.mem.copy()
    want[12:204, 0:6] = cols(294, 6)
    e.queue(e.sync(want, cols=[0]))
    res = []
    for speed, fps, secs in segs:
        e.beeps.append(e.t)
        nt = e.t
        end = nt + secs
        p0 = pos
        while nt < end - 1e-9:
            e.at(nt)
            pos += speed / fps
            target = int(pos)
            if e.pending:
                target = min(target, 6 * k + 5)
            target = min(target, 6 * (k + 1) + 5)
            if target // 6 > k:
                e.now(e.scroll(2, target % 6, 0, 0))
                k += 1
                want = e.mem.copy()
                want[12:204, 0:6] = cols(288 + 6 * (k + 1), 6)
                e.queue(e.sync(want, cols=[0]))
            elif target % 6 != e.h:
                e.now(e.scroll(0, target % 6, 0, 0))
            pos = min(pos, target + 0.999)
            nt += 1 / fps
        res.append((speed, fps, (pos - p0) / secs))
    e.at(e.t + 0.5)
    e.drain()
    return load, res


def pan_v(e, strip, segs, overlay=None, clut_fn=None):
    hs, ws = strip.shape

    def rows(y0, n):
        return strip[np.arange(y0, y0 + n) % hs, :]

    e.drain()
    e.now(e.scroll(0, 0, 0, 0))
    want = e.mem.copy()
    want[12:216, 6:294] = rows(0, 204)
    want[0:12, 6:294] = rows(204, 12)
    t0 = e.t
    e.queue(e.sync(want))
    e.drain()
    load = e.t - t0
    k = 0
    pos = 0.0
    res = []

    def build():
        w = e.mem.copy()
        w[12:216, 6:294] = rows(12 * k, 204)
        w[0:12, 6:294] = rows(204 + 12 * k, 12)
        return w

    for seg in segs:
        speed, fps, secs = seg[:3]
        if len(seg) > 3:
            seg[3]()
        e.beeps.append(e.t)
        nt = e.t
        end = nt + secs
        p0 = pos
        while nt < end - 1e-9:
            e.at(nt)
            pos += speed / fps
            target = int(pos)
            if e.pending:
                target = min(target, 12 * k + 11)
            target = min(target, 12 * (k + 1) + 11)
            moved = coarse = False
            if target // 12 > k:
                e.now(e.scroll(0, 0, 2, target % 12))
                k += 1
                moved = coarse = True
            elif target % 12 != e.v:
                e.now(e.scroll(0, 0, 0, target % 12))
                moved = True
            if overlay is not None and moved:
                w = build()
                orows = overlay(w, e.v)
                e.now(e.sync(w, rows=orows))
            if coarse:
                w = build()
                e.queue(e.sync(w, rows=[0]))
            pos = min(pos, target + 0.999)
            nt += 1 / fps
        res.append((speed, fps, (pos - p0) / secs))
    e.at(e.t + 0.5)
    e.drain()
    return load, res


def t_pan(which):
    e = Enc()
    start(e)
    if which == "1bit":
        card(e, "SIDEWAYS PAN, 1-BIT", [
            "THE WHOLE SCREEN SLIDES LEFT A PIXEL AT A TIME.",
            "ONLY A 6-PIXEL COLUMN IS DRAWN PER 6 PIXELS MOVED.",
            "",
            "BEEP 1: 60 PIXELS A SECOND, 1 PIXEL A STEP.",
            "BEEP 2: SAME SPEED IN 2-PIXEL JUMPS (30 FPS).",
            "BEEP 3: 120 PIXELS A SECOND. BEEP 4: 240.",
            "",
            "IF IT JUMPS 6 PIXELS AT A TIME, THE PLAYER",
            "IGNORES SIDEWAYS FINE SCROLLING."])
        strip, pal = skyline(1400, 2)
        e.now(clut_packs(pad16(pal)))
        e.now(e.preset(0))
        load, res = pan_h(e, strip, [(60, 60, 4), (60, 30, 4), (120, 60, 4), (240, 60, 4)])
    elif which == "2bit":
        card(e, "SIDEWAYS PAN, 2-BIT", [
            "SAME PAN WITH 4 COLORS. EACH NEW COLUMN NEEDS",
            "UP TO TWICE THE PACKS.",
            "",
            "BEEP 1: 30, BEEP 2: 60, BEEP 3: 120 PIXELS A SECOND",
            "",
            "IF THE COLUMN IS NOT READY IN TIME, THE PAN",
            "WAITS FOR IT, SO YOU SEE IT STUTTER."])
        strip, pal = skyline(1600, 4)
        e.now(clut_packs(pad16(pal)))
        e.now(e.preset(0))
        load, res = pan_h(e, strip, [(30, 60, 4), (60, 60, 4), (120, 60, 4)])
    elif which == "4bit":
        card(e, "SIDEWAYS PAN, 16 COLORS", [
            "A DITHERED 16-COLOR PICTURE. A COLUMN CAN NEED",
            "UP TO 4 PACKS PER TILE.",
            "",
            "BEEP 1: 15, BEEP 2: 30, BEEP 3: 60 PIXELS A SECOND",
            "",
            "THE SCREEN DRAWS IN FIRST: THAT IS HOW LONG A",
            "FULL 16-COLOR PICTURE TAKES."])
        strip, pal = skyline(1000, 16)
        e.now(clut_packs(pad16(pal)))
        e.now(e.preset(0))
        load, res = pan_h(e, strip, [(15, 60, 4), (30, 60, 4), (60, 60, 4)])
    else:
        card(e, "UPWARD PAN", [
            "THE WHOLE SCREEN SLIDES UP A PIXEL AT A TIME.",
            "A FULL ROW (48 TILES) IS DRAWN PER 12 PIXELS.",
            "",
            "1-BIT. BEEP 1: 30, BEEP 2: 60, BEEP 3: 120 PIXELS",
            "A SECOND.",
            "",
            "STUTTER MEANS THE NEXT ROW WAS NOT READY."])
        pal = np.array([(0, 0, 3), (14, 14, 15)])
        tall = tall_strip()
        e.now(clut_packs(pad16(pal)))
        e.now(e.preset(0))
        load, res = pan_v(e, tall, [(30, 60, 4), (60, 60, 4), (120, 60, 4)])
    stat("pan-" + which, f"first screen drew in {load:.1f}s")
    for speed, fps, got in res:
        stat("pan-" + which, f"asked {speed} px/s at {fps} steps/s -> got {got:.0f} px/s")
    e.run_until(e.n + PPS)
    return e


def ball_mask(t, d, h=192, w=288):
    cx = 144 + 105 * math.sin(2 * math.pi * t / 2.2)
    cy = 108 + 50 * math.sin(2 * math.pi * t / 1.4)
    yy, xx = np.mgrid[0:h, 0:w]
    return (xx - cx) ** 2 + (yy - cy) ** 2 < (d / 2) ** 2


def t_sprites():
    e = Enc()
    start(e)
    card(e, "MOVING BALL SIZES", [
        "A 1-BIT BALL IS REDRAWN AS FAST AS THE PACKS ALLOW",
        "(THE AIM IS 60 FRAMES A SECOND).",
        "ONLY TILES THAT CHANGE ARE SENT.",
        "",
        "IT GETS BIGGER EVERY 4 SECONDS. WATCH WHEN IT",
        "STARTS TO JERK, TEAR OR LAG BEHIND.",
        "THE TOP LINE SAYS ITS SIZE IN PIXELS."])
    e.now(e.preset(0))
    e.now(clut_packs(pad16([(0, 0, 5), (15, 15, 15), (15, 13, 0)])))
    want = blank()
    for d in (8, 16, 24, 36, 48, 72):
        e.queue(label(e, want, f"BALL {d} PIXELS", 2, 0))
        e.drain()
        e.beeps.append(e.t)
        bgw = want.copy()

        def tgt(t, d=d, bgw=bgw):
            w = bgw.copy()
            w[36:204, 6:294][ball_mask(t, d)[24:192]] = 1
            return w
        fr = animate(e, 4, tgt, rows=range(3, 17))
        stat("sprites", f"{d}px ball, plain screen: {fr / 4:.0f} frames/s")
        e.drain()
        want = e.mem.copy()
        want[36:204, 6:294] = 0
        e.queue(e.sync(want, rows=range(3, 17)))
    e.drain()
    e.run_until(e.n + PPS // 2)
    return e


def t_layer():
    e = Enc()
    start(e)
    card(e, "BALL OVER A PICTURE", [
        "PART 1: 8-COLOR PICTURE. THE BALL LIVES IN THE",
        "TOP BIT OF EACH PIXEL, LIKE A SEPARATE LAYER, SO",
        "MOVING IT NEVER REDRAWS THE PICTURE (1 PACK A TILE).",
        "",
        "PART 2 (AFTER THE PICTURE REDRAWS): 15-COLOR",
        "PICTURE, BALL DRAWN THE NORMAL WAY. EVERY TILE IT",
        "TOUCHES IS REDRAWN WITH THE PICTURE (UP TO 4 PACKS).",
        "COMPARE HOW SMOOTH THE 48 PIXEL BALLS ARE."])
    img = scene()
    pal8 = make_pal(img, 8)
    pic = ordered(img, pal8)
    e.now(e.preset(0))
    e.now(clut_packs(pad16(list(pal8) + [(15, 15, 15)] * 8)))
    want = blank()
    want[12:204, 6:294] = pic
    t0 = e.t
    e.queue(e.sync(want))
    e.drain()
    stat("layer", f"8-color picture drew in {e.t - t0:.1f}s")
    for d in (24, 48, 72):
        e.beeps.append(e.t)

        def tgt(t, d=d):
            w = want.copy()
            w[12:204, 6:294] |= (ball_mask(t, d).astype(np.uint8) << 3)
            return w
        fr = animate(e, 4, tgt, xor_only=True)
        stat("layer", f"{d}px ball on its own bit plane: {fr / 4:.0f} frames/s")
    e.drain()
    pal15 = make_pal(img, 15)
    pic15 = ordered(img, pal15)
    e.now(clut_packs(pad16(list(pal15) + [(15, 15, 15)])))
    want = blank()
    want[12:204, 6:294] = pic15
    t0 = e.t
    e.queue(e.sync(want))
    e.drain()
    stat("layer", f"15-color picture drew in {e.t - t0:.1f}s")
    for d in (24, 48):
        e.beeps.append(e.t)

        def tgt2(t, d=d):
            w = want.copy()
            w[12:204, 6:294][ball_mask(t, d)] = 15
            return w
        fr = animate(e, 4, tgt2)
        stat("layer", f"{d}px ball redrawn with the picture: {fr / 4:.0f} frames/s")
    e.drain()
    e.run_until(e.n + PPS // 2)
    return e


def t_scroll_anim():
    e = Enc()
    start(e)
    card(e, "SCROLL + ANIMATION", [
        "TEXT CRAWLS UP SMOOTHLY. BETWEEN THE LINES,",
        "RAINBOW BANDS ANIMATE BY COLOR TABLE (30 FPS)",
        "WHILE THEY SCROLL.",
        "",
        "TOP RIGHT: A LOGO THAT SHOULD STAY STILL. IT IS",
        "REDRAWN 1 PIXEL LOWER EVERY TIME THE SCREEN MOVES",
        "UP 1 PIXEL. SMALL LOGO FIRST, BIG LOGO AFTER",
        "THE BEEP. LOOK FOR SHAKING OR TEARING."])
    hues = [to4(np.array(hsv(i / 8, 0.8, 1)) * 255) for i in range(8)]
    base = [(0, 0, 3), (15, 15, 15), (0, 0, 0), (15, 13, 0)] + [(0, 0, 0)] * 4
    e.now(clut_packs(base + hues))
    e.now(e.preset(0))
    lines = ["THE SCREEN MOVES UP", "ONE PIXEL AT A TIME", "AND THE BANDS KEEP", "CHANGING COLOR",
             "WITHOUT ANY REDRAW", "THE LOGO IS PINNED", "BY REDRAWING IT", "EVERY STEP", "KEEP WATCHING",
             "THE TOP RIGHT", "CORNER FOR JITTER", "NOW A BIGGER LOGO", "MORE TILES EACH STEP",
             "MORE PACKS NEEDED", "DOES IT KEEP UP", "OR DOES IT LAG", "END OF TEST", ""]
    pitch = 48
    strip = np.zeros((pitch * len(lines) + 192, 288), np.uint8)
    for i, ln in enumerate(lines):
        put_text(strip, ln, i * pitch + 4, 1, 2, origin=(0, 0), outline=2)
        yy, xx = np.mgrid[0:12, 0:288]
        strip[i * pitch + 28:i * pitch + 40, :] = 8 + ((xx + yy) // 6 % 8).astype(np.uint8)
    phase = [0]
    size = [12]

    def logo_mask(d):
        yy, xx = np.mgrid[0:d, 0:d]
        rr = np.hypot(xx - d / 2 + 0.5, yy - d / 2 + 0.5)
        return (rr < d / 2) & ((rr > d / 2 - 3) | ((np.abs(xx - yy) < 2)))

    def overlay(w, v):
        d = size[0]
        m = logo_mask(d)
        y0 = 12 + v + 6
        x0 = 6 + 288 - d - 8
        w[y0:y0 + d, x0:x0 + d][m] = 3
        return range(1, 1 + (6 + 11 + d) // 12 + 2)

    # colour cycling across the whole track
    s0 = e.n
    total = 26
    for k in range(total * 30):
        phase[0] += 1
        e.fix(s0 + k * 10, clut_pack(base + hues[phase[0] % 8:] + hues[:phase[0] % 8], 1))
    def big():
        size[0] = 30
    load, res = pan_v(e, strip, [(20, 60, 12), (20, 60, 10, big)], overlay=overlay)
    stat("scroll-anim", f"small logo: asked 20 px/s, got {res[0][2]:.0f} px/s")
    stat("scroll-anim", f"big logo: asked 20 px/s, got {res[1][2]:.0f} px/s")
    e.run_until(max(e.n, s0 + total * PPS))
    return e


# ======================================================================= dithering & video
def t_dither():
    e = Enc()
    start(e)
    card(e, "DITHERING", [
        "ONE PICTURE, 9 WAYS: 16, 4 AND 2 COLORS, EACH",
        "WITH NO DITHER, PATTERN DITHER AND ERROR",
        "DIFFUSION (NOISY DOTS). A CARD NAMES EACH ONE.",
        "",
        "EACH PICTURE DRAWS IN, THEN HOLDS 4 SECONDS.",
        "DRAW TIME IS PART OF THE TEST: BUSIER DITHERS",
        "NEED MORE PACKS PER TILE."])
    img = scene()
    for n in (16, 4, 2):
        pal = make_pal(img, n)
        for name, fn in (("NO DITHER", nearest), ("PATTERN DITHER", ordered), ("ERROR DIFFUSION", floyd)):
            card(e, f"{n} COLORS", [name], secs=2)
            idx = fn(img, pal)
            e.now(e.preset(0))
            e.now(clut_packs(pad16(pal)))
            want = blank()
            want[12:204, 6:294] = idx
            t0 = e.t
            e.queue(e.sync(want))
            e.drain()
            stat("dither", f"{n} colors, {name.lower()}: drew in {e.t - t0:.1f}s")
            e.run_until(e.n + 4 * PPS)
    return e


def t_temporal():
    e = Enc()
    start(e)
    card(e, "FLICKER DITHERING", [
        "DARK GRAY BARS, DARKEST ON THE LEFT.",
        "",
        "FIRST 5 SECONDS: 8 STEPS (WHAT 4-BIT COLOR ALLOWS",
        "IN THIS RANGE).",
        "AFTER THE BEEP: 16 STEPS. EVERY OTHER BAR",
        "SWAPS BETWEEN TWO GRAYS 60 TIMES A SECOND, SO",
        "IT SHOULD LOOK HALFWAY BETWEEN THEM.",
        "LOOK FOR SMOOTHER STEPS, OR VISIBLE SHIMMER."])
    want = blank()
    for i in range(16):
        want[24:180, 6 + i * 18:6 + i * 18 + 18] = i
    want[180:204, 6:294] = 0
    a = [(i // 2, i // 2, i // 2 + 1) for i in range(16)]
    b = [((i + 1) // 2, (i + 1) // 2, (i + 1) // 2 + 1) for i in range(16)]
    e.now(e.preset(0))
    e.now(clut_packs(a))
    e.queue(e.sync(want))
    e.drain()
    e.run_until(e.n + 5 * PPS)
    s0 = e.n
    e.beeps.append(e.t)
    for k in range(6 * 60):
        p = b if k % 2 else a
        e.fix(s0 + k * 5, clut_pack(p, 0))
        e.fix(s0 + k * 5 + 1, clut_pack(p, 1))
    e.run_until(s0 + 6 * PPS)
    e.now(clut_packs(a))
    e.run_until(e.n + PPS)
    return e


class Clip:
    def __init__(self, fn, n, method, size=(VH, VW), fps=30):
        self.fn, self.method, self.size, self.fps = fn, method, size, fps
        samples = np.concatenate([fn(t, *size) for t in (0, 0.7, 1.4, 2.1)], 0)
        self.pal = make_pal(samples, n)
        self.cache = {}

    def frame(self, t):
        k = int(t * self.fps)
        if k not in self.cache:
            img = self.fn(k / self.fps, *self.size)
            self.cache = {k: {"nearest": nearest, "ordered": ordered, "floyd": floyd}[self.method](img, self.pal)}
        return self.cache[k]


def video_seg(e, key, title, lines, clip, secs, window=None):
    card(e, title, lines, secs=3)
    e.now(e.preset(0))
    e.now(clut_packs(pad16(clip.pal)))
    t0 = e.t
    want = blank()
    if window is None:
        Y, X = 0, 0
        rows, cols = range(1, 17), range(1, 49)
    else:
        Y, X = window
        h, w = clip.size
        rows = range(1 + Y // 12, 1 + (Y + h) // 12)
        cols = range(1 + X // 6, 1 + (X + w) // 6)

    def tgt(t):
        w_ = want.copy()
        f = clip.frame(t - t0)
        w_[12 + Y:12 + Y + f.shape[0], 6 + X:6 + X + f.shape[1]] = f
        return w_
    e.beeps.append(e.t)
    fr = animate(e, secs, tgt, rows, cols)
    e.drain()
    stat(key, f"{title.lower()} / {lines[0].lower()}: {fr / secs:.1f} frames/s")


def t_video_full():
    e = Enc()
    start(e)
    card(e, "VIDEO, FULL SCREEN", [
        "A BOUNCING BALL CLIP (30 FPS SOURCE), SENT AS",
        "FAST AS THE PACKS ALLOW. THE NEWEST FRAME IS",
        "ALWAYS DRAWN, SO SLOW MEANS SKIPPED FRAMES.",
        "",
        "1-BIT PATTERN, 1-BIT NOISY, 2-BIT, 16 COLORS,",
        "THEN A PLASMA WHERE EVERY PIXEL CHANGES."])
    video_seg(e, "video-full", "VIDEO 1-BIT", ["PATTERN DITHER"], Clip(ball_clip, 2, "ordered"), 8)
    video_seg(e, "video-full", "VIDEO 1-BIT", ["ERROR DIFFUSION (NOISY DOTS)"], Clip(ball_clip, 2, "floyd"), 8)
    video_seg(e, "video-full", "VIDEO 2-BIT", ["4 COLORS, PATTERN DITHER"], Clip(ball_clip, 4, "ordered"), 8)
    video_seg(e, "video-full", "VIDEO 16 COLORS", ["PATTERN DITHER"], Clip(ball_clip, 16, "ordered"), 10)
    video_seg(e, "video-full", "PLASMA 1-BIT", ["EVERY PIXEL CHANGES: WORST CASE"], Clip(plasma, 2, "ordered"), 8)
    e.run_until(e.n + PPS // 2)
    return e


def t_video_window():
    e = Enc()
    start(e)
    card(e, "VIDEO, SMALL WINDOW", [
        "THE SAME CLIP IN A 96 X 96 WINDOW (16 X 8 TILES).",
        "1-BIT, 2-BIT, 16 COLORS, THEN A 48 X 48 WINDOW.",
        "",
        "SMALLER AREA MEANS FEWER PACKS PER FRAME."])
    win = (48, 96)
    video_seg(e, "video-window", "WINDOW 1-BIT", ["96 X 96, PATTERN DITHER"],
              Clip(ball_clip, 2, "ordered", (96, 96)), 6, win)
    video_seg(e, "video-window", "WINDOW 2-BIT", ["96 X 96, 4 COLORS"],
              Clip(ball_clip, 4, "ordered", (96, 96)), 6, win)
    video_seg(e, "video-window", "WINDOW 16 COLORS", ["96 X 96"],
              Clip(ball_clip, 16, "ordered", (96, 96)), 6, win)
    video_seg(e, "video-window", "WINDOW 1-BIT", ["48 X 48"],
              Clip(ball_clip, 2, "ordered", (48, 48)), 6, (72, 120))
    video_seg(e, "video-window", "WINDOW 2-BIT", ["48 X 48, 4 COLORS"],
              Clip(ball_clip, 4, "ordered", (48, 48)), 6, (72, 120))
    e.run_until(e.n + PPS // 2)
    return e


def t_video_db():
    e = Enc()
    start(e)
    card(e, "TEAR-FREE VIDEO", [
        "THE CLIP IS DRAWN OUT OF SIGHT IN SPARE BITS,",
        "THEN SHOWN WITH ONE COLOR-TABLE CHANGE, SO EVERY",
        "FRAME APPEARS WHOLE. NO TEARING, SAME SPEED LIMIT.",
        "",
        "PART 1: 96 X 96 WINDOW, 4 COLORS",
        "PART 2: FULL SCREEN, 1-BIT",
        "COMPARE WITH THE TEARING IN THE LAST 2 TRACKS."])
    for title, n, size, win, secs in (("TEAR-FREE WINDOW", 4, (96, 96), (48, 96), 8),
                                      ("TEAR-FREE FULL", 2, (VH, VW), (0, 0), 10)):
        clip = Clip(ball_clip, n, "ordered", size)
        card(e, title, [f"{size[1]} X {size[0]}, {n} COLORS"], secs=3)
        bits = 2 if n == 4 else 1
        pal = [tuple(c) for c in clip.pal]
        show = [[pal[(i >> (bits * p)) & (n - 1)] for i in range(16)] for p in (0, 1)]
        e.now(e.preset(0))
        e.now(clut_packs(show[1]))
        Y, X = win
        h, w = size
        rows = range(1 + Y // 12, 1 + (Y + h) // 12)
        cols = range(1 + X // 6, 1 + (X + w) // 6)
        t0 = e.t
        end = e.n + secs * PPS
        hidden = 0
        frames = 0
        e.beeps.append(e.t)
        while e.n < end:
            f = clip.frame(e.t - t0)
            want = e.mem.copy()
            reg = want[12 + Y:12 + Y + h, 6 + X:6 + X + w]
            keep = (n - 1) << (bits * (1 - hidden))
            reg[:] = (reg & keep) | (f.astype(np.uint8) << (bits * hidden))
            ps = e.sync(want, rows, cols, xor_only=True)
            e.queue(ps)
            while e.pending and e.n < end:
                e.step()
            e.now(clut_packs(show[hidden]))
            hidden ^= 1
            frames += 1
        stat("video-db", f"{title.lower()}: {frames / secs:.1f} whole frames/s")
    e.run_until(e.n + PPS // 2)
    return e


# ======================================================================= lyrics strategies
LYRICS = ["THIS IS PAGE ONE", "WATCH HOW THE NEXT ONE", "ARRIVES ON THE SCREEN",
          "HERE COMES PAGE TWO", "DID IT DRAW IN SLOWLY", "OR SNAP IN ALL AT ONCE",
          "NOW WE ARE ON THREE", "LOOK FOR ANY FLICKER", "AS EACH WORD FILLS IN",
          "AND PAGE FOUR IS LAST", "THAT IS HOW THIS ONE", "HANDLES A NEW PAGE"]
PER_PAGE = 3
WORD, LGAP, PGAP = 0.42, 0.45, 1.6
MELODY = [262, 294, 330, 392, 440, 392, 330, 294, 262, 330, 392, 523]


def song(t0):
    """Word timings: list of (time, line, word index); and page start times."""
    ev, pstart, lend = [], [], {}
    t = t0
    for li, ln in enumerate(LYRICS):
        if li % PER_PAGE == 0:
            if li:
                t += PGAP
            pstart.append(t)
        for wi, _ in enumerate(ln.split()):
            ev.append((t, li, wi))
            t += WORD
        lend[li] = t
        t += LGAP
    return ev, pstart, lend, t


def line_img(text, nsung, col, outline=True):
    """24 x 288 index array of one lyric line. col = (bg, outline, unsung, sung)."""
    bg, ol, un, su = col
    out = np.full((24, 288), bg, np.uint8)
    words = text.split()
    full = " ".join(words)
    width = (len(full) * 6 - 1) * 2
    x = (288 - width) // 2
    for wi, w in enumerate(words):
        put_text(out, w, 5, su if wi < nsung else un, 2, X=x, origin=(0, 0),
                 outline=ol if outline else None)
        x += (len(w) + 1) * 12
    return out


LCOL = [(0, 0, 6), (0, 0, 0), (15, 15, 15), (15, 13, 0)]


def lyr_common(e, title, lines):
    card(e, title, lines, secs=5)
    e.drain()


def notes_for(e, ev):
    for i, (t, li, wi) in enumerate(ev):
        e.notes.append((t, MELODY[(li * 3 + wi) % len(MELODY)], WORD * 0.9))


def t_lyr_classic():
    e = Enc()
    start(e)
    lyr_common(e, "CLEAR AND DRAW", [
        "THE USUAL WAY: WHEN A PAGE IS DONE, THE SCREEN",
        "CLEARS AND THE NEXT PAGE DRAWS IN, VISIBLY.",
        "WORDS TURN YELLOW AS THEY ARE SUNG.",
        "16 COLORS ARE FREE TO USE."])
    e.now(e.preset(0))
    e.now(clut_packs(pad16(LCOL)))
    ev, pstart, lend, tend = song(e.t + 2.0)
    notes_for(e, ev)
    rows_of = lambda i: (4 + 4 * i) * 12  # noqa: E731
    want = blank()
    sung = {}
    for p, ps in enumerate(pstart):
        e.at(ps - 1.3 if p else e.t)
        e.drain()
        e.now(e.preset(0))
        want = blank()
        for i in range(PER_PAGE):
            want[rows_of(i):rows_of(i) + 24, 6:294] = line_img(LYRICS[p * PER_PAGE + i], 0, (0, 1, 2, 3))
        e.queue(e.sync(want))
        t_drawn = None
        for (t, li, wi) in ev:
            if li // PER_PAGE != p:
                continue
            e.at(t)
            if t_drawn is None and not e.pending:
                t_drawn = t
            i = li % PER_PAGE
            want[rows_of(i):rows_of(i) + 24, 6:294] = line_img(LYRICS[li], wi + 1, (0, 1, 2, 3))
            e.queue(e.sync(want))
        sung[p] = True
    e.at(tend + 1.5)
    return e


def t_lyr_drawover():
    e = Enc()
    start(e)
    lyr_common(e, "DRAW OVER SUNG LINES", [
        "EACH LINE IS REPLACED BY THE NEXT PAGE'S LINE",
        "AS SOON AS IT HAS BEEN SUNG. NO CLEAR, NO WAIT,",
        "BUT OLD AND NEW LINES ARE MIXED ON SCREEN.",
        "16 COLORS ARE FREE TO USE."])
    e.now(e.preset(0))
    e.now(clut_packs(pad16(LCOL)))
    ev, pstart, lend, tend = song(e.t + 2.0)
    notes_for(e, ev)
    rows_of = lambda i: (4 + 4 * i) * 12  # noqa: E731
    want = blank()
    for i in range(PER_PAGE):
        want[rows_of(i):rows_of(i) + 24, 6:294] = line_img(LYRICS[i], 0, (0, 1, 2, 3))
    e.queue(e.sync(want))
    e.drain()
    todo = []
    for li in range(len(LYRICS) - PER_PAGE):
        todo.append((lend[li] + 0.25, li))
    events = [(t, "w", li, wi) for (t, li, wi) in ev] + [(t, "r", li, 0) for (t, li) in todo]
    for t, kind, li, wi in sorted(events):
        e.at(t)
        i = li % PER_PAGE
        if kind == "w":
            want[rows_of(i):rows_of(i) + 24, 6:294] = line_img(LYRICS[li], wi + 1, (0, 1, 2, 3))
        else:
            want[rows_of(i):rows_of(i) + 24, 6:294] = line_img(LYRICS[li + PER_PAGE], 0, (0, 1, 2, 3))
        e.queue(e.sync(want))
    e.at(tend + 1.5)
    return e


def t_lyr_fade():
    e = Enc()
    start(e)
    lyr_common(e, "FADE AND REVEAL", [
        "WHEN A PAGE IS DONE IT FADES OUT, THE NEXT PAGE",
        "IS DRAWN WHILE INVISIBLE, THEN FADES IN WHOLE.",
        "NO VISIBLE DRAWING, ALL 16 COLORS FREE, BUT A",
        "SHORT BLANK GAP BETWEEN PAGES."])
    pal = pad16(LCOL)
    hid = pad16([LCOL[0]] * 4)
    e.now(e.preset(0))
    e.now(clut_packs(hid))
    ev, pstart, lend, tend = song(e.t + 2.5)
    notes_for(e, ev)
    rows_of = lambda i: (4 + 4 * i) * 12  # noqa: E731

    def mix(a, b, f):
        return [tuple(round(x + (y - x) * f) for x, y in zip(ca, cb)) for ca, cb in zip(a, b)]
    for p, ps in enumerate(pstart):
        if p:
            e.at(ps - PGAP + 0.2)
            for k in range(1, 5):
                e.now([clut_pack(mix(pal, hid, k / 4), 0)])
                e.run_until(e.n + 12)
        e.drain()
        e.now(e.preset(0))
        want = blank()
        for i in range(PER_PAGE):
            want[rows_of(i):rows_of(i) + 24, 6:294] = line_img(LYRICS[p * PER_PAGE + i], 0, (0, 1, 2, 3))
        t0 = e.t
        e.queue(e.sync(want))
        e.drain()
        if p == 0:
            stat("lyr-fade", f"a page draws in {e.t - t0:.2f}s while hidden")
        for k in range(1, 5):
            e.now([clut_pack(mix(hid, pal, k / 4), 0)])
            e.run_until(e.n + 12)
        for (t, li, wi) in ev:
            if li // PER_PAGE != p:
                continue
            e.at(t)
            i = li % PER_PAGE
            want[rows_of(i):rows_of(i) + 24, 6:294] = line_img(LYRICS[li], wi + 1, (0, 1, 2, 3))
            e.queue(e.sync(want))
    e.at(tend + 1.5)
    return e


def t_lyr_scroll():
    e = Enc()
    start(e)
    lyr_common(e, "SCROLLING LYRICS", [
        "THE LYRICS CRAWL UP SMOOTHLY, LIKE A TELEPROMPTER.",
        "THE LINE BEING SUNG IS NEAR THE MIDDLE.",
        "NEW LINES ARE DRAWN BELOW THE SCREEN, SO THERE IS",
        "NO PAGE CHANGE AT ALL. 16 COLORS FREE."])
    e.now(e.preset(0))
    e.now(clut_packs(pad16(LCOL)))
    pitch = 36
    lead = 4.0
    ev, pstart, lend, tend = song(e.t + lead)
    # one line every (line duration); crawl at a steady speed so line i is mid-screen when sung
    starts = {}
    for (t, li, wi) in ev:
        starts.setdefault(li, t)
    t_first, t_last = starts[0], starts[len(LYRICS) - 1]
    speed = pitch * (len(LYRICS) - 1) / (t_last - t_first)
    notes_for(e, ev)
    top = 96 - 12   # line i is at the reading spot (Y=84) when its first word starts
    canvas = np.zeros((top + pitch * len(LYRICS) + 400, 288), np.uint8)
    state = [0] * len(LYRICS)

    def draw_line(li):
        canvas[top + li * pitch:top + li * pitch + 24] = line_img(LYRICS[li], state[li], (0, 1, 2, 3))
    for li in range(len(LYRICS)):
        draw_line(li)
    # canvas y offset at time t: pos(t) = speed * (t - t_first); start so that pos(t_first) = top + 0*pitch - 84
    off0 = top - 84
    t_begin = e.t + 1.0
    pos_at = lambda t: max(0.0, off0 + speed * (t - t_first))  # noqa: E731
    e.drain()
    e.now(e.scroll(0, 0, 0, 0))
    y0 = int(pos_at(t_begin))
    base = (y0 // 12) * 12
    canvas2 = canvas[base:]
    k = 0

    def build():
        w = e.mem.copy()
        idx = np.arange(12 * k, 12 * k + 204) % canvas2.shape[0]
        w[12:216, 6:294] = canvas2[idx]
        w[0:12, 6:294] = canvas2[np.arange(204 + 12 * k, 216 + 12 * k) % canvas2.shape[0]]
        return w
    e.queue(e.sync(build()))
    e.drain()
    wev = list(ev)
    tick = 1 / 60
    nt = e.t
    while nt < tend + 2:
        e.at(nt)
        while wev and wev[0][0] <= nt:
            t, li, wi = wev.pop(0)
            state[li] = wi + 1
            draw_line(li)
            canvas2 = canvas[base:]
            e.queue(e.sync(build(), rows=range(1, 18)))
        target = int(pos_at(nt)) - base
        if e.pending:
            target = min(target, 12 * k + 11)
        target = min(target, 12 * (k + 1) + 11)
        if target // 12 > k and not e.pending:
            e.now(e.scroll(0, 0, 2, target % 12))
            k += 1
            e.queue(e.sync(build(), rows=[0]))
        elif target // 12 == k and target % 12 != e.v and target >= 0:
            e.now(e.scroll(0, 0, 0, target % 12))
        nt += tick
    e.drain()
    return e


def t_lyr_instant4():
    e = Enc()
    start(e)
    lyr_common(e, "INSTANT, 4 COLORS", [
        "THE NEXT PAGE IS DRAWN OUT OF SIGHT WHILE THIS ONE",
        "IS SUNG, THEN SWAPPED IN WITH ONE COLOR-TABLE",
        "CHANGE. THE WHOLE SCREEN USES 4 COLORS: BACKGROUND,",
        "OUTLINE, TEXT AND SUNG TEXT."])
    show = [[LCOL[(i >> (2 * p)) & 3] for i in range(16)] for p in (0, 1)]
    e.now(e.preset(0))
    e.now(clut_packs(show[1]))
    ev, pstart, lend, tend = song(e.t + 3.0)
    notes_for(e, ev)
    rows_of = lambda i: (4 + 4 * i) * 12  # noqa: E731

    def draw_page(p, plane, nsung_of):
        want = e.mem.copy()
        keep = 3 << (2 * (1 - plane))
        want &= keep
        for i in range(PER_PAGE):
            li = p * PER_PAGE + i
            img = line_img(LYRICS[li], nsung_of(li), (0, 1, 2, 3))
            want[rows_of(i):rows_of(i) + 24, 6:294] |= (img << (2 * plane))
        return e.sync(want, xor_only=True)
    e.queue(draw_page(0, 0, lambda li: 0))
    e.drain()
    for p, ps in enumerate(pstart):
        plane = p % 2
        e.at(ps - 0.4)
        if e.pending:
            stat("lyr-instant4", f"page {p + 1} was not ready in time")
            e.drain()
        e.now(clut_packs(show[plane]))
        if p + 1 < len(pstart):
            e.queue(draw_page(p + 1, 1 - plane, lambda li: 0))
        for (t, li, wi) in ev:
            if li // PER_PAGE != p:
                continue
            e.at(t)
            i = li % PER_PAGE
            want = e.mem.copy()
            reg = want[rows_of(i):rows_of(i) + 24, 6:294]
            reg &= (3 << (2 * (1 - plane)))
            reg |= (line_img(LYRICS[li], wi + 1, (0, 1, 2, 3)) << (2 * plane))
            e.now(e.sync(want, xor_only=True))
    e.at(tend + 1.5)
    return e


def band_picture(n):
    img = scene()[56:104]
    pal = make_pal(img, n)
    return ordered(img, pal), pal


def t_lyr_pairs(k):
    """Instant flip in a lyrics band; k colours per page (k*k indices); picture gets the rest."""
    e = Enc()
    start(e)
    npic = 16 - k * k
    if k == 3:
        lyr_common(e, "INSTANT BAND + PICTURE", [
            "A 7-COLOR PICTURE ON TOP STAYS PUT. ONLY THE",
            "LYRICS AREA FLIPS INSTANTLY. PAGES USE 3 COLORS",
            "(BACKGROUND, TEXT, SUNG TEXT), WHICH TAKES 9 OF",
            "THE 16 COLOR SLOTS. NO OUTLINE."])
    else:
        lyr_common(e, "INSTANT + 12 COLORS", [
            "A 12-COLOR PICTURE ON TOP STAYS PUT. ONLY THE",
            "LYRICS AREA FLIPS INSTANTLY. PAGES USE 2 COLORS",
            "(BACKGROUND, TEXT), WHICH TAKES 4 COLOR SLOTS.",
            "NO SUNG COLOR IS LEFT, SO WORDS DO NOT FILL IN."])
    pic, ppal = band_picture(npic)
    lc = [(0, 0, 6), (15, 15, 15), (15, 13, 0)][:k]
    show = []
    for p in (0, 1):
        pal = [tuple(c) for c in ppal]
        for i in range(k * k):
            a, b = i % k, i // k
            pal.append(lc[a] if p == 0 else lc[b])
        show.append(pad16(pal))
    e.now(e.preset(npic))      # index npic = pair (0, 0) = background in both
    e.now(clut_packs(show[1]))
    want = e.mem.copy()
    want[12:60, 6:294] = pic
    e.queue(e.sync(want))
    e.drain()
    ev, pstart, lend, tend = song(e.t + 3.0)
    notes_for(e, ev)
    rows_of = lambda i: (6 + 4 * i) * 12  # noqa: E731
    pages = {}

    def page_vals(p, nsung):
        out = {}
        for i in range(PER_PAGE):
            li = p * PER_PAGE + i
            out[i] = line_img(LYRICS[li], nsung.get(li, 0) if k == 3 else 0, (0, 0, 1, 2 if k == 3 else 1),
                              outline=False)
        return out
    cur = {0: None, 1: None}   # page shown on each plane (a = plane 0, b = plane 1)
    comp = np.zeros((2, 216, 300), np.uint8)   # component values per plane in the band

    def apply():
        want = e.mem.copy()
        band = npic + comp[0] + k * comp[1]
        want[60:204, 6:294] = band[60:204, 6:294]
        return e.sync(want, rows=range(5, 17), xor_only=True)

    def set_page(plane, p, nsung):
        comp[plane][60:204, :] = 0
        for i, img in page_vals(p, nsung).items():
            comp[plane][rows_of(i):rows_of(i) + 24, 6:294] = img
    set_page(0, 0, {})
    e.queue(apply())
    e.drain()
    nsung = {}
    for p, ps in enumerate(pstart):
        plane = p % 2
        e.at(ps - 0.4)
        if e.pending:
            stat(f"lyr-pairs{k}", f"page {p + 1} was not ready in time")
            e.drain()
        e.now(clut_packs(show[plane]))
        if p + 1 < len(pstart):
            set_page(1 - plane, p + 1, {})
            e.queue(apply())
        for (t, li, wi) in ev:
            if li // PER_PAGE != p:
                continue
            e.at(t)
            if k == 3:
                nsung[li] = wi + 1
                i = li % PER_PAGE
                comp[plane][rows_of(i):rows_of(i) + 24, 6:294] = line_img(LYRICS[li], wi + 1, (0, 0, 1, 2),
                                                                          outline=False)
                e.now(apply())
    e.at(tend + 1.5)
    return e


def t_lyr_interleave():
    e = Enc()
    start(e)
    lyr_common(e, "INSTANT, INTERLEAVED", [
        "PAGES TAKE TURNS ON ALTERNATE LINE SLOTS, SO THE",
        "TWO PAGES NEVER SHARE PIXELS. EACH PAGE NEEDS ONLY",
        "3 SLOTS (OUTLINE, TEXT, SUNG) + A SHARED BACKGROUND.",
        "RESULT: OUTLINED, FILLING LYRICS THAT FLIP WITH ONE",
        "PACK, AND A 9-COLOR PICTURE ON TOP."])
    pic, ppal = band_picture(9)
    pal_pic = [tuple(c) for c in ppal]
    # indices: picture 0-7 and 15; band bg 8; page A 9-11; page B 12-14
    remap = np.array([0, 1, 2, 3, 4, 5, 6, 7, 15], np.uint8)
    pic = remap[pic]
    bgc, olc, unc, suc = LCOL
    show = []
    for p in (0, 1):
        pal = pal_pic[:8] + [bgc]
        a = [olc, unc, suc] if p == 0 else [bgc] * 3
        b = [olc, unc, suc] if p == 1 else [bgc] * 3
        pal += a + b + [pal_pic[8]]
        show.append(pal)
    e.now(e.preset(8))
    e.now(clut_packs(show[1]))
    want = e.mem.copy()
    want[12:60, 6:294] = pic
    e.queue(e.sync(want))
    e.drain()
    ev, pstart, lend, tend = song(e.t + 3.0)
    notes_for(e, ev)

    def slot_y(p, i):
        return (5 + 2 * (2 * i + (p % 2))) * 12

    def line(p, li, nsung):
        base = 9 if p % 2 == 0 else 12
        return line_img(LYRICS[li], nsung, (8, base, base + 1, base + 2))

    def draw_page(p):
        want = e.mem.copy()
        for i in range(PER_PAGE):
            y = slot_y(p, i)
            want[y:y + 24, 6:294] = line(p, p * PER_PAGE + i, 0)
        return e.sync(want, rows=range(5, 17))
    e.queue(draw_page(0))
    e.drain()
    for p, ps in enumerate(pstart):
        e.at(ps - 0.4)
        if e.pending:
            stat("lyr-interleave", f"page {p + 1} was not ready in time")
            e.drain()
        e.now([clut_pack(show[p % 2], 1)])
        if p + 1 < len(pstart):
            e.queue(draw_page(p + 1))
        for (t, li, wi) in ev:
            if li // PER_PAGE != p:
                continue
            e.at(t)
            want = e.mem.copy()
            y = slot_y(p, li % PER_PAGE)
            want[y:y + 24, 6:294] = line(p, li, wi + 1)
            e.now(e.sync(want, rows=range(y // 12, y // 12 + 2), xor_only=True))
    e.at(tend + 1.5)
    return e


# ======================================================================= colours & edges
def t_raster():
    e = Enc()
    start(e)
    card(e, "MID-FRAME COLOR CHANGE", [
        "CAN A COLOR CHANGE PART WAY DOWN THE SCREEN?",
        "THE BOX SWAPS BETWEEN TEAL AND PURPLE:",
        "BEEP 1: 60 TIMES A SECOND (NTSC RATE)",
        "BEEP 2: 50 TIMES A SECOND (PAL RATE)",
        "",
        "A SLOWLY ROLLING LINE ACROSS THE BOX MEANS THE",
        "PLAYER CHANGES COLORS MID-PICTURE: TOP AND BOTTOM",
        "COULD THEN HAVE DIFFERENT COLOR SETS. A WHOLE BOX",
        "SLOWLY CHANGING OR SHIMMERING MEANS IT DOES NOT."])
    A = [(0, 0, 0), (3, 8, 8), (15, 15, 15)] + [(0, 0, 0)] * 13
    B = [(0, 0, 0), (8, 4, 9), (15, 15, 15)] + [(0, 0, 0)] * 13
    e.now(e.preset(0))
    e.now(clut_packs(A))
    want = blank()
    want[60:168, 54:246] = 1
    e.queue(e.sync(want))
    e.drain()
    for every, secs, txt in ((5, 12, "60 SWAPS A SECOND"), (6, 12, "50 SWAPS A SECOND")):
        e.queue(label(e, want, txt, 2, 0))
        e.drain()
        s0 = e.n
        e.beeps.append(e.t)
        for k in range(secs * PPS // every):
            e.fix(s0 + k * every, clut_pack(B if k % 2 else A, 0))
        e.run_until(s0 + secs * PPS)
    e.now(clut_packs(A))
    e.run_until(e.n + PPS)
    return e


def t_overscan():
    e = Enc()
    start(e)
    card(e, "HIDDEN EDGES", [
        "CD+G MEMORY IS 300 X 216. ONLY 288 X 192 IS MEANT",
        "TO SHOW. THIS TRACK DRAWS RED STRIPES AND TEXT IN",
        "THE HIDDEN EDGE TILES AND A WHITE FRAME ON THE",
        "LAST VISIBLE PIXELS.",
        "",
        "IF YOU SEE RED, YOUR PLAYER SHOWS THE HIDDEN",
        "EDGES, AND WE COULD USE THE EXTRA SPACE.",
        "THE BORDER COLOR IS SET TO GREEN."])
    pal = [(0, 0, 5), (15, 15, 15), (15, 13, 0), (15, 0, 0), (0, 12, 0)] + [(0, 0, 0)] * 11
    e.now(e.preset(0))
    e.now(clut_packs(pal))
    e.now(e.border(4))
    want = blank()
    want[0:12, :] = 3
    want[204:216, :] = 3
    want[:, 0:6] = 3
    want[:, 294:300] = 3
    put_text(want, "HIDDEN TOP ROW", 2, 1, 1, origin=(0, 6))
    put_text(want, "HIDDEN BOTTOM ROW", 2, 1, 1, origin=(204, 6))
    v = want[12:204, 6:294]
    v[0, :] = 1
    v[-1, :] = 1
    v[:, 0] = 1
    v[:, -1] = 1
    put_text(want, "WHITE FRAME IS THE", 70, 2, 2)
    put_text(want, "EDGE OF SAFE AREA", 96, 2, 2)
    e.queue(e.sync(want))
    e.drain()
    e.run_until(e.n + 12 * PPS)
    return e


def t_maxload():
    e = Enc()
    start(e)
    card(e, "FULL SPEED DATA", [
        "EVERY ONE OF THE 300 PACKS A SECOND CARRIES A",
        "DRAWING COMMAND FOR 10 SECONDS (STRIPES SWEEP",
        "ACROSS, ONE TILE AT A TIME).",
        "THEN 10 SECONDS WHERE EVERY OTHER PACK ALSO",
        "RELOADS THE COLOR TABLE.",
        "",
        "THE PLAYER SHOULD KEEP UP WITHOUT GLITCHES,",
        "FREEZING OR LOSING SOUND SYNC."])
    pal = [(0, 0, 4), (2, 5, 12), (15, 15, 15)] + [(0, 0, 0)] * 13
    e.now(e.preset(0))
    e.now(clut_packs(pal))
    cells = [(r, c) for r in range(1, 17) for c in range(1, 49)]
    yy, xx = np.mgrid[0:216, 0:300]
    for phase, secs in ((0, 10), (1, 10)):
        e.beeps.append(e.t)
        end = e.n + secs * PPS
        k = 0
        while e.n < end:
            r, c = cells[k % len(cells)]
            sh = e.n // 3
            tile = (((xx[r * 12:r * 12 + 12, c * 6:c * 6 + 6] + yy[r * 12:r * 12 + 12, c * 6:c * 6 + 6] + sh)
                     // 8) % 2).astype(np.uint8)
            e.mem[r * 12:r * 12 + 12, c * 6:c * 6 + 6] = tile
            e.now([tp(6, 0, 1, r, c, [int(v) for v in (tile * np.array([32, 16, 8, 4, 2, 1])).sum(1)])])
            if phase == 1:
                e.now([clut_pack(pal, k % 2)])
            k += 1
    e.run_until(e.n + PPS)
    return e


def t_channels():
    e = Enc()
    start(e)
    card(e, "CHANNELS", [
        "CD+G HAS 16 CHANNELS, MEANT FOR THINGS LIKE A",
        "SECOND LANGUAGE. MOST PLAYERS SHOW 0 AND 1.",
        "FOUR LINES FOLLOW, EACH SENT ON ITS OWN CHANNEL.",
        "",
        "IF YOUR PLAYER HAS A CHANNEL OR LANGUAGE BUTTON,",
        "TRY IT DURING THIS TRACK. IF CHANNELS 2 AND 3 CAN",
        "BE SWITCHED ON, WE COULD HIDE DUET PARTS OR A",
        "SECOND LANGUAGE ON THE SAME DISC."])
    pal = [(0, 0, 5), (15, 15, 15), (15, 13, 0), (6, 15, 6), (15, 8, 8)] + [(0, 0, 0)] * 11
    e.now(e.preset(0))
    e.now(clut_packs(pal))
    for ch, row, col in ((0, 2, 1), (1, 6, 2), (2, 10, 3), (3, 14, 4)):
        want = e.mem.copy()
        put_text(want, f"CHANNEL {ch}", (row - 1) * 12 + 5, col, 2)
        e.queue(e.sync(want, rows=range(row, row + 2), ch=ch))
    e.drain()
    e.run_until(e.n + 15 * PPS)
    return e


TRACKS = [
    ("color-cycling", "Color cycling speeds", t_cycle),
    ("flipbook", "Flipbook in 4 bits", t_flipbook),
    ("pan-1bit", "Sideways pan 1-bit", lambda: t_pan("1bit")),
    ("pan-2bit", "Sideways pan 2-bit", lambda: t_pan("2bit")),
    ("pan-4bit", "Sideways pan 16 colors", lambda: t_pan("4bit")),
    ("pan-up", "Upward pan", lambda: t_pan("up")),
    ("sprites", "Moving ball sizes", t_sprites),
    ("layer", "Ball over a picture", t_layer),
    ("scroll-anim", "Scroll plus animation", t_scroll_anim),
    ("dither", "Dithering", t_dither),
    ("temporal", "Flicker dithering", t_temporal),
    ("video-full", "Video full screen", t_video_full),
    ("video-window", "Video small window", t_video_window),
    ("video-db", "Tear-free video", t_video_db),
    ("lyr-classic", "Lyrics clear and draw", t_lyr_classic),
    ("lyr-drawover", "Lyrics draw over sung lines", t_lyr_drawover),
    ("lyr-scroll", "Lyrics scrolling", t_lyr_scroll),
    ("lyr-fade", "Lyrics fade and reveal", t_lyr_fade),
    ("lyr-instant4", "Lyrics instant 4 colors", t_lyr_instant4),
    ("lyr-pairs3", "Lyrics instant band, 7-color picture", lambda: t_lyr_pairs(3)),
    ("lyr-pairs2", "Lyrics instant band, 12-color picture", lambda: t_lyr_pairs(2)),
    ("lyr-interleave", "Lyrics instant interleaved, 9-color picture", t_lyr_interleave),
    ("raster", "Mid-frame color change", t_raster),
    ("overscan", "Hidden edges", t_overscan),
    ("maxload", "Full speed data", t_maxload),
    ("channels", "Channels", t_channels),
]


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = sys.argv[1]
    first = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 1
    only = None
    for a in sys.argv[2:]:
        if a.startswith("only="):
            only = set(a[5:].split(","))
    os.makedirs(out, exist_ok=True)
    total = 0
    for i, (key, name, fn) in enumerate(TRACKS):
        num = first + i
        if only and key not in only:
            continue
        t0 = time.time()
        print(f"{num:02d} {name}")
        e = fn()
        e.drain()
        while e.fixed:
            e.step()
        data = b"".join(e.out)
        secs = len(e.out) / PPS
        base = os.path.join(out, f"{num:02d} {name}")
        with open(base + ".cdg", "wb") as f:
            f.write(data)
        write_audio(base + ".wav", secs, e.beeps, e.notes)
        to_mp3(base + ".wav", base + ".mp3")
        os.remove(base + ".wav")
        busy = sum(1 for p in e.out if p != bytes(24))
        stat(key, f"length {secs:.1f}s, {100 * busy / len(e.out):.0f}% of packs used")
        total += secs
        print(f"   built in {time.time() - t0:.0f}s")
    with open(os.path.join(out, "stats.txt"), "a") as f:
        for key, lines in STATS.items():
            f.write(key + "\n" + "".join(f"  {ln}\n" for ln in lines))
    print(f"total {total / 60:.1f} min")


if __name__ == "__main__":
    main()
