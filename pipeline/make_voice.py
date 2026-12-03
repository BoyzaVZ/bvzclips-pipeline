"""Narration prep for one episode: single TTS take -> aligned, tightened, sliced beats.

Pipeline: a single voice take (voice/single/take.mp3) -> forced alignment
(pocketsphinx) -> pause tightening driven by the script's own punctuation
(sentence 0.27 s / comma 0.17 s / inner 0.10 s by default, overridable per episode
via "pauses" in script.json) -> per-beat slices + words.json with word timings,
offsets and durations that prep_captions.py and the renderer consume.

Environment:
  ALIGN_PY   path to the forced-alignment script (default: ./tools/align.py)
  VENV_PY    python interpreter for the aligner (default: sys.executable)

  python make_voice.py       # run inside the episode folder
"""
import json
import os
import re
import subprocess
import sys
import wave
import contextlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
VOICE = ROOT / "voice"
SINGLE = VOICE / "single"
VENV_PY = os.environ.get("VENV_PY", sys.executable)
ALIGN = Path(os.environ.get("ALIGN_PY", ROOT / "tools" / "align.py"))

script = json.loads((VOICE / "script.json").read_text())
P = {"sentence": 0.27, "comma": 0.17, "inner": 0.10, **script.get("pauses", {})}

# --- tokens: one entry per spoken word, keeping the script's punctuation and beat id ---
TOK = re.compile(r"[A-Za-z0-9][A-Za-z0-9'’-]*")
tokens = []  # {disp, word (with trailing punct), beat}
for beat in script["beats"]:
    tts = beat["tts"]
    for m in TOK.finditer(tts):
        tail = re.match(r"[.,!?:;…]*", tts[m.end():]).group(0)
        tokens.append({"disp": m.group(0).rstrip(".-"), "word": m.group(0).rstrip(".-") + tail, "beat": beat["id"]})

# --- 1. mp3 -> wav, run the forced aligner ---
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(SINGLE / "take.mp3"),
                "-ar", "44100", "-ac", "1", str(SINGLE / "take.wav")], check=True)
(SINGLE / "script.txt").write_text(" ".join(b["tts"] for b in script["beats"]))
(SINGLE / "spoken.json").write_text(json.dumps({"BTU": "b t u", **script.get("spoken", {})}))
r = subprocess.run([VENV_PY, str(ALIGN), str(SINGLE / "take.wav"),
                    str(SINGLE / "script.txt"), str(SINGLE / "aligned.json")],
                   capture_output=True, text=True)
print(r.stdout.strip())
if r.returncode != 0:
    print(r.stderr[-2000:])
    sys.exit("ALIGN FAILED")
aligned = json.loads((SINGLE / "aligned.json").read_text())
assert len(aligned) == len(tokens), f"aligned {len(aligned)} != tokens {len(tokens)}"
for tok, al in zip(tokens, aligned):
    tok["start"], tok["end"] = al["start"], al["end"]

# --- 2. pause tightening, driven by the script's own punctuation ---
def read_wav(path):
    with contextlib.closing(wave.open(str(path))) as f:
        rate = f.getframerate()
        return np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float64) / 32768, rate


def write_wav(path, x, rate):
    with contextlib.closing(wave.open(str(path), "wb")) as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


x, rate = read_wav(SINGLE / "take.wav")
cuts = []  # (start_s, end_s) removed from the original timeline
for i in range(1, len(tokens)):
    prev, nxt = tokens[i - 1], tokens[i]
    gap = nxt["start"] - prev["end"]
    if re.search(r"[.!?…]$", prev["word"]):
        target = P["sentence"]
    elif re.search(r"[,;:]$", prev["word"]):
        target = P["comma"]
    else:
        target = P["inner"]
    if gap > target + 0.02:
        cuts.append((prev["end"] + target * 0.6, nxt["start"] - target * 0.4))
if tokens[0]["start"] > 0.06:
    cuts.append((0.0, tokens[0]["start"] - 0.05))
tail_at = tokens[-1]["end"] + 0.30
if tail_at < len(x) / rate:
    cuts.append((tail_at, len(x) / rate))
cuts.sort()


def removed_before(t):
    return sum(min(e, t) - s for s, e in cuts if s < t)


pieces, cursor = [], 0
for s, e in cuts:
    a, b = int(s * rate), int(e * rate)
    if a > cursor:
        pieces.append(x[cursor:a])
    cursor = max(cursor, b)
pieces.append(x[cursor:])
edited = np.concatenate(pieces)
fade = int(0.04 * rate)
edited[-fade:] *= np.linspace(1, 0, fade)
for tok in tokens:
    tok["start"] -= removed_before(tok["start"])
    tok["end"] -= removed_before(tok["end"])
print(f"edited take {len(edited) / rate:.2f} s (cut {sum(e - s for s, e in cuts):.2f} s of pauses)")

# --- 3. slice into contiguous beats at the quietest frame between them ---
hop = int(0.01 * rate)
frames = np.array([np.sqrt(np.mean(edited[i:i + hop] ** 2)) for i in range(0, len(edited) - hop, hop)])
beat_ids = [b["id"] for b in script["beats"]]
first_idx = {}
for i, tok in enumerate(tokens):
    first_idx.setdefault(tok["beat"], i)
cuts_s = [0]
for n in range(1, len(beat_ids)):
    a, b = tokens[first_idx[beat_ids[n]] - 1]["end"], tokens[first_idx[beat_ids[n]]]["start"]
    lo = max(int(min(a, b) / 0.01) - 3, cuts_s[-1] // hop + 1)
    hi = min(int(max(a, b) / 0.01) + 3, len(frames) - 1)
    cuts_s.append((lo + int(np.argmin(frames[lo:hi + 1])) if hi > lo else lo) * hop)
cuts_s.append(len(edited))

store = {}
for n, bid in enumerate(beat_ids):
    a, b = cuts_s[n], cuts_s[n + 1]
    write_wav(VOICE / f"vo-{bid}.wav", edited[a:b], rate)
    t0 = a / rate
    span = [t for t in tokens if t["beat"] == bid]
    rel = [{"word": t["word"], "start": round(max(0.0, t["start"] - t0), 3),
            "end": round(max(0.0, t["end"] - t0), 3)} for t in span]
    store[bid] = {"file": f"vo-{bid}.wav", "offset": round(t0, 4),
                  "duration": round((b - a) / rate, 4), "words": rel,
                  "heard": " ".join(t["word"] for t in span), "contiguous": True,
                  "take": "single/take.mp3", "tempo": 1.0}
    print(bid, f"{t0:6.2f}-{b / rate:6.2f}", " ".join(t["word"] for t in span)[:80])
json.dump(store, open(VOICE / "words.json", "w"), ensure_ascii=False, indent=1)
write_wav(VOICE / "vo-full.wav", edited, rate)
chars = sum(len(t["word"]) for t in tokens)
speech = sum(t["end"] - t["start"] for t in tokens)
print(f"vo-full.wav {len(edited) / rate:.2f} s · speech rate {chars / speech:.1f} chars/s · {len(tokens)} words")
