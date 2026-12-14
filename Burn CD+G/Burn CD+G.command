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
python3 - "$SONGS" "$WORK" <<'PY'
import os, re, shutil, subprocess, sys, zipfile
songs, work = sys.argv[1], sys.argv[2]
AUDIO, SUB = 2352, 96          # bytes per CD sector: audio, and CD+G lyric data
src = os.path.join(work, "src"); os.makedirs(src)

def natural(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]

# Unzip CD+G Studio downloads; take loose pairs as they are.
items = []
for name in sorted(os.listdir(songs), key=natural):
    p = os.path.join(songs, name)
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
            items += [os.path.join(d, f) for f in sorted(os.listdir(d), key=natural)]
    elif os.path.isfile(p):
        items.append(p)
    elif os.path.isdir(p):
        items += [os.path.join(p, f) for f in sorted(os.listdir(p), key=natural)]

cdgs = {os.path.splitext(i)[0].lower(): i for i in items if i.lower().endswith(".cdg")}
pairs, skipped = [], []
for i in items:
    if i.lower().endswith(".mp3"):
        c = cdgs.get(os.path.splitext(i)[0].lower())
        (pairs.append((i, c)) if c else skipped.append(os.path.basename(i)))
for s in skipped:
    print(f"  Skipping {s}: no matching .cdg file")
if not pairs:
    print("No MP3 + CDG pairs found."); sys.exit(2)

def aiff_pcm(path):
    d = open(path, "rb").read()
    if d[:4] != b"FORM": raise ValueError("not an AIFF file")
    p = 12
    while p + 8 <= len(d):
        cid, size = d[p:p+4], int.from_bytes(d[p+4:p+8], "big")
        if cid == b"SSND":
            off = int.from_bytes(d[p+8:p+12], "big")
            return d[p+16+off:p+8+size]
        p += 8 + size + (size & 1)
    raise ValueError("no audio in AIFF file")

def decode(mp3):
    # Raw 16-bit big-endian 44.1 kHz stereo, the layout cdrdao expects.
    if shutil.which("ffmpeg"):
        return subprocess.run(["ffmpeg", "-v", "error", "-i", mp3, "-f", "s16be", "-ar", "44100", "-ac", "2", "-"],
                              check=True, stdout=subprocess.PIPE).stdout
    out = os.path.join(work, "decode.aiff")
    subprocess.run(["afconvert", "-f", "AIFF", "-d", "BEI16@44100", "-c", "2", mp3, out], check=True)
    pcm = aiff_pcm(out); os.remove(out); return pcm

toc, total = ["CD_DA", ""], 0
for n, (mp3, cdg) in enumerate(pairs, 1):
    try:
        pcm = decode(mp3)
    except Exception as e:
        print(f"Couldn't read {os.path.basename(mp3)} ({e})."); sys.exit(3)
    g = open(cdg, "rb").read()
    sectors = max(-(-len(pcm) // AUDIO), -(-len(g) // SUB), 300)
    pcm, g = pcm.ljust(sectors * AUDIO, b"\0"), g.ljust(sectors * SUB, b"\0")
    name = f"track{n:02d}.bin"
    with open(os.path.join(work, name), "wb") as o:
        for i in range(sectors):
            o.write(pcm[i*AUDIO:(i+1)*AUDIO]); o.write(g[i*SUB:(i+1)*SUB])
    total += sectors
    secs = sectors / 75
    print(f"  {n:2d}. {os.path.splitext(os.path.basename(mp3))[0]}  ({int(secs//60)}:{int(secs%60):02d})")
    toc += ["TRACK AUDIO RW", "NO COPY", f'DATAFILE "{name}"', ""]
open(os.path.join(work, "disc.toc"), "w").write("\n".join(toc))
mins = (total + 150) / 75 / 60
print(f"\n  Total: {int(mins)}:{int(mins%1*60):02d} of 80:00")
if mins > 79.5:
    print("  That's too long for one CD-R. Move some songs out of the folder and try again.")
    sys.exit(4)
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
  i=0; printf '%s\n' "$DRIVES" | while IFS='|' read -r d m; do i=$((i+1)); say "  $i. $m"; done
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
