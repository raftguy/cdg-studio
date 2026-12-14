"""Marks on auto-timed words that may be off: which words get one, and how they show and save.

The scoring (AT.doubt in index.html) is run on its own in a blank page, on made-up timings
where the right answer is known. tools/eval_autotime_marks/ measures it on real model output.
"""
import json
import os
import re

import pytest

from conftest import ROOT
from test_editor import PROJECT, open_project, save_project, download, tab

SRC = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()


def doubt_source():
    weight = re.search(r"^function weight\(s\).*$", SRC, re.M).group(0)
    body = SRC[SRC.index("const SQZ="):SRC.index("return {analyze,draft,doubt,SR};")]
    return weight + "\n" + body + "\nwindow.doubt=doubt;"


@pytest.fixture
def doubt(browser):
    page = browser.new_page()
    page.add_script_tag(content=doubt_source())
    yield lambda lines, ev=None, must=None: page.evaluate("([l,e,m])=>doubt(l,e,m)", [lines, ev, must])
    page.close()


def song(n_lines=12, words="we sing a happy song tonight", step=0.4):
    """Evenly sung lines: every word takes `step` seconds."""
    lines, t = [], 2.0
    for _ in range(n_lines):
        toks = []
        for w in words.split():
            toks.append({"s": w, "sp": True, "t": round(t, 3)})
            t += step
        toks[-1]["sp"] = False
        lines.append({"toks": toks})
        t += 1.5
    return lines


def marked(scores):
    return [(i, j) for i, line in enumerate(scores) for j, v in enumerate(line) if v]


def test_a_well_timed_song_has_no_marks(doubt):
    lines = song()
    ev = [[-0.5 - (i * 7 + j) % 5 * 0.6 for j, _ in enumerate(l["toks"])] for i, l in enumerate(lines)]
    assert marked(doubt(lines)) == []
    assert marked(doubt(lines, ev)) == []


def test_two_words_in_one_moment_are_marked(doubt):
    lines = song()
    lines[4]["toks"][2]["t"] = lines[4]["toks"][3]["t"] - 0.04
    assert marked(doubt(lines)) == [(4, 2), (4, 3)]
    # With the model's evidence, only the word it heard less clearly.
    ev = [[-0.5] * len(l["toks"]) for l in lines]
    ev[4][3] = -6
    assert marked(doubt(lines, ev)) == [(4, 3)]


def test_a_word_far_longer_than_the_rest_is_marked(doubt):
    lines = song()
    later = lines[6]["toks"][3:] + [k for line in lines[7:] for k in line["toks"]]
    for k in later:
        k["t"] += 4  # "a" now lasts 4.4 s, in the middle of its line
    assert marked(doubt(lines)) == [(6, 2)]


def test_a_long_last_word_is_not_marked(doubt):
    lines = song()
    for line in lines[4:]:  # the last word of line 3 is held for 5 s: that's singing, not a mistake
        for k in line["toks"]:
            k["t"] += 5
    assert marked(doubt(lines)) == []


def test_only_words_heard_far_less_clearly_than_the_rest_are_marked(doubt):
    lines = song()
    # A song the model hears poorly throughout: low scores everywhere are not marks.
    ev = [[-6 - (i * 7 + j) % 5 * 0.8 for j, _ in enumerate(l["toks"])] for i, l in enumerate(lines)]
    assert marked(doubt(lines, ev)) == []
    ev[2][1] = -25
    assert marked(doubt(lines, ev)) == [(2, 1)]


def test_marks_are_capped_to_the_worst_few(doubt):
    lines = song(20)
    ev = [[-0.5] * len(l["toks"]) for l in lines]
    for i in range(10):
        ev[i][1] = -10 - i  # one bad word in each of 10 lines: 10 of 120
    got = marked(doubt(lines, ev))
    assert got == [(i, 1) for i in range(2, 10)]  # the worst 8: 6% of 120, rounded up


def test_guessed_words_are_marked(doubt):
    lines = song()
    must = [[False] * len(l["toks"]) for l in lines]
    must[5][0] = True
    assert marked(doubt(lines, None, must)) == [(5, 0)]


def with_marks(tmp_path, marks=None, conf=None):
    o = json.load(open(PROJECT))
    if marks:
        o["marks"] = [[1 if (i, j) in marks else 0 for j, _ in enumerate(line)] for i, line in enumerate(o["times"])]
    if conf:
        o["conf"] = [[0.01 for _ in line] for line in o["times"]]
    p = tmp_path / "p.json"
    p.write_text(json.dumps(o))
    return str(p)


def test_marked_words_are_underlined_and_can_be_cleared_one_by_one(editor, tmp_path):
    open_project(editor, with_marks(tmp_path, marks={(0, 2), (1, 3)}))
    tab(editor, "timing")
    assert editor.locator(".tk.doubt").count() == 2
    assert editor.inner_text("#conftxt") == "2 to double-check"
    editor.click("#confnext")
    editor.click("#confok")
    assert editor.locator(".tk.doubt").count() == 1
    assert editor.inner_text("#conftxt") == "1 to double-check"
    # Marks are kept in the project file.
    _, data = download(editor, lambda: save_project(editor))
    marks = json.loads(data)["marks"]
    assert sum(map(sum, marks)) == 1


def test_old_projects_lose_their_noisy_scores(editor, tmp_path):
    # Projects saved before marks were reworked scored every word; those scores are ignored.
    open_project(editor, with_marks(tmp_path, conf=True))
    tab(editor, "timing")
    assert editor.locator(".tk.doubt").count() == 0
    assert editor.is_hidden("#confrow")
