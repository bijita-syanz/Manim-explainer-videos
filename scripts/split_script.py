"""Phase 1: split script.md into parts/part_XX/narration.txt and run the exit check.

Usage: python3 common/split_script.py   (from the riemann_zeta folder or anywhere)
Exit code 0 = PASS, 1 = FAIL.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
WPM = 150
ALLOWED = re.compile(r"[^A-Za-z ,.'?\n]")  # letters, spaces, basic punctuation only


def main():
    text = (ROOT / "script.md").read_text()
    chunks = re.split(r"^## Part (\d+): (.+)$", text, flags=re.M)
    parts = []
    for i in range(1, len(chunks), 3):
        num, ttl, body = int(chunks[i]), chunks[i + 1].strip(), chunks[i + 2].strip()
        parts.append((num, ttl, body))

    ok = True
    total_words = 0
    print(f"{'Part':<5}{'Title':<32}{'Words':>6}{'Est s':>8}  Status")
    for num, ttl, body in parts:
        out_dir = ROOT / "parts" / f"part_{num:02d}"
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "narration.txt").write_text(body + "\n")

        words = len(body.split())
        secs = words / WPM * 60
        total_words += words
        problems = []
        bad = sorted(set(ALLOWED.findall(body)))
        if bad:
            problems.append(f"bad chars {bad!r}")
        lo, hi = (15, 30) if num == 1 else (45, 120)
        if not lo <= secs <= hi:
            problems.append(f"length outside {lo}-{hi}s")
        if problems:
            ok = False
        print(f"{num:<5}{ttl[:31]:<32}{words:>6}{secs:>8.1f}  {'OK' if not problems else '; '.join(problems)}")

    total_min = total_words / WPM
    print(f"TOTAL words={total_words}  est={total_min:.2f} min  parts={len(parts)}")
    if not 6 <= total_min <= 10:
        ok = False
        print("total length outside 6-10 min")
    if not 5 <= len(parts) <= 9:
        ok = False
        print("part count outside 5-9")
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
