#!/usr/bin/env bash
# Phase 6 + 7: render missing/outdated 1080p parts, merge each with its audio,
# concatenate into final/video.mp4 and write final/report.txt.
# Copy into <project>/common/ and run: bash common/build_final.sh
# Override the manim binary with MANIM=/path/to/manim if it is not on PATH.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MANIM="${MANIM:-manim}"
FIN="$ROOT/final"
LOG="$FIN/build.log"
REPORT="$FIN/report.txt"
LIST="$FIN/concat.txt"
mkdir -p "$FIN/av"
: > "$LOG"
: > "$LIST"

dur() { ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$1"; }
fail() { echo "ERROR: $1" >> "$LOG"; echo "BUILD_FAIL" >> "$LOG"; exit 1; }

printf "%-8s %9s %9s %8s %9s %s\n" Part Audio Video Diff Merged Render > "$REPORT"
sum=0
for d in "$ROOT"/parts/part_*; do
  n=$(basename "$d" | cut -d_ -f2)
  cls="Part$n"
  vid="$d/media/videos/scene/1080p30/$cls.mp4"
  if [ ! -f "$vid" ] || [ "$d/scene.py" -nt "$vid" ] || [ "$ROOT/common/style.py" -nt "$vid" ]; then
    echo "== render $cls $(date +%T)" >> "$LOG"
    (cd "$d" && "$MANIM" -qh scene.py "$cls" >> "$LOG" 2>&1) || fail "render $cls"
    how=rendered
  else
    echo "== reuse $cls" >> "$LOG"
    how=reused
  fi
  [ -f "$vid" ] || fail "missing $vid"
  audio=$(ls "$d"/audio.* 2>/dev/null | head -1)
  [ -n "$audio" ] || fail "no audio in $d"
  av="$FIN/av/part_$n.mp4"
  ffmpeg -y -v error -i "$vid" -i "$audio" -map 0:v:0 -map 1:a:0 -c:v copy \
    -af apad -c:a aac -b:a 192k -ar 48000 -ac 2 -shortest "$av" >> "$LOG" 2>&1 || fail "merge $cls"
  a=$(dur "$audio"); v=$(dur "$vid"); m=$(dur "$av")
  df=$(awk "BEGIN{printf \"%+.2f\", $v-$a}")
  sum=$(awk "BEGIN{print $sum+$m}")
  printf "%-8s %9.2f %9.2f %8s %9.2f %s\n" "part_$n" "$a" "$v" "$df" "$m" "$how" >> "$REPORT"
  echo "file '$av'" >> "$LIST"
done

F="$FIN/video.mp4"
ffmpeg -y -v error -f concat -safe 0 -i "$LIST" -c copy -movflags +faststart "$F" >> "$LOG" 2>&1 || fail "concat"
{
  echo
  echo "sum of merged parts: $(awk "BEGIN{printf \"%.2f\", $sum}") s"
  echo "final duration:      $(awk "BEGIN{printf \"%.2f\", $(dur "$F")}") s"
  echo "video stream:        $(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,r_frame_rate -of csv=p=0 "$F")"
  echo "audio stream:        $(ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels -of csv=p=0 "$F")"
} >> "$REPORT"
echo "BUILD_DONE $(date +%T)" >> "$LOG"
