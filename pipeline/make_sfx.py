"""Synthesised sound design for one episode — no stock music, no licences.

Bed: a warm two-chord sine pad under the whole film, ducked under a designated
quiet scene. Accents, driven by the cues in film_data.json (written by
prep_captions.py): a rising shimmer at the reveal cue, soft pings on stepped
"meter" cues, pops on "chip" cues, and a two-note bell at the end chip.
The narration (voice/vo-full.wav) is placed at the film's cold-open offset and
everything is written as a 48 kHz stereo mix ready for loudnorm + mux.

  python make_sfx.py        # run inside the episode folder
"""
import json
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent
FILM = json.loads((ROOT / "film_data.json").read_text())
SR = 48000
TOTAL = FILM["total"]
N = int(TOTAL * SR)
t = np.arange(N) / SR
mix = np.zeros((N, 2), dtype=np.float64)

# ---- VO ----
vo, vsr = sf.read(ROOT / "voice" / "vo-full.wav", dtype="float64")
assert vsr == 44100, vsr
# resample 44.1k -> 48k (linear is fine for voice at this fidelity step)
n48 = int(round(len(vo) / vsr * SR))
vo48 = np.interp(np.arange(n48) / SR, np.arange(len(vo)) / vsr, vo)
off = int(FILM["offset"] * SR)
mix[off:off + n48, 0] += vo48
mix[off:off + n48, 1] += vo48

# ---- pad bed: two chords crossfading every ~9 s ----
CHORDS = [
    [130.81, 196.00, 329.63, 493.88],   # C3 G3 E4 B4 (Cmaj9 colour)
    [110.00, 164.81, 261.63, 392.00],   # A2 E3 C4 G3 (Am7 colour)
]
bed = np.zeros(N)
seg = 9.0
for ci, chord in enumerate(CHORDS * 4):
    start = ci * seg
    if start >= TOTAL:
        break
    env = np.ones(N)
    env[t < start] = 0
    env[t > start + seg] = 0
    fade = 2.5
    m_in = (t >= start) & (t < start + fade)
    env[m_in] = (t[m_in] - start) / fade
    m_out = (t > start + seg - fade) & (t <= start + seg)
    env[m_out] = (start + seg - t[m_out]) / fade
    for j, f in enumerate(chord):
        trem = 0.75 + 0.25 * np.sin(2 * np.pi * (0.07 + 0.03 * j) * t + j * 1.7)
        bed += env * trem * (np.sin(2 * np.pi * f * t + j) + 0.4 * np.sin(2 * np.pi * f * 2.001 * t)) / (1 + 0.35 * j)
bed /= (np.max(np.abs(bed)) + 1e-9)
# quieter under the designated quiet scene, if the episode defines one
quiet = FILM.get("cues", {}).get("quietScene")
if quiet is not None and quiet < len(FILM["scenes"]):
    sc = FILM["scenes"][quiet]
    duck = np.ones(N)
    duck[(t >= sc["start"]) & (t <= sc["end"])] = 0.65
    bed *= duck
# global fade in/out
bed *= np.clip(t / 1.2, 0, 1) * np.clip((TOTAL - t) / 1.6, 0, 1)
mix[:, 0] += bed * 0.045
mix[:, 1] += bed * 0.045


def add_tone(t0, freq_fn, dur, gain, decay=6.0):
    n = int(dur * SR)
    i0 = int(t0 * SR)
    if i0 >= N:
        return
    tt = np.arange(min(n, N - i0)) / SR
    f = freq_fn(tt)
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) * np.exp(-decay * tt) * gain
    mix[i0:i0 + len(tone), 0] += tone
    mix[i0:i0 + len(tone), 1] += tone


cues = FILM.get("cues", {})
# reveal shimmer at the "pulse" cue
if "pulse" in cues:
    add_tone(cues["pulse"], lambda tt: 380 + 1150 * (tt / 0.95), 0.95, 0.055, decay=2.2)
    for k, dt in enumerate([0.15, 0.38, 0.62]):
        add_tone(cues["pulse"] + dt, lambda tt, f=1250 + 260 * k: np.full_like(tt, f), 0.5, 0.028, decay=7.0)
# stepped pings (skip the initial step)
for k, step in enumerate(cues.get("meter", [])[1:]):
    add_tone(step["t"], lambda tt, f=640 + 170 * k: np.full_like(tt, f), 0.35, 0.05, decay=8.0)
# soft pops on chip cues
for c in cues.get("statChips", []):
    add_tone(c["t"], lambda tt: np.full_like(tt, 520.0), 0.22, 0.035, decay=10.0)
# end-chip two-note bell
add_tone(TOTAL - 3.35, lambda tt: np.full_like(tt, 659.25), 0.9, 0.04, decay=3.5)
add_tone(TOTAL - 3.05, lambda tt: np.full_like(tt, 987.77), 1.1, 0.035, decay=3.0)

peak = np.max(np.abs(mix))
print(f"mix peak {peak:.3f}")
(ROOT / "audio").mkdir(exist_ok=True)
sf.write(ROOT / "audio" / "mix.wav", mix.astype(np.float32), SR)
print(f"wrote audio/mix.wav {TOTAL:.2f}s")
