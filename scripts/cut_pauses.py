"""Find dead pauses in the VOICE and cut them out (never speeds up the voice), producing a
near-lossless intermediate at the source frame rate plus cuts.json for make_data.py.

Rules (from the style): cut pauses longer than --min (0.30 s), leave --keep (0.18 s) of air,
skip cuts that would remove less than --min-remove (0.20 s, tiny jump cuts are worse than
the pause), never cut inside --skip ranges (B-roll montages), and keep longer "beats" where
asked (e.g. a tasting reaction) with --beat START:KEEP.

Usage:
  python scripts/cut_pauses.py --video raw/clip.mov --voice work/vocals.wav --out remotion/public/cut.mov \
      --skip 5.2-16.6 --beat 34.6:0.45 --beat 36.3:0.6 --cuts work/cuts.json
  (add --dry to only print the plan)
"""
import argparse, json, re, subprocess
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--video", required=True)
ap.add_argument("--voice", help="voice-only wav (defaults to the video's own audio)")
ap.add_argument("--out", required=True)
ap.add_argument("--cuts", default="work/cuts.json")
ap.add_argument("--noise", default="-35dB")
ap.add_argument("--min", type=float, default=0.30)
ap.add_argument("--keep", type=float, default=0.18)
ap.add_argument("--min-remove", type=float, default=0.20)
ap.add_argument("--skip", action="append", default=[], help="A-B range (s) never cut, e.g. a B-roll montage")
ap.add_argument("--beat", action="append", default=[], help="START:KEEP keep KEEP s of the pause starting near START")
ap.add_argument("--grade", default="none", help="none | warm | neutral (presets.json); default keeps original colors")
ap.add_argument("--dry", action="store_true")
a = ap.parse_args()

src = a.voice or a.video
log = subprocess.run(["ffmpeg", "-nostdin", "-i", src, "-vn", "-af", f"silencedetect=n={a.noise}:d={a.min}", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.video],
                           capture_output=True, text=True).stdout)
skips = [tuple(map(float, s.split("-"))) for s in a.skip]
beats = [tuple(map(float, b.split(":"))) for b in a.beat]
cuts = []
for s, e in zip(st, en):
    if any(s < B and e > A for A, B in skips) or s < 0.05 or e > dur - 0.05:
        continue
    keep = next((k for bs, k in beats if abs(bs - s) < 0.5), a.keep)
    remove = (e - s) - keep
    if remove < a.min_remove:
        continue
    c0 = round(s + 0.10, 3)                       # 0.10 s tail after the last word
    cuts.append((c0, round(c0 + remove, 3)))
print("cuts:", cuts, "| removed", round(sum(b - a_ for a_, b in cuts), 2), "s")
segs, t = [], 0.0
for c0, c1 in cuts:
    segs.append((t, c0)); t = c1
segs.append((t, dur))
Path(a.cuts).parent.mkdir(parents=True, exist_ok=True)
json.dump(dict(cuts=cuts, segs=segs, source=a.video, duration=dur), open(a.cuts, "w"), indent=1)
if a.dry:
    raise SystemExit

fps = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", a.video],
                     capture_output=True, text=True).stdout.strip()
fc = []
for i, (s, e) in enumerate(segs):
    fc.append(f"[0:v]trim={s}:{e},setpts=PTS-STARTPTS[v{i}]")
    fc.append(f"[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS,afade=t=in:d=0.006,afade=t=out:st={max(0, e - s - 0.008):.3f}:d=0.008[a{i}]")
grade = json.load(open(Path(__file__).resolve().parent.parent / "presets.json", encoding="utf-8"))["grades"][a.grade]["filter"]
fc.append("".join(f"[v{i}][a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=1[{'vc' if grade else 'v'}][a]")
if grade:
    fc.append(f"[vc]{grade}[v]")
fcf = Path(a.cuts).with_suffix(".filter.txt"); fcf.write_text(";\n".join(fc))
# CRF 6 + short GOP: visually lossless and fast to seek for Remotion. No resize; grade only if asked.
subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-i", a.video, "-/filter_complex", str(fcf), "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-crf", "6", "-preset", "medium", "-g", "30", "-bf", "0", "-pix_fmt", "yuv420p",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-r", fps,
                "-c:a", "pcm_s16le", "-ar", "48000", a.out], check=True)
print("wrote", a.out)
