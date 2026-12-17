# cdg-studio
Simple vibe-coded project to create cd-g files for old karaoke machines.

**CD+G Studio** is a karaoke editor that runs in your web browser. Load an MP3, paste the lyrics, tap along to time them, and download a CD+G track (an `.mp3` + `.cdg` pair, often called MP3+G) that shows the lyrics with a color wipe on CD+G karaoke machines. A helper script burns those songs to a CD-R on a Mac or a Windows PC.

![CD+G Studio: the karaoke preview with the second line mid color-wipe, next to the timing list](docs/screenshots/editor.png)

## What's in this repository

| File | What it is |
| --- | --- |
| `index.html` | The editor. One self-contained page; open it in a browser. |
| `Burn CD+G/` | A double-click helper that burns MP3+G songs to a CD-R, on a Mac or on Windows. |
| `tools/windows-cdrdao/` | How the Windows copy of `cdrdao` in `Burn CD+G/windows` is built. |
| `mp3g2toc.py` | A command-line script that turns MP3+G pairs into a disc image for `cdrdao`. The helper uses a copy of it to do the same thing for you. |
| `tests/`, `tools/` | Automated tests, and the script that keeps the helper's copies up to date. See [Development](#development). |
| `LICENSE` | MIT license. |

## Getting started

Either:
- **Open it from your computer:** download `index.html` and double-click it. It works offline.
- **Use it as a web page:** in this repository's **Settings → Pages**, set the source to **Deploy from a branch**, branch `main`, folder `/ (root)`. It's then available at `https://raftguy.github.io/cdg-studio/`.

It was built and tested in Chrome, and should work in current versions of Safari, Firefox and Edge.

## How to use it

The top bar has **Songs**, the song you're editing, and **Project** (save or open your work as a `.json` file). Below it, the preview on the left shows the karaoke screen as it will look on a TV, and each song is made in five steps on the right: **Lyrics**, **Timing**, **Look**, **Screens** and **Finish**. A step gets a pink tick when it is done, and **Next** at the bottom of a step goes to the following one.

### Songs
- A fresh page opens here. **Add songs** takes one song or several, **Add album folder** takes a whole album, or drop folders, files or a Bandcamp `.zip` on the page. Adding a single song takes you straight to its Lyrics step; **look around with the sample song** opens the editor without adding anything.
- With one song you never need to come back: everything, including downloading and burning, is in the five steps.
- **All songs** is your library: every song you have set up, once. Each row says what the song still needs and which discs it is on; click it to open the song at that step. Search finds songs by title or artist.
- A song's **⋯** menu adds it to a disc (or makes a new disc with it), changes its title, downloads just that song's files, or deletes it. Deleting always asks first, and says which discs and tracks the song is on.
- **Discs** are named track lists, shown as tabs next to All songs. **New disc** starts one. On a disc, **Add from your songs** picks songs you have already set up and **Add new songs** adds files straight onto it. Drag a row to change the order (with a keyboard, focus its handle and press ↑ or ↓), and **Take off disc** removes a track without deleting the song.
- A song can be on any number of discs, and on one disc more than once. Change its lyrics, timing or look and every disc gets the change. For a different look on one disc, add the song again: it comes in as a separate copy.
- Each disc shows its total against 80:00, with a warning before it won't fit on a CD-R. **Finish this disc** lists what isn't ready and **Download this disc (.zip)** gives you every track's files, numbered for the Burn CD+G helper. **Duplicate** copies the track list; **Delete disc** removes the list and keeps the songs.
- **Download songs**, beside All songs, gets song files without making a disc: all of them, or the ones you tick.
- In the top bar, the song button shows the song you're editing, and "track 2 of 5 on Party mix" when you opened it from a disc. Its menu switches between that disc's tracks, or between all your songs.
- A song list from an earlier version becomes one disc, in the same order, as well as your library.
- Tags fill in titles, artists and lyrics. A folder's cover image becomes the background and title screen and sets the colors; an image named `back` becomes the end screen. `.lrc` or `.txt` lyrics named like a song are added to it, with the `.lrc` timing.
- MP3s are used as they are. FLAC, WAV, AIFF, AAC and Ogg are converted to MP3 320 (Apple Lossless only in Safari). A video file (MP4, MOV, MKV or WebM) can be a song too: its sound is converted the same way. Its subtitle track (or a subtitle file picked with it) becomes the lyrics, already timed, and you can pick its cover art or a frame from it as the background, or skip. Which videos work depends on the browser (Chrome and Edge read the most). The converter, [lamejs](https://github.com/zhuker/lamejs) (LGPL), is built into the page.
- In Chrome and Edge, every download asks where to save the file, so you can put songs straight into the helper's **Songs to burn** folder. Other browsers save to your Downloads folder.
- Every new song starts with the default look (Classic blue, no pictures), not the look of the song you had open. An album folder's own cover art and colors still apply. To reuse a look, copy it.
- **Copy a look to other songs** has three choices: the song to copy from, the songs to copy onto, and what to copy (text style, colors, background image, title screen, instrumental breaks, end screen, lyrics area and screen timing). Lyrics, timing and single-screen colors or images are never changed.

![The Songs page: All songs with the discs each song is on, disc tabs, and Download songs](docs/screenshots/songs.png)

#### From Bandcamp
Bandcamp has no sign-in for apps, so download the album (MP3 320 is best) and add the `.zip`. For lyrics, drag the **CD+G lyrics** button to your bookmarks bar, click it on the album's Bandcamp page, and paste it under **Lyrics from Bandcamp** on the Songs page. Lyrics you've already timed are never replaced.

### 1. Lyrics
- Paste the lyrics. Each line becomes one line on screen, and a **blank line starts a new screen**. A screen holds up to 5 lines; longer verses are split for you.
- To time syllables separately, split a word with `/`, as in `beau/ti/ful`. The slash doesn't show on screen.
- **Import lyrics file** loads lyrics with timing from an LRC file or a subtitle file (`.srt`, `.vtt`, `.ass`/`.ssa`). Karaoke timing in `.ass` files (`\k` tags) and YouTube's word-timed `.vtt` captions come in with word timing. Subtitle times are the video's: if they're off, use **Read a lyric video** and pick the video and the subtitle file together.
- **Find lyrics online** searches [LRCLIB](https://lrclib.net), a free, open lyrics database, by artist, title and (optionally) album. Results with word or line timing come in already timed; text-only results come in untimed. If LRCLIB has nothing, it asks lyrics.ovh for plain lyrics, and if that fails too, **Search the web** and **Search Genius** open a search. Copy the lyrics on that page and come back: CD+G Studio offers **Use copied lyrics** and cleans out extras such as "Source:" lines and [Chorus] labels. The **Grab lyrics** bookmark copies a Genius page's lyrics (or any selected text) in one click. If your MP3 is loaded, its length is used to pick the right version. Only the artist, title, album and song length are sent. See [docs/lyrics-sources.md](docs/lyrics-sources.md) for why LRCLIB and not Spotify or Musixmatch.
- **Guess from the song** writes down the lyrics it hears in your MP3, each word with its timing, when they can't be found anywhere else. It runs an AI speech model ([Whisper](https://github.com/openai/whisper) large-v3 turbo) in your browser, only on the parts of the song that have singing. It asks first, then downloads the model once (about 565 MB in Chrome or Edge with a graphics card, about 760 MB otherwise) and keeps it in the browser. Nothing is uploaded. Expect some wrong words: it's a first draft to fix. **Guess from the song**, **Read a lyric video** and Accurate auto-time can be stopped; they ask first, and nothing changes. It's much faster in Chrome or Edge (WebGPU); other browsers can take 10 minutes or more.
- **Read a lyric video** gets the lyrics from a video file (MP4, MOV, MKV or WebM) and keeps only the text. If the video has subtitles (a track inside an MKV or MP4, or a subtitle file you pick together with the video), it uses those, with no download. Otherwise it reads the lyrics on screen. It jumps through the video instead of playing it, so a 4-minute video takes well under 4 minutes. It also matches the video's sound to your MP3, so intro scenes, silences or extra scenes in a music video don't throw off the line times; title cards before the song starts are left out. For reading the screen it asks first, then downloads a text reader ([Tesseract](https://github.com/naptha/tesseract.js), about 7 MB) once. Nothing is uploaded. It can't open YouTube links: download your own copy of the video first.

### 2. Timing
- Choose **Tap lines** or **Tap words**, play the song, and press **Space** as each line (or word) starts. A quick pass by line, then a pass by word on lines you care about, works well.
- **Auto-time words** times the words for you, as a draft to check in the timeline editor. **Quick** needs the lines timed first. **Accurate** (46 MB download, once) and **Most accurate** (86 MB, about a minute per song) use a speech model and can time the lines too. Your song stays on your computer.
- Auto-timing is right nearly every time, so it underlines in red only the few words that stand out as likely off: two words squeezed into one moment, a word that lasts far longer than the rest, or a word the speech model heard much less clearly than the rest of the song. **Show next** jumps through them, **Looks right** clears a mark, and adjusting a word clears its mark too. The marks also show on the word boxes in the timeline editor. They are a guide, not a guarantee: a word with no mark can still be off.
- Long gaps between screens show as **Instrumental** rows in the list, with their times.
- **Jump to playing line** scrolls the list to the line at the playhead. **Follow playback** keeps the playing line in view while the song plays.
- Press **B** at the moment the next screen should appear. Screens you don't mark appear a few seconds before their first line.
- In **Tap words**, **Z** jumps to the next word and **X** stays in the same word. **C** starts an instrumental break, which lasts until the next line (press it again to show the next screen sooner); **, / .** skip 5 seconds. Holding a key counts once.
- Click any word to select it and jump there. **← / →** nudge it: move its timing a little earlier or later (0.05 s, or 0.25 s with Shift), **R** replays from just before it, and **Backspace** or **Undo** undoes.
- **Change keys** under the preview sets your own keys.
- Each line has a **1 / 2 / 1+2** button for duets: each singer's words light up in their own color.
- Each screen's **More** button opens **Clear timing** (retime that screen), **Colors** (its own colors) and **Add image** (its own background image). A small swatch or thumbnail next to the screen shows when it has its own colors or image.
- **Screen breaks by hand:** right-click a line and pick **New screen starts here** to split its screen there, or **Join with screen above** on a screen's first line. Drag the dashed line between two screens (or focus it and press ↑ / ↓) to move lines across. Only that screen changes: later screens keep their lines and just move up or down a number, and a move that would overfill a screen is refused rather than pushing lines along. The breaks show as blank lines in the Lyrics tab. **Line places** in a screen's **More** menu puts a short screen's lines in chosen places of a full screen (say lines 2 and 4 of 6); empty places cost nothing to draw. If a screen ends up with more lines than fit (for example after lowering Lines per screen), it gets a red **!** with **Keep as separate screens** or **Move the rest to the next screen**; until then it's drawn split. **Automatic screens** goes back to the screens worked out from the verses, and **Undo** covers all of it.
- **Clear all timing** sits under the list, next to the count of timed lines. **Undo** brings the timing back.
- **Timeline editor** opens a timeline with the song's waveform. Drag screens, lines and words to move them, or drag their edges to change where they start and end. Stretching or shrinking a line keeps its words evenly spaced. While you drag, the box gets a pink outline (a line's words get a dashed one) and a label shows its time. Dashed words aren't timed yet. Double-click a word to clear it, or a screen to unmark it.

![The timeline editor: waveform, screens, lines and words as draggable boxes](docs/screenshots/timeline.png)

| Key | Does |
| --- | --- |
| Space | Tap timing (plays the song if it's paused) |
| Z | Next word (Tap words) |
| X | Next syllable of the same word (Tap words) |
| C | Start an instrumental break (again: show the next screen sooner) |
| B | Next screen appears now |
| , / . | Back or ahead 5 seconds |
| ← / → | Nudge the selected word earlier or later (Shift: bigger steps) |
| R | Replay from just before the selected word |
| Delete | Clear the selected word's timing |
| Backspace, Cmd/Ctrl+Z | Undo |
| P or K | Play or pause (so does clicking the preview) |
| Esc | Close the timeline editor |

All of these except Esc and Cmd/Ctrl+Z can be changed under **Change keys** in the Timing step.

### 3. Look
Under the preview is a strip with every screen in the song, in order: the title screen, each lyrics screen, instrumental breaks and the end screen. Click one to jump the preview to it. In the Timing step, the strip marks the screen you're working on in the list.

Look's settings change every screen in the song. Its sections open one at a time, so only one set of settings is showing, and each closed section's header sums up its settings. To change one screen, go to the next step, **Screens**.

- **Font and size:** font, outline, bold, italic, underline and the largest text size (long lines shrink to fit). In lines with Japanese, Chinese or Korean, English words are set in italics (a switch shows when the lyrics have such lines).
- **Colors and background:** pick a **Color preset** to start from (the menu shows each preset's five colors as dots), then adjust any color. The **Background** is either a color or an image: **Use an image instead** puts a picture behind every screen that has none of its own, and **Use a color instead** goes back. While there's a background image, the background color isn't used, so it is hidden. **Black & white TV** reads well on black-and-white karaoke monitors. The text colors come first, then the background, then the image settings (shown once the song has an image; **More image settings** holds detail, shading and border), then the color budget. **Image fit** chooses between filling the screen (cropping the edges) and showing the whole image; a 3:2 image, such as 1200 × 800, fits exactly. Pictures are drawn with the closest color from the whole budget, text colors included: if your sung color is also in the picture, the picture uses it and no image color is spent on it (the budget marks such a color). The **color budget** shows how the 16 colors a CD+G screen can use are shared, and a bar under it shows how much of the image each color covers. Push **Image colors** past 11 (up to 16) and the image also shares the text colors, which shift slightly toward the image but stay readable. Click an image color in the budget to change, lock or remove it, or use **Pick from image**: it opens a large view of the image with a magnifier that follows the pointer, and each color you click is added and locked. The popup stays open so you can pick several, and shows the color budget as you go; click a locked color there to unlock it. **Border** fills the CD+G border (the strip around the picture area) to match the image's edges, so the picture seems to reach the edge of the TV; choose **Pick a color** to use your own color instead (the closest of the screen's colors).
- **Second singer:** sung colors for singer 2 and for lines both singers share, each with an optional fill pattern (stripes, diagonal or checks) in the unsung color or any of the song's colors, so the singers read apart in black and white or for colorblind viewers. In Timing, the button by each line switches its singer (1, 2, both); Shift-click another line to set every line in between the same way.
- **Lyrics style and timing:** pick one **Lyrics style**, and only that style's settings show under it.
  - **Standard screens** (the default): each screen replaces the last. It draws in from the top, each lyric line at full height, so the first line is up as soon as it can be, on a plain background or over a picture. (For screens that appear whole, use **Instant screens**.) **Screen change** picks how one screen gives way to the next: **Cut (no wipe)**, or a wipe (left to right, right to left, top to bottom, bottom to top, diagonal, a circle opening from the middle or closing to it, or a dissolve) that replaces the old screen with the new one tile by tile in that pattern, over the **Wipe time**. A player has one set of colors for the whole screen, so a screen with colors of its own appears as usual, and so does the first screen after a blank start. A wipe takes at most half the time before the screen's first line, so it never makes lyrics late. If the next screen comes up while the last line is still being sung, that line keeps lighting up until the wipe reaches it, so a top-down wipe lets you sing the bottom line while the next screen arrives. The same goes without a wipe over a picture: the old words keep filling in until the new screen is drawn over them. (On a plain background without a wipe, the old screen is cleared when the next one starts.) Not used with animated pictures.
  - **Instant screens:** each screen is drawn out of sight and appears all at once. A screen can have 4 colors in all, so it works as it is on plain screens. For songs with pictures, set **Picture screens** to **Make pictures two-color** under it (or have picture screens draw in as usual, or replace sung lines): every picture is redrawn with two colors, which with Lyrics and Sung makes the four. A small panel shows those four colors; change the picture colors there, pick them from the image, or let the app pick. The outline's own color would be a fifth color, so the panel lets the outline use one of the picture colors instead, or none. A note under the switch says how many screens are instant and why not the others. On picture screens it doesn't combine with Replace sung lines.
  - **Replace sung lines:** as each line finishes, it is cleared and the next screen's line is drawn in its place, so the next screen builds up while you sing. Paired lines (like Japanese over romaji) are cleared together once both are sung. **Start replacing** sets when the new line is drawn: right away, or as late as possible before it's needed. Works with any colors and pictures.
  - **Smooth scroll:** the lyrics glide up one pixel at a time and each line reaches the middle of the screen as it starts. It needs a plain background, so screen pictures, instrumental screens and the end screen are left out. Where the lines stop is chosen so that, between glides, every line is either wholly on screen or wholly off it: no tails of g's, y's or commas are left at the top edge, and no half line at the bottom.
  - **Animated picture:** **Play an animated GIF above the lyrics** plays a GIF in the space over the lyrics area (turning it on moves the lyrics to the bottom of the screen if they have the whole screen). **Size** (20-100% of the space) and **Across** / **Up and down** place it within that space; a smaller picture has less to draw, so a long GIF's frames come faster. Each frame is redrawn in one **Picture color** on the background color, with **Dots** for shades of gray or **Solid** for two colors only, and **Use the picture color for** picks the light or the dark parts of the GIF. Frames appear all at once: up to three are kept on screen out of sight, one in each bit of colors 8-15, and one color-table load switches between them; the lyrics keep to colors 0-7. A GIF with three frames or fewer plays at any **Frames per second**. With more, each next frame is drawn out of sight while another shows, in the data the lyrics leave free, so frames can only come so fast: the help text says how fast, the slider shows the pace it actually plays at when that's slower, and **Frames to use** (every other, third or fourth frame) makes a long GIF move faster in bigger steps. A quarter of the disc's data is kept for it while it plays, so it keeps going while a new screen draws (screens take a little longer to draw). It plays from the first lyrics screen until the end screen (the title and end screens show as usual) and, like the rest of the screen, is rewritten for players that skip. It needs Standard screens or Replace sung lines, a plain background behind the lyrics and the CD+G format; a note says when something stops it.
  - **Layout** (all styles but Smooth scroll, which has its own **Scroll text size**): **Lines per screen:** up to 5, 4, 3 or 2, or 6 as three close pairs. Even numbers keep paired lines (like Japanese over romaji) on the same screen; importing paired subtitles sets 4. **Keep the lyrics inside an area of the screen** puts them in a box you drag on the preview (for images with a blank area meant for text).
  - **Timing:** how early each screen appears before its first line (for screens you didn't mark with **B** while tapping). With Smooth scroll, it's when the title gives way to the lyrics.
- **Instrumental breaks:** during long breaks, show a message with **countdown dots** before singing resumes, a **progress bar**, or just the message, and how long a gap must be to get a break screen (**Shortest break**). One set of settings covers every break in the song; the section says how many breaks there are, with the time of each to jump the preview there. One break can have its own style and message in Screens.
- **Copy this look to other songs** (at the bottom, shown when the disc has more than one song) copies the parts you tick from this song onto the songs you tick. **Undo copy** puts them back.

### 4. Screens
A list of every screen in the song, in play order, with what each one shows. Pick one there or in the strip under the preview to change just that screen; everything else follows the song's look.

- **A lyrics screen** can have its own colors and its own image. **Copy this style to other screens** gives its colors, its image or both to the screens you tick; **Every other screen** ticks alternate screens, for a two-color pattern. **Undo copy** puts things back.
- **Title screen:** song title and artist, whether its words show (turn them off if your title image has its own), and its image, which can be an animated GIF. **Give this image its own settings** lets the title image (and likewise the end image) have its own darkening, detail and shading instead of the song's. Image colors and Image fit stay shared by the whole song.
- **An instrumental break:** **Give this break its own style** sets its own style (countdown dots, progress bar or message only) and message; the other breaks keep the song's. **Use for all breaks** makes this break's style the song's and clears the other breaks' own styles. Turning breaks on and the shortest break stay in Look.
- **End screen:** a message after the last line, and its image (also an animated GIF if you like).
- The title screen, the breaks and the end screen each have a **Show** switch, on by default. A screen you switch off stays in the strip, dimmed and marked **Hidden**, so you can pick it and switch it back on.
- A strip label also tells you when a lyrics screen is **Not timed** yet, or when the title screen is **Not showing** (it needs 2 seconds before the first lyrics).

On/off settings are switches. Settings that depend on a switch, such as the instrumental-break style, only appear once it is on. When Smooth scroll or Instant screens overrides another setting, a note in that setting's own box says so.

![The Screens step: the strip of screens under the preview, and one screen with its own colors](docs/screenshots/look.png)

Under the preview, **Black & white** shows the screen as a mono monitor would, and **Draw like a real CD+G disc** plays the real encoded track instead of the fast preview, so slow screen changes show exactly as they will on the machine.

Each step keeps its help to a line or two. Click a **More about…** link under a setting for the details.

### 5. Finish
Finish is three numbered parts, then an optional lyrics file and sharing on LRCLIB. When a download or burn finishes, the preview says **Ready to sing!** for a moment. With several songs, this step is for the song you're editing; the Songs page downloads a whole disc.

The check also looks at the start of the song. If the title screen has no room before the first lyrics (it needs about 2 seconds, more with a picture), it offers **Add silence at the start**. If the song opens with a long silence, it offers to **Trim** it. Either one re-saves the audio as a 320 kbps MP3 and moves all your timing with it, and **Undo** puts the original back. The same offer appears on the Title screen in Look.

- **1. Check** warns about untimed lines, colors that are hard to tell apart in black and white, and screens that can't finish drawing before their lyrics start.
- **2. Download:** **Download song files (.zip)** gives you `Artist - Title.cdg` and the matching `.mp3` (an MP3+G pair), plus `Artist - Title (CD+G Studio).json` with the song's lyrics, timing and look. Karaoke players and the burn helpers only use the first two. You can also download the `.cdg` and `.mp3` separately.
- **Disc format:** CD+G plays everywhere. **CD+EG** gives pictures up to 256 colors on the few players that support it (Sega Saturn, Victor VS-G2/G3); every other player shows the 16-color version. Burn the [player test disc](docs/test-disc.md) to check what your machine supports.
- **3. Burn to CD:** see the next section.
- **Lyrics file (optional):** LRC (music players, LRCLIB), SRT (subtitles) or TTML (the timed-lyrics format Apple Music uses), with line or word timing.
- **Share on LRCLIB (optional, off until you turn it on):** **Publish to LRCLIB** shares the song's timed lyrics on LRCLIB, so **Find lyrics online**, music players and other karaoke makers can find them. It shows what will be sent, checks whether LRCLIB already has the song, and asks you to confirm the artist agreed. Publishing is public, anonymous and can't be deleted, so only publish released songs whose artist said yes.
- **Project** (top right) has **Save everything…**, **Save this song**, **Open project**, **Merge another project…** and **Rename project…**. The project's name shows beside the logo with its color dot; click it to rename it or change its color. The color also runs along the top of the page, and the browser tab is titled with the project's name, so you can tell projects apart.
- **Merge another project…** brings in a project saved with Save everything, for example a copy you worked on on another computer. Every song remembers when each of its parts last changed (title and artist, lyrics, lyric timing, look, pictures), and the Songs page shows when each song and disc was last changed. The merge screen lists the songs that differ, with both versions of each part that differs side by side, what's different (a line-by-line lyrics comparison, how much the timing moved, which look settings changed, the pictures), and which side is newer. Pick a whole version, the newest of each part, or each part from either side. If you keep one side's lyrics and the other side's timing, the timing is moved over word by word and any new words are left for you to time. New songs and discs can be added too, and a disc that differs can be kept, replaced or kept as both. It saves a copy of this project first unless you untick that. Opening a saved copy of the project you have open suggests **Merge** instead of Replace.
- **One tab at a time.** Every tab of the editor saves to the same place in the browser, so two open tabs would save over each other. If you open the editor in a second tab, that tab is paused and says the project is already open in another tab. **Edit in this tab** moves editing there: the other tab saves what it has and pauses.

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
python3 mp3g2toc.py disc "01 Song.mp3" "02 Song.zip"   # each .mp3 needs a matching .cdg; .zip files and folders work too
cdrdao scanbus                                          # find your burner's device name
cd disc && cdrdao write --device "<device>" --speed 8 --eject disc.toc
```

## Burning a CD+G disc (Windows)

1. Copy the `Burn CD+G` folder anywhere, keeping its `windows` folder.
2. Put your songs in **Songs to burn**, as on a Mac.
3. Double-click **Burn CD+G (Windows).bat** and click **Yes** when Windows asks. (If Windows says it protected your PC, click **More info**, then **Run anyway**.)
4. Follow the prompts. The first time, it offers to install `ffmpeg` with `winget`.

It uses `windows\cdrdao.exe`, a Windows build of the same `cdrdao` the Mac helper uses (see `tools/windows-cdrdao`). The Windows helper is new: try one cheap CD-R first.

## Windows and Linux

- **The editor** works in any modern browser on Windows and Linux.
- **The burn helper works on a Mac and on Windows** (see above). The Windows version is new and not yet tested with a real burner. Paid CD+G burning software such as PowerCD+G Burner is an alternative.
- **Inside the installed desktop app**, the **Burn disc** button is Mac-only for now; on Windows the editor offers the helper instead.
- **On Linux**, `mp3g2toc.py` with `ffmpeg` and `cdrdao` from your package manager should work (the burner is usually `/dev/sr0`), but it hasn't been tested either.

## How your work is saved, and privacy

- **Everything stays on your computer.** The editor runs entirely in your browser. There's no account and no server, it doesn't upload anything, and it makes no outside connections (it uses your system's own fonts).
- **Songs and pictures** you load are read in the browser and never sent anywhere.
- **Guess from the song** and **Read a lyric video** run on your computer too. They download their models only after you agree, and send nothing about your song or video.
- **Autosave:** your songs (including their audio), lyrics, timing, looks, pictures and discs are kept automatically in the browser's own storage on that computer. They stay in that browser only: another browser or computer won't see them, and clearing the browser's site data deletes them. Private or incognito windows may not keep them.
- **Save everything…** asks for a project name and downloads one `.zip` with every song, its audio, its lyrics, timing, look and pictures, and your discs. It is about the size of your MP3s together. Use it to back up your work or move it to another computer. **Open project** reopens it, and asks whether to replace the songs and discs already there or add to them.
- **Save this song** downloads a small `.json` file for the song you're editing: lyrics, timing, look and pictures, but not the audio. Opening it adds the song to your list.
- **Song downloads bring their timing back.** Every song `.zip` (from Finish, the Songs page or a disc) also holds that song's lyrics, timing and look. Add the `.zip` with **Add songs** or **Open project**, in this project or another, and the song comes back ready, audio included. Adding an `.mp3` together with a `.json` from Save this song does the same.
- **The burn helper** downloads and installs Homebrew (only if you agree), `cdrdao`, and `ffmpeg` if your Mac can't read MP3s without it. It builds the disc image in a temporary folder and deletes it afterwards. It only uses your Mac password if you choose to.
- **On Windows**, the helper installs `ffmpeg` with `winget` only if you agree, and downloads `cdrdao.exe` from this repository only if it's missing from the `windows` folder. It runs as administrator so it can reach the burner.

## Limitations

- **CD+G itself is limited.** A screen has 16 colors in total, pictures show in a 288 × 192 area inside a one-color border, and drawing is slow: a full screen change can take 1 to 3 seconds. That's why animated GIFs only play on the title and end screens, and why busy pictures are simplified into flat colors.
- **Skipping to a track:** a player starts reading a track a moment late when you skip to it, and can miss the colors and clear-screen sent at its very start (songs then show another song's colors). Discs from this editor send that setup repeatedly over the first third of a second, send each song's colors again over the first seconds and every 10 seconds after, clear the screen before each color change, and write the whole screen again twice from 0.4 s, every tile including the empty ones, so nothing the last song left on screen stays behind (songs with or without a title screen, in every lyrics style). The title screen, when there is one, is also drawn a second time once it's up. The title screen is never an instant screen, so the instant screens that follow always start from a clean screen. **A skip mid-song** (a bumped or scratched disc) loses some packets or reads some twice: a highlight can miss part of a word, and screens drawn over that spot later (wipes, Instant screens) could come out half sung. It is healed the same way: each line's rows are written again as soon as it has been sung, each screen once it is up (for Instant screens, the half just hidden too, since the next screen is drawn there), and the whole screen at least every 15 seconds. A rewritten tile looks the same while it is being written: a tile with three or more colors takes several packets, and the in-between state is picked to look as close as possible to the tile, so these rewrites (and wipes) don't flicker across the screen.
- **Read errors:** a player can misread a little of the lyric data, more often on burned CD-Rs. Every packet of a disc from this editor carries the CD+G check bytes (the error correction in the CD standard), so a player that uses them can fix the mistake. Without them, a misread color or position can draw a wrong tile, often a small black box, until that tile is drawn again.
- **One disc holds about 80 minutes** (roughly 15 to 20 songs).
- **Burning has been tested on one Mac with one drive** (a slim USB DVD writer). Some drives, especially slim USB ones, don't write the lyric data reliably; full-size external burners are the safest choice.
- Old TVs crop a little off every edge of the picture, so keep important parts of pictures away from the edges.

## Development

The editor and the burn helper don't need building: edit the files and open `index.html`.

**One source for the burn helper.** The helper has to work on its own, so some files are copied into others:

- `mp3g2toc.py` is the disc builder inside `Burn CD+G/Burn CD+G.command`.
- `Burn CD+G.command` and `READ ME.txt` are copied into `index.html`, which offers them as the **Burn CD+G** download.

Edit the originals, then run `python3 tools/sync_burn.py` to update the copies. The tests fail if a copy is out of date.

**Tests.** They need Python 3, and `ffmpeg` for the tests that decode a real MP3:

```bash
pip install -r requirements-dev.txt
python3 -m playwright install chromium     # or set CHROME_PATH to an installed Chrome
python3 -m pytest
```

- `tests/test_disc_image.py`: the disc image (sector layout, padding, track order, .zip files, the 80-minute limit).
- `tests/test_burn_helper.py`: the helper copies are in sync, and the whole helper runs with a stand-in for `cdrdao`.
- `tests/test_editor.py`: opens `index.html` in a browser, loads a test project and checks the exports. The `.cdg` is checked with a separate decoder (`tests/cdg.py`): its colors, that each screen is drawn before its lyrics start, and that the color wipe happens on time. LRC, SRT, TTML, LRC import, saved projects and the helper download are checked too.
- `tests/test_lyrics_guess.py`: Guess from the song, Read a lyric video, subtitle files and tracks, and videos as songs, with small stand-ins for the speech model and text reader: the opt-in popup, the model's word timing kept as is, reading screens of a test video, and matching its sound to the MP3 past an intro. Needs `ffmpeg`.

GitHub Actions runs the tests on every pull request.

## License

MIT. See [LICENSE](LICENSE).

## Credits

The Accurate auto-timing methods run these models in your browser with [ONNX Runtime Web](https://github.com/microsoft/onnxruntime) (MIT; its WebAssembly build sends no telemetry), as converted by [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) (Apache-2.0):
- [Spleeter](https://github.com/deezer/spleeter) 2-stems by Deezer (MIT), for separating the vocals.
- NVIDIA NeMo [Conformer-CTC small](https://catalog.ngc.nvidia.com/orgs/nvidia/teams/nemo/models/stt_en_conformer_ctc_small) English speech recognition (CC-BY-4.0).

To use them offline or in a self-hosted copy, put the model files in a `models/` folder and ONNX Runtime Web's `ort.wasm.min.js`, `ort-wasm-simd-threaded.mjs` and `ort-wasm-simd-threaded.wasm` in `vendor/ort/`, next to `index.html`. The file names are listed at the top of the auto-timing code (`AIM`). The page checks there before downloading.

**Guess from the song** runs OpenAI's [Whisper](https://github.com/openai/whisper) large-v3 turbo (MIT), as converted to ONNX by [onnx-community](https://huggingface.co/onnx-community/whisper-large-v3-turbo_timestamped), with [Transformers.js](https://github.com/huggingface/transformers.js) (Apache-2.0). To use it offline, put Transformers.js's `transformers.min.js` in `vendor/transformers/` and the model in `models/onnx-community/whisper-large-v3-turbo_timestamped/`.

**Read a lyric video** uses [Tesseract.js](https://github.com/naptha/tesseract.js) (Apache-2.0) with its English data. To use it offline, put `tesseract.esm.min.js` and `worker.min.js` in `vendor/tesseract/`, the `tesseract.js-core` files in `vendor/tesseract/core/` and `eng.traineddata.gz` in `vendor/tesseract/lang/`.
