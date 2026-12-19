"""Merging a saved project into the one that's open, the per-part "last changed" times it uses,
and the guard that pauses a second tab so two tabs don't save over each other."""
import io
import json
import os
import zipfile

from conftest import FIXTURES, ROOT
from test_editor import download, open_project

PROJECT = os.path.join(FIXTURES, "two-screens.json")


def save_everything(page):
    page.click("#projmenu > summary")
    page.click("#saveall")
    return download(page, lambda: page.click("#sdlg button.pri"))


def song_files(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    meta = json.loads(z.read("project.json"))
    return z, meta


def write_zip(path, meta, songs):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("project.json", json.dumps(meta))
        for sid, p in songs.items():
            z.writestr(sid + ".json", json.dumps(p))


def cur(page, expr):
    return page.evaluate(f"(()=>{{const p=JSON.parse(localStorage.getItem('cdg-studio-v1'));return {expr}}})()")


def test_edits_stamp_the_part_they_change(editor):
    open_project(editor)
    editor.wait_for_timeout(700)
    before = cur(editor, "p.upd||{}")
    # The title field sits in a Look panel; typing into it is all that matters here.
    editor.evaluate("(()=>{const i=document.querySelector('#title');i.value='Renamed Song';i.dispatchEvent(new Event('input',{bubbles:true}))})()")
    editor.wait_for_timeout(900)
    after = cur(editor, "p.upd")
    assert after.get("info", 0) > before.get("info", 0)
    # Nothing else changed, so nothing else was stamped.
    for k in ("lyrics", "timing", "look", "pictures"):
        assert after.get(k) == before.get(k)
    # The song's own "last changed" is shown on the Songs page.
    editor.click("#navsongs")
    assert "changed today" in editor.inner_text("#songs")


def test_merge_picks_parts_from_each_side(editor, tmp_path):
    open_project(editor)
    editor.wait_for_timeout(700)
    _, data = save_everything(editor)
    z, meta = song_files(data)
    sid = meta["songs"][0]["id"]
    theirs = json.loads(z.read(sid + ".json"))
    # The other copy: a lyric changed, every word half a second later, a new background color. All newer than here.
    theirs["lyrics"] = theirs["lyrics"].replace("Sec/ond line here", "Sec/ond line right here")
    theirs["times"][1] = [8.0, 8.5, 8.8, 9.0, 9.6]
    theirs["times"] = [[t + 0.5 if t is not None else None for t in l] for l in theirs["times"]]
    theirs["look"]["bg"] = "#003322"
    later = 4102444800000  # 2100
    theirs["upd"] = {"lyrics": later, "timing": later, "look": later}
    meta["songs"][0]["upd"] = later
    meta["name"] = "Other copy"
    other = tmp_path / "other.zip"
    write_zip(other, meta, {sid: theirs})

    editor.click("#navsongs")
    editor.set_input_files("#mergein", str(other))
    editor.wait_for_selector("#sdlg[open] .mgsong")
    parts = editor.eval_on_selector_all("#sdlg .mgpart", "els=>els.map(e=>e.dataset.k)")
    assert parts == ["lyrics", "timing", "look"]
    # The newer side is picked to start with.
    for k in parts:
        assert editor.is_checked(f'#sdlg input[name="r0-{k}"][value="b"]')
    assert "1 song differs" in editor.inner_text("#sdlg .mgsumline")
    editor.click('#sdlg [data-k="lyrics"] summary')
    assert "right here" in editor.inner_text('#sdlg [data-k="lyrics"] .mgdiff')
    # Their lyrics, our timing: the timing moves over word by word, and one new word needs timing.
    editor.check('#sdlg input[name="r0-timing"][value="a"]')
    note = editor.inner_text("#sdlg .mgnote")
    assert "1 word" in note
    editor.uncheck("#mgbak")
    editor.click("#sdlg button.pri")
    editor.wait_for_function("document.querySelector('#flash').textContent.startsWith('Merged')")
    editor.wait_for_timeout(800)
    p = cur(editor, "p")
    assert "right here" in p["lyrics"]
    assert p["times"][0] == [5.0, 5.4, 5.8, 6.2]
    assert p["times"][1] == [8.0, 8.5, 9.0, None, 9.6]  # "right" is new; "here" keeps its time
    assert p["look"]["bg"] == "#003322"


def test_merge_offered_when_opening_a_copy_of_this_project(editor, tmp_path):
    open_project(editor)
    editor.wait_for_timeout(700)
    name, data = save_everything(editor)
    path = tmp_path / name
    path.write_bytes(data)
    editor.click("#projmenu > summary")
    editor.set_input_files("#proj", str(path))
    editor.wait_for_selector("#sdlg[open]")
    assert "saved copy of this project" in editor.inner_text("#sdlg")
    assert editor.get_attribute('#sdlg button[value="merge"]', "class") == "pri"


def test_project_color_and_tab_title(editor):
    open_project(editor)
    editor.wait_for_timeout(700)
    assert editor.title() == "My CD+G songs · CD+G Studio"
    editor.click("#projmenu > summary")     # the header's project name button went in the December 16 review
    editor.click("#renproj")
    editor.check('#sdlg input[name="pcol"][value="#7c3aed"]', force=True)
    editor.fill("#pnin", "Album A")
    editor.click("#sdlg button.pri")
    editor.wait_for_function("document.title === 'Album A · CD+G Studio'")
    assert editor.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--pc')").strip() == "#7c3aed"


def test_a_second_tab_starts_paused_and_can_take_over(browser):
    ctx = browser.new_context()
    try:
        url = "file://" + os.path.join(ROOT, "index.html")
        a = ctx.new_page()
        a.goto(url)
        a.set_input_files("#proj", PROJECT)
        a.wait_for_function("document.querySelector('#title').value === 'Test Song'")
        a.wait_for_timeout(800)
        b = ctx.new_page()
        b.goto(url)
        b.wait_for_selector("#tabcover:not([hidden])")
        assert "already open in another tab" in b.inner_text("#tabcover")
        assert a.is_hidden("#tabcover")
        b.click("#tabgo")
        b.wait_for_load_state()
        a.wait_for_selector("#tabcover:not([hidden])")
        assert "in another tab now" in a.inner_text("#tabcover")
        b.wait_for_function("document.querySelector('#title').value === 'Test Song'")
        assert b.is_hidden("#tabcover")
    finally:
        ctx.close()
