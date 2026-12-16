"""Guess from the song and Read a lyric video.

The real speech model and text reader are big downloads, so these tests stand in small fakes for
them (served in place of the CDN files) and check everything around them: the opt-in popup, what
is sent to the model, how words and screens become lines and timing, and lining up a video's
sound with the MP3. Needs ffmpeg to make the test song and video; skipped without it.
"""
import os
import random
import shutil
import struct
import subprocess
import wave

import re

import pytest

from conftest import ROOT
from test_editor import lyrics_file, tab

TF_URL = "**/npm/@huggingface/transformers@*/dist/transformers.min.js"
TS_URL = "**/npm/tesseract.js@*/dist/tesseract.esm.min.js"

FAKE_TF = """
export const env = {};
export async function pipeline(task, model, opts) {
  window.__tf = {task, model, device: opts.device, dtype: opts.dtype, calls: []};
  opts.progress_callback && opts.progress_callback({status: 'progress_total', progress: 50, total: 6e8});
  return async (audio, o) => {
    window.__tf.calls.push({n: audio.length, o});
    if (window.__tf.calls.length > 1) return {text: '', chunks: []};
    return {text: 'x', chunks: [
      {text: ' Hello', timestamp: [0.5, 0.9]}, {text: ' little', timestamp: [1.0, 1.3]},
      {text: ' star.', timestamp: [1.4, 2.0]}, {text: ' [Music]', timestamp: [2.0, 3.0]},
      {text: ' How', timestamp: [3.2, 3.4]}, {text: ' I', timestamp: [3.5, 3.6]},
      {text: ' wonder', timestamp: [3.7, 4.2]}]};
  };
}
"""

# Reads the color of the frame it is given (after the editor's grayscale and flip) and answers
# with that screen's lines, the way the real reader would answer with what's written there.
FAKE_TS = """
export default {
  async createWorker() {
    return {
      terminate() {},
      async recognize(cv) {
        const p = cv.getContext('2d').getImageData(cv.width >> 1, cv.height >> 1, 1, 1).data[0];
        const line = (text) => ({text, confidence: 92});
        // Gray levels after the flip: black intro 255, then 176, 64 (flipped to 191) and 224.
        const screens = [[245, 255, []], [166, 184, [line('Hello there'), line('How are you')]],
                         [185, 200, [line('Sing along now')]], [212, 236, [line('Last screen'), {text: '~|', confidence: 20}]]];
        const s = screens.find(([a, b]) => p >= a && p <= b);
        return {data: {blocks: [{paragraphs: [{lines: s ? s[2] : []}]}]}};
      }
    };
  }
};
"""


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def clicks(path, seconds, lead=0.0, seed=7):
    """A mono WAV of random clicks (something with sharp onsets to line up), after `lead` s of silence."""
    sr = 8000
    rnd = random.Random(seed)
    n = int(seconds * sr)
    data = [0] * int(lead * sr) + [0] * n
    i = int(lead * sr)
    while i < len(data) - 400:
        amp = rnd.randint(8000, 26000)
        for k in range(300):
            data[i + k] = int(amp * (1 - k / 300) * (1 if k % 2 else -1))
        i += rnd.randint(800, 4000)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", v) for v in data))


@pytest.fixture(scope="module")
def media(tmp_path_factory):
    if not shutil.which("ffmpeg"):
        pytest.skip("needs ffmpeg")
    d = tmp_path_factory.mktemp("media")
    clicks(str(d / "song.wav"), 15)
    ffmpeg("-i", str(d / "song.wav"), "-ar", "44100", "-b:a", "128k", str(d / "song.mp3"))
    # The video: 3 s of black and silence (an intro), then three colored "screens" over the same sound.
    clicks(str(d / "vid.wav"), 15, lead=3)
    ffmpeg("-f", "lavfi", "-i", "color=c=black:s=320x180:d=3:r=10",
           "-f", "lavfi", "-i", "color=c=0xB0B0B0:s=320x180:d=5:r=10",
           "-f", "lavfi", "-i", "color=c=0x404040:s=320x180:d=5:r=10",
           "-f", "lavfi", "-i", "color=c=0xE0E0E0:s=320x180:d=5:r=10",
           "-i", str(d / "vid.wav"),
           "-filter_complex", "[0:v][1:v][2:v][3:v]concat=n=4:v=1[v]", "-map", "[v]", "-map", "4:a",
           "-c:v", "libvpx", "-b:v", "200k", "-c:a", "libopus", str(d / "lyrics.webm"))
    # The same video with its lyrics as a subtitle track: MKV (SubRip) and MP4 (mov_text, sound only).
    (d / "subs.srt").write_text("1\n00:00:04,000 --> 00:00:06,000\nHello there\nHow are you\n\n"
                                "2\n00:00:12,000 --> 00:00:14,000\nLast screen\n")
    ffmpeg("-i", str(d / "lyrics.webm"), "-i", str(d / "subs.srt"), "-map", "0", "-map", "1", "-c", "copy", "-c:s", "srt", str(d / "subs.mkv"))
    ffmpeg("-i", str(d / "lyrics.webm"), "-i", str(d / "subs.srt"), "-map", "0:a", "-map", "1", "-c:a", "copy", "-c:s", "mov_text",
           "-strict", "-2", str(d / "subs.mp4"))
    # Cover art inside an MP4, and a video with no cover but a detailed picture.
    ffmpeg("-f", "lavfi", "-i", "color=c=red:s=64x64:d=1", "-frames:v", "1", str(d / "cover.jpg"))
    ffmpeg("-i", str(d / "subs.mp4"), "-i", str(d / "cover.jpg"), "-map", "0", "-map", "1", "-c", "copy", "-c:v:0", "mjpeg",
           "-disposition:v:0", "attached_pic", str(d / "cover.mp4"))
    ffmpeg("-f", "lavfi", "-i", "testsrc=s=320x180:d=15:r=10", "-i", str(d / "song.wav"), "-shortest",
           "-pix_fmt", "yuv420p", "-c:v", "libvpx", "-b:v", "300k", "-c:a", "libopus", str(d / "picture.webm"))
    return d


def load_song(page, media):
    page.set_input_files("#song", str(media / "song.mp3"))
    page.wait_for_function("document.querySelector('#flash').textContent.startsWith('Loaded')")


def helpers(page):
    """The editor's GL and VR helpers (they use nothing else from the page), for checking on their own."""
    src = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    a, b = src.index("const GL=(()=>{"), src.index("// Model files are kept in this browser")
    page.evaluate("src => { window.H = new Function(src + '; return {GL, VR}')() }", src[a:b])


def open_editor(page, media):
    if page.is_visible("#songspage"):
        page.click("#trysample")
    load_song(page, media)


def test_guess_asks_first_and_cancel_changes_nothing(editor, media):
    editor.route(TF_URL, lambda r: r.fulfill(body=FAKE_TF, content_type="text/javascript"))
    open_editor(editor, media)
    before = editor.input_value("#lyr")
    editor.evaluate("document.querySelector('#moreget').open = true")
    editor.click("#guessbtn")
    editor.wait_for_selector("#optdlg[open]")
    body = editor.inner_text("#optdlg")
    assert "on this computer" in body and "Nothing is uploaded" in body and "MB" in body
    editor.click("#optno")
    assert not editor.is_visible("#optdlg")
    assert editor.input_value("#lyr") == before
    assert editor.evaluate("window.__tf") is None  # nothing was downloaded


def test_guess_uses_the_models_word_timing(editor, media):
    editor.route(TF_URL, lambda r: r.fulfill(body=FAKE_TF, content_type="text/javascript"))
    open_editor(editor, media)
    editor.evaluate("document.querySelector('#moreget').open = true")
    editor.click("#guessbtn")
    editor.click("#optyes")
    editor.wait_for_function("document.querySelector('#lyr').value.startsWith('Hello little star')", timeout=30000)
    tf = editor.evaluate("window.__tf")
    assert tf["task"] == "automatic-speech-recognition" and "whisper-large-v3-turbo" in tf["model"]
    assert tf["calls"] and all(c["o"]["return_timestamps"] == "word" for c in tf["calls"])
    assert all(c["n"] <= 28.5 * 16000 for c in tf["calls"])  # one sung stretch at a time
    assert editor.input_value("#lyr").split("\n") == ["Hello little star", "How I wonder"]
    assert "with word timing" in editor.text_content("#flash")
    # Agreed once: the next guess doesn't ask again.
    calls = len(tf["calls"])
    editor.evaluate("document.querySelector('#moreget').open = true")
    editor.click("#guessbtn")
    editor.wait_for_function(f"window.__tf.calls.length > {calls}")
    assert not editor.is_visible("#optdlg")
    # Every word keeps the model's time (no second model run to time them): the gaps are the model's.
    _, text = lyrics_file(editor, "lrc", "word")
    line = next(l for l in text.splitlines() if "Hello" in l)
    t = [int(m) * 60 + float(s) for m, s in re.findall(r"<(\d+):([\d.]+)>", line)]
    assert [round(x - t[0], 2) for x in t[:3]] == [0, 0.5, 0.9]
    assert editor.text_content("#autost") == ""


def test_read_a_lyric_video(editor, media):
    editor.route(TS_URL, lambda r: r.fulfill(body=FAKE_TS, content_type="text/javascript"))
    open_editor(editor, media)
    editor.set_input_files("#vidin", str(media / "lyrics.webm"))
    editor.wait_for_selector("#optdlg[open]")
    assert "Nothing is uploaded" in editor.inner_text("#optdlg")
    editor.click("#optyes")
    editor.wait_for_function("document.querySelector('#lyr').value.includes('Last screen')", timeout=60000)
    assert editor.input_value("#lyr") == "Hello there\nHow are you\n\nSing along now\n\nLast screen"
    _, text = lyrics_file(editor, "lrc", "line")
    starts = {b: int(m) * 60 + float(s) for m, s, b in re.findall(r"^\[(\d+):([\d.]+)\](.+)$", text, re.M)}
    # On screen at 3, 8 and 13 s in the video; the video has a 3 s intro the MP3 doesn't.
    assert starts["Hello there"] == pytest.approx(0, abs=0.6)
    assert starts["Sing along now"] == pytest.approx(5, abs=0.6)
    assert starts["Last screen"] == pytest.approx(10, abs=0.6)


def test_screens_to_lines(editor):
    helpers(editor)
    out = editor.evaluate("""H.VR.toLines([
      {t: 1, lines: [{text: 'First line here', conf: 90}, {text: 'Second line here', conf: 90}]},
      {t: 4, lines: [{text: 'First line here', conf: 90}, {text: 'Second 1ine here', conf: 80}, {text: 'Third line', conf: 90}]},
      {t: 7, lines: [{text: 'New screen', conf: 90}, {text: '~~ |', conf: 30}]}]).lines""")
    assert [(l["raw"], l["ts"][0], l["brk"]) for l in out] == [
        ("First line here", 1, False), ("Second line here", None, False),
        ("Third line", 4, False), ("New screen", 7, True)]


def test_sound_matching_skips_extra_scenes(editor):
    helpers(editor)
    # The video: 7 s intro, the song's first 100 s, a 15 s scene with other sound, then the rest.
    got = editor.evaluate("""(() => {
      const VR = H.VR, ER = VR.ER, N = ER * 180, song = new Float32Array(N); let x = 1;
      const rnd = () => { x = (x * 16807) % 2147483647; return x / 2147483647 };
      for (let i = 0; i < N; i++) song[i] = rnd() < .1 ? rnd() : 0;
      const vid = new Float32Array(N + ER * 22);
      vid.set(song.subarray(0, ER * 100), ER * 7);
      for (let i = 0; i < ER * 15; i++) vid[ER * 107 + i] = rnd() < .1 ? rnd() : 0;
      vid.set(song.subarray(ER * 100), ER * 122);
      const A = VR.aligner(vid, song);
      return [10, 50, 112, 130, 190].map(A.map);
    })()""")
    assert got == [3, 43, None, 108, 168]


def test_guessed_words_to_lines(editor):
    helpers(editor)
    out = editor.evaluate("""H.GL.toLines(H.GL.clean([
      {text: 'Hello', s: 1, e: 1.3}, {text: 'darkness,', s: 1.35, e: 1.8}, {text: 'my', s: 1.9, e: 2},
      {text: 'old', s: 2.05, e: 2.3}, {text: 'friend.', s: 2.35, e: 2.8}, {text: '♪', s: 3, e: 4},
      {text: "I've", s: 9, e: 9.2}, {text: 'come', s: 9.3, e: 9.5}])).lines""")
    assert [(l["raw"], l["ts"][0], l["brk"]) for l in out] == [
        ("Hello darkness, my old friend", 1, False), ("I've come", 9, True)]
    assert editor.evaluate("H.GL.clean([{text: ' Thank you for watching!', s: 0, e: 1}])") == []


def line_starts(page, detail="line"):
    _, text = lyrics_file(page, "lrc", detail)
    return text, {b: int(m) * 60 + float(s) for m, s, b in re.findall(r"^\[(\d+):([\d.]+)\](.+)$", text, re.M)}


@pytest.mark.parametrize("name", ["subs.mkv", "subs.mp4"])
def test_video_subtitle_track_is_used_and_matched_to_the_song(editor, media, name):
    open_editor(editor, media)
    editor.set_input_files("#vidin", str(media / name))
    editor.wait_for_function("document.querySelector('#lyr').value.includes('Last screen')", timeout=60000)
    assert not editor.is_visible("#optdlg")  # no text reader needed, so nothing to download
    assert editor.input_value("#lyr") == "Hello there\nHow are you\n\nLast screen"
    _, starts = line_starts(editor)
    # At 4 and 12 s in the video, which starts 3 s before the song.
    assert starts["Hello there"] == pytest.approx(1, abs=0.1)
    assert starts["Last screen"] == pytest.approx(9, abs=0.1)


def test_subtitle_file_picked_with_the_video(editor, media):
    open_editor(editor, media)
    editor.set_input_files("#vidin", [str(media / "lyrics.webm"), str(media / "subs.srt")])
    editor.wait_for_function("document.querySelector('#lyr').value.includes('Last screen')", timeout=60000)
    _, starts = line_starts(editor)
    assert starts["Hello there"] == pytest.approx(1, abs=0.1)


SUBS = {
    "plain.srt": ("1\n00:00:01,000 --> 00:00:03,000\n<i>Hello there</i>\n\n2\n00:00:04,000 --> 00:00:05,000\n[Music]\n\n"
                  "3\n00:00:12,000 --> 00:00:14,000\n♪ New screen ♪\n",
                  "Hello there\n\nNew screen", ["[00:01.00]Hello there", "[00:12.00]New screen"]),
    # YouTube's word-timed captions repeat the last line in each cue.
    "yt.vtt": ("WEBVTT\nKind: captions\n\n00:00:01.000 --> 00:00:03.000 align:start\nhello<00:00:01.500><c> little</c><00:00:02.000><c> star</c>\n\n"
               "00:00:03.000 --> 00:00:03.010\nhello little star\n\n00:00:03.010 --> 00:00:05.000\nhello little star\nhow<00:00:03.400><c> I</c><00:00:03.800><c> wonder</c>\n",
               "Hello little star\nHow I wonder", ["[00:01.00]<00:01.00>Hello <00:01.50>little <00:02.00>star", "[00:03.01]<00:03.01>How <00:03.40>I <00:03.80>wonder"]),
    # Karaoke timing in an .ass file becomes syllable timing.
    "karaoke.ass": ("[Script Info]\nTitle: x\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
                    "Dialogue: 0,0:00:01.00,0:00:04.00,Default,,0,0,0,,{\\k50}Twin{\\k50}kle {\\k40}twin{\\k60}kle\n",
                    "Twin/kle twin/kle", ["[00:01.00]<00:01.00>Twin<00:01.50>kle <00:02.00>twin<00:02.40>kle"]),
}


@pytest.mark.parametrize("name", list(SUBS))
def test_import_subtitle_files(editor, tmp_path, name):
    body, lyrics, want = SUBS[name]
    (tmp_path / name).write_text(body, encoding="utf-8")
    editor.set_input_files("#lrcin", str(tmp_path / name))
    editor.wait_for_function(f"document.querySelector('#lyr').value === {lyrics!r}")
    text, _ = line_starts(editor, "word")
    for w in want:
        assert any(l.startswith(w) for l in text.splitlines()), (w, text)


@pytest.mark.parametrize("name", ["lyrics.webm", "subs.mkv"])
def test_a_video_can_be_the_song(editor, media, name):
    if editor.is_visible("#songspage"):
        editor.click("#trysample")
    editor.set_input_files("#song", str(media / name))
    editor.wait_for_function("document.querySelector('#flash').textContent.startsWith('Loaded')", timeout=60000)
    assert ".mp3" in editor.text_content("#flash")


def add_songs(page, *paths):
    page.set_input_files("#addsongs", [str(p) for p in paths])
    page.wait_for_function("/^Added/.test(document.querySelector('#flash').textContent)", timeout=60000)


@pytest.mark.parametrize("files", [("lyrics.webm", "subs.srt"), ("subs.mkv",)])
def test_add_a_video_with_its_subtitles(editor, media, files):
    # Different names on purpose: one song and one subtitle file picked together belong together.
    add_songs(editor, *[media / f for f in files])
    assert "came with lyrics (1 already timed)" in editor.text_content("#flash")
    editor.wait_for_function("document.querySelector('#lyr').value.includes('Last screen')")
    _, starts = line_starts(editor)
    assert starts["Hello there"] == pytest.approx(4, abs=0.01)  # the video is the song: its own times


@pytest.mark.parametrize("name", ["cover.mp4", "picture.webm"])
def test_pick_a_videos_cover_or_a_frame(editor, media, name):
    editor.set_input_files("#addsongs", str(media / name))
    editor.wait_for_selector("#optdlg[open] .vpick button")
    assert editor.text_content("#opth") == "Pick a background"
    editor.click("#optdlg .vpick button >> nth=0")
    editor.wait_for_function("/^Added/.test(document.querySelector('#flash').textContent)", timeout=60000)
    assert "Found the album cover" in editor.text_content("#flash")


def test_skip_the_video_background(editor, media):
    editor.set_input_files("#addsongs", str(media / "picture.webm"))
    editor.wait_for_selector("#optdlg[open] .vpick button")
    editor.click("#optno")
    editor.wait_for_function("/^Added/.test(document.querySelector('#flash').textContent)", timeout=60000)
    assert "album cover" not in editor.text_content("#flash")


def test_stop_reading_a_video_asks_first(editor, media):
    slow = FAKE_TS.replace("async recognize(cv) {", "async recognize(cv) { await new Promise(r => setTimeout(r, 400));")
    editor.route(TS_URL, lambda r: r.fulfill(body=slow, content_type="text/javascript"))
    open_editor(editor, media)
    before = editor.input_value("#lyr")
    editor.set_input_files("#vidin", str(media / "lyrics.webm"))
    editor.click("#optyes")
    editor.wait_for_function("/Reading the video/.test(document.querySelector('#impst').textContent)")
    editor.click("#vidstop")
    editor.wait_for_selector("#optdlg[open]")
    editor.click("#optmore button:text-is('Keep going')")
    editor.click("#vidstop")
    editor.click("#optmore button:text-is('Stop')")
    editor.wait_for_function("document.querySelector('#flash').textContent.startsWith('Stopped')", timeout=30000)
    assert editor.input_value("#lyr") == before
    editor.evaluate("document.querySelector('#moreget').open = true")
    assert editor.is_visible("#vidlab") and not editor.is_visible("#vidstop")


def test_a_plain_video_frame_is_not_a_cover(editor, media):
    add_songs(editor, media / "lyrics.webm")  # one flat color at a time: no picture worth using
    assert "album cover" not in editor.text_content("#flash")


TWO_LINE_VTT = ("WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n星が光る\nHoshi ga hikaru\n\n"
                "00:00:04.000 --> 00:00:06.000\n空の下\nSora no shita\n\n"
                "00:00:07.000 --> 00:00:09.000\n歌おう\nUtaou\n")


@pytest.mark.parametrize("pick,lyrics", [
    ("Both lines", "星が光る\nHoshi ga hikaru\n空の下\nSora no shita\n歌おう\nUtaou"),
    ("Second line", "Hoshi ga hikaru\nSora no shita\nUtaou"),
])
def test_two_line_subtitles_ask_what_to_keep(editor, tmp_path, pick, lyrics):
    (tmp_path / "two.vtt").write_text(TWO_LINE_VTT, encoding="utf-8")
    editor.set_input_files("#lrcin", str(tmp_path / "two.vtt"))
    editor.wait_for_selector("#optdlg[open]")
    assert "Hoshi ga hikaru" in editor.inner_text("#optdlg")
    editor.click(f"#optmore button:text-is('{pick}')")
    editor.wait_for_function(f"document.querySelector('#lyr').value === {lyrics!r}")
    if pick == "Both lines":
        _, starts = line_starts(editor)
        text, _ = line_starts(editor, "word")
        # Both lines of a pair start together and wipe over the same span.
        assert starts["星が光る"] == starts["Hoshi ga hikaru"] == 1
        assert any(l.startswith("[00:01.00]<00:01.00>Hoshi <00:01.") for l in text.splitlines())


def screens(page):
    return page.locator("#list .pg").count()


def test_pairs_stay_together_with_4_or_6_lines_per_screen(editor, tmp_path):
    cues = "".join(f"00:00:{2*i+1:02d}.000 --> 00:00:{2*i+2:02d}.000\n行{i}\nLine {i}\n\n" for i in range(6))
    (tmp_path / "pairs.vtt").write_text("WEBVTT\n\n" + cues, encoding="utf-8")
    editor.set_input_files("#lrcin", str(tmp_path / "pairs.vtt"))
    editor.click("#optmore button:text-is('Both lines')")
    editor.wait_for_function("document.querySelector('#lyr').value.includes('Line 5')")
    tab(editor, "look")
    assert editor.input_value("#nlines") == "4"  # set for pairs
    tab(editor, "timing")
    assert screens(editor) == 3  # 12 lines: three screens of two pairs
    tab(editor, "look")
    editor.evaluate("document.querySelector('#g-adv').open = true")
    editor.select_option("#nlines", "6")
    tab(editor, "timing")
    assert screens(editor) == 2  # two screens of three close pairs
    first = editor.locator("#list .pg").first.locator(".ln").all_inner_texts()
    assert [t.split()[-1] for t in first[:2]] == ["行0", "0"]


def test_instrumental_breaks_show_between_screens(editor, tmp_path):
    (tmp_path / "gap.srt").write_text("1\n00:00:01,000 --> 00:00:03,000\nHello there\n\n"
                                      "2\n00:00:22,500 --> 00:00:24,000\nNew screen\n", encoding="utf-8")
    editor.set_input_files("#lrcin", str(tmp_path / "gap.srt"))
    editor.wait_for_function("document.querySelector('#lyr').value.includes('New screen')")
    tab(editor, "timing")
    rows = editor.locator("#list .instr").all_inner_texts()
    assert len(rows) == 1 and rows[0].startswith("Instrumental") and "0:22.5" in rows[0]


def test_singer_buttons_keep_scroll_and_shift_click_a_range(editor):
    tab(editor, "timing")
    singers = lambda: editor.locator("#list [data-sing]").all_inner_texts()
    assert singers()[:8] == ["1"] * 8
    editor.locator("#list [data-sing]").nth(1).click()
    editor.locator("#list [data-sing]").nth(6).click(modifiers=["Shift"])
    # The shift-clicked line's next singer (2) goes to every line from the first click to it.
    assert singers()[:8] == ["1", "2", "2", "2", "2", "2", "2", "1"]
    top = editor.evaluate("document.querySelector('#list').scrollTop")
    y = editor.evaluate("window.scrollY")
    editor.locator("#list [data-sing]").nth(6).click()
    assert editor.evaluate("document.querySelector('#list').scrollTop") == top
    assert editor.evaluate("window.scrollY") == y


def test_reopened_project_gets_its_video_audio_back(editor, browser, media, tmp_path):
    # A project file keeps the lyrics and look, not the audio. Opened in another copy of the app,
    # it names the video to pick, and picking it puts the sound back on that song.
    from conftest import ROOT
    from test_editor import download, save_project, open_project
    add_songs(editor, media / "subs.mkv")
    editor.wait_for_function("document.querySelector('#lyr').value.includes('Last screen')")
    name, data = download(editor, lambda: save_project(editor))
    proj = tmp_path / name
    proj.write_bytes(data)
    ctx = browser.new_context()
    b = ctx.new_page()
    errors = []
    b.on("pageerror", lambda e: errors.append(str(e)))
    b.goto("file://" + ROOT + "/index.html")
    b.wait_for_function("document.querySelector('#lyr').value !== ''")
    open_project(b, str(proj))
    assert 'pick "subs.mkv"' in b.text_content("#flash")
    # The song is on the list right away, waiting for its audio.
    b.click("#navsongs")
    b.wait_for_selector("#songspage label[data-sfor]")
    assert b.locator("#songspage label[data-sfor]").count() == 1
    b.set_input_files("#addsongs", str(media / "subs.mkv"))
    b.wait_for_function("document.querySelector('#flash').textContent.startsWith('Added the audio back')", timeout=60000)
    assert b.text_content("#songname").endswith(".mp3")
    assert not b.is_visible("#addaudio")
    assert b.evaluate("JSON.parse(localStorage.getItem('cdg-studio-disc')).songs.length") == 1
    assert "Last screen" in b.input_value("#lyr")
    ctx.close()
    assert not errors, errors


def test_picked_frame_is_the_new_songs_background(editor, media):
    # New songs start from the default look, so the frame picked from a video is used even
    # when the song open before it had a background of its own.
    add_songs(editor, media / "subs.mkv")
    tab(editor, "look")
    editor.set_input_files("#f-bg", str(media / "cover.jpg"))
    editor.wait_for_selector("#bgimg.has", state="attached")
    editor.set_input_files("#addsongs", str(media / "picture.webm"))
    editor.wait_for_selector("#optdlg[open] .vpick button")
    editor.click("#optdlg .vpick button >> nth=0")
    editor.wait_for_function("/^Added/.test(document.querySelector('#flash').textContent)", timeout=60000)
    assert "Found the album cover" in editor.text_content("#flash")

def test_look_background_from_a_video(editor, media):
    tab(editor, "look")
    editor.set_input_files("#f-bg", str(media / "picture.webm"))
    editor.wait_for_selector("#optdlg[open] .vpick button")
    editor.click("#optdlg .vpick button >> nth=1")
    editor.wait_for_selector("#bgimg.has", state="attached")
    assert editor.text_content("#bgpick") == "Change image"


def test_follow_playback_and_jump(editor):
    if editor.is_visible("#songspage"):
        editor.click("#trysample")
    tab(editor, "timing")
    editor.evaluate("document.querySelector('#list').style.maxHeight='120px'")
    editor.check("#follow")
    editor.click("#play")
    editor.wait_for_function("document.querySelector('#list .ln.live')", timeout=20000)
    editor.wait_for_function("""(() => {const l=document.querySelector('#list'),e=l.querySelector('.ln.live');
      if(!e)return false;const a=l.getBoundingClientRect(),b=e.getBoundingClientRect();return b.top>=a.top&&b.bottom<=a.bottom})()""", timeout=20000)
    editor.click("#play")
    editor.evaluate("(()=>{const s=document.querySelector('#seek');s.value=900;s.dispatchEvent(new Event('input',{bubbles:true}));s.dispatchEvent(new Event('change',{bubbles:true}))})()")
    editor.evaluate("document.querySelector('#list').scrollTop=0")
    editor.click("#jumpnow")
    assert editor.evaluate("document.querySelector('#list').scrollTop") > 0


def test_instant_screens_outline_can_use_a_picture_color(editor, media):
    if editor.is_visible("#songspage"):
        editor.click("#trysample")
    tab(editor, "look")
    editor.set_input_files("#f-bg", str(media / "cover.jpg"))
    editor.wait_for_selector("#bgimg.has", state="attached")
    editor.evaluate("document.querySelector('#g-adv').open = true")
    editor.select_option("#lstyle", "instant")
    editor.select_option("#picmode", "two")
    editor.wait_for_selector("#ip-out", state="visible")
    assert editor.is_visible("#ip-warn")  # its own outline color is a fifth color
    editor.select_option("#ip-out", "a")
    editor.wait_for_selector("#ip-warn", state="hidden")
    assert editor.input_value("#ip-out") == "a"
    editor.select_option("#ip-out", "off")
    assert editor.input_value("#outline") == "0"


def test_instant_picture_colors_keep_their_numbers_after_picking(editor, media):
    # Picture color 1 and 2 above the Outline menu are the colors the outline draws with
    # (the song's first two image colors), also after a color is picked from the image.
    img = media / "two-tone.png"
    if not img.exists():
        ffmpeg("-f", "lavfi", "-i", "color=c=0x777777:s=300x216,drawbox=x=0:y=0:w=110:h=216:color=black:t=fill",
               "-frames:v", "1", str(img))
    if editor.is_visible("#songspage"):
        editor.click("#trysample")
    tab(editor, "look")
    editor.set_input_files("#f-bg", str(img))
    editor.wait_for_selector("#bgimg.has", state="attached")
    editor.evaluate("document.querySelector('#g-adv').open = true")
    editor.select_option("#lstyle", "instant")
    editor.select_option("#picmode", "two")
    editor.wait_for_selector("#ip-a", state="visible")

    def swatches():
        return [editor.input_value("#ip-a"), editor.input_value("#ip-b")]

    def image_slots():  # the budget lists colors by slot; image colors follow the 5 text colors
        return editor.evaluate("""[...document.querySelectorAll('#budget [data-slot]')].filter(b => +b.dataset.slot >= 5)
            .map(b => '#' + getComputedStyle(b).backgroundColor.match(/\\d+/g).map(v => (+v).toString(16).padStart(2, '0')).join(''))""")

    before = swatches()
    assert before == image_slots() and before[1] == "#000000"  # gray covers more, so it comes first
    editor.click("#ip-pick")
    box = editor.locator("#pkcv").bounding_box()
    editor.mouse.click(box["x"] + box["width"] * 0.15, box["y"] + box["height"] * 0.5)  # the black part
    editor.wait_for_function("document.querySelector('#pkmsg').textContent.startsWith('Added')")
    editor.click("#pkx")
    assert swatches() == image_slots() == before
