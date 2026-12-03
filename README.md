# BVZClips Pipeline

The production system behind **BVZClips**, a short-form educational channel built on one promise: *discover something surprising you didn't know*. Every video delivers exactly one verified, surprising fact in 45–60 seconds of vertical video — researched, scripted, voiced, subtitled in two languages, and published on a fixed twice-daily cadence, all with a zero-budget, fully local toolchain.

## The format system

Four rotating formats, one niche (surprising facts — science, animals, history, how things work, the human body):

| Format | What it does |
| :--- | :--- |
| **60-Second Facts** | One surprising fact, explained fast |
| **Let's Break It Down** | How a familiar thing actually works, layer by layer |
| **Fact vs Myth** | A popular misconception, challenged with evidence |
| **Hidden in Plain Sight** | The surprising detail hiding inside an everyday object |

Every episode: hook inside the first 2 seconds, one fact only, a closing question to the audience. Narration in natural international English at ~140–150 wpm; English subtitles primary with the Indonesian translation directly beneath. Two locked narrator voices, cast by format (see `docs/voice-casting.md`).

## Features

- **Fact-check gate** — every premise is verified against at least two independent sources before scripting; unverifiable facts are rejected, and sources are recorded.
- **Voice pipeline** (`pipeline/make_voice.py`) — one TTS take → forced alignment → pause tightening (sentence/comma/inner rules) → per-beat slices + word timings.
- **Caption builder** (`pipeline/prep_captions.py`) — turns word timings + script beats into timed bilingual caption chunks and scene bounds for the renderer.
- **Synth sound design** (`pipeline/make_sfx.py`) — a generated pad bed, reveal shimmers and accent pings mixed under the narration; no stock music, no licences.
- **Publish queue** (`docs/publish-queue-format.md`) — a two-slot daily queue (06:00 and 23:00) with a strict no-repost rule and a mandatory AI-content label on every post.
- **ASMR assembly** (`pipeline/assemble_asmr.py`) — the miniature-assembly line: scene clips (or animated-still fallbacks) conformed to a 9:16 blurred-cover canvas and muxed with a loudness-normalised foley track.

## Structure

```
docs/
  production-standard.md   The full production standard (niche, specs, QC)
  voice-casting.md         Which voice narrates which format, and why
  publish-queue-format.md  The daily queue format and posting rules
pipeline/
  make_voice.py            TTS take -> aligned, tightened, sliced narration
  prep_captions.py         Word timings -> caption chunks + scene bounds
  make_sfx.py              Synthesised music/SFX bed mixed under the voice
  assemble_asmr.py         Miniature-assembly final edit (clips -> 9:16 master)
```

## Usage

Per episode, in order:

```bash
python pipeline/make_voice.py      # in the episode folder: voice/single/take.mp3 -> voice/words.json + vo-*.wav
python pipeline/prep_captions.py   # -> film_data.json (captions, scenes, cues)
python pipeline/make_sfx.py        # -> audio/mix.wav (bed + accents under the voice)
# render the film from film_data.json, then add the episode to the publish queue
```

## Production rules that never bend

- Zero budget: no paid credits, subscriptions, or stock licences without explicit approval.
- One fact per video. If it needs a second fact to work, it's the wrong fact.
- The AI label goes ON for every post, on every platform.
- Never repost a video that has already been published anywhere.

## License

MIT
