"""Tests for the Burn CD+G helper and for the copies of it that tools/sync_burn.py keeps up to date."""
import os
import shutil
import stat
import subprocess
import sys
import zipfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HELPER = os.path.join(ROOT, "Burn CD+G", "Burn CD+G.command")


def test_copies_are_in_sync():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "sync_burn.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_helper_is_valid_bash_and_executable():
    subprocess.run(["bash", "-n", HELPER], check=True)
    assert os.stat(HELPER).st_mode & stat.S_IXUSR


@pytest.mark.skipif(not shutil.which("shellcheck"), reason="needs shellcheck")
def test_helper_passes_shellcheck():
    subprocess.run(["shellcheck", "-S", "warning", HELPER], check=True)


FAKE_CDRDAO = """#!/bin/sh
case "$1" in
  scanbus) echo "IODVDServices : HL-DT-ST, DVDRAM GP65NB60, RF01" ;;
  write) echo "$@" > "$LOG/args"; pwd > "$LOG/cwd"; cp disc.toc "$LOG/"; ls > "$LOG/files" ;;
esac
"""


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_helper_burns_with_a_stand_in_cdrdao(tmp_path):
    """Run the whole helper, answering its prompts, with a fake cdrdao that records what it was asked to burn."""
    helper_dir = tmp_path / "Burn CD+G"
    helper_dir.mkdir()
    shutil.copy(HELPER, helper_dir)
    songs = helper_dir / "Songs to burn"
    songs.mkdir()
    mp3 = tmp_path / "tone.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=5", str(mp3)], check=True)
    with zipfile.ZipFile(songs / "01 Artist - Song.zip", "w") as z:
        z.write(mp3, "Artist - Song.mp3")
        z.writestr("Artist - Song.cdg", b"\x09" * 24 * 1500)

    bin_dir, log = tmp_path / "bin", tmp_path / "log"
    bin_dir.mkdir()
    log.mkdir()
    fake = bin_dir / "cdrdao"
    fake.write_text(FAKE_CDRDAO)
    fake.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "LOG": str(log), "TMPDIR": str(tmp_path)}
    # Prompts: insert disc (Return), burn (Return), close window (Return).
    r = subprocess.run(["bash", str(helper_dir / "Burn CD+G.command")], input="\n\n\n", env=env,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "1. Artist - Song" in r.stdout
    assert "Found: HL-DT-ST, DVDRAM GP65NB60" in r.stdout
    assert "Done!" in r.stdout
    args = (log / "args").read_text().split()
    assert args[:3] == ["write", "--device", "IODVDServices"] and args[-1] == "disc.toc"
    assert "generic-mmc-raw" not in args
    assert (log / "disc.toc").read_text() == 'CD_DA\n\nTRACK AUDIO RW\nNO COPY\nDATAFILE "track01.bin"\n'
    assert "track01.bin" in (log / "files").read_text().split()
    # The temporary disc image is deleted afterwards.
    assert not os.path.exists((log / "cwd").read_text().strip())
