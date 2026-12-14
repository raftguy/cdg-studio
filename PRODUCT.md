# PRODUCT.md

## Register

product

CD+G Studio is a working tool, not a marketing site. The interface exists to make one thing (a karaoke disc) and should get out of the way of the karaoke preview.

## Users

- **Owners of old CD+G karaoke machines**: thrift-store and hand-me-down units, often with a small black-and-white or low-resolution monitor, who want new songs on discs those machines can play.
- **Home party hosts and families**: making a handful of songs for a birthday, holiday or a kid's favorite tracks. They are comfortable with a browser but not with Terminal, device names or audio jargon.
- **Hobbyists and tinkerers**: people who enjoy getting old hardware working, and who will read the README and use the command-line tools.

They arrive with an MP3 and the words to a song, and leave with a disc that shows the lyrics, in time, on their machine. Most use a Mac. Sessions are short and occasional: someone may make three songs this month and none for half a year, so nothing can depend on remembering how it worked last time.

## Product Purpose

Make CD+G karaoke tracks from an MP3 and its lyrics, and burn them to a CD-R, without paid Windows-only software and without typing timestamps or terminal commands.

Success means:
- A first-time user times a song by tapping along, in roughly the length of the song plus a quick fix-up pass.
- The disc works on the first burn: lyrics show, in time, readable on the machine's own screen.
- What the preview shows is what the TV shows, so there are no surprises after burning.

## Platform

- A single self-contained HTML page that runs in a desktop browser (Chrome, Safari, Firefox, Edge), online or opened as a local file. No install, no account, no server.
- Desktop-first: timing uses the keyboard (Space to tap) and a pointer (dragging in the timeline). Layout must still hold at about 700 px wide, beside another window.
- Burning happens outside the page: a double-click Mac helper script, or the installed desktop app version. Windows users burn with third-party CD+G software.
- The output target is CD+G: a 300 × 216 screen with a 288 × 192 picture area, 16 colors, and slow drawing. Every visual feature is designed around those limits.

## Brand Personality

Warm, practical and a little playful, like a well-loved karaoke machine. Plain-spoken: it says what will happen in everyday words ("the screen takes about 2 seconds to draw") rather than format jargon ("R-W subcode packets"). Confident about defaults and honest about limits. The nostalgia lives in the karaoke preview, not in the chrome around it.

## Anti-references

- **Pro lyric editors like karlyriceditor**: typed timestamps, timing markup syntax, settings for fonts and colors that are hard to find or understand, many menus.
- **DAW and video-editor density**: walls of tiny controls, panels within panels, jargon labels.
- **Faux-retro kitsch**: CRT scanline filters over the whole app, pixel fonts for body text, neon and chrome. Retro belongs only inside the preview, where it is real.
- **Generic AI and SaaS styling**: purple gradients, glassmorphism, glowing accents, hero banners, feature-card grids.
- **Hidden failure**: anything that lets someone burn a disc that will look wrong, without warning them first.

## Design Principles

1. **The preview is the truth.** It shows exactly what the karaoke screen will show, including the border, the 16-color limit, black-and-white monitors and drawing delays. If the output can't do something, the preview doesn't pretend it can.
2. **Tap, don't type.** Timing comes from listening and pressing a key, and fixing comes from dragging. People never type a timestamp.
3. **Explain limits where they bite.** CD+G constraints (colors, drawing speed, picture area) are shown at the moment they matter, in plain words with a fix, such as the color budget, drawing-time estimates and pre-export checks.
4. **Private and local by default.** Songs, lyrics and pictures never leave the computer. No accounts, tracking or outside connections. Saving is explicit and understandable.
5. **One screen, one job at a time.** The four tabs follow the real order of the work (Lyrics, Timing, Look, Export), and advanced tools (the timeline, the lyrics area, duets) stay out of the way until someone reaches for them.

## Accessibility & Inclusion

- Meet WCAG 2.1 AA for the interface in both light and dark themes: text contrast, visible focus, and 44 px targets for buttons and controls.
- Everything in timing works from the keyboard, with shortcuts shown on screen. Dragging in the timeline always has a keyboard or button alternative (select a word, then nudge it with the arrow keys, undo).
- Respect reduced-motion settings. The only motion is the karaoke wipe and playback.
- Plain-language copy throughout: say what will happen and what to do next, with no format jargon, and the same word for the same thing everywhere.
- Karaoke output must be readable for singers: large text, outlines by default, and checks that sung and unsung colors stay distinguishable on black-and-white screens and for people with color-vision differences.
