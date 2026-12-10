"""Phase 3 exit check: verify parts/part_XX/shotlist.md against narration and audio.

Usage: python3 common/check_shotlist.py [part_numbers...]   (default: all parts)
Checks per part:
  - every narration sentence appears, in order, in the narration column
    (a long sentence may be split over consecutive beats)
  - beats are numbered 1..n, each beat is > 0 s and <= 8 s
  - sum of planned seconds equals duration.txt within +-0.5 s
  - the line 'TOTAL = xx.xxs | AUDIO = xx.xxs | DIFF = +x.xxs' exists and matches
Exit 0 = PASS, 1 = FAIL.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOL = 0.5
MAX_BEAT = 8.0
TOTAL_RE = re.compile(
    r"TOTAL\s*=\s*([\d.]+)s\s*\|\s*AUDIO\s*=\s*([\d.]+)s\s*\|\s*DIFF\s*=\s*([+-]?[\d.]+)s")


def norm(s):
    return " ".join(re.sub(r"[^a-z]+", " ", s.lower()).split())


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.?!])\s+", text.strip()) if s.strip()]


def check(d):
    errs = []
    sl = d / "shotlist.md"
    dur = d / "duration.txt"
    if not sl.exists():
        return None, ["missing shotlist.md"]
    if not dur.exists():
        return None, ["missing duration.txt"]
    audio = float(dur.read_text().strip())
    text = sl.read_text()

    beats = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not cells or not cells[0].isdigit():
            continue
        if len(cells) != 5:
            errs.append(f"beat {cells[0]}: expected 5 columns, got {len(cells)} (no '|' inside cells)")
            continue
        try:
            secs = float(cells[4].rstrip("s").strip())
        except ValueError:
            errs.append(f"beat {cells[0]}: bad planned seconds {cells[4]!r}")
            continue
        beats.append((int(cells[0]), cells[1], secs))

    if not beats:
        return None, errs + ["no beat rows found"]

    nums = [b[0] for b in beats]
    if nums != list(range(1, len(beats) + 1)):
        errs.append(f"beats not numbered 1..n: {nums}")
    for n, _, s in beats:
        if s <= 0:
            errs.append(f"beat {n}: planned seconds must be > 0")
        if s > MAX_BEAT:
            errs.append(f"beat {n}: {s:.2f}s is longer than {MAX_BEAT:.0f}s")

    joined = " ".join(norm(b[1]) for b in beats)
    pos = 0
    for s in sentences((d / "narration.txt").read_text()):
        ns = norm(s)
        k = joined.find(ns, pos)
        if k < 0:
            errs.append(f"sentence not covered (or out of order): {s!r}")
        else:
            pos = k + len(ns)

    total = sum(b[2] for b in beats)
    diff = total - audio
    if abs(diff) > TOL:
        errs.append(f"sum {total:.2f}s differs from audio {audio:.2f}s by {diff:+.2f}s (limit +-{TOL}s)")

    m = TOTAL_RE.search(text)
    if not m:
        errs.append("missing line 'TOTAL = xx.xxs | AUDIO = xx.xxs | DIFF = +x.xxs'")
    else:
        t, a, df = (float(g) for g in m.groups())
        if abs(t - total) > 0.011 or abs(a - audio) > 0.011 or abs(df - diff) > 0.011:
            errs.append(f"TOTAL line says '{m.group(0)}', computed "
                        f"TOTAL = {total:.2f}s | AUDIO = {audio:.2f}s | DIFF = {diff:+.2f}s")
    return (len(beats), total, audio, diff), errs


def main():
    dirs = sorted((ROOT / "parts").glob("part_*"))
    wanted = {int(a) for a in sys.argv[1:]}
    if wanted:
        dirs = [d for d in dirs if int(d.name.split("_")[1]) in wanted]
    ok = True
    print(f"{'Part':<9}{'Beats':>6}{'Total':>9}{'Audio':>9}{'Diff':>8}  Status")
    report = []
    for d in dirs:
        stats, errs = check(d)
        if errs:
            ok = False
            report.append((d.name, errs))
        status = "OK" if not errs else f"FAIL ({len(errs)})"
        if stats:
            n, total, audio, diff = stats
            print(f"{d.name:<9}{n:>6}{total:>9.2f}{audio:>9.2f}{diff:>+8.2f}  {status}")
        else:
            print(f"{d.name:<9}{'-':>6}{'-':>9}{'-':>9}{'-':>8}  {status}")
    for name, errs in report:
        for e in errs:
            print(f"ERROR {name}: {e}")
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
