# Player test disc

`tools/make_test_disc.py` builds a three-track disc that shows what a karaoke player
can do beyond plain CD+G drawing. Burn it once per player you care about.

```
python3 tools/make_test_disc.py test-disc
```

Convert the `.wav` files to `.mp3` (same names), put them with the `.cdg` files in
"Songs to burn", and run **Burn CD+G**. Or pass the `.wav` files to `mp3g2toc.py`.

| Track | What you should see | If you see this instead |
|---|---|---|
| 1 CD+EG check | Purple screen, "CD+EG WORKS", 224 color squares | Blue screen, "CD+G ONLY", 16 color bars: the player is CD+G only (normal) |
| 2 Instant page flips | "PAGE 1" … "PAGE 18", each snapping in whole on the beep | Pages drawing in, or flicker on the beep: the player applies color changes late |
| 3 Smooth scroll | Lines gliding up one pixel at a time | Lines jumping 12 pixels at a time: the player skips fine scrolling |

Track 2 tests the trick an "instant page" mode would rely on: the next page is drawn
into bits of each pixel that the current color table hides, then one color-table change
swaps which page is visible. Track 3 tests what a scrolling-lyrics mode would rely on.

`tools/preview_cdg.py` renders any `.cdg` to PNG frames, as a CD+G or a CD+EG player
would show them, so you can check a file without burning it:

```
python3 tools/preview_cdg.py "test-disc/1 CD+EG check.cdg" out cdeg 6
```

CD+EG details follow IEC 60908 clause 23 as documented by
[Adélaïde Casa](https://adelaide.casa/cdeg/) and Adam Gashlin's
[cdg-decode](https://github.com/hcs64/cdg-decode).
