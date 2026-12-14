# Where lyrics can come from

CD+G Studio's **Find lyrics online** is the fallback for when a song's source (for example Bandcamp) has no lyrics. This note records which lyric sources exist, which ones a browser-only app can legally and technically use, and why the app uses LRCLIB.

## Where a DistroKid release's lyrics actually live

DistroKid sends lyrics to **Musixmatch** (DistroKid and Musixmatch are partners). Musixmatch is the lyrics provider behind the lyrics shown in Spotify, Instagram, Apple Music, Amazon Music and Google. Synced (line-timed) lyrics are added through DistroKid's Lyric Blaster or the Musixmatch app. DistroKid also delivers synced lyrics to Apple Music directly.

So the line timing an artist sees in Spotify is stored at Musixmatch, not at Spotify or DistroKid.

## Sources, and whether this app can use them

| Source | Timing | Key or account | Usable from this app? |
| --- | --- | --- | --- |
| **LRCLIB** (lrclib.net) | Word (some songs), line, plain | None | **Yes.** Free, open, allows requests from web pages (CORS). Used by Find lyrics online. |
| Musixmatch API | Line ("subtitles") and word ("richsync") only on paid commercial plans; the free plan returns a partial (about 30%) plain-text excerpt for non-commercial use | API key | Not now. A key would be visible to anyone in a browser-only app, and the free plan can't return usable lyrics. Would need a paid plan and a small server. |
| Spotify | Line (from Musixmatch) | Spotify account | **No.** No public lyrics API. The unofficial endpoint needs a user's login cookie and breaks Spotify's terms. |
| Apple Music | Word/syllable (TTML) | Developer account plus a subscriber's token | **No.** Lyrics aren't part of the public MusicKit API. |
| DistroKid | n/a | Artist's login | **No.** DistroKid has no public API; it only forwards lyrics to stores. |
| Genius | Plain only | API key | **No.** The API doesn't return lyrics; getting them means scraping, which its terms forbid. |
| NetEase, QQ Music, Kugou | Line or word | None (unofficial) | **No.** Unofficial, undocumented endpoints. |

## How the lookup works

`LYR.find({artist, title, album, duration})` in `index.html`:

1. Asks LRCLIB's `/api/get` for an exact match (artist, title, album, and length to within 2 seconds), then again without the album.
2. Searches `/api/search` by title and artist, then by free text, to collect alternatives.
3. Scores each result on title, artist, album and length match, preferring **word timing** (from LRCLIB's Lyricsfile field), then **line timing**, then plain text. Instrumental records are left out.

Each result has `kind` (`word`, `line`, `text`), `lrc` (enhanced LRC when timed), `plain`, and `lengthDiff` (seconds versus the loaded MP3). `LYR.use(result)` loads it through the same path as **Import .lrc**, so **Undo import** works.

For batch imports (an album), call `LYR.find(q, {alternatives: false})`: it stops after the exact match when that is good, which keeps to LRCLIB's rate limits (about 45 requests a minute per IP). Requests go one at a time, at least 300 ms apart, and wait when LRCLIB answers 429.

The timed lines are also the anchors an auto-timing pass can start from: line starts from LRC, and word starts where LRCLIB has word timing.

## Getting a friend's lyrics into LRCLIB

If a song isn't on LRCLIB, time it once in CD+G Studio, export the LRC (Export tab, **Lyrics file**), and publish it to LRCLIB with a tool such as [LRCGET](https://github.com/tranxuanthang/lrcget). After that, Find lyrics online finds it for everyone.

## Sources

- [LRCLIB API documentation](https://lrclib.net/docs)
- [Lyricsfile format](https://github.com/tranxuanthang/lyricsfile)
- [Musixmatch + DistroKid](https://medium.com/musixmatch-blog/musixmatch-distrokid-empowering-independent-artists-2f155a1c6e24)
- [DistroKid: Adding lyrics to your music](https://support.distrokid.com/hc/en-us/articles/360013534574-Adding-Lyrics-to-Your-Music)
- [DistroKid: synced lyrics](https://distrokid.com/resources/blog/you-can-now-upload-synced-lyrics-with-distrokid)
