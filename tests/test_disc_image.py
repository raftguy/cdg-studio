"""Tests for mp3g2toc.py, the disc-image builder shared by the command line and the Burn CD+G helper."""
import os
import shutil
import subprocess
import sys
import zipfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import mp3g2toc as m  # noqa: E402

SECTOR = m.AUDIO + m.SUB


def fake_decoder(pcm_by_name):
    """Stands in for ffmpeg: returns the given PCM bytes for each .mp3, by file name."""
    def decode(mp3, work):
        return pcm_by_name[os.path.basename(mp3)]
    return decode


def touch(path, data=b""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return path


def read_bin(path):
    with open(path, "rb") as f:
        return f.read()


def test_natural_order():
    names = ["10 Ten.mp3", "2 Two.mp3", "1 One.mp3", "b.mp3", "A.mp3"]
    assert sorted(names, key=m.natural) == ["1 One.mp3", "2 Two.mp3", "10 Ten.mp3", "A.mp3", "b.mp3"]


def test_track_interleaves_audio_and_lyric_data(tmp_path):
    # 400 sectors of audio, each sector filled with its own number; lyric data shorter than the audio.
    pcm = b"".join(bytes([i % 256]) * m.AUDIO for i in range(400))
    cdg = b"".join(bytes([0x40 | (i % 64)]) * m.SUB for i in range(350))
    out = tmp_path / "t.bin"
    assert m.write_track(pcm, cdg, out) == 400
    data = read_bin(out)
    assert len(data) == 400 * SECTOR
    for i in (0, 1, 299, 349):
        sector = data[i * SECTOR:(i + 1) * SECTOR]
        assert sector[:m.AUDIO] == bytes([i % 256]) * m.AUDIO
        assert sector[m.AUDIO:] == bytes([0x40 | (i % 64)]) * m.SUB
    # Past the end of the lyric data, the subcode is padded with zeros.
    assert data[399 * SECTOR + m.AUDIO:] == b"\0" * m.SUB


def test_track_is_as_long_as_the_longer_input_and_at_least_4_seconds(tmp_path):
    out = tmp_path / "t.bin"
    assert m.write_track(b"\1" * 10, b"\2" * 10, out) == m.MIN_SECTORS
    assert m.write_track(b"\1" * (m.AUDIO * 500), b"\2" * (m.SUB * 600), out) == 600
    assert m.write_track(b"\1" * (m.AUDIO * 600 + 1), b"", out) == 601
    assert len(read_bin(out)) == 601 * SECTOR


def test_toc():
    assert m.toc(["track01.bin", "track02.bin"]) == (
        'CD_DA\n\nTRACK AUDIO RW\nNO COPY\nDATAFILE "track01.bin"\n\n'
        'TRACK AUDIO RW\nNO COPY\nDATAFILE "track02.bin"\n')


def test_build_from_a_folder_of_pairs_and_zips(tmp_path):
    songs = tmp_path / "Songs to burn"
    touch(songs / "10 Last.mp3")
    touch(songs / "10 Last.cdg", b"L" * 96)
    touch(songs / "2 Second.MP3")
    touch(songs / "2 second.cdg", b"S" * 96)          # names match regardless of case
    touch(songs / "3 No lyrics.mp3")                  # skipped: no .cdg
    touch(songs / ".DS_Store")
    with zipfile.ZipFile(songs / "1 First.zip", "w") as z:  # as CD+G Studio downloads it
        z.writestr("Artist - First.cdg", b"F" * 96)
        z.writestr("Artist - First.mp3", b"")
        z.writestr("__MACOSX/._Artist - First.mp3", b"junk")
    pcm = {"Artist - First.mp3": b"f" * m.AUDIO * 300, "2 Second.MP3": b"s" * m.AUDIO * 400,
           "10 Last.mp3": b"l" * m.AUDIO * 500}
    out, log = tmp_path / "disc", []
    mins = m.build(str(out), [str(songs)], decoder=fake_decoder(pcm), log=log.append)

    assert sorted(os.listdir(out)) == ["disc.toc", "track01.bin", "track02.bin", "track03.bin"]
    assert (out / "disc.toc").read_text() == m.toc(["track01.bin", "track02.bin", "track03.bin"])
    for n, (audio, sub, sectors) in enumerate([(b"f", b"F", 300), (b"s", b"S", 400), (b"l", b"L", 500)], 1):
        data = read_bin(out / f"track{n:02d}.bin")
        assert len(data) == sectors * SECTOR
        assert data[:m.AUDIO] == audio * m.AUDIO and data[m.AUDIO:SECTOR] == sub * m.SUB
    assert "  Skipping 3 No lyrics.mp3: no matching .cdg file" in log
    assert mins == pytest.approx((1200 + 150) / 75 / 60)


def test_build_from_named_files_keeps_their_order(tmp_path):
    a = touch(tmp_path / "a.mp3")
    touch(tmp_path / "a.cdg", b"A" * 96)
    b = touch(tmp_path / "b.mp3")
    touch(tmp_path / "b.cdg", b"B" * 96)
    out = tmp_path / "disc"
    m.build(str(out), [b, a], decoder=fake_decoder({"a.mp3": b"", "b.mp3": b""}), log=lambda s: None)
    assert read_bin(out / "track01.bin")[m.AUDIO] == ord("B")
    assert read_bin(out / "track02.bin")[m.AUDIO] == ord("A")


def test_build_with_no_pairs_fails(tmp_path):
    touch(tmp_path / "songs" / "lonely.mp3")
    with pytest.raises(m.DiscError, match="No MP3 \\+ CDG pairs"):
        m.build(str(tmp_path / "disc"), [str(tmp_path / "songs")], decoder=fake_decoder({}), log=lambda s: None)


def test_build_refuses_more_than_fits_on_a_cd(tmp_path):
    touch(tmp_path / "long.mp3")
    touch(tmp_path / "long.cdg")
    too_long = b"\0" * (m.AUDIO * 75 * 60 * 80)
    with pytest.raises(m.DiscError, match="too long"):
        m.build(str(tmp_path / "disc"), [str(tmp_path / "long.mp3")],
                decoder=fake_decoder({"long.mp3": too_long}), log=lambda s: None)


def test_unreadable_mp3_is_reported_by_name(tmp_path):
    touch(tmp_path / "bad.mp3")
    touch(tmp_path / "bad.cdg")

    def broken(mp3, work):
        raise subprocess.CalledProcessError(1, "ffmpeg")
    with pytest.raises(m.DiscError, match="Couldn't read bad.mp3"):
        m.build(str(tmp_path / "disc"), [str(tmp_path / "bad.mp3")], decoder=broken, log=lambda s: None)


def test_aiff_pcm():
    samples = bytes(range(16))
    ssnd = b"SSND" + (8 + len(samples)).to_bytes(4, "big") + b"\0" * 8 + samples
    comm = b"COMM" + (18).to_bytes(4, "big") + b"\0" * 18
    aiff = b"FORM" + (4 + len(comm) + len(ssnd)).to_bytes(4, "big") + b"AIFF" + comm + ssnd
    assert m.aiff_pcm(aiff) == samples
    with pytest.raises(ValueError):
        m.aiff_pcm(b"RIFF....WAVE")


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_real_mp3_as_the_helper_runs_it(tmp_path):
    """Decode a real MP3 with ffmpeg, running the builder from stdin the way Burn CD+G.command does."""
    songs = tmp_path / "Songs to burn"
    songs.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=5",
                    "-ac", "2", "-ar", "44100", str(songs / "01 Tone.mp3")], check=True)
    touch(songs / "01 Tone.cdg", b"\x09" * 24 * 300 * 5)
    work = tmp_path / "work"
    with open(os.path.join(ROOT, "mp3g2toc.py"), "rb") as src:
        r = subprocess.run([sys.executable, "-", str(work), str(songs)], stdin=src,
                           capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "1. 01 Tone" in r.stdout and "Wrote" not in r.stdout
    data = read_bin(work / "track01.bin")
    sectors = len(data) // SECTOR
    assert len(data) % SECTOR == 0 and 375 <= sectors <= 385   # 5 seconds, plus MP3 encoder padding
    audio = b"".join(data[i * SECTOR:i * SECTOR + m.AUDIO] for i in range(100, 110))
    assert audio.count(0) < len(audio) // 2                     # it's a tone, not silence
    assert data[m.AUDIO:SECTOR] == b"\x09" * m.SUB


def test_command_line_usage():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "mp3g2toc.py")], capture_output=True, text=True)
    assert r.returncode == 1 and "Usage" in r.stderr
