"""Build film_data.json for one episode: timed caption chunks + scene bounds.

Inputs (in the episode folder):
  voice/words.json   per-beat word timings, written by make_voice.py
  voice/script.json  the episode script: {"beats": [{"id": ..., "caption": ...}, ...]}

The Indonesian caption text in each beat is split into sentences; every sentence is
aligned to the moment its English counterpart finishes in the narration, then chunked
into short caption cards (<= ~6 words, breaking early at commas/dashes). A cold-open
OFFSET and an end-hold TAIL frame the narration. Episode-specific renderer cues can be
carried through verbatim by adding a "cues" object to script.json.

  python prep_captions.py        # writes film_data.json next to this script's episode
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OFFSET = 1.2  # cold open before VO
TAIL = 2.2    # end hold after VO (loop frame + end chip)

words = json.loads((ROOT / "voice" / "words.json").read_text())
script = json.loads((ROOT / "voice" / "script.json").read_text())
beats = {b["id"]: b for b in script["beats"]}
ORDER = [b["id"] for b in script["beats"]]


def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p for p in parts if p]


def en_sentence_ends(bid):
    info = words[bid]
    off = OFFSET + info["offset"]
    ws = info["words"]
    ends, start = [], off + ws[0]["start"]
    for w in ws:
        if re.search(r"[.!?]['’]?$", w["word"]):
            ends.append(off + w["end"])
    if not ends or ends[-1] < off + ws[-1]["end"] - 0.01:
        ends.append(off + ws[-1]["end"])
    return start, ends


captions = []
for bid in ORDER:
    id_sents = sentences(beats[bid]["caption"])
    start, ends = en_sentence_ends(bid)
    assert len(id_sents) == len(ends), (bid, len(id_sents), len(ends))
    prev = start
    for sent, end in zip(id_sents, ends):
        toks = sent.split()
        chunks, cur = [], []
        for t in toks:
            cur.append(t)
            if (t.endswith(",") or t.endswith("—")) and len(cur) >= 3:
                chunks.append(" ".join(cur))
                cur = []
            elif len(cur) >= 6:
                chunks.append(" ".join(cur))
                cur = []
        if cur:
            chunks.append(" ".join(cur))
        total = sum(len(c.split()) for c in chunks)
        t = prev
        for c in chunks:
            dur = (end - prev) * len(c.split()) / total
            captions.append({"text": c, "start": round(t, 3), "end": round(t + dur, 3)})
            t += dur
        prev = end

scene_bounds = []
t = 0.0
for bid in ORDER:
    info = words[bid]
    end = OFFSET + info["offset"] + info["duration"]
    scene_bounds.append({"id": bid, "start": round(t, 3), "end": round(end, 3)})
    t = end
TOTAL = round(t + TAIL, 3)

out = {
    "offset": OFFSET,
    "total": TOTAL,
    "scenes": scene_bounds,
    "captions": captions,
    "cues": script.get("cues", {}),
}
(ROOT / "film_data.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print("scenes:", scene_bounds)
print("total:", TOTAL, "frames:", round(TOTAL * 30), "captions:", len(captions))
