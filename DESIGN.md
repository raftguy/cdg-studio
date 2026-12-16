---
name: CD+G Studio
description: A friendly, private workbench for making karaoke CD+G discs.
colors:
  spotlight-pink: "#d4004f"
  spotlight-pink-dark: "#ff4d8a"
  pink-press: "#b80044"
  button-pink-dark: "#ff8fb4"
  button-pink-press-dark: "#ffa3c2"
  plum-ink-dark: "#2a0612"
  ink: "#17171f"
  ink-dark: "#ececf1"
  paper: "#ffffff"
  paper-dark: "#121216"
  bench-gray: "#f2f2f0"
  bench-gray-dark: "#1c1c22"
  rule-line: "#dcdcd8"
  rule-line-dark: "#2e2e37"
  field-border: "#85858f"
  field-border-dark: "#6c6c78"
  quiet-text: "#62626e"
  quiet-text-dark: "#a0a0ad"
  tapped-yellow: "#ffe27a"
  tapped-yellow-dark: "#5c4800"
  shine-yellow: "#ffd23f"
  live-pulse: "#ffc2d8"
  live-pulse-dark: "#5a1f38"
  tv-bezel: "#1b1b22"
  singer-two-blue: "#0a6e99"
  singer-two-blue-dark: "#4fc0ee"
  all-good-green: "#22773a"
  all-good-green-dark: "#5cc977"
  over-limit-red: "#c92a2a"
  heads-up-amber: "#b45309"
  heads-up-amber-dark: "#f5a524"
  tv-switch-off: "#74747f"
typography:
  headline:
    fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
    fontSize: "22px"
    fontWeight: 700
    lineHeight: 1.05
  title:
    fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
    fontSize: "18px"
    fontWeight: 700
    lineHeight: 1.3
  body:
    fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.5
  control:
    fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
    fontSize: "16px"
    fontWeight: 500
    lineHeight: 1.5
  help:
    fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.5
  label-small:
    fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: 1.35
rounded:
  dot: "2px"
  tick: "4px"
  key: "6px"
  control: "10px"
  card: "12px"
  bench: "16px"
  tv: "22px"
  pill: "99px"
spacing:
  hair: "4px"
  tight: "8px"
  snug: "10px"
  base: "12px"
  roomy: "16px"
  section: "24px"
components:
  button:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.control}"
    rounded: "{rounded.control}"
    padding: "0 16px"
    height: "44px"
  button-primary:
    backgroundColor: "{colors.spotlight-pink}"
    textColor: "{colors.paper}"
    typography: "{typography.control}"
    rounded: "{rounded.control}"
    padding: "0 16px"
    height: "44px"
  button-primary-dark:
    backgroundColor: "{colors.button-pink-dark}"
    textColor: "{colors.plum-ink-dark}"
    typography: "{typography.control}"
    rounded: "{rounded.control}"
    padding: "0 16px"
    height: "44px"
  button-primary-hover:
    backgroundColor: "{colors.pink-press}"
  button-small:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.help}"
    rounded: "{rounded.control}"
    padding: "0 9px"
    height: "30px"
  tab:
    textColor: "{colors.quiet-text}"
    typography: "{typography.control}"
    padding: "0 14px"
    height: "44px"
  tab-selected:
    textColor: "{colors.ink}"
  segmented-selected:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.control}"
  singer-chip:
    backgroundColor: "{colors.bench-gray}"
    textColor: "{colors.quiet-text}"
    typography: "{typography.label-small}"
    rounded: "{rounded.pill}"
    height: "28px"
  input:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.control}"
    padding: "0 10px"
    height: "44px"
  switch-off:
    backgroundColor: "{colors.field-border}"
    rounded: "{rounded.pill}"
    width: "42px"
    height: "26px"
  switch-on:
    backgroundColor: "{colors.spotlight-pink}"
    rounded: "{rounded.pill}"
    width: "42px"
    height: "26px"
  card:
    backgroundColor: "{colors.paper}"
    rounded: "{rounded.card}"
    padding: "10px 12px"
  bench-panel:
    backgroundColor: "{colors.bench-gray}"
    rounded: "{rounded.bench}"
    padding: "6px 16px 18px"
  tv-preview:
    backgroundColor: "{colors.tv-bezel}"
    rounded: "{rounded.tv}"
  tapped-word:
    backgroundColor: "{colors.tapped-yellow}"
    textColor: "{colors.ink}"
    rounded: "{rounded.tick}"
---

# Design System: CD+G Studio

## Overview

**Creative North Star: "The Song Workbench"**

CD+G Studio is a clean, well-organized bench for making a karaoke disc. Every tool sits where you'd expect it, in the order the work happens: Lyrics, Timing, Look, Finish. The bench itself is quiet: white paper, a soft gray work surface, thin rule lines and the system's own font. The only thing on it that glows is the karaoke TV, because that's the real product and the place people should look.

The mood is transparent, fun and clean. The fun is a seasoning, not a theme: it shows up when something good just happened (a tap landed, a step is done, a disc is ready) and is otherwise quiet. Transparent: the preview shows exactly what the disc will show, and the color budget, drawing times and checks are on the bench, not hidden in a manual. Fun: the karaoke itself brings the play (the wipe across tapped words, the TV with its chunky bezel, Spotlight Pink marking what's live), not decoration around it. Clean: flat surfaces, one primary action per area, and explanations short enough that they don't crowd the tools.

The bench rejects the look of pro lyric editors (typed timestamps, menus of hard-to-find font and color settings) and anything that would hide a CD+G limitation until after a disc is burned.

**Key Characteristics:**
- A pixel-drawn pink disc and a pink "+" in the name, as if made of CD+G tiles.
- A dark, lifted TV preview on an otherwise flat, light bench.
- Small joys at the right moments: a word pops when you tap it, the live line pulses as it starts, each finished step gets a pink tick, and a finished download or burn says "Ready to sing!" on the TV.
- Spotlight Pink marks what is selected, live or in progress.
- Tapped-word yellow means "this is timed".
- Big, friendly 44px controls with gently rounded corners.
- System font throughout; no web fonts and no outside connections.
- Light and dark themes that follow the computer's setting.

## Colors

A neutral bench with one confident pink, a warm timing yellow and a dark TV. Every color has a light and a dark value; the app switches with the computer's theme.

### Primary
- **Spotlight Pink** (#d4004f light, #ff4d8a dark): primary buttons, the selected tab's underline, the playhead, the live lyric line, focus rings, sliders, checkboxes and progress bars. It points at what is happening now and what to press next.
- **Button Pink, dark theme** (#ff8fb4 with Plum Ink #2a0612 text): primary buttons in dark mode only. It's lighter than the dark-theme Spotlight Pink so the button reads softly with dark text (8.7:1); thin pink marks such as underlines and focus rings keep #ff4d8a.

### Secondary
- **Tapped-Word Yellow** (#ffe27a light, #5c4800 dark, with #17171f / #fff3c4 text): the background of every tapped word and the "Next tap" label. Yellow means timed. It's also the lettering of the TV's empty-state hint and of "Ready to sing!", and half of the celebration sparkles.
- **Shine Yellow** (#ffd23f): the highlight pixels on the logo disc.
- **Live Pulse** (#ffc2d8 light, #5a1f38 dark): the brief, stronger wash a lyric line flashes as it becomes live, fading to its normal live tint.

### Tertiary
- **Singer Two Blue** (#0a6e99 light, #4fc0ee dark): the second singer's chip.
- **All-Good Green** (#22773a light, #5cc977 dark): "both singers" chips and passed checks.
- **Over-Limit Red** (#c92a2a): a disc-length bar that runs past what fits on a CD.
- **Heads-Up Amber** (#b45309 light, #f5a524 dark): warnings that need a fix before burning, such as a failed check, a screen timed out of order, or a song missing its MP3. Always paired with a "!" badge, never pink.

### Neutral
- **Ink** (#17171f light, #ececf1 dark): text, and the fill of selected segmented-control choices.
- **Paper** (#ffffff light, #121216 dark): the page, inputs, cards and buttons.
- **Bench Gray** (#f2f2f0 light, #1c1c22 dark): the work panel behind the tabs, the timeline drawer and code blocks.
- **Rule Line** (#dcdcd8 light, #2e2e37 dark): borders, dividers and unselected button outlines.
- **Field Border** (#85858f light, #6c6c78 dark): the outline of text fields, dropdowns and the lyrics box, at least 3:1 against both the field and the bench so fields are easy to find.
- **Quiet Text** (#62626e light, #a0a0ad dark): help text, labels, timestamps and unselected tabs.
- **TV Bezel** (#1b1b22): the frame around the karaoke preview in both themes. In dark mode it gets a faint 1px light ring (#ffffff1f) so it still lifts off the page.

### Supporting tints
Pale washes that only ever sit behind Ink text:
- **Live wash** (#fff4f8 light, #2a1720 dark): the live lyric line, and (#fff1f6) the current song in the song menu.
- **Timeline lanes:** screens #e2e2ea / #2c2c36, title and end screens #efe5cf / #3b3220, singer 2 #bfe9ff / #0d4a66 with #063a52 / #d9f3ff text, both singers #c9f2d0 / #14512a with #0f3d1b / #dcf8e2 text.
- **Duet defaults** (#33ccff singer 2, #66ff66 both): karaoke screen colors, not interface colors.

### Named Rules
**The One Spotlight Rule.** Spotlight Pink marks the one thing that is selected, live or moving, and the one button to press next. It is never a background fill for large areas, and never a warning: warnings are Heads-Up Amber, and plain status text is Ink with a small pink dot.

**The Milestone Rule.** Celebrate milestones only: a successful download or burn plays "Ready to sing!" once on the TV, for under 3 seconds, as an overlay that is clearly not part of the disc. Nothing celebrates while the preview is being used to judge the karaoke screen.

**The Yellow Means Timed Rule.** Tapped-Word Yellow appears only on words and lines that have a timing, so a glance shows what's left to tap.

The karaoke screen's own colors (the user's palette) live inside the TV and never style the bench.

## Motion

Motion is reserved for two things: feedback on tapping, and milestones. Everything is short, eases out, and is switched off entirely when the computer asks for reduced motion.

- **Tap pop:** a tapped word (or line) scales to 1.2 and back over 0.24 s with a slight overshoot (cubic-bezier(.2,.8,.3,1.5)). The bounce is deliberate: it's the app's one playful gesture.
- **Live pulse:** a line that becomes live flashes Live Pulse and fades to its live tint over 0.6 s.
- **Step tick:** a tab's pink tick scales in over 0.3 s with the same overshoot.
- **Ready to sing!:** the badge scales in over 0.45 s; 18 pink and yellow square sparkles burst outward over 1.2 s; the whole overlay fades by 2.8 s.
- **Controls:** switches and chevrons move over 0.15 s ease-out. Nothing else animates.

## Typography

**Body, Display and Label Font:** the operating system's own interface font (system-ui, then -apple-system, Segoe UI, Roboto, Helvetica Neue, Arial). It's familiar, fast and private, since nothing is fetched.

### Hierarchy
- **Headline** (700, 22px, line-height 1.05): the app name in the header.
- **Title** (700, 18px): section headings inside a tab, such as "Title screen" and "Colors".
- **Body** (400, 16px, line-height 1.5): lyrics, inputs and the main text.
- **Control** (500, 16px): button, tab and select labels.
- **Help** (400, 14px, Quiet Text): field labels, help lines and status text, up to about 70 characters per line.
- **Label Small** (400, 12–13px): timeline labels, screen headers, chip text and timestamps, which use tabular numbers. 12px is the floor: nothing in the interface is smaller.
- **Check text** (400, 15px): the Finish checks and small section headings inside a group.
- **Dialog title** (700, 20px): the heading of a popup.
- **Page title** (700, 26px): the Songs page heading.

Karaoke lyrics inside the preview use their own fonts (chosen in Look), drawn as CD+G pixels. They are content, not interface type.

## Layout

Two columns on screens wider than 900px: the TV preview and playback controls on the left (about 53%), and the tabbed bench on the right. The left column stays put while the right one scrolls. The page is capped at 1400px wide, with outer padding of max(16px, 3vw) and a 24px gap between columns. Below 900px, the columns stack with the preview first. Below 600px (phones) the header becomes two rows (logo and name, then Songs, Save and Open), the tabs drop their "1 ·" numbers so all four fit, and the outer padding tightens to 12px. The tab bar sticks to the top of the window while the bench scrolls, at every size.

Inside the bench, the four numbered tabs follow the order of the work. Sections inside a tab use a Title heading, then a grid of fields (two or three across at 170px minimum, or 120px for color swatches), then short help text. Spacing builds from 4px: 8–10px inside rows of controls, 12px between fields, 14–16px between sections. Section headings get about 28px above and 8px below, so they belong to what follows, not to the block above. The timeline editor opens as a drawer fixed to the bottom of the window.

## Elevation & Depth

Flat and tonal. The bench is built from tone (Paper on Bench Gray) and 1px Rule Lines, not shadows. Only two things lift off the bench: the TV preview, and the timeline drawer, which slides over the page.

**Shadow Vocabulary:**
- `0 2px 0 #000 inset, 0 14px 30px -18px #000`: the TV bezel. An inset lip plus a soft drop below.
- `0 -10px 28px -14px #0007`: the timeline drawer, casting upward onto the page.

**The Only the Stage Lifts Rule.** Cards, buttons and panels stay flat. A shadow means "this is the TV" or "this sits on top of the page".

## Shapes

Gently rounded everywhere, getting rounder as things get bigger: 2px for the tiny color dots in the TV bar and budget key, 4px for tapped-word highlights, swatches and screen thumbnails, 6px for keycaps, 10px for buttons, inputs and selects, 12px for cards, 16px for menus, popovers, the Songs page cards and the bench panel, and 22px for the TV bezel. Chips are full pills. Borders are 1px Rule Line. Dashed outlines mean "empty" or "not yet": an empty picture slot, a free color in the budget, an untapped word in the timeline, the current line being tapped and the lyrics area box.

## Components

### Buttons
Friendly and roomy: 44px tall, 16px side padding, 10px corners and weight 500.
- **Default:** Paper fill, Rule Line border, Ink text. On hover, the border darkens to Ink. Focus shows a 3px Spotlight Pink ring, offset 2px.
- **Primary:** Spotlight Pink fill (#d4004f) with white text in light mode; Button Pink (#ff8fb4) with Plum Ink text (#2a0612) in dark mode. One per area, for the main action: Add songs, Play, Download MP3+G. (Decided December 2026; the editor switches from Ink-filled primaries as part of the button hierarchy fixes.)
- **Primary hover:** a deeper pink (#b80044) in light mode, a lighter pink (#ffa3c2) in dark mode.
- **Disabled:** 45% opacity with a not-allowed cursor; no hover change.
- **Small:** 30–32px tall and 13–14px text, used inside screen headers, screen menus and lists (More, Clear timing, Colors, Add image, Remove).
- **More menus:** a small "More" button with a chevron that flips when open. It reveals that screen's actions in a row beneath it rather than a floating menu, so nothing gets clipped inside the scrolling list.
- File pickers are labels styled as buttons, so they behave the same way.

### Brand mark
A 12 × 12 pixel disc drawn in square "tiles": Spotlight Pink body, four Shine Yellow highlight pixels at the upper left, and a Paper hole in the middle. It sits 28px (24px on phones) to the left of the name, and the "+" in "CD+G" is Spotlight Pink. The same disc, in fixed colors, is the browser tab icon.

### Icons
One family: 24px grid, 2px round-capped strokes in currentColor, drawn as inline SVG (play and pause are filled shapes). Used for Play/Pause, back and forward 5 s, Undo, the Backspace and arrow keycaps, and moving songs up and down in the burn list. Text glyphs and emoji are not used as icons.

### Tabs
Text-only tabs with a 3px bottom border. A finished step shows a 18px Spotlight Pink circle with a white tick after its label: Lyrics when the lyrics are your own, Timing when every line is timed, Look and Screens once you've opened either, and Finish after a download or burn, cleared again by any later change. Unselected tabs use Quiet Text; the selected one uses Ink with a Spotlight Pink underline. They're numbered "1 · Lyrics" through "5 · Finish" to show the order of the work; when the panel is narrower than 640px the numbers drop so all five fit.

### Numbered steps
When a tab is a sequence, its headings are numbered ("1. Check", "2. Download", "3. Burn to CD"), with one primary button in the whole sequence. Extras that aren't part of the sequence come after it, marked with a small Quiet Text "optional".

### Segmented control
Two buttons joined in one 10px-rounded outline. The chosen one fills with Ink. It's used for Tap lines / Tap words.

### Singer chip
A 28px pill on Bench Gray reading 1, 2 or 1+2. Singer two uses a blue outline and text, and both singers use green.

### Inputs
Text fields and selects are 44px with 10px corners, a Paper fill, a Field Border and 16px text. Labels sit above in 14px Quiet Text. Selects draw their own chevron (12 × 8, 2px rounded stroke in Quiet Text) 14px from the right edge, with 42px of right padding so text never runs under it.

**Switches** are for settings that turn something on or off immediately (Show a title screen, Bold, Black & white): a 42 × 26 pill, Field Border when off and Spotlight Pink when on, with a white 20px knob that slides 16px. They carry role="switch". On the TV bar they shrink to 34 × 20 and use TV Switch Off gray (#74747f). Checkboxes stay for options attached to one action, such as Raw mode when burning.

Space and Enter work normally on a control reached with the keyboard; after a mouse click, Space goes back to tapping timing. Color swatches are small bordered tiles with the color well and its name. Checkboxes and sliders use Spotlight Pink.

### Cards and lists
Flat Paper cards with a 1px Rule Line and 12px corners: the burn steps, the color budget and the checks. Each check has a round 20px badge: a green "✓" when it passes, and a Heads-Up Amber "!" with an amber border when it needs attention. The timing list is one bordered Paper list split by screen, each with a small header row.

### Setting groups
Long tabs are split into folding groups. In Look, each group's summary row is a flat Paper row with a 1px Rule Line border and 12px corners, at least 56px tall: a 32px Bench Gray tile with the group's icon in Quiet Text (never pink), the group title as an 18px bold heading, a 14px Quiet Text status on the right that sums up the current settings (such as "Countdown dots" or "Not used"), and a small chevron drawn with two borders that points down when closed and up when open. Only the settings most people need start open. Settings that depend on a switch stay hidden until the switch is on.

### Help text and "More about" disclosures
Help is one line of 14px Quiet Text under the setting it explains. Anything longer goes in a disclosure, closed by default: a "More about [topic]" summary (44px tall, Ink, weight 500, with a Spotlight Pink triangle marker) that opens to short 14px Quiet Text paragraphs up to 68 characters wide.

### Empty states
Each empty place says what to do next in a friendly line. Before an MP3 is loaded, the TV shows "Load an MP3 to start" in Tapped-Word Yellow with a black outline (like karaoke lettering) and a small white line beneath, over the real preview. The lyrics box has a placeholder explaining lines and screens, and Timing without lyrics points back to the Lyrics tab.

### Screen by screen
A Look group with a Screen dropdown (number, first line, and "(custom)" when it has its own look), that screen's four colors, its image (thumbnail with Change and Remove, or Add image), and Use song colors. It edits exactly what each screen's More row in Timing edits.

### Signature: the karaoke TV
The real CD+G screen drawn pixel-for-pixel at 300 × 216 inside a 22px-rounded TV Bezel. A thin status bar below the screen shows the current screen, a 16-square color strip and the Black & white and Exact CD+G output toggles. The lyrics area box is a dashed Spotlight Pink overlay with round corner handles.

### Signature: tapped words
Each tapped word is a Tapped-Word Yellow tile with 4px corners. Syllables split with "/" are joined by a dotted divider. The word being tapped gets a Spotlight Pink outline, and the live line gets a Spotlight Pink bar and a pale pink wash.

### Signature: the timeline
A drawer of lanes (Screens, Lines, Words) under a waveform. Boxes use the same yellow, singer colors and dashed "not yet" outline as the timing list. Edge handles are 12px wide and show a two-line grip on hover and on the selected box. The box being dragged gets a 2px Spotlight Pink outline, a soft lift and a small Ink label with its name and time; when a line is dragged, its words get a dashed pink outline. Stretching a line from either edge scales all its words evenly. There's 20px of room under the last lane so it's easy to grab at the bottom of the screen.

### Signature: keycaps
Shortcuts are shown as small keycaps: Bench Gray, 6px corners and a 2px bottom border so they read as physical keys.

## Do's and Don'ts

### Do:
- **Do** keep Spotlight Pink (#d4004f, #ff4d8a dark) as the single accent, for selection, focus, live state and progress.
- **Do** give each area one primary button (pink fill), make the rest outlined defaults, and move rarely used actions into a smaller control or menu.
- **Do** use a switch for settings that turn something on or off, and a dropdown when choosing one of several presets.
- **Do** keep controls 44px tall with 10px corners, and small in-list buttons at 30px.
- **Do** show CD+G limits on the bench, where they matter, with a short plain-language line and a fix.
- **Do** fold long tabs into groups with a status line, leaving only the essentials open.
- **Do** keep help text to one short line in 14px Quiet Text. Put longer explanations in a closed "More about [topic]" disclosure.
- **Do** keep the bench flat: tone and 1px Rule Lines, with shadows only on the TV and drawers.
- **Do** use the system font, and nothing loaded from the internet.
- **Do** keep the fun to tapping feedback, step ticks and milestone moments, and turn all of it off for reduced motion.
- **Do** draw icons as inline SVG in one family (24px grid, 2px round strokes).

### Don't:
- **Don't** fill large areas with Spotlight Pink or use it as decoration.
- **Don't** use pink for warnings or for plain status text; warnings are Heads-Up Amber with a "!" badge.
- **Don't** use colored text below 4.5:1 or field outlines below 3:1 in either theme.
- **Don't** put black text on the #ff4d8a pink; dark-mode buttons use #ff8fb4 with #2a0612 text.
- **Don't** put more than one primary button in the same area, or line up many equal buttons in one row.
- **Don't** add shadows to cards, buttons or panels.
- **Don't** celebrate anything but a finished download or burn, or let a celebration look like part of the disc.
- **Don't** use emoji or text glyphs (▶, ⌫, arrows) as icons.
- **Don't** style the bench with the karaoke palette; the user's colors stay inside the TV.
- **Don't** use typed timestamps or timing syntax where tapping or dragging works.
- **Don't** let a disc that will look wrong be exported or burned without a visible check first.
- **Don't** use heavy display fonts like Impact for karaoke text; they blur at CD+G resolution.
