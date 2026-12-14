#!/usr/bin/env python3
"""
mp3g2toc.py - turn MP3+G karaoke pairs (song.mp3 + song.cdg) into a
cdrdao disc image you can burn as a CD+G.

Usage:
    python3 mp3g2toc.py OUTPUT_DIR song1.mp3 song2.mp3 ...
    (each songN.mp3 needs a songN.cdg with the same name next to it)

Then burn:
    cdrdao write --device <your burner> --speed 8 --eject OUTPUT_DIR/disc.toc

Needs ffmpeg on your PATH (brew install ffmpeg).
"""
import os
import subprocess
import sys

AUDIO = 2352   # bytes of audio per CD sector (588 stereo 16-bit samples)
SUB = 96       # bytes of R-W subcode per sector (4 CD+G packs x 24 bytes)


def build_track(mp3, out_bin):
    cdg = os.path.splitext(mp3)[0] + ".cdg"
    if not os.path.exists(cdg):
        sys.exit(f"Missing lyrics file: {cdg}")

    # Decode MP3 to raw big-endian 16-bit 44.1 kHz stereo (cdrdao's raw format)
    pcm = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", mp3, "-f", "s16be",
         "-ar", "44100", "-ac", "2", "-"],
        check=True, stdout=subprocess.PIPE).stdout
    with open(cdg, "rb") as f:
        graphics = f.read()

    sectors = max(-(-len(pcm) // AUDIO), -(-len(graphics) // SUB))
    sectors = max(sectors, 4 * 75)  # CD tracks must be at least 4 seconds
    pcm = pcm.ljust(sectors * AUDIO, b"\0")
    graphics = graphics.ljust(sectors * SUB, b"\0")

    # Interleave: [2352 audio][96 subcode] per sector, as cdrdao expects
    with open(out_bin, "wb") as out:
        for i in range(sectors):
            out.write(pcm[i * AUDIO:(i + 1) * AUDIO])
            out.write(graphics[i * SUB:(i + 1) * SUB])
    return sectors


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    outdir, songs = sys.argv[1], sys.argv[2:]
    os.makedirs(outdir, exist_ok=True)

    toc = ["CD_DA", ""]
    total = 0
    for n, mp3 in enumerate(songs, 1):
        name = f"track{n:02d}.bin"
        secs = build_track(mp3, os.path.join(outdir, name))
        total += secs
        print(f"Track {n:2d}: {os.path.basename(mp3)}  ({secs / 75:.0f}s)")
        # RW = packed R-W subcode (what .cdg files contain);
        # cdrdao interleaves it and adds the error-correction data.
        toc += ["TRACK AUDIO RW", "NO COPY", f'DATAFILE "{name}"', ""]

    with open(os.path.join(outdir, "disc.toc"), "w") as f:
        f.write("\n".join(toc))

    mins = (total + 150) / 75 / 60
    print(f"\nTotal: {mins:.1f} minutes "
          f"({'OK' if mins <= 79.5 else 'TOO LONG for an 80-min CD-R'})")
    print(f"Wrote {os.path.join(outdir, 'disc.toc')}")


if __name__ == "__main__":
    main()
