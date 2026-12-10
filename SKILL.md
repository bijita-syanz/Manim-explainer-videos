---
name: manim-explainer-video
description: Produce a finished 6-10 minute narrated math explainer video (16:9, 1920x1080, 30 fps, 3Blue1Brown style) with Manim, TTS narration and ffmpeg assembly. Use when the user asks for a math or science explainer video, a Manim animation with voiceover, or a video about a math topic (e.g. "create me a video about the zeta function"). Not for editing existing video files.
---

# Manim explainer video

Full phase rules: `workflow_reference.md` (next to this file). Reusable scripts: `scripts/`. Do the phases in order and run each exit check before moving on. Never say a check passed unless you ran it and showed its output.

## 0. Setup
1. Project folder `<topic_slug>/` holding `brief.md`, `script.md`, `parts/part_XX/`, `common/`, `media/` and `final/`.
2. Copy everything in `scripts/` into `<project>/common/`. The scripts find the project as the parent of `common/`.
3. Check the environment once: `manim`, `latex`, `ffmpeg`/`ffprobe`, `edge-tts`, and the Python packages you plan to use (`python3 -c "import numpy, scipy"`). Use only what is installed; this env had scipy but no mpmath.
4. Write `brief.md`: topic plus a one-line assumption, viewer (high-school beginner), format, the promise, the ONE key insight, the 3-7 ideas, and a parts table.
5. Exit check: `python3 -c "import sys; sys.path.append('common'); import style"`.

## 1. Narration
Write `script.md` with a `## Part N: Title` heading for each part. Part 1 is a 15-30 s hook; the other parts run 45-120 s; total 6-10 min. Use plain spoken English written for TTS, with numbers as words and no symbols.
Check: `python3 common/split_script.py` writes each `narration.txt` and must print PASS.

## 2. Audio
`python3 common/make_audio.py` (edge-tts `en-US-AndrewNeural`, espeak-ng fallback) writes `audio.mp3` and `duration.txt`. The real audio length sets every timing after this point.

## 3. Shot list (before any code)
Write `parts/part_XX/shotlist.md` with 5 columns (Beat, Narration line, On screen, Animations, Planned seconds) and no `|` inside cells. Each beat is 8 s or less. End it with `TOTAL = xx.xxs | AUDIO = xx.xxs | DIFF = +x.xxs`.
Check: `python3 common/check_shotlist.py N` must print PASS. If it fails, fix the table, never the audio.

## 4. Scene code (one part at a time)
- `parts/part_XX/scene.py` holds `class PartXX(BaseScene)` and does `from style import *` through a `sys.path` append of `../../common`.
- Put one `# ---- BEAT n (planned Xs): ...` block per shot-list beat, all inside `construct()`. The checker only reads `construct`, so don't move beats into mixins or helper methods. Helper functions that build objects are fine.
- Every `self.play` takes a literal `run_time=`, and every pause is a literal `self.wait(x)`.
- Build text only with `T`/`M`/`X`, so it is always white. Show text with `Write`; colour goes on graphics only. Use `fit()` to keep things in the safe frame, and add `add_background_rectangle` to labels that sit over graphics.
- Heavy math goes into a `gen_data.py` that saves `data.npz` (numpy + scipy). The scene only loads that file. Make the script print sanity checks against known values.
- Clear updaters (`clear_updaters()`) once a tracker animation is done.
Check: `python3 ../../common/check_part.py scene.py $(cat duration.txt)` must PASS (within ±0.5 s).

## 5. Draft render and visual QA
- Draft: `manim -ql scene.py PartXX` (style.py switches to 854x480 at 15 fps).
- Pull 3-5 stills at the start, the long beats and the end: `ffmpeg -ss T -i file.mp4 -frames:v 1 /tmp/fN.png`. Look at them for black background, white text, no overlap, nothing cut off, readable size, and no frame frozen longer than 8 s.
- Fix any problem, then do the final render with `manim -qh scene.py PartXX` and confirm 1920x1080, 30/1 fps, and a length within 0.5 s of the audio.

## 6. Assembly
`bash common/build_final.sh` (set `MANIM=` to override the binary). It re-renders a part only when its `scene.py` or `style.py` is newer than the render. It then merges each part with its audio, concatenates them into `final/video.mp4`, and writes `final/report.txt`. Check that `BUILD_DONE` appears in `final/build.log` and the total runs 6-10 min.
Final report to the user: topic, total length, part table with the A/V diff, the path to `final/video.mp4`, and any assumptions or failures.

## Lessons from use (tool quirks)
- **Terminal output gets lost.** Run long jobs as `{ cmd; } > /tmp/x.log 2>&1; echo '== DONE' >> /tmp/x.log`, poll the log's last line for `== DONE`, then read the log.
- **Big edits get rejected.** The editor turns down anything over about 6,000 characters. Create the file with the first chunk, then add the rest in later inserts, and re-read the file before rendering.
- **Write calls can silently not land.** After any batch of writes, `ls` the folder to confirm the files exist.
- **Kill stale renders first.** Stop any old render (`pkill -f 'manim -q'`) before starting a new one of the same part.
