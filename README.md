# cdg-studio
Simple vibe-coded project to create cd-g files for old karaoke machines.

**CD+G Studio** is a karaoke editor that runs in your web browser. Load an MP3, paste the lyrics, tap along to time them, and download a CD+G track (an `.mp3` + `.cdg` pair, often called MP3+G) that shows the lyrics with a color wipe on CD+G karaoke machines. A helper script burns those songs to a CD-R on a Mac.

![CD+G Studio: the karaoke preview with the second line mid color-wipe, next to the timing list](docs/screenshots/editor.png)

## What's in this repository

| File | What it is |
| --- | --- |
| `index.html` | The editor. One self-contained page; open it in a browser. |
| `vendor/lame.min.js` | The MP3 encoder used only to convert non-MP3 songs ([lamejs](https://github.com/zhuker/lamejs), a JavaScript port of [LAME](https://lame.sourceforge.io/), LGPL). |
| `Burn CD+G/` | A double-click helper that burns MP3+G songs to a CD-R (Mac only). |
| `mp3g2toc.py` | A command-line script that turns MP3+G pairs into a disc image for `cdrdao`. The helper does the same thing for you. |
| `LICENSE` | MIT license. |

## Getting started

Either:
- **Open it from your computer:** download `index.html` and double-click it. It works offline. To convert FLAC, WAV and other non-MP3 songs offline, keep the `vendor` folder next to it; without it, the converter is fetched from the web the first time it's needed.
- **Use it as a web page:** in this repository's **Settings → Pages**, set the source to **Deploy from a branch**, branch `main`, folder `/ (root)`. It's then available at `https://raftguy.github.io/cdg-studio/`.

It was built and tested in Chrome, and should work in current versions of Safari, Firefox and Edge.

## How to use it

The editor has four tabs, used roughly in order. The preview on the left shows the karaoke screen as it will look on a TV. Each tab gets a pink tick when that step is done: your own lyrics are in, every line is timed, you've looked at Look, and you've downloaded or burned the latest version.

### Songs (whole albums)
- One project can hold a whole album. **Add album folder** takes a folder of songs (subfolders too), **Add songs** takes several files at once, and you can drop folders, files or a Bandcamp `.zip` anywhere on the page. Click a song to edit it; ↑ / ↓ set the disc order.
- Other files in the folder are used too: the cover picture (`cover`, `folder`, `front`… or the biggest picture) becomes the background and title screen, a picture named `back` becomes the end screen, and `.lrc` or `.txt` lyrics named like a song (`01 Song.lrc` or `Song.txt`) are added to it, with the timing from `.lrc` files.
- Titles, artists, track numbers and any lyrics stored in the MP3 tags are filled in for you. The album art (`cover.jpg` in the zip, or the picture inside the MP3) becomes the background and title-screen picture, and the lyric, wipe and title colors are picked to match it. **Colors from picture** in the Look tab does the same for any picture you add.
- The disc total shows against 80:00. You're warned when the songs won't fit on an 80-minute CD-R, need an 80-minute disc rather than a 74-minute one, or go over 99 tracks. What counts is playing time: a CD stores plain CD audio, so MP3 bitrate doesn't change how much fits.
- **Download all songs (.zip)** gives you every song as numbered `.mp3` + `.cdg` pairs, ready for the Burn CD+G helper.

#### From Bandcamp
Bandcamp has no sign-in for apps (its API is only for labels and merch partners), so you download as usual and drop the files in:
1. In your Bandcamp collection, click **download** on the album or song, choose **MP3 320**, and add the `.zip` with **Add songs**.
2. Drag the **CD+G lyrics** button (Songs tab) to your bookmarks bar. On the album's Bandcamp page, click it: it copies the lyrics for every song on the page. Paste them into the box in the Songs tab. Or save the album page (Ctrl+S / Cmd+S) and add the `.html` file instead.

Lyrics you've already timed are never replaced.

### 1. Lyrics
- **Load song** (top right) loads the song. If the file is named `Artist - Title.mp3`, the title and artist are filled in for you.
- MP3s are used exactly as they are. FLAC, WAV, AIFF, AAC (.m4a) and Ogg files are converted to MP3 320 when you add them, because MP3+G needs an MP3. Apple Lossless (ALAC) only converts in browsers that can play it, such as Safari.
- Paste the lyrics. Each line becomes one line on screen, and a **blank line starts a new screen**. A screen holds up to 5 lines; longer verses are split for you.
- To time syllables separately, split a word with `/`, as in `beau/ti/ful`. The slash doesn't show on screen.
- **Import .lrc** loads lyrics with timing from an LRC file.

### 2. Timing
- Choose **Tap lines** or **Tap words**, play the song, and press **Space** as each line (or word) starts. A quick pass by line, then a pass by word on lines you care about, works well.
- Press **B** at the moment the next screen should appear. Screens you don't mark appear a few seconds before their first line.
- Click any word to select it and jump there. **← / →** nudge it (hold Shift for bigger steps), **R** replays from just before it, and **Backspace** or **Undo** undoes.
- Each line has a **1 / 2 / 1+2** button for duets: each singer's words light up in their own color.
- Each screen's **More** button opens **Clear timing** (retime that screen), **Colors** (its own colors) and **Add image** (its own background image). A small swatch or thumbnail next to the screen shows when it has its own colors or image.
- **Clear all timing** sits under the list, next to the count of timed lines. **Undo** brings the timing back.
- **Timeline editor** opens a timeline with the song's waveform. Drag screens, lines and words to move them, or drag their edges to change where they start and end. Stretching or shrinking a line keeps its words evenly spaced. While you drag, the box gets a pink outline (a line's words get a dashed one) and a label shows its time. Dashed words aren't timed yet. Double-click a word to clear it, or a screen to unmark it.

![The timeline editor: waveform, screens, lines and words as draggable boxes](docs/screenshots/timeline.png)

| Key | Does |
| --- | --- |
| Space | Tap timing (plays the song if it's paused) |
| B | Next screen appears now |
| ← / → | Nudge the selected word (Shift: bigger steps) |
| R | Replay from just before the selected word |
| Backspace, Cmd/Ctrl+Z | Undo |
| P | Play or pause |
| Esc | Close the timeline editor |

### 3. Look
Settings are in seven groups. The first two are open; click any group's title to open or close it. Each title shows a one-line summary of its settings, so you can see them without opening it.

- **Text and colors:** font, outline and size (long lines shrink to fit). Pick a **Color preset** to start from, then adjust any color below it. **Black & white TV** reads well on black-and-white karaoke monitors.
- **Title and end screens:** song title and artist, whether to show a title screen and its words (turn the words off if your title image has its own), and an end-screen message.
- **Images:** a background, a title-screen image and an end-screen image. The title and end screens can use an animated GIF. **Image fit** chooses between filling the screen (cropping the edges) and showing the whole image; a 3:2 image, such as 1200 × 800, fits exactly. The **color budget** shows how the 16 colors a CD+G screen can use are shared, and a bar under it shows how much of the image each color covers. **Image colors** goes up to 11 with your text colors kept exact. Push it past 11 (up to 16) and the image also shares the text colors, cheapest first: background, outline, title, duet colors, sung, then lyrics. Shared text colors shift a little toward the image's own colors and are pulled back if the lyrics would get hard to read. **Smooth shading** mixes two close colors in a fine pattern to suggest the shades in between.
- **Instrumental breaks:** during long breaks, show a message with **countdown dots** before singing resumes, a **progress bar**, or just the message.
- **Screen by screen:** pick a screen to give it its own colors or image (the same options as **More** on that screen in Timing).
- **Second singer:** sung colors for singer 2 and for lines both singers share.
- **Lyrics area and screen timing:** keep the lyrics inside a box you drag on the preview (for images with a blank area meant for text), and how early each screen appears before its first line.

On/off settings are switches. Settings that depend on a switch, such as the instrumental-break style, only appear once it is on.

![The Look tab in folding groups, with the Images group open showing a background image, the color budget and the image settings](docs/screenshots/look.png)

Under the preview, **Black & white** shows the screen as a mono monitor would, and **Draw like a real CD+G disc** plays the real encoded track instead of the fast preview, so slow screen changes show exactly as they will on the machine.

Each tab keeps its help to a line or two. Click a **More about…** link under a setting for the details.

### 4. Export
Export is three numbered steps, then an optional lyrics file. When a download or burn finishes, the preview says **Ready to sing!** for a moment.

- **1. Check** warns about untimed lines, colors that are hard to tell apart in black and white, and screens that can't finish drawing before their lyrics start.
- **2. Download:** **Download song files (.zip)** gives you `Artist - Title.cdg` and the matching `.mp3` (an MP3+G pair). You can also download the two files separately.
- **3. Burn to CD:** see the next section.
- **Lyrics file (optional):** LRC (music players, LRCLIB), SRT (subtitles) or TTML (the timed-lyrics format Apple Music uses), with line or word timing.
- **Save project** / **Open project** (top right) save and reopen your work as a `.json` file.

## Burning a CD+G disc (Mac)

1. Unzip or copy the `Burn CD+G` folder anywhere.
2. Put your songs in its **Songs to burn** folder: the `.zip` files the editor downloads, or `.mp3` + `.cdg` pairs with matching names. Songs go on the disc in name order, so put `01`, `02`... in front of the names to choose the order. (The folder is created the first time you run the helper.)
3. Double-click **Burn CD+G.command**. The first time, macOS may say it can't check the file: right-click it, choose **Open**, then **Open** again.
4. Follow the prompts. It installs the free `cdrdao` tool the first time (using Homebrew, which it can install for you), finds your CD burner, asks you to insert a blank CD-R, and burns.

Tips:
- Use **CD-R** discs, not CD-RW. If your Mac asks what to do with the blank disc, click **Ignore**.
- If a disc plays music but no lyrics, burn another one and type **R** at the last prompt to use raw mode.
- The helper doesn't do a test run first: some drives treat cdrdao's test mode as a real write and the disc ends up used.

### Command-line alternative

`mp3g2toc.py` needs Python 3, `ffmpeg` and `cdrdao`:

```bash
python3 mp3g2toc.py disc "01 Song.mp3" "02 Song.mp3"   # each .mp3 needs a matching .cdg
cdrdao scanbus                                          # find your burner's device name
cd disc && cdrdao write --device "<device>" --speed 8 --eject disc.toc
```

## Windows and Linux

- **The editor** works in any modern browser on Windows and Linux.
- **The burn helper is Mac-only.** It relies on macOS tools and Homebrew, and it has only been tested on a Mac.
- **On Windows**, burn the MP3+G files with CD+G burning software instead, such as PowerCD+G Burner (paid). The command-line route isn't recommended there: `cdrdao` is poorly supported on Windows, and it hasn't been tested.
- **On Linux**, `mp3g2toc.py` with `ffmpeg` and `cdrdao` from your package manager should work (the burner is usually `/dev/sr0`), but it hasn't been tested either.

## How your work is saved, and privacy

- **Everything stays on your computer.** The editor runs entirely in your browser. There's no account and no server, it doesn't upload anything, and it makes no outside connections (it uses your system's own fonts).
- **Songs and pictures** you load are read in the browser and never sent anywhere.
- **Autosave:** your lyrics, timing, settings and pictures are saved automatically in the browser's local storage on that computer. They stay in that browser only: another browser or computer won't see them, and clearing the browser's site data deletes them. Private or incognito windows may not keep them. Large pictures or GIFs can be too big to autosave; the editor tells you when that happens.
- **The MP3 isn't autosaved.** When you come back, your lyrics and timing are there, but you need to load the MP3 again.
- **Save project** downloads a `.json` file with your lyrics, timing, settings and pictures (but not the MP3). Use it to back up a song, move it to another computer, or keep work that's too big to autosave.
- **The burn helper** downloads and installs Homebrew (only if you agree), `cdrdao`, and `ffmpeg` if your Mac can't read MP3s without it. It builds the disc image in a temporary folder and deletes it afterwards. It only uses your Mac password if you choose to.

## Limitations

- **CD+G itself is limited.** A screen has 16 colors in total, pictures show in a 288 × 192 area inside a one-color border, and drawing is slow: a full screen change can take 1 to 3 seconds. That's why animated GIFs only play on the title and end screens, and why busy pictures are simplified into flat colors.
- **One disc holds about 80 minutes** (roughly 15 to 20 songs).
- **Burning has been tested on one Mac with one drive** (a slim USB DVD writer). Some drives, especially slim USB ones, don't write the lyric data reliably; full-size external burners are the safest choice.
- Old TVs crop a little off every edge of the picture, so keep important parts of pictures away from the edges.

## License

MIT. See [LICENSE](LICENSE).
