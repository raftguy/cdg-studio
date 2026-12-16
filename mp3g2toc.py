#!/usr/bin/env python3
"""
mp3g2toc.py - turn MP3+G karaoke songs into a cdrdao disc image you can burn as a CD+G.

Usage:
    python3 mp3g2toc.py OUTPUT_DIR SONG [SONG ...]

Each SONG can be:
  - an .mp3 with a .cdg of the same name next to it,
  - a .zip downloaded from CD+G Studio, or
  - a folder holding any of those.
Songs go on the disc in the order given; files inside a folder or .zip go in name order.

Then burn:
    cdrdao write --device <your burner> --speed 8 --eject OUTPUT_DIR/disc.toc

Needs ffmpeg on your PATH (brew install ffmpeg). On a Mac without ffmpeg, the built-in
afconvert is used instead.

This file is also the disc builder inside "Burn CD+G/Burn CD+G.command". Edit it here, then
run  python3 tools/sync_burn.py  to copy it into the helper and into index.html.
"""
import os
import re
import shutil
import subprocess
import sys
import zipfile

AUDIO = 2352      # bytes of audio per CD sector (588 stereo 16-bit samples)
SUB = 96          # bytes of R-W subcode per sector (4 CD+G packs x 24 bytes)
MIN_SECTORS = 300  # CD tracks must be at least 4 seconds (75 sectors a second)
MAX_MINUTES = 79.5  # what fits on an 80-minute CD-R, with a little room to spare


class DiscError(Exception):
    """A problem worth telling the user about in plain words."""


def natural(s):
    """Sort key that puts "2 Song" before "10 Song"."""
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def expand(inputs, work):
    """Turn the given .mp3/.cdg files, .zip files and folders into one list of files, in order.

    CD+G Studio .zip downloads are unpacked into WORK/src.
    """
    src = os.path.join(work, "src")
    items = []

    def add(p):
        p = os.fspath(p)
        name = os.path.basename(p)
        if name.lower().endswith(".zip"):
            d = os.path.join(src, os.path.splitext(name)[0])
            with zipfile.ZipFile(p) as z:
                for m in z.namelist():
                    base = os.path.basename(m)
                    if base and not base.startswith(".") and os.path.splitext(base)[1].lower() in (".mp3", ".cdg"):
                        os.makedirs(d, exist_ok=True)
                        with z.open(m) as f, open(os.path.join(d, base), "wb") as o:
                            shutil.copyfileobj(f, o)
            if os.path.isdir(d):
                items.extend(os.path.join(d, f) for f in sorted(os.listdir(d), key=natural))
        elif os.path.isfile(p):
            items.append(p)
            # A .cdg next to a named .mp3 is picked up too.
            cdg = os.path.splitext(p)[0] + ".cdg"
            if p.lower().endswith(".mp3") and os.path.isfile(cdg) and cdg not in items:
                items.append(cdg)
        elif os.path.isdir(p):
            for f in sorted(os.listdir(p), key=natural):
                if not f.startswith("."):
                    add(os.path.join(p, f))
        else:
            raise DiscError(f"Can't find {p}")

    for p in inputs:
        add(p)
    return items


def pair(items):
    """Match each .mp3 with the .cdg of the same name. Returns (pairs, names of skipped mp3s)."""
    cdgs = {os.path.splitext(i)[0].lower(): i for i in items if i.lower().endswith(".cdg")}
    pairs, skipped, seen = [], [], set()
    for i in items:
        if i.lower().endswith(".mp3") and i not in seen:
            seen.add(i)
            c = cdgs.get(os.path.splitext(i)[0].lower())
            if c:
                pairs.append((i, c))
            else:
                skipped.append(os.path.basename(i))
    return pairs, skipped


def aiff_pcm(data):
    """The sample bytes of an AIFF file (big-endian 16-bit, as afconvert writes it)."""
    if data[:4] != b"FORM":
        raise ValueError("not an AIFF file")
    p = 12
    while p + 8 <= len(data):
        cid, size = data[p:p + 4], int.from_bytes(data[p + 4:p + 8], "big")
        if cid == b"SSND":
            off = int.from_bytes(data[p + 8:p + 12], "big")
            return data[p + 16 + off:p + 8 + size]
        p += 8 + size + (size & 1)
    raise ValueError("no audio in AIFF file")


def decode(mp3, work):
    """Raw 16-bit big-endian 44.1 kHz stereo, the layout cdrdao expects."""
    if shutil.which("ffmpeg"):
        return subprocess.run(["ffmpeg", "-v", "error", "-i", mp3, "-f", "s16be", "-ar", "44100", "-ac", "2", "-"],
                              check=True, stdout=subprocess.PIPE).stdout
    if shutil.which("afconvert"):
        out = os.path.join(work, "decode.aiff")
        subprocess.run(["afconvert", "-f", "AIFF", "-d", "BEI16@44100", "-c", "2", mp3, out], check=True)
        with open(out, "rb") as f:
            pcm = aiff_pcm(f.read())
        os.remove(out)
        return pcm
    raise DiscError("ffmpeg is needed to read MP3 files (brew install ffmpeg)")


def write_track(pcm, graphics, out_bin):
    """Interleave [2352 audio][96 subcode] per sector, as cdrdao expects. Returns the sector count."""
    sectors = max(-(-len(pcm) // AUDIO), -(-len(graphics) // SUB), MIN_SECTORS)
    pcm = pcm.ljust(sectors * AUDIO, b"\0")
    graphics = graphics.ljust(sectors * SUB, b"\0")
    with open(out_bin, "wb") as out:
        for i in range(sectors):
            out.write(pcm[i * AUDIO:(i + 1) * AUDIO])
            out.write(graphics[i * SUB:(i + 1) * SUB])
    return sectors


def toc(names):
    # RW = packed R-W subcode (what .cdg files contain). cdrdao passes the packs on as they
    # are, so their check bytes must already be in the .cdg (the editor fills them in).
    lines = ["CD_DA", ""]
    for name in names:
        lines += ["TRACK AUDIO RW", "NO COPY", f'DATAFILE "{name}"', ""]
    return "\n".join(lines)


def minutes(total_sectors):
    return (total_sectors + 150) / 75 / 60  # plus the 2-second lead-in


def mmss(m):
    return f"{int(m)}:{int(m % 1 * 60):02d}"


def build(outdir, inputs, decoder=decode, log=print):
    """Build OUTPUT_DIR/disc.toc and its trackNN.bin files. Returns the total length in minutes."""
    os.makedirs(outdir, exist_ok=True)
    pairs, skipped = pair(expand(inputs, outdir))
    for s in skipped:
        log(f"  Skipping {s}: no matching .cdg file")
    if not pairs:
        raise DiscError("No MP3 + CDG pairs found.")
    names, total = [], 0
    for n, (mp3, cdg) in enumerate(pairs, 1):
        try:
            pcm = decoder(mp3, outdir)
        except DiscError:
            raise
        except Exception as e:
            raise DiscError(f"Couldn't read {os.path.basename(mp3)} ({e}).")
        with open(cdg, "rb") as f:
            graphics = f.read()
        name = f"track{n:02d}.bin"
        sectors = write_track(pcm, graphics, os.path.join(outdir, name))
        names.append(name)
        total += sectors
        log(f"  {n:2d}. {os.path.splitext(os.path.basename(mp3))[0]}  ({mmss(sectors / 75 / 60)})")
    shutil.rmtree(os.path.join(outdir, "src"), ignore_errors=True)
    with open(os.path.join(outdir, "disc.toc"), "w") as f:
        f.write(toc(names))
    mins = minutes(total)
    log(f"\n  Total: {mmss(mins)} of 80:00")
    if mins > MAX_MINUTES:
        raise DiscError("That's too long for one CD-R. Take some songs out and try again.")
    return mins


def main(argv):
    if len(argv) < 2:
        print(__doc__.strip(), file=sys.stderr)
        return 1
    try:
        build(argv[0], argv[1:])
    except DiscError as e:
        print(e, file=sys.stderr)
        return 2
    if sys.argv[0] != "-":  # not when run from inside the Burn CD+G helper
        print(f"Wrote {os.path.join(argv[0], 'disc.toc')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
