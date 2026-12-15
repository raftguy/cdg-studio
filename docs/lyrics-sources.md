# Where lyrics can come from

CD+G Studio's **Find lyrics online** is the fallback for when a song's source (for example Bandcamp) has no lyrics. This note records which lyric sources exist, which ones a browser-only app can legally and technically use, and why the app uses LRCLIB.

## Where a DistroKid release's lyrics actually live

DistroKid sends lyrics to **Musixmatch** (DistroKid and Musixmatch are partners). Musixmatch is the lyrics provider behind the lyrics shown in Spotify, Instagram, Apple Music, Amazon Music and Google. Synced (line-timed) lyrics are added through DistroKid's Lyric Blaster or the Musixmatch app. DistroKid also delivers synced lyrics to Apple Music directly.

So the line timing an artist sees in Spotify is stored at Musixmatch, not at Spotify or DistroKid.

## Sources, and whether this app can use them

| Source | Timing | Key or account | Usable from this app? |
| --- | --- | --- | --- |
| **LRCLIB** (lrclib.net) | Word (some songs), line, plain | None | **Yes.** Free, open, allows requests from web pages (CORS). Used by Find lyrics online. |
| **lyrics.ovh** | Plain only | None | **Yes, as a fallback.** Free, allows requests from web pages. It asks LRCLIB first, then copies lyrics from other lyrics sites (NetEase, eLyrics and others), which is a legal gray area. Used only when LRCLIB has nothing; can be slow or down. |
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
3. If LRCLIB has nothing, asks [lyrics.ovh](https://github.com/NTag/lyrics.ovh) for plain text (pass `{fallback:false}` to skip it). If that fails too, the panel offers **Search the web** and **Search Genius** links so the person can copy lyrics from any site.
4. Scores each result on title, artist, album and length match, preferring **word timing** (from LRCLIB's Lyricsfile field), then **line timing**, then plain text. Instrumental records are left out.

Each result has `kind` (`word`, `line`, `text`), `lrc` (enhanced LRC when timed), `plain`, and `lengthDiff` (seconds versus the loaded MP3). `LYR.use(result)` loads it through the same path as **Import .lrc**, so **Undo import** works.

For batch imports (an album), call `LYR.find(q, {alternatives: false})`: it stops after the exact match when that is good, which keeps to LRCLIB's rate limits (about 45 requests a minute per IP). Requests go one at a time, at least 300 ms apart, and wait when LRCLIB answers 429.

The timed lines are also the anchors an auto-timing pass can start from: line starts from LRC, and word starts where LRCLIB has word timing.

## When no source has the lyrics

Two fallbacks work from what the person already has, on their own computer:

- **Guess from the song** transcribes the MP3 with Whisper large-v3 turbo in the browser (Transformers.js, WebGPU when available). Only the sung stretches (from the Quick auto-time's voice level) are sent to the model, one at a time, because Whisper makes words up over long instrumental parts. Word timestamps come from the same pass, so no auto-time run is needed after it. On the main lyrics benchmark (Jam-ALT) the best open models still get about one word in four wrong ([Cífka et al. 2024](https://arxiv.org/abs/2408.06370)), so it's a draft.
  - Considered: [openlrc](https://github.com/zh-plus/openlrc), a Python pipeline (faster-whisper plus a cloud LLM for polishing). It can't run in the page, and without the cloud step it is plain Whisper, which this already is.
  - Worth revisiting: [Qwen3-ASR](https://arxiv.org/abs/2601.21337) (Apache-2.0, 2026) beats Whisper on full songs and has a forced aligner, but had no browser runtime yet.
- **Read a lyric video** reads the text of a lyric video file with Tesseract.js, jumping through it twice a second and reading each screen once it holds still. The video's sound is matched to the MP3 (a sound "onset" curve, compared in 20-second stretches) so line times land in the MP3's time, past intro scenes and inserted scenes. When the video has a subtitle track (SubRip, ASS or WebVTT in MKV; 3GPP timed text in MP4) or a subtitle file is picked with it, that text is used instead of reading the screen; the subtitles' times are still matched to the MP3 the same way. YouTube links aren't supported: a web page can't fetch YouTube videos, and YouTube's terms forbid downloading them without permission.

## Publishing to LRCLIB

LRCLIB is filled by its users; nothing comes in from DistroKid or the stores, so a new independent release is usually missing until someone uploads it. **Publish to LRCLIB** (Finish step) does that from CD+G Studio:

1. Checks the song has an MP3 loaded (for its exact length), a title, artist and album, and every line timed.
2. Looks the song up first. If LRCLIB already has it, it says so and asks again, because publishing adds a newer version over it.
3. Asks LRCLIB for a challenge (`POST /api/request-challenge`) and solves its proof of work: a nonce where SHA-256(prefix + nonce) is at most the target, the same scheme as LRCGET's `challenge_solver.rs`. This runs in Web Workers on every core but one, and usually takes a few seconds.
4. Sends `POST /api/publish` with `X-Publish-Token: prefix:nonce` and the title, artist, album, length, plain lyrics, line-timed LRC, and a Lyricsfile with word timing when the song is word-timed.

Uploads are anonymous and public at once. LRCLIB keeps every earlier version, and has no published delete; entries can only be flagged. Only publish released songs whose artist agreed.

## Sources

- [LRCLIB API documentation](https://lrclib.net/docs)
- [Lyricsfile format](https://github.com/tranxuanthang/lyricsfile)
- [Musixmatch + DistroKid](https://medium.com/musixmatch-blog/musixmatch-distrokid-empowering-independent-artists-2f155a1c6e24)
- [DistroKid: Adding lyrics to your music](https://support.distrokid.com/hc/en-us/articles/360013534574-Adding-Lyrics-to-Your-Music)
- [DistroKid: synced lyrics](https://distrokid.com/resources/blog/you-can-now-upload-synced-lyrics-with-distrokid)
