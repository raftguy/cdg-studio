"""Screen breaks placed by hand in the Timing list: split, join, move, the red ! fixes, line places and undo."""
import io
import json
import zipfile

import pytest

from cdg import screen_at
from test_editor import download, open_project, save_project, tab

LYRICS = (2, 3)
LINES = ["One line here", "Two line here", "Three line here", "Four line here", "Five line here", "Six line here"]


@pytest.fixture
def song(editor, tmp_path):
    """Six lines in one verse, 4 lines per screen, so the editor splits them 4 + 2."""
    times = [[5.0 + 3 * i, 5.6 + 3 * i, 6.2 + 3 * i] for i in range(6)]
    p = tmp_path / "six.json"
    p.write_text(json.dumps({"v": 1, "lyrics": "\n".join(LINES), "times": times, "shows": [None] * 6,
                             "title": "Six", "artist": "Lines", "mode": "word", "offset": 0.08,
                             "look": {"lines": 4, "card": False, "instOn": False}}))
    open_project(editor, str(p))
    tab(editor, "timing")
    return editor


def screens(page):
    """The lines of each screen in the Timing list, by number."""
    return page.evaluate("""[...document.querySelectorAll('#list .pg')].map(g =>
        [...g.querySelectorAll('.ln')].map(l => +l.dataset.l))""")


def set_lines(page, n):
    """Look > Lines per screen (it sits in a closed section)."""
    page.eval_on_selector("#nlines", "(e, n) => { e.value = n; e.dispatchEvent(new Event('change')) }", n)


def right_click(page, line, item):
    page.click(f'#list .ln[data-l="{line}"] .tx', button="right")
    page.click(f'#brkmenu [data-bm="{item}"]')


def test_split_only_changes_that_screen_and_undo_restores_it(song):
    assert screens(song) == [[0, 1, 2, 3], [4, 5]]
    right_click(song, 2, "split")
    assert screens(song) == [[0, 1], [2, 3], [4, 5]]
    # The break is a blank line in the Lyrics tab, so it's saved with the song.
    assert song.input_value("#lyr") == "One line here\nTwo line here\n\nThree line here\nFour line here\n\nFive line here\nSix line here"
    song.click("#undo")
    assert screens(song) == [[0, 1, 2, 3], [4, 5]]
    assert song.input_value("#lyr") == "\n".join(LINES)


def test_join_and_move_refuse_to_overfill_a_screen(song):
    right_click(song, 4, "join")                     # 4 + 2 lines don't fit in 4
    assert screens(song) == [[0, 1, 2, 3], [4, 5]]
    song.focus('#list .brk[data-brk="4"]')
    song.keyboard.press("ArrowDown")                 # screen 1 is full
    assert screens(song) == [[0, 1, 2, 3], [4, 5]]
    song.keyboard.press("ArrowUp")                   # line 4 goes down to screen 2
    assert screens(song) == [[0, 1, 2], [3, 4, 5]]
    right_click(song, 3, "join")
    assert screens(song) == [[0, 1, 2], [3, 4, 5]]   # 6 lines: still refused


def test_dragging_the_break_moves_lines(song):
    bar = song.locator('#list .brk[data-brk="4"]').bounding_box()
    target = song.locator('#list .ln[data-l="2"]').bounding_box()
    song.mouse.move(bar["x"] + bar["width"] / 2, bar["y"] + bar["height"] / 2)
    song.mouse.down()
    song.mouse.move(bar["x"] + bar["width"] / 2, target["y"] + 2, steps=5)
    song.mouse.up()
    assert screens(song) == [[0, 1], [2, 3, 4, 5]]


def test_too_many_lines_get_a_red_mark_and_fixes(song):
    right_click(song, 3, "split")                    # 3 + 1 + 2, placed by hand
    assert screens(song) == [[0, 1, 2], [3], [4, 5]]
    set_lines(song, "2")
    # Screen 1 has 3 lines for 2: it's drawn as 2 + 1 for now, and flagged, not re-split into the rest.
    assert screens(song) == [[0, 1], [2], [3], [4, 5]]
    assert song.locator("#list .pg.over").count() == 2
    song.click("#list [data-ovsend]")
    assert screens(song) == [[0, 1], [2, 3], [4, 5]]
    assert song.locator("#list .pg.over").count() == 0
    song.click("#undo")
    assert song.locator("#list .pg.over").count() == 2
    song.click("#list [data-ovkeep]")
    assert screens(song) == [[0, 1], [2], [3], [4, 5]]
    assert song.locator("#list .pg.over").count() == 0


def cdg_of(page):
    tab(page, "export")
    _, data = download(page, lambda: page.click("#dlzip"))
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        name = [n for n in z.namelist() if n.endswith(".cdg")][0]
        return z.read(name), json.loads(z.read([n for n in z.namelist() if n.endswith(".json")][0]))


def test_line_places_draw_lines_in_the_chosen_rows(song):
    centered = screen_at(cdg_of(song)[0], 17.5).bands(LYRICS)   # screen 2, lines 5 and 6
    tab(song, "timing")
    song.click('#list [data-pmenu="1"]')
    song.click('#list [data-pslot="1"]')
    song.click('#list [data-slot="0"][data-pi="1"]')
    song.click('#list [data-slot="3"][data-pi="1"]')
    data, proj = cdg_of(song)
    placed = screen_at(data, 17.5).bands(LYRICS)
    assert len(centered) == len(placed) == 2
    assert placed[0][0] < centered[0][0] and placed[1][0] > centered[1][0]
    assert proj["manual"] is False and proj["pslots"][4] == [0, 3]


def test_breaks_and_places_survive_saving(song, tmp_path):
    right_click(song, 1, "split")
    song.click('#list [data-pmenu="0"]')
    song.click('#list [data-pslot="0"]')
    song.click('#list [data-slot="2"][data-pi="0"]')
    _, data = download(song, lambda: save_project(song))
    p = tmp_path / "saved.json"
    p.write_bytes(data)
    o = json.loads(data)
    assert o["manual"] is True and o["pslots"][0] == [2]
    right_click(song, 5, "split")                    # changed after saving
    open_project(song, str(p))
    tab(song, "timing")
    assert screens(song) == [[0], [1, 2, 3], [4, 5]]
    # Fewer lines per screen keeps the hand-placed breaks; screen 2 is flagged, not re-split into the rest.
    set_lines(song, "2")
    assert screens(song) == [[0], [1, 2], [3], [4, 5]]
    assert song.locator("#list .pg.over").count() == 2
