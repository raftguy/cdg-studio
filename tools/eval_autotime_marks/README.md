# Checking the red marks on auto-timed words

Auto-timing marks a word in red when it looks off (`AT.doubt` in `index.html`). These scripts
measure how often a mark lands on a word that really is off, and how many off words get one,
using the real editor and the real speech model in a headless browser.

1. **Songs with known timing.** Either make test songs (espeak-ng speaks each word over a
   simple backing track, so every start time is known):

       python3 synth.py SONGS_DIR 1

   or put real songs in `SONGS_DIR`: `NAME.mp3` with `NAME.json`, a CD+G Studio project whose
   word timing you have checked by hand. Real sung songs are the better test.

2. **Model files**, not downloaded by the scripts: `conformer-ctc-small.int8.onnx` and
   `conformer-ctc-small.tokens.txt` (the `model.int8.onnx` and `tokens.txt` of
   sherpa-onnx-nemo-ctc-en-conformer-small) in `MODELS_DIR`, and onnxruntime-web 1.31.1's
   `dist` folder as `ORT_DIR` (`npm pack onnxruntime-web@1.31.1`).

3. **Run and score** (Node with Playwright):

       node run.js SONGS_DIR MODELS_DIR ORT_DIR results.json
       python3 score.py results.json --list

Each song runs four times: with its lyrics as sung (`clean`), with three words added that
aren't sung (`extra`), three sung words left out (`missing`), and three words changed
(`subst`). A good result marks almost nothing on `clean` and most of the bad words on the rest.
