"""Make test songs with known word timing: espeak-ng speaks each word, words are laid out with
gaps (and some held words), a simple backing track is mixed under it. Writes <name>.wav and
<name>.json with the sung words and their true start times.

Needs espeak-ng and numpy. Usage: python3 synth.py OUTDIR SEED
"""
import json, os, random, subprocess, sys, wave, tempfile
import numpy as np

SR = 16000
SONGS = {
 "grace": """Amazing grace how sweet the sound
That saved a wretch like me
I once was lost but now am found
Was blind but now I see
Twas grace that taught my heart to fear
And grace my fears relieved
How precious did that grace appear
The hour I first believed
Through many dangers toils and snares
I have already come
Tis grace has brought me safe thus far
And grace will lead me home""",
 "susanna": """I come from Alabama with my banjo on my knee
I am going to Louisiana my true love for to see
It rained all night the day I left the weather it was dry
The sun so hot I froze to death Susanna don't you cry
Oh Susanna oh don't you cry for me
For I come from Alabama with my banjo on my knee
I had a dream the other night when everything was still
I thought I saw Susanna dear a coming down the hill""",
 "clementine": """In a cavern in a canyon excavating for a mine
Dwelt a miner forty niner and his daughter Clementine
Oh my darling oh my darling oh my darling Clementine
You are lost and gone forever dreadful sorry Clementine
Light she was and like a fairy and her shoes were number nine
Herring boxes without topses sandals were for Clementine
Drove she ducklings to the water every morning just at nine
Hit her foot against a splinter fell into the foaming brine""",
 "home": """Oh give me a home where the buffalo roam
Where the deer and the antelope play
Where seldom is heard a discouraging word
And the skies are not cloudy all day
Home home on the range
Where the deer and the antelope play
Where seldom is heard a discouraging word
And the skies are not cloudy all day
How often at night when the heavens are bright
With the light from the glittering stars
Have I stood there amazed and asked as I gazed
If their glory exceeds that of ours""",
}


def say(word, speed, pitch, voice):
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        subprocess.run(["espeak-ng", "-v", voice, "-s", str(speed), "-p", str(pitch), "-w", f.name, word], check=True)
        with wave.open(f.name) as w:
            sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    if sr != SR:
        x = np.interp(np.arange(0, len(x), sr / SR), np.arange(len(x)), x)
    # Trim silence so the start time is the sound's start.
    nz = np.where(np.abs(x) > 0.02)[0]
    return x[nz[0]:nz[-1] + 1] if len(nz) else x


def hold(x, k):
    """Stretch a word k times by repeating its middle (a crude sung hold)."""
    n = len(x); a, b = int(n * .35), int(n * .65); mid = x[a:b]
    reps = max(1, int((n * (k - 1)) / max(1, len(mid))))
    return np.concatenate([x[:a]] + [mid] * (reps + 1) + [x[b:]])


def backing(n, rng, bpm):
    t = np.arange(n) / SR; out = np.zeros(n, np.float32)
    beat = 60 / bpm; chords = [[220, 277, 330], [196, 247, 294], [175, 220, 262], [196, 247, 294]]
    for i in range(int(n / SR / beat / 4) + 1):
        c = chords[i % 4]; a = int(i * 4 * beat * SR); b = min(n, int((i + 1) * 4 * beat * SR))
        if a >= n: break
        for f in c:
            out[a:b] += 0.05 * np.sin(2 * np.pi * f * t[a:b]) + 0.02 * np.sin(4 * np.pi * f * t[a:b])
    for k in range(int(n / SR / beat)):  # kick + hat
        a = int(k * beat * SR); L = min(int(.12 * SR), n - a)
        if L <= 0: break
        e = np.exp(-np.arange(L) / (.03 * SR)); out[a:a + L] += .25 * np.sin(2 * np.pi * 55 * np.arange(L) / SR) * e
        h = int((k + .5) * beat * SR); L2 = min(int(.04 * SR), n - h)
        if L2 > 0: out[h:h + L2] += .04 * rng.standard_normal(L2) * np.exp(-np.arange(L2) / (.01 * SR))
    return out


def build(name, text, seed, outdir):
    rng = np.random.default_rng(seed); r = random.Random(seed)
    voice = r.choice(["en-us", "en", "en-us+m3", "en+f3"])
    speed = r.choice([130, 150, 170]); base = r.choice([35, 50, 65])
    lines = [l.split() for l in text.strip().splitlines()]
    parts, words = [], []
    t = 1.5 + r.random() * 2
    for li, line in enumerate(lines):
        for wi, w in enumerate(line):
            x = say(w, speed + r.randint(-15, 15), base + r.randint(-15, 15), voice)
            if r.random() < .08 or (wi == len(line) - 1 and r.random() < .5):
                x = hold(x, r.choice([2, 3, 4]))
            words.append({"line": li, "word": w, "t": round(t, 3), "d": round(len(x) / SR, 3)})
            parts.append((t, x)); t += len(x) / SR + r.uniform(.02, .2)
        t += r.uniform(.5, 1.6)
        if r.random() < .15: t += r.uniform(3, 6)  # instrumental break
    n = int((t + 2) * SR); voc = np.zeros(n, np.float32)
    for s, x in parts:
        a = int(s * SR); voc[a:a + len(x)] += x[:n - a]
    voc /= max(1e-6, np.abs(voc).max())
    mix = .7 * voc + backing(n, rng, r.choice([80, 96, 110]))
    mix = mix / np.abs(mix).max() * .9
    path = os.path.join(outdir, f"{name}-{seed}")
    with wave.open(path + ".wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    json.dump({"lines": [" ".join(l) for l in lines], "words": words}, open(path + ".json", "w"), indent=0)
    return path


if __name__ == "__main__":
    out, seed = sys.argv[1], int(sys.argv[2])
    os.makedirs(out, exist_ok=True)
    for i, (k, v) in enumerate(SONGS.items()):
        print(build(k, v, seed * 10 + i, out))
