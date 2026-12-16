# Product

<!-- impeccable:product-schema 1 -->

## Register

product

## Platform

web

## Users

**Primary: karaoke hobbyists with older CD+G machines.** They want new songs on discs their machine can play. Their skill with old technology varies a lot: some know CD+G well, many have never heard of subcode, tile limits or a CD+G border. The editor has to stay approachable for the second group and explain each CD+G limitation in plain words where it matters, so nobody is surprised by what the disc looks like on their machine.

**Secondary: smaller artists making karaoke versions of their own songs** to distribute beyond personal use. They care about a polished, correct result and about exports that work outside a disc (LRC, SRT, TTML).

## Product Purpose

Make CD+G karaoke tracks from an MP3 and its lyrics, and burn them to a CD-R, without paid Windows-only software and without typing timestamps or terminal commands.

Success means:
- Someone new to CD+G can time a song by tapping along, then fix it up, without learning a timing syntax.
- The disc works on the first burn: lyrics show, in time, readable on the machine's own screen.
- What the preview shows is what the karaoke screen shows, so there are no surprises after burning.

## Positioning

A free, private, browser-based CD+G editor that runs from a single HTML file with no install, account or server. Timing is done by tapping along to the song, not by typing timestamps. The preview models real CD+G limits (the 288 × 192 picture area and border, 16 colors, slow screen drawing, black-and-white monitors) and explains them instead of hiding them. On a Mac, the same project goes to a burned disc with a double-click helper that finds the drive itself.

## Operating Context

- Discs are played on older home karaoke machines, for example Memorex units with a small black-and-white CRT, which can also be plugged into a TV.
- Burning is done on a Mac with a USB CD/DVD burner and blank CD-R discs, using the "Burn CD+G" helper or the installed desktop app version.
- Input is an MP3 plus lyrics typed or pasted in, or an imported LRC file; optional pictures and GIFs for backgrounds, title and end screens.
- Work is saved as project files on the user's own computer; the page also keeps a local autosave in the browser.

## Capabilities and Constraints

**What it does:** lyrics entry with automatic screens; tap-to-time by line or word; a timeline editor for dragging timings; title, end and instrumental screens (countdown dots or progress bar); a second singer and duet colors; per-screen colors; background, title and per-screen pictures; animated GIFs on title and end screens only; a lyrics area box; a color budget display; a black-and-white preview; exports to CD+G (with MP3), LRC, SRT and TTML; LRC import; guessing lyrics from the song (speech model, with word timing); reading lyrics from a lyric video file (text only); burning (Mac).

**CD+G limits the design must respect:** a 300 × 216 screen of 6 × 12-pixel tiles, with a 288 × 192 picture area inside a one-color border; 16 colors on screen at once, from 4-bit RGB; drawing is slow (a full screen takes about 2 seconds), so animation is limited to non-singing screens.

**Technical constraints:** one self-contained HTML file with no outside connections (system fonts only, no CDNs, no analytics), except for features the user opts into: finding lyrics online (LRCLIB, then lyrics.ovh; sends only the song's details), publishing lyrics to LRCLIB (off until turned on in Finish), the Accurate auto-time model download, and the Guess from the song and Read a lyric video downloads (each asks in a short popup first; the song and video never leave the computer). Burning uses cdrdao in raw mode; it is confirmed on a Mac only. Windows and Linux users can use the editor but burn with other CD+G software. The burn flow does not use a test run (simulate), because on some drives it leaves the disc marked as written.

**Terminology:** screen, title screen, end screen, instrumental break, lyrics area, singer 1 / singer 2 / both, color budget, border, Burn CD+G helper. Say "image" (not "picture"), "song files" for the .cdg and .mp3 pair (mentioning MP3+G once where it helps), and "Draw like a real CD+G disc" for the exact-output preview.

## Brand Commitments

- Name: CD+G Studio.
- Voice: warm and plain-spoken, a little playful. Everyday words that say what will happen ("the screen takes about 2 seconds to draw"), not format jargon. Honest about limits.
- The repository and the standalone HTML carry no references to the AI tools used to build it, and no personal information.
- Visual direction: the current clean, neutral "Song Workbench" look (see DESIGN.md) with Spotlight Pink primary buttons. In December 2026 it was confirmed over two explored alternatives, a cream-and-plum "sing-along" look and a black "songbook" look with colored step tabs. Refine within this look rather than proposing a new one unless asked.

## Anti-references

- **Pro lyric editors like karlyriceditor:** typed timestamps, timing markup syntax, and font and color settings that are hard to find or understand.
- **Hidden failure:** anything that lets someone burn a disc that will look wrong without warning them first.
- **Hard-to-read karaoke text:** heavy display fonts (such as Impact) that blur together at CD+G resolution.

## Evidence on Hand

- Screenshots of the editor: `docs/screenshots/editor.png`, `docs/screenshots/timeline.png`, `docs/screenshots/look.png`.
- Discs made with CD+G Studio have been burned on a Mac and played on a Memorex karaoke machine with a black-and-white CRT.
- The README (`README.md`) documents use, burning, saving and privacy.
- There are no testimonials, user counts, reviews or press. Do not invent any.

## Product Principles

1. **Transparent about CD+G.** Explain each limitation where it bites, in plain words, with what to do about it. Users of every skill level should understand why the disc will look the way it does.
2. **The preview is the truth.** It shows what the karaoke screen will show, including the border, color limits, black-and-white monitors and drawing delays.
3. **Tap, don't type.** Timing comes from listening and pressing a key; fixing comes from dragging. Nobody types a timestamp.
4. **Private and local.** Songs, lyrics and pictures stay on the user's computer, with no accounts. The only outside connections are features the user opts into (see Technical constraints).
5. **Simple first, power when reached for.** The four tabs follow the order of the work (Lyrics, Timing, Look, Finish). Advanced tools such as the timeline, lyrics area and duets stay out of the way until needed.

## Accessibility & Inclusion

- Meet WCAG 2.1 AA for the interface: text contrast, visible focus, keyboard access and target sizes, in both light and dark themes.
- Timing works fully from the keyboard, with shortcuts shown on screen. Dragging in the timeline has a keyboard or button alternative.
- Respect reduced-motion settings; the only motion is the karaoke wipe and playback.
- Plain-language copy for people unfamiliar with CD+G and old technology.
- Karaoke output stays readable for singers: large text, outlines, and sung and unsung colors that stay distinguishable on black-and-white screens and for people with color-vision differences.
