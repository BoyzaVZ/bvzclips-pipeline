#!/usr/bin/env python3
"""Assemble a miniature-assembly ASMR final edit.

Takes the scene clips of one build (04_Video_Clips/s1.mp4 … s7.mp4) — or, for any
scene whose clip is missing, an animated-still fallback (slow zoom over the scene's
start frame) — conforms each scene to a 720x1280 9:16 canvas (blurred cover
background + full foreground centred), concatenates them in story order, and muxes
the foley/ASMR track with loudness normalisation (ASMR target ≈ −20 LUFS).

Usage:
  python assemble_asmr.py <project-dir> [-o OUTPUT.mp4]

<project-dir> must contain:
  04_Video_Clips/   s1.mp4 … s7.mp4 (any may be missing -> still fallback)
  02_Components/    still-s1-*.jpg … still-s7-*.jpg (fallback frames)
  05_ASMR_Audio/    asmr-track.wav
Default output: <project-dir>/06_Final_Edit/<PROJECT>_ASMR_FINAL.mp4
"""
import argparse
import json
import pathlib
import subprocess
import sys
import tempfile

SLOTS = [  # (scene, seconds) — duration follows the build's stage count
    ("s1", 1.6), ("s2", 1.8), ("s3", 1.8), ("s4", 1.6),
    ("s5", 1.8), ("s6", 1.6), ("s7", 1.8),
]
STILL_FOR = {
    "s1": "still-s1-components.jpg", "s2": "still-s2-frontwheel.jpg",
    "s3": "still-s3-rearwheel.jpg", "s4": "still-s4-crankset.jpg",
    "s5": "still-s5-cockpit.jpg", "s6": "still-s6-clean.jpg", "s7": "still-s7-reveal.jpg",
}


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        print(p.stderr[-2000:])
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project", type=pathlib.Path)
    ap.add_argument("-o", "--output", type=pathlib.Path)
    args = ap.parse_args()

    root = args.project
    clips = root / "04_Video_Clips"
    stills = root / "02_Components"
    audio = root / "05_ASMR_Audio" / "asmr-track.wav"
    out = args.output or (root / "06_Final_Edit" / f"{root.name.upper()}_ASMR_FINAL.mp4")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="asmr_edit_"))

    segs, used = [], {}
    for sid, dur in SLOTS:
        clip = clips / f"{sid}.mp4"
        seg = tmp / f"seg-{sid}.mp4"
        # 9:16 canvas: blurred cover background + full 2:3 foreground (720x1080) centred
        vf = ("split[a][b];[a]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,"
              "gblur=sigma=28,eq=brightness=-0.08[bg];[b]scale=720:1080[fg];"
              "[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=24,format=yuv420p")
        if clip.exists():
            # skip the first 0.6 s (model warm-up), take the slot duration
            run(["ffmpeg", "-y", "-ss", "0.6", "-i", str(clip), "-t", str(dur),
                 "-vf", vf, "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(seg)])
            used[sid] = "motion-clip"
        else:
            run(["ffmpeg", "-y", "-loop", "1", "-i", str(stills / STILL_FOR[sid]), "-t", str(dur),
                 "-vf", "zoompan=z='min(zoom+0.0006,1.12)':d=" + str(int(dur * 24)) + ":s=480x720," + vf,
                 "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(seg)])
            used[sid] = "still-fallback"
        segs.append(seg)

    concat = tmp / "concat.txt"
    concat.write_text("".join(f"file '{s}'\n" for s in segs))
    joined = tmp / "joined.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(joined)])
    run(["ffmpeg", "-y", "-i", str(joined), "-i", str(audio),
         "-af", "loudnorm=I=-20:TP=-1.5:LRA=11", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
         "-shortest", str(out)])
    print(json.dumps({"out": str(out), "scenes": used}, indent=2))


if __name__ == "__main__":
    main()
