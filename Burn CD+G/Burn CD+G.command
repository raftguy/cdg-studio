#!/bin/bash
# Burn CD+G: burns karaoke songs (MP3 + CDG pairs) to a CD-R that plays lyrics on CD+G machines.
#
# 1. Put your songs in the "Songs to burn" folder next to this file. Use the .zip files
#    CD+G Studio downloads, or .mp3 + .cdg pairs with matching names.
#    Songs go on the disc in name order; put 01, 02... in front of the names to choose.
# 2. Double-click this file. The first time, macOS may say it can't check it:
#    right-click it, choose Open, then Open again.
#
# It installs the one tool it needs (cdrdao) the first time, finds your CD burner by
# itself, then burns. Nothing on your computer is changed apart from
# that install; the disc image is built in a temporary folder and deleted afterwards.

HERE="$(cd "$(dirname "$0")" && pwd)"
SONGS="$HERE/Songs to burn"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
WORK=""

say()  { printf '%s\n' "$*"; }
head1(){ printf '\n\033[1m%s\033[0m\n' "$*"; }
bye()  { [ -n "$WORK" ] && rm -rf "$WORK"; printf '\nPress Return to close this window.'; read -r _; exit "${1:-0}"; }
ask()  { printf '%s ' "$1"; read -r REPLY; }

clear 2>/dev/null
head1 "Burn CD+G"

# ---- songs folder -------------------------------------------------------------
if [ ! -d "$SONGS" ]; then mkdir -p "$SONGS"; fi
if ! find "$SONGS" -maxdepth 2 \( -iname '*.zip' -o -iname '*.mp3' \) -print -quit | grep -q .; then
  say "Put your songs in the \"Songs to burn\" folder (it's opening now), then double-click"
  say "Burn CD+G again. Use the .zip files from CD+G Studio, or .mp3 + .cdg pairs."
  command -v open >/dev/null && open "$SONGS"
  bye 0
fi

# ---- tools --------------------------------------------------------------------
if ! command -v cdrdao >/dev/null; then
  head1 "First-time setup"
  say "Burning needs a free tool called cdrdao, installed with Homebrew."
  if ! command -v brew >/dev/null; then
    say "Homebrew isn't installed yet. It's the standard way to add tools like this to a Mac."
    say "Installing it asks for your Mac password (nothing shows as you type) and can take"
    say "10 to 15 minutes the first time."
    ask "Install Homebrew now? [y/N]"
    case "$REPLY" in y|Y|yes|YES) ;; *) say "Okay, nothing was installed."; bye 1;; esac
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" || { say "Homebrew didn't install. See https://brew.sh"; bye 1; }
    for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)"; done
  fi
  say "Installing cdrdao..."
  brew install cdrdao || { say "cdrdao didn't install. Try running:  brew install cdrdao"; bye 1; }
fi
if ! command -v python3 >/dev/null || ! python3 -c 'import sys' 2>/dev/null; then
  say "Python 3 is missing. Run  xcode-select --install  in Terminal, then try again."; bye 1
fi
if ! command -v ffmpeg >/dev/null && ! command -v afconvert >/dev/null; then
  say "Installing ffmpeg to read the MP3 files..."
  brew install ffmpeg || { say "ffmpeg didn't install. Try running:  brew install ffmpeg"; bye 1; }
fi

# ---- build the disc image -------------------------------------------------------
head1 "Getting the songs ready"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/burncdg.XXXXXX")"
python3 - "$WORK" "$SONGS" <<'PY'  # the disc builder: a copy of mp3g2toc.py (tools/sync_burn.py)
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
PY
[ $? -eq 0 ] || bye 1

# ---- find the burner ------------------------------------------------------------
find_drives() { cdrdao scanbus 2>&1 | sed -nE 's/^(.*[^ ]) +: +([^,]+, *[^,]+),.*$/\1|\2/p'; }
head1 "Finding your CD burner"
while :; do
  DRIVES="$(find_drives)"
  COUNT=$(printf '%s' "$DRIVES" | grep -c . )
  [ "$COUNT" -gt 0 ] && break
  say "No CD burner found. Plug it in (straight into the Mac if you can, not through a hub)."
  ask "Press Return to look again, or type Q to quit:"
  case "$REPLY" in q|Q) bye 1;; esac
done
if [ "$COUNT" -eq 1 ]; then
  DEV="${DRIVES%%|*}"; say "Found: ${DRIVES##*|}"
else
  i=0; printf '%s\n' "$DRIVES" | while IFS='|' read -r _ m; do i=$((i+1)); say "  $i. $m"; done
  ask "Which one? [1-$COUNT]"
  LINE="$(printf '%s\n' "$DRIVES" | sed -n "${REPLY}p")"
  [ -n "$LINE" ] || { say "That's not one of the choices."; bye 1; }
  DEV="${LINE%%|*}"; say "Using: ${LINE##*|}"
fi

# ---- burn -----------------------------------------------------------------------
cd "$WORK" || bye 1
head1 "Insert a blank CD-R"
say "Use a CD-R, not a CD-RW. If your Mac asks what to do with the blank disc, click Ignore."
ask "Press Return when it's in."

head1 "Ready to burn"
say "Press Return to burn the disc."
say "Type R first if an earlier disc from this drive played music with no lyrics (raw mode)."
ask "Return to burn, R for raw mode, Q to quit:"
case "$REPLY" in q|Q) bye 0;; r|R) EXTRA="--driver generic-mmc-raw";; *) EXTRA="";; esac
# No test run: some drives treat cdrdao's --simulate as a real write and the disc ends up used.
SUDO=""
while :; do
  # shellcheck disable=SC2086
  if $SUDO cdrdao write --device "$DEV" --speed 8 $EXTRA --eject disc.toc; then
    head1 "Done!"
    say "Try the disc in your karaoke machine. If you hear music but the screen stays blank,"
    say "burn another disc and type R at the last step."
    bye 0
  fi
  say ""
  say "The burn didn't finish. If it stopped before writing (for example \"Cannot setup device\"),"
  say "the disc is still blank. Wait a few seconds after inserting it, click Ignore if macOS asks"
  say "about it, or plug the drive straight into the Mac. If it stopped partway, use a new CD-R."
  [ -z "$SUDO" ] && say "You can also try again with your Mac password (sudo), which some drives need."
  ask "Try again? [y/N]"
  case "$REPLY" in y|Y) ;; *) bye 1;; esac
  if [ -z "$SUDO" ]; then ask "Use your Mac password this time? [y/N]"; case "$REPLY" in y|Y) SUDO=sudo;; esac; fi
  ask "Put a blank CD-R in the drive, then press Return."
done
