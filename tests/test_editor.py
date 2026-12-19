"""Browser tests for index.html: open a project, export it, and check what comes out.

The .cdg is checked with tests/cdg.py, a decoder written separately from the editor's own.
"""
import io
import json
import os
import xml.etree.ElementTree as ET
import zipfile

import pytest

from cdg import KNOWN, Screen, check_bytes_ok, hex_to_cdg, is_graphics, packets, screen_at
from conftest import FIXTURES, ROOT

PROJECT = os.path.join(FIXTURES, "two-screens.json")
BG, OUTLINE, TEXT, SUNG = 0, 1, 2, 3   # the editor's color slots
LYRICS = (TEXT, SUNG)


def download(page, click):
    with page.expect_download() as d:
        click()
    dl = d.value
    with open(dl.path(), "rb") as f:
        return dl.suggested_filename, f.read()


def open_project(page, path=PROJECT):
    page.set_input_files("#proj", path)
    page.wait_for_function("document.querySelector('#title').value !== 'Twinkle Twinkle'")


def tab(page, name):
    # A fresh page opens on the Songs page; the steps live in the song editor.
    if page.is_visible("#songspage"):
        page.click("#navsongs")
    page.click(f'[role=tab][data-tab="{name}"]')


def save_project(page):
    page.click("#projmenu > summary")
    page.click("#saveproj")


def lyrics_file(page, fmt, detail):
    tab(page, "export")
    page.select_option("#lyrfmt", fmt)
    if fmt != "srt":
        page.select_option("#lrcmode", detail)
    name, data = download(page, lambda: page.click("#dllrc"))
    return name, data.decode("utf-8")


def test_page_loads_with_the_sample_song(editor):
    assert editor.title() == "CD+G Studio"
    assert "Twin" in editor.input_value("#lyr")


@pytest.fixture
def cdg(editor):
    open_project(editor)
    tab(editor, "export")
    name, data = download(editor, lambda: editor.click("#dlzip"))
    assert name == "Test Artist - Test Song.zip"
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.testzip() is None                      # the editor's own zip writer, CRCs included
        # No MP3 loaded; the song's own .json rides along so the download can be opened again.
        assert z.namelist() == ["Test Artist - Test Song.cdg", "Test Artist - Test Song (CD+G Studio).json"]
        song = json.loads(z.read("Test Artist - Test Song (CD+G Studio).json"))
        assert song["title"] == "Test Song" and song["times"]
        return z.read("Test Artist - Test Song.cdg")


def test_cdg_is_whole_packets_for_the_length_of_the_song(cdg):
    assert len(cdg) % 24 == 0
    seconds = len(cdg) / 24 / 300
    # Last line ends at about 23.3 s; the end screen follows.
    assert 24 < seconds < 28


def test_cdg_packets_are_all_known_graphics_instructions(cdg):
    used = set()
    for p in packets(cdg):
        if any(p):
            assert is_graphics(p), p
            assert p[1] & 63 in KNOWN, p
            used.add(p[1] & 63)
    assert {1, 2, 6, 30, 31, 38} <= used


def test_cdg_packets_carry_their_check_bytes(cdg):
    # Players correct misread sub-code with these; a pack without them that is misread draws a
    # wrong tile (a black box on a rewritten line) until the tile is written again.
    live = [p for p in packets(cdg) if any(p)]
    assert live and all(check_bytes_ok(p) for p in live)
    assert any(p[20:24] != b"\0\0\0\0" for p in live)


def test_cdg_colors_come_from_the_project(cdg):
    look = json.load(open(PROJECT))["look"]
    s = screen_at(cdg, 1)
    assert s.palette[BG] == hex_to_cdg(look["bg"])
    assert s.palette[TEXT] == hex_to_cdg(look["text"])
    assert s.palette[SUNG] == hex_to_cdg(look["sung"])
    assert s.palette[OUTLINE] == hex_to_cdg(look["out"])


def test_cdg_lines_are_drawn_before_they_are_sung_and_wiped_in_time(cdg):
    # Screen 1 (lines 1 and 2) is fully drawn before the first line starts at 5.0 s.
    before = screen_at(cdg, 4.95)
    bands = before.bands(LYRICS)
    assert len(bands) == 2, bands
    (a0, a1), (b0, b1) = bands
    assert a1 <= b0
    line1 = before.count(LYRICS, a0, a1)
    assert line1 > 100 and before.count([SUNG]) == 0

    # Mid-line: some of line 1 is sung, none of line 2.
    mid = screen_at(cdg, 5.6)
    assert 0 < mid.count([SUNG], a0, a1) < line1
    assert mid.count([SUNG], b0, b1) == 0

    # Line 1 ends at about 6.8 s; all of it is sung and nothing was lost in the wipe.
    after = screen_at(cdg, 7.5)
    assert after.count([SUNG], a0, a1) == line1 and after.count([TEXT], a0, a1) == 0
    assert after.count([SUNG], b0, b1) == 0
    assert screen_at(cdg, 10.4).count([TEXT], b0, b1) == 0


def test_cdg_second_screen_after_the_instrumental_break(cdg):
    # Screen 2 is a single line sung at 22.0 s.
    s = screen_at(cdg, 21.95)
    bands = s.bands(LYRICS)
    assert len(bands) == 1, bands
    assert s.count([SUNG]) == 0
    done = screen_at(cdg, 23.8)
    assert done.count([TEXT], *bands[0]) == 0 and done.count([SUNG], *bands[0]) > 0


def test_exact_preview_plays_without_errors(editor):
    """'Exact CD+G output' decodes the real track in the page; script errors fail the test."""
    open_project(editor)
    editor.check("#exact")
    editor.click("#play")
    editor.wait_for_timeout(500)
    editor.click("#play")


def test_lrc_line_timing(editor):
    open_project(editor)
    name, text = lyrics_file(editor, "lrc", "line")
    assert name == "Test Artist - Test Song.lrc"
    assert text == ("[ti:Test Song]\n[ar:Test Artist]\n[by:CD+G Studio]\n\n"
                    "[00:05.00]Hello there world\n"
                    "[00:08.00]Second line here\n"
                    "[00:10.43]\n"
                    "[00:22.00]Third line\n"
                    "[00:23.63]\n")


def test_lrc_word_timing(editor):
    open_project(editor)
    _, text = lyrics_file(editor, "lrc", "word")
    lines = text.splitlines()
    assert "[00:05.00]<00:05.00>Hel<00:05.40>lo <00:05.80>there <00:06.20>world<00:06.80>" in lines
    assert "[00:22.00]<00:22.00>Third <00:22.80>line<00:23.33>" in lines


def test_srt(editor):
    open_project(editor)
    name, text = lyrics_file(editor, "srt", None)
    assert name.endswith(".srt")
    cues = [c.splitlines() for c in text.strip().split("\n\n")]
    assert [c[0] for c in cues] == ["1", "2", "3"]
    assert [c[1].split(" --> ")[0] for c in cues] == ["00:00:05,000", "00:00:08,000", "00:00:22,000"]
    assert [c[2] for c in cues] == ["Hello there world", "Second line here", "Third line"]
    # A caption ends before the next one starts.
    assert cues[0][1].split(" --> ")[1] <= "00:00:07,950"


def test_ttml_word_timing(editor):
    open_project(editor)
    _, text = lyrics_file(editor, "ttml", "word")
    ns = {"tt": "http://www.w3.org/ns/ttml"}
    root = ET.fromstring(text)
    divs = root.findall(".//tt:div", ns)
    assert len(divs) == 2                                      # one per screen
    ps = root.findall(".//tt:p", ns)
    assert [p.get("begin") for p in ps] == ["00:00:05.000", "00:00:08.000", "00:00:22.000"]
    spans = ps[0].findall("tt:span", ns)
    assert [s.text for s in spans] == ["Hel", "lo", "there", "world"]
    assert [s.get("begin") for s in spans] == ["00:00:05.000", "00:00:05.400", "00:00:05.800", "00:00:06.200"]


def test_lrc_import_keeps_word_timing_and_applies_offset(editor):
    editor.set_input_files("#lrcin", os.path.join(FIXTURES, "words.lrc"))
    editor.wait_for_function("document.querySelector('#lyr').value.startsWith('One')")
    assert editor.input_value("#lyr") == "One two three\nFour five"
    assert editor.input_value("#title") == "Imported Song"
    _, text = lyrics_file(editor, "lrc", "word")
    lines = text.splitlines()
    # [offset:+500] moves everything 0.5 s earlier.
    assert lines[0] == "[ti:Imported Song]"
    assert "[00:03.00]<00:03.00>One <00:03.50>two <00:04.00>three<00:04.60>" in lines
    assert any(l.startswith("[00:06.50]<00:06.50>Four <00:07.10>five") for l in lines)


def test_save_and_reopen_project(editor):
    open_project(editor)
    name, data = download(editor, lambda: save_project(editor))
    assert name == "Test Artist - Test Song (CD+G project).json"
    saved, original = json.loads(data), json.load(open(PROJECT))
    assert saved["lyrics"] == original["lyrics"]
    assert saved["times"] == original["times"]
    assert saved["look"]["bg"] == original["look"]["bg"]
    assert [saved[k] for k in ("title", "artist", "mode")] == ["Test Song", "Test Artist", "word"]


def test_downloaded_burn_helper_matches_the_repository(editor):
    tab(editor, "export")
    name, data = download(editor, lambda: editor.click("#bhelp"))
    assert name == "Burn CD+G.zip"
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.testzip() is None
        files = {i.filename: i for i in z.infolist()}
        assert "Burn CD+G/Songs to burn/" in files
        with open(os.path.join(ROOT, "Burn CD+G", "Burn CD+G.command"), "rb") as f:
            assert z.read("Burn CD+G/Burn CD+G.command") == f.read()
        assert files["Burn CD+G/Burn CD+G.command"].external_attr >> 16 & 0o111   # executable
        with open(os.path.join(ROOT, "Burn CD+G", "READ ME.txt"), "rb") as f:
            readme = f.read().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")   # Windows line endings
        assert z.read("Burn CD+G/READ ME.txt") == readme


@pytest.mark.parametrize("pat,share", [("", 1.0), ("stripes", 2 / 3), ("checks", 1 / 2)])
def test_second_singer_fill_pattern(editor, tmp_path, pat, share):
    # A second singer's sung words can be striped or checked, so they read apart in black and white.
    o = json.load(open(PROJECT))
    o["singers"] = [2] + [1] * (len(o["lyrics"].split("\n")) - 1)
    o["look"]["pat2"] = pat
    path = tmp_path / "duet.json"
    path.write_text(json.dumps(o))
    open_project(editor, str(path))
    tab(editor, "export")
    _, data = download(editor, lambda: editor.click("#dlzip"))
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        cdg = z.read(z.namelist()[0])
    SUNG2 = 5
    (a0, a1), _ = screen_at(cdg, 4.95).bands(LYRICS)
    line = screen_at(cdg, 4.95).count(LYRICS, a0, a1)
    after = screen_at(cdg, 7.5)
    assert after.count([SUNG2], a0, a1) == pytest.approx(line * share, rel=0.08)
    assert after.count([SUNG2, TEXT], a0, a1) == line


def test_second_singer_pattern_color(editor, tmp_path):
    # The pattern's other color can be one of the song's colors instead of the unsung color.
    o = json.load(open(PROJECT))
    o["singers"] = [2] + [1] * (len(o["lyrics"].split("\n")) - 1)
    o["look"]["pat2"] = "stripes"
    path = tmp_path / "duet.json"
    path.write_text(json.dumps(o))
    open_project(editor, str(path))
    tab(editor, "look")
    editor.evaluate("document.querySelector('#g-duet').open=true")
    editor.click("#pc-sung2")
    editor.click('#pg-sung2 [data-pcv="title"]')
    assert editor.get_attribute('#pg-sung2 [data-pcv="title"]', "aria-pressed") == "true"
    tab(editor, "export")
    _, data = download(editor, lambda: editor.click("#dlzip"))
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        cdg = z.read(z.namelist()[0])
    SUNG2, TITLE = 5, 4
    (a0, a1), _ = screen_at(cdg, 4.95).bands(LYRICS)
    line = screen_at(cdg, 4.95).count(LYRICS, a0, a1)
    after = screen_at(cdg, 7.5)
    assert after.count([SUNG2], a0, a1) == pytest.approx(line * 2 / 3, rel=0.08)
    assert after.count([SUNG2, TITLE], a0, a1) == line


def _roll_project(tmp_path, pair_gap, wait=0):
    o = json.load(open(PROJECT))
    lines, times = [], []
    for p in range(6):
        s = 3 + 4 * p
        lines += [f"Top/line num/ber {p}", f"Bot/tom line num/ber {p}"]
        times += [[s, s + .4, s + .8, s + 1.2], [s + pair_gap + .5 * k for k in range(6)]]
    o.update(lyrics="\n".join(lines), times=times, shows=[None] * 12)
    o["look"] = dict(o["look"], lines=6, roll=True, rollWait=wait)
    path = tmp_path / "roll.json"
    path.write_text(json.dumps(o))
    return str(path)


def _frames(editor, path, both=False):
    from cdg import Screen, PACKET, PER_SECOND
    open_project(editor, path)
    tab(editor, "export")
    _, data = download(editor, lambda: editor.click("#dlzip"))
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        cdg = z.read(z.namelist()[0])
    s, out, text, every, due = Screen(), {}, {}, PER_SECOND // 10, None
    for i in range(0, len(cdg), PACKET):
        s.apply(cdg[i:i + PACKET])
        if (i // PACKET) % every == 0:
            due = round(i // PACKET / PER_SECOND, 1)
        # A tile with three colors takes two packets in a row (the second one XORs); look between
        # tiles, not halfway through one.
        nx = cdg[i + PACKET:i + 2 * PACKET]
        if due is not None and not (len(nx) == PACKET and nx[0] & 63 == 9 and nx[1] & 63 == 38
                                    and nx[6] & 31 == cdg[i + 6] & 31 and nx[7] & 63 == cdg[i + 7] & 63):
            out[due] = Screen.count(s, [SUNG], 48, 72)  # the first bottom line
            text[due] = Screen.count(s, [TEXT], 48, 72)
            due = None
    return (out, text) if both else out


@pytest.mark.parametrize("pair_gap", [0, 1.5])
def test_replace_sung_lines_never_unsings_the_line_below(editor, tmp_path, pair_gap):
    # On a 6-line screen of close pairs, swapping the top line must not redraw the line under it.
    sung = _frames(editor, _roll_project(tmp_path, pair_gap))
    end = 3 + pair_gap + 2.5
    seq = [sung[t] for t in sorted(sung) if 3 <= t <= end + .3]
    assert seq[-1] > 0
    assert all(b >= a for a, b in zip(seq, seq[1:])), seq


def test_paired_lines_swap_together_and_start_replacing_waits(editor, tmp_path):
    # A pair (same start) is cleared once both lines are sung; its replacement is drawn
    # right away, or later when Start replacing says to wait.
    def times(wait):
        sung, text = _frames(editor, _roll_project(tmp_path, 0, wait), both=True)
        ts = sorted(sung)
        cleared = min(t for t in ts if t > 5 and sung[t] == 0)
        drawn = min(t for t in ts if t >= cleared and text[t] > 0)
        return cleared, drawn
    c0, d0 = times(0)
    assert c0 > 5.5                      # not before the bottom line is sung (ends 5.5)
    assert d0 - c0 < 0.5                 # right away
    c1, d1 = times(100)
    assert abs(c1 - c0) < 0.3            # cleared at about the same time
    assert d1 > c1 + 0.8                 # drawn later


def test_instant_screens_leave_no_ghost_words(editor, tmp_path):
    # Instant screens hold two screens in one, half of each pixel each. A wipe that was still
    # waiting when the next screen showed used to be dropped, and came back later as ghost text.
    lines = ["Short one", "A much much longer line of words here", "Mid size line", "Tiny",
             "Another long long long line to show", "x y"]
    o = json.load(open(PROJECT))
    o.update(lyrics="\n".join(lines), shows=[None] * 6,
             times=[[2 + 2 * i + .3 * k for k in range(len(l.split()))] for i, l in enumerate(lines)])
    o["look"] = dict(o["look"], lines=2, instant=True)
    path = tmp_path / "instant.json"
    path.write_text(json.dumps(o))
    open_project(editor, str(path))
    tab(editor, "export")
    _, data = download(editor, lambda: editor.click("#dlzip"))
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        cdg = z.read(z.namelist()[0])
    s = screen_at(cdg, 10.5)  # third screen: a long line over "x y"
    bg = s.palette[s.px[150 * 300 + 150]]
    bands = s.bands(LYRICS)        # the bottom line's rows (the hidden half can add a band below it)
    b0, b1 = bands[1][0], bands[-1][1]
    stray = sum(1 for y in range(b0 - 4, b1 + 4) for x in range(210, 290) if s.palette[s.px[y * 300 + x]] != bg)
    assert stray == 0


@pytest.mark.parametrize("look", [{}, {"instant": True}, {"scroll": True},
                                  {"card": False}, {"card": False, "instant": True}, {"card": False, "scroll": True}])
def test_skipping_to_a_track_wipes_the_last_songs_screen(editor, tmp_path, look):
    # A player that skips to a track starts reading it a moment late, and can miss the clear
    # screen at its start. The screen is written again tile by tile, empty tiles too (and the
    # title screen, if there is one, as well), so whatever the last song left on screen is gone
    # before the lyrics start.
    lines = ["Hello there my friend", "How are you today", "Now the second singer"]
    o = json.load(open(PROJECT))
    o.update(lyrics="\n".join(lines), shows=[None] * 3,
             times=[[8 + 2.5 * i + .3 * k for k in range(len(l.split()))] for i, l in enumerate(lines)])
    o["look"] = dict(o["look"], **look)
    path = tmp_path / "skip.json"
    path.write_text(json.dumps(o))
    open_project(editor, str(path))
    tab(editor, "export")
    _, data = download(editor, lambda: editor.click("#dlzip"))
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        cdg = z.read([n for n in z.namelist() if n.endswith(".cdg")][0])
    want = Screen()                                  # just before the first words are sung
    for p in packets(cdg[:int(7.5 * 300) * 24]):
        want.apply(p)
    s = Screen()
    s.px[:] = bytes(range(16)) * (300 * 216 // 16)    # the last song's screen, in other colors
    s.palette = [(15 - k, k, 7) for k in range(16)]
    for i, p in enumerate(packets(cdg[:int(7.5 * 300) * 24])):
        if i >= 300:                                   # the player missed the first second
            s.apply(p)
    assert s.palette == want.palette
    bad = [i for i in range(300 * 216) if s.px[i] != want.px[i]]
    assert not bad, (len(bad), sorted({(i // 300 // 12, i % 300 // 6) for i in bad})[:20])


def _export(editor, tmp_path, o, name):
    path = tmp_path / name
    path.write_text(json.dumps(o))
    open_project(editor, str(path))
    tab(editor, "export")
    _, data = download(editor, lambda: editor.click("#dlzip"))
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return z.read(z.namelist()[0])


@pytest.mark.parametrize("size", [20, 28])
def test_smooth_scroll_leaves_no_sliver_of_a_line_at_the_edges(editor, tmp_path, size):
    # Between glides each line is wholly on screen or wholly off it: the tails of g, y and
    # commas of a line that has gone past the top used to stay showing with large text.
    from cdg import Screen, PACKET, PER_SECOND
    lines = ["I'm a ghost in a sheet", "I come down the street", "to a nu metal beat", "Gggg yyyy pppp, jjjj",
             "You were wearing a smile", "In the midst of a song", "Jumping, gypsy jig", "Last line, quickly"]
    o = json.load(open(PROJECT))
    o.update(lyrics="\n".join(lines), shows=[None] * 8,
             times=[[3 + 3 * i + .3 * k for k in range(len(l.split()))] for i, l in enumerate(lines)])
    o["look"] = dict(o["look"], scroll=True, scrollSize=size)
    cdg = _export(editor, tmp_path, o, "scroll.json")
    end = len(cdg) // PACKET / PER_SECOND - .1
    rest = [3 * i + .6 for i in range(2, 9)] + [end]   # each line settled, and the very end
    s, seen = Screen(), []
    for i in range(0, len(cdg), PACKET):
        s.apply(cdg[i:i + PACKET])
        if rest and i // PACKET >= rest[0] * PER_SECOND:
            t = rest.pop(0)
            lit = [y for y, row in enumerate(s.view()) if any(c != BG for c in row)]
            seen.append((t, lit[:1], lit[-1:]))
            if t == end:
                assert not lit, "the last line didn't glide all the way off"
            else:
                assert lit and lit[0] > 0 and lit[-1] < 191, seen
    assert not rest


@pytest.mark.parametrize("kind", ["right", "iris"])
def test_screen_wipe_replaces_the_screen_in_its_pattern(editor, tmp_path, kind):
    from cdg import PACKET, PER_SECOND
    lines = ["First screen line one", "First screen line two", "Second screen, gypsy", "Second screen bottom"]
    o = json.load(open(PROJECT))
    o.update(lyrics="\n".join(lines), shows=[None] * 4,
             times=[[3 + 6 * (i // 2) + 2 * (i % 2) + .3 * k for k in range(len(l.split()))] for i, l in enumerate(lines)])
    o["look"] = dict(o["look"], lines=2, trans=kind, transTime=1.0)
    cdg = _export(editor, tmp_path, o, "wipe.json")
    # When each column (or ring) of the lyrics first changes during the second screen's change.
    s, first = screen_at(cdg, 5.5), {}
    n, n1 = int(5.5 * PER_SECOND), int(9 * PER_SECOND)
    while n < n1:
        p, before = cdg[n * PACKET:(n + 1) * PACKET], bytes(s.px)
        s.apply(p)
        n += 1
        if not (p[0] & 63 == 9 and p[1] & 63 == 6):
            continue
        # A tile can take a few packets in a row; count it only if it ends up changed (the
        # skip-safety rewrite resends tiles just as they are).
        row, col = p[6] & 31, p[7] & 63
        while n < n1 and cdg[n * PACKET + 1] & 63 == 38 and cdg[n * PACKET + 6] & 31 == row and cdg[n * PACKET + 7] & 63 == col:
            s.apply(cdg[n * PACKET:(n + 1) * PACKET])
            n += 1
        if s.px != before:
            key = col if kind == "right" else round(((col * 6 + 3 - 150) ** 2 + (row * 12 + 6 - 108) ** 2) ** .5 / 12)
            first.setdefault(key, n - 1)
    keys = sorted(first)
    assert len(keys) > 5
    order = [first[k] for k in keys]
    assert order == sorted(order), first          # left to right / from the middle outward
    assert order[-1] - order[0] > .4 * PER_SECOND  # spread over the wipe, not all at once
    # The screen isn't cleared for a wipe: no memory preset while it happens.
    assert not any(cdg[n * PACKET + 1] & 63 == 1 and cdg[n * PACKET] & 63 == 9 for n in range(int(5.5 * PER_SECOND), int(9 * PER_SECOND)))
    s = screen_at(cdg, 9.5)
    assert s.count([TEXT, SUNG, OUTLINE]) > 0


@pytest.mark.parametrize("look", [{"instant": True, "outline": 0}, {"trans": "right"}])
def test_a_skip_mid_song_heals_within_a_refresh(editor, tmp_path, look):
    # A bumped or scratched disc can make the player lose data mid-song. Instant screens and wipes
    # build on what is already showing, so the damage used to stay. The whole screen is written
    # again every 15 s, so it heals.
    lines = ["hello there my friend", "how are you today", "now the second singer", "takes another turn"] * 5
    o = json.load(open(PROJECT))
    o.update(lyrics="\n".join(lines), shows=[None] * len(lines),
             times=[[8 + 2.5 * i + .3 * k for k in range(len(l.split()))] for i, l in enumerate(lines)])
    o["look"] = dict(o["look"], **look)
    path = tmp_path / "mid.json"
    path.write_text(json.dumps(o))
    open_project(editor, str(path))
    tab(editor, "export")
    _, data = download(editor, lambda: editor.click("#dlzip"))
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        cdg = z.read([n for n in z.namelist() if n.endswith(".cdg")][0])
    end = 45 * 300
    want, s = _play(cdg, 45), Screen()
    for i, p in enumerate(packets(cdg[:end * 24])):
        if not 20 * 300 <= i < 21 * 300:               # a second of data lost at 20 s
            s.apply(p)
    assert s.palette == want.palette
    assert s.px == want.px


def _play(cdg, upto, lose=None):
    """What a player shows after reading the first UPTO seconds, losing the packets in LOSE (s, s)."""
    s = Screen()
    for i, p in enumerate(packets(cdg[:int(upto * 300) * 24])):
        if not (lose and lose[0] * 300 <= i < lose[1] * 300):
            s.apply(p)
    return s


def _shown(s):
    return [s.palette[c] for row in s.view() for c in row]


def _song(look, n=16):
    # Four-line screens, from 8, 18, 28 and 38 s; a line every 2.5 s.
    lines = ["hello there my friend", "how are you today", "now the second singer", "takes another turn"] * (n // 4)
    o = json.load(open(PROJECT))
    o.update(lyrics="\n".join(lines), shows=[None] * len(lines),
             times=[[8 + 2.5 * i + .3 * k for k in range(len(l.split()))] for i, l in enumerate(lines)])
    o["look"] = dict(o["look"], lines=4, **look)
    return o


@pytest.mark.parametrize("look", [{}, {"trans": "right"}, {"instant": True}])
def test_rewrites_never_show_on_screen(editor, tmp_path, look):
    # Rewrites that mend skips resend tiles exactly as they are. A tile with 3 or more colors takes
    # a tile packet and XOR packets in a row, and a player can show it in between: resent every
    # 15 s and behind each sung line, those tiles flashed as a box running along the lines. Only
    # tiles that can be written with nothing showing in between are resent now. (Not counted: the
    # title screen, where everything is written again for a player that skipped to the track.)
    cdg = _export(editor, tmp_path, _song(look), "resend.json")
    s, n, N, shown, runs = Screen(), 0, len(cdg) // 24, [], 0
    while n < N:
        p = cdg[n * 24:(n + 1) * 24]
        m = n + 1
        while m < N and p[1] & 63 == 6 and cdg[m * 24 + 1] & 63 == 38 and cdg[m * 24 + 6] & 31 == p[6] & 31 and cdg[m * 24 + 7] & 63 == p[7] & 63:
            m += 1
        if p[0] & 63 == 9 and p[1] & 63 == 6 and p[6] & 31 < 18 and p[7] & 63 < 50 and n > 6 * 300:
            r, c = p[6] & 31, p[7] & 63
            idx = [(r * 12 + y) * 300 + c * 6 + x for y in range(12) for x in range(6)]
            before = [s.palette[s.px[i]] for i in idx]
            mids = []
            for k in range(n, m):
                s.apply(cdg[k * 24:(k + 1) * 24])
                mids.append([s.palette[s.px[i]] for i in idx])
            if mids[-1] == before:
                runs += 1
                if any(mid != before for mid in mids):
                    shown.append((n / 300, r, c))
            n = m
            continue
        s.apply(p)
        n += 1
    assert runs > 100
    assert not shown, shown[:10]


def test_a_highlight_lost_in_a_skip_is_gone_on_the_next_screen(editor, tmp_path):
    cdg = _export(editor, tmp_path, _song({}), "lost.json")
    # Line 2 (tile rows 6-7) is sung from 10.5 s to about 11.6 s; a skip loses 0.3 s in the
    # middle of it, leaving a gap. Mending it would flash its tiles, so it stays until the next
    # screen (at 18 s) replaces it.
    def line2(s):
        return _shown(s)[(6 * 12 - 12) * 288:(8 * 12 - 12) * 288]
    assert line2(_play(cdg, 11.7, (10.9, 11.2))) != line2(_play(cdg, 11.7))     # the gap
    assert _shown(_play(cdg, 19, (10.9, 11.2))) == _shown(_play(cdg, 19))


# Instant screens without an outline: with one, text tiles have three colors and can't be mended
# without a flash, so a skip there can last until a screen that is drawn from scratch.
@pytest.mark.parametrize("look", [{"instant": True, "outline": 0}, {"trans": "right"}])
def test_a_skip_never_shows_up_on_a_later_screen(editor, tmp_path, look):
    # A highlight or a tile lost in a skip used to come back on later screens drawn over the same
    # spot: words that start out half sung and flip back as the highlight passes.
    cdg = _export(editor, tmp_path, _song(look), "later.json")
    for lose in [(8.3, 8.6), (10.9, 11.2), (13.4, 13.7), (16.0, 16.3)]:
        for t in (19.5, 29.5, 39.5):           # the next three screens, while their first lines are sung
            assert _shown(_play(cdg, t, lose)) == _shown(_play(cdg, t)), (lose, t)


def test_lyrics_style_menu_shows_only_that_styles_settings(editor, tmp_path):
    # The four lyrics styles can't be combined, so they are one menu; a saved project's
    # instant/roll/scroll switches pick its entry.
    o = json.load(open(PROJECT))
    o["look"] = dict(o["look"], scroll=True)
    path = tmp_path / "scroll.json"
    path.write_text(json.dumps(o))
    open_project(editor, str(path))
    tab(editor, "look")
    editor.evaluate("document.querySelector('#g-adv').open = true")
    assert editor.input_value("#lstyle") == "scroll"
    assert editor.is_visible("#ssize") and not editor.is_visible("#nlines") and not editor.is_visible("#trans")
    editor.select_option("#lstyle", "draw")
    assert editor.is_visible("#trans") and editor.is_visible("#nlines") and not editor.is_visible("#ssize")
    assert not editor.is_visible("#transtime")
    editor.select_option("#trans", "diag")
    assert editor.is_visible("#transtime")
    editor.select_option("#lstyle", "roll")
    assert editor.is_visible("#rollwait") and not editor.is_visible("#trans")
    editor.select_option("#lstyle", "instant")
    assert not editor.is_visible("#rollwait") and editor.is_visible("#nlines")
    assert editor.inner_text("#gs-adv").startswith("Instant screens")


def test_instrumental_breaks_are_a_whole_song_section(editor):
    # The settings for every break sit in Look with the other whole-song sections; picking a
    # break there only previews it.
    open_project(editor)
    tab(editor, "look")
    editor.click("#g-inst>summary")
    assert editor.is_visible("#inst-style") and editor.is_visible("#lk-song")
    editor.wait_for_selector("#strip .st[data-key^='i']")
    n = editor.locator("#strip .st[data-key^='i']").count()
    assert n >= 1
    assert editor.locator("#ps-inst-n [data-brk]").count() == n
    editor.locator("#ps-inst-n [data-brk]").first.click()  # jumps the preview, stays in Look
    assert editor.is_visible("#lk-song") and editor.is_visible("#inst-style")
    editor.locator("#strip .st[data-key^='i']").first.click()
    assert editor.is_visible("#t-look") and not editor.is_visible("#lk-scr")
    editor.select_option("#inst-style", "bar")
    assert editor.inner_text("#gs-inst") == "Progress bar"


def test_screens_step_gives_one_break_its_own_style(editor):
    # Screens lists every screen; a break picked there can have its own style, and
    # "Use for all breaks" makes that style the song's.
    open_project(editor)
    tab(editor, "screens")
    editor.wait_for_selector("#scrlist [data-key^='i']")
    assert editor.locator("#scrlist [data-key]").count() == editor.locator("#strip .st").count()
    editor.locator("#scrlist [data-key^='i']").first.click()
    assert editor.inner_text("#ps-name").startswith("Instrumental break")
    assert editor.is_visible("#brk-own") and not editor.is_visible("#brk-dep")
    styles = "getTL().segs.filter(g => g.kind === 'inst').map(g => g.style)"
    before = editor.evaluate(styles)
    editor.click("label:has(#brk-own)")
    assert editor.is_visible("#brk-dep")
    other = "text" if before[0] != "text" else "bar"
    editor.select_option("#brk-style", other)
    editor.fill("#brk-text", "Solo!")
    after = editor.evaluate(styles)
    assert after[0] == other and after[1:] == before[1:]
    assert editor.evaluate("getTL().segs.find(g => g.kind === 'inst').text") == "Solo!"
    if len(before) > 1:
        editor.click("#brk-all")
        assert set(editor.evaluate(styles)) == {other}
        assert editor.evaluate("S.look.instStyle") == other and editor.evaluate("S.look.brk") is None
    else:
        editor.click("label:has(#brk-own)")
        assert editor.evaluate(styles) == before


def test_old_screen_keeps_being_sung_while_the_wipe_comes_down(editor, tmp_path):
    # The next screen shows (and its top-down wipe starts) while the bottom line of this one
    # is still being sung: that line goes on lighting up until the wipe reaches it.
    lines = ["First screen line one", "Bottom line sung slowly here", "Second screen, gypsy", "Second screen bottom"]
    o = json.load(open(PROJECT))
    o.update(lyrics="\n".join(lines), shows=[None, None, 6.0, None],
             times=[[3, 3.3, 3.6, 3.9], [5, 5.6, 6.2, 6.8, 7.4], [10, 10.3, 10.6], [12, 12.3, 12.6]])
    o["look"] = dict(o["look"], lines=2, trans="down", transTime=2.0)
    cdg = _export(editor, tmp_path, o, "overlap.json")
    sung = lambda t: screen_at(cdg, t).count([SUNG], 108, 204)   # the bottom line
    assert sung(6.9) > sung(6.1) > 0
    o["look"]["trans"] = "none"
    plain = _export(editor, tmp_path, o, "overlap-cut.json")
    a, b = screen_at(cdg, 9.5), screen_at(plain, 9.5)
    assert a.px == b.px                                   # the wipe ends on the same screen


def _bg_picture():
    import base64, zlib, struct
    # A small two-tone checkerboard PNG, so screens are drawn over a picture (no clear between them).
    w, h = 60, 40
    rows = b"".join(b"\0" + b"".join((b"\x30\x80\x30" if (x // 10 + y // 10) % 2 else b"\x90\xb0\xd0") for x in range(w)) for y in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")
    return "data:image/png;base64," + base64.b64encode(png).decode()


@pytest.mark.parametrize("trans", ["none", "down"])
def test_last_word_keeps_filling_while_the_next_screen_draws_over_a_picture(editor, tmp_path, trans):
    # The next screen is marked to show in the middle of the last word. Over a picture the screen
    # isn't cleared, so the last word goes on filling in until its tiles are drawn over.
    lines = ["First screen line one", "Bottom line ends right here", "Second screen top", "Second screen bottom"]
    o = json.load(open(PROJECT))
    o.update(lyrics="\n".join(lines), shows=[None, None, 7.6, None],
             times=[[3, 3.3, 3.6, 3.9], [5, 5.6, 6.2, 6.8, 7.4], [10, 10.3, 10.6], [12, 12.3, 12.6]],
             ends=[None, 8.4, None, None], img={"bg": _bg_picture(), "title": None, "end": None})
    o["look"] = dict(o["look"], lines=2, trans=trans, transTime=1.5, card=False)
    cdg = _export(editor, tmp_path, o, "late.json")
    b0, b1 = screen_at(cdg, 7.55).bands([SUNG, TEXT])[-1]      # the bottom line
    def sung(t):   # sung pixels in the last word ("here"), at the right end of the line
        s = screen_at(cdg, t)
        return sum(1 for y in range(b0, b1) for x in range(225, 294) if s.px[y * 300 + x] == SUNG)
    assert sung(7.95) > sung(7.6) + 20     # "here" keeps filling in after the next screen starts


def _gif(frames, w, h):
    """A minimal two-color animated GIF: each frame is a list of 0/1 rows. The LZW data is sent
    as plain codes with a clear code every two pixels, so the code size never grows."""
    import struct
    out = bytearray(b"GIF89a" + struct.pack("<HH", w, h) + bytes([0x80, 0, 0]) + bytes([0, 0, 0, 255, 255, 255]))
    out += b"\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00"
    for f in frames:
        out += b"\x21\xf9\x04\x00\x0a\x00\x00\x00" + b"\x2c" + struct.pack("<HHHH", 0, 0, w, h) + b"\x00\x02"
        px = [v for row in f for v in row]
        codes = []
        for i in range(0, len(px), 2):
            codes += [4] + px[i:i + 2]
        codes.append(5)
        bits, n, data = 0, 0, bytearray()
        for c in codes:
            bits |= c << n
            n += 3
            while n >= 8:
                data.append(bits & 255)
                bits >>= 8
                n -= 8
        if n:
            data.append(bits & 255)
        for i in range(0, len(data), 255):
            out += bytes([len(data[i:i + 255])]) + data[i:i + 255]
        out += b"\x00"
    return bytes(out + b"\x3b")


def _anim_project(n_frames, fps=3, nlines=12):
    import base64
    # A block that moves across a 48x20 picture: it fills the 288x120 picture area exactly.
    frames = [[[1 if 8 * k <= x < 8 * k + 8 or y == 0 else 0 for x in range(48)] for y in range(20)] for k in range(n_frames)]
    lines = [f"line number {i} goes here" for i in range(nlines)]
    o = json.load(open(PROJECT))
    o.update(lyrics="\n".join(lines), shows=[None] * nlines,
             times=[[6 + 3 * i + .4 * k for k in range(len(l.split()))] for i, l in enumerate(lines)])
    o["look"] = dict(o["look"], boxOn=True, box={"c0": 1, "c1": 48, "r0": 12, "r1": 16}, lines=2,
                     animOn=True, animFps=fps, animShade="solid", animInk="#ffffff")
    o["img"] = {"anim": "data:image/gif;base64," + base64.b64encode(_gif(frames, 48, 20)).decode()}
    return o


@pytest.mark.parametrize("n_frames", [3, 6])
def test_animated_gif_plays_whole_frames_above_the_lyrics(editor, tmp_path, n_frames):
    # Up to three frames are kept on screen, one per bit of colors 8-15, and one color-table load
    # switches between them; longer GIFs load each next frame into the hidden bit. Either way the
    # picture area only ever shows a whole frame, and the lyrics under it carry on as usual.
    from cdg import PACKET, PER_SECOND
    cdg = _export(editor, tmp_path, _anim_project(n_frames), "anim.json")
    fr = editor.evaluate("animFrames().fr.map(f=>Array.from(f))")
    assert len(fr) == n_frames
    ink, s, seen, lyr = (15, 15, 15), Screen(), set(), 0
    times = [8 + .37 * k for k in range(80)]
    for i in range(0, len(cdg), PACKET):
        if times and i // PACKET >= times[0] * PER_SECOND:
            times.pop(0)
            got = [1 if s.palette[s.px[(12 + y) * 300 + 6 + x]] == ink else 0 for y in range(120) for x in range(288)]
            match = [k for k, f in enumerate(fr) if f == got]
            assert match, f"part of a frame showing at {i // PACKET / PER_SECOND:.2f} s"
            seen.add(match[0])
            lyr = max(lyr, s.count([TEXT, SUNG], 144, 204))
            if not times:
                break
        s.apply(cdg[i:i + PACKET])
    assert seen == set(range(n_frames))
    assert lyr > 0


def test_animated_gif_heals_after_a_skip_and_leaves_the_end_screen_alone(editor, tmp_path):
    from cdg import PACKET, PER_SECOND
    cdg = _export(editor, tmp_path, _anim_project(6, nlines=14), "anim.json")
    # Joining mid-song, with the last song's screen still showing: right within a refresh.
    want, s = screen_at(cdg, 40), Screen()
    s.px[:] = bytes(range(16)) * (300 * 216 // 16)
    s.palette = [(15 - k, k, 7) for k in range(16)]
    for p in packets(cdg[int(18 * PER_SECOND) * PACKET:40 * PER_SECOND * PACKET]):
        s.apply(p)
    assert s.palette == want.palette
    assert s.px == want.px
    # The end screen shows no picture: the area above the lyrics is plain background.
    end = len(cdg) // PACKET / PER_SECOND - .2
    e = screen_at(cdg, end)
    bg = e.palette[e.px[0]]
    assert all(e.palette[e.px[(12 + y) * 300 + 6 + x]] == bg for y in range(120) for x in range(288))


def test_animated_gif_size_and_placement(editor, tmp_path):
    # Half size, top right: the picture keeps to that corner of the space above the lyrics.
    o = _anim_project(3)
    o["look"].update(animSize=50, animX="r", animY="t")
    cdg = _export(editor, tmp_path, o, "anim.json")
    fr = editor.evaluate("animFrames().fr.map(f=>Array.from(f))")
    ink = [(i // 288, i % 288) for f in fr for i, v in enumerate(f) if v]
    assert ink and min(x for _, x in ink) >= 144 and max(y for y, _ in ink) < 60
    s = screen_at(cdg, 15)
    got = [1 if s.palette[s.px[(12 + y) * 300 + 6 + x]] == (15, 15, 15) else 0 for y in range(120) for x in range(288)]
    assert got in fr


def test_plain_background_screen_draws_in_from_the_top(editor, tmp_path):
    # On a plain background a screen used to be drawn out of sight and shown all at once when
    # done, so with screens close together the top line came up late. It now draws in where it
    # can be seen, top line first, as it does over a picture.
    from cdg import PACKET, PER_SECOND
    lines = ["Top line of the screen here", "Second line goes under it", "Third line comes after that", "Bottom line ends the screen"]
    o = json.load(open(PROJECT))
    o.update(lyrics="\n".join(lines), shows=[None] * 4,
             times=[[4 + 2 * i + .3 * k for k in range(len(l.split()))] for i, l in enumerate(lines)])
    o["look"] = dict(o["look"], lines=4)
    cdg = _export(editor, tmp_path, o, "plain.json")
    bands = screen_at(cdg, 12).bands(LYRICS)
    assert len(bands) == 4
    s, seen = Screen(), {}
    for n, p in enumerate(packets(cdg[:int(4 * PER_SECOND) * PACKET])):
        s.apply(p)
        bg = s.palette[BG]
        for k, (y0, y1) in enumerate(bands):
            if k not in seen and any(s.palette[s.px[y * 300 + x]] != bg for y in range(y0, y1) for x in range(6, 294, 3)):
                seen[k] = n / PER_SECOND
    assert sorted(seen) == [0, 1, 2, 3], seen
    assert seen[0] < seen[1] < seen[2] < seen[3]         # top to bottom
    assert seen[3] - seen[0] > .2                         # drawing in, not appearing at once


def test_animated_gif_keeps_playing_while_screens_draw(editor, tmp_path):
    # A quarter of the slots are kept for the picture, so its frames keep switching on time even
    # while a new lyrics screen is being drawn.
    from cdg import PACKET, PER_SECOND
    cdg = _export(editor, tmp_path, _anim_project(3, fps=4), "anim.json")
    last, flips = None, []
    for i in range(0, len(cdg), PACKET):
        p = cdg[i:i + PACKET]
        if p[0] & 63 == 9 and p[1] & 63 == 31:
            v = bytes(b & 63 for b in p[4:20])
            if v != last:
                flips.append(i // PACKET / PER_SECOND)
                last = v
    play = [t for t in flips if 9 < t < 38]
    gaps = [b - a for a, b in zip(play, play[1:])]
    assert len(play) > 100 and max(gaps) < .3, max(gaps)
