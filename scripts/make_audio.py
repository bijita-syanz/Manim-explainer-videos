"""Phase 2: generate TTS audio per part and measure the real duration.

Usage: python3 common/make_audio.py [part_numbers...]   (default: all parts)
Primary TTS: edge-tts (en-US-AndrewNeural) -> parts/part_XX/audio.mp3
Fallback:    espeak-ng                     -> parts/part_XX/audio.wav
Writes parts/part_XX/duration.txt (seconds, 2 decimals). Exit 0 = PASS.
"""
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
VOICE = "en-US-AndrewNeural"
RATE = "+0%"


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def edge(narr, out):
    exe = shutil.which("edge-tts")
    if not exe:
        raise RuntimeError("edge-tts not installed")
    subprocess.run([exe, "--voice", VOICE, f"--rate={RATE}", "--file", str(narr),
                    "--write-media", str(out)], check=True, capture_output=True, timeout=180)
    if not out.exists() or out.stat().st_size < 1000:
        raise RuntimeError("edge-tts produced no audio")


def espeak(narr, out):
    subprocess.run(["espeak-ng", "-v", "en-us", "-s", "150", "-f", str(narr), "-w", str(out)],
                   check=True, capture_output=True, timeout=180)


def main():
    dirs = sorted((ROOT / "parts").glob("part_*"))
    wanted = {int(a) for a in sys.argv[1:]}
    if wanted:
        dirs = [d for d in dirs if int(d.name.split("_")[1]) in wanted]
    ok = True
    rows = []
    for d in dirs:
        narr = d / "narration.txt"
        if not narr.exists():
            rows.append((d.name, "-", "MISSING narration.txt", None))
            ok = False
            continue
        for old in (d / "audio.mp3", d / "audio.wav"):
            old.unlink(missing_ok=True)
        engine = "edge-tts"
        out = d / "audio.mp3"
        try:
            edge(narr, out)
        except Exception as e:  # noqa: BLE001
            print(f"{d.name}: edge-tts failed ({e}); falling back to espeak-ng")
            out.unlink(missing_ok=True)
            engine = "espeak-ng"
            out = d / "audio.wav"
            espeak(narr, out)
        dur = probe(out)
        (d / "duration.txt").write_text(f"{dur:.2f}\n")
        rows.append((d.name, out.name, engine, dur))

    print(f"{'Part':<9}{'Audio':<11}{'Engine':<11}{'Seconds':>8}")
    total = 0.0
    for name, audio, engine, dur in rows:
        if dur is None:
            print(f"{name:<9}{audio:<11}{engine}")
            continue
        total += dur
        print(f"{name:<9}{audio:<11}{engine:<11}{dur:>8.2f}")
    print(f"TOTAL {total:.2f}s = {total / 60:.2f} min")
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
