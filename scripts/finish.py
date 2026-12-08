"""Final loudness pass (two-pass loudnorm to -14 LUFS, video stream copied untouched) and phone
previews. Previews stay 1080p and are split into parts so each fits a 20 MB upload limit
(a single 720p file looked soft and made the edit seem low quality).

Usage:  python scripts/finish.py --render remotion/out/render.mp4 --out done/draft-v1.mp4 [--preview-dir work] [--parts 2]
"""
import argparse, json, re, subprocess
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--render", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--preview-dir", default=None)
ap.add_argument("--parts", type=int, default=0, help="0 = choose automatically")
ap.add_argument("--lufs", type=float, default=-14)
a = ap.parse_args()
out = Path(a.out)
if out.exists():
    raise SystemExit(f"{out} exists: never overwrite a delivered draft, use the next version number")
out.parent.mkdir(parents=True, exist_ok=True)
FF = ["ffmpeg", "-nostdin", "-hide_banner"]
log = subprocess.run(FF + ["-i", a.render, "-af", f"loudnorm=I={a.lufs}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
J = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
af = (f"loudnorm=I={a.lufs}:TP=-1.5:LRA=11:measured_I={J['input_i']}:measured_TP={J['input_tp']}:measured_LRA={J['input_lra']}:"
      f"measured_thresh={J['input_thresh']}:offset={J['target_offset']}:linear=true,aresample=48000")
subprocess.run(FF + ["-y", "-loglevel", "error", "-i", a.render, "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "256k",
                     "-movflags", "+faststart", str(out)], check=True)
chk = subprocess.run(FF + ["-i", str(out), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
print("final:", " ".join(re.findall(r"^\s+(?:I|Peak):\s+\S+ \S+", chk, re.M)[-2:]).split())
if a.preview_dir:
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                               capture_output=True, text=True).stdout)
    parts = a.parts or max(1, int(dur // 29.5) + (1 if dur % 29.5 > 1 else 0))
    seg = dur / parts
    pdir = Path(a.preview_dir); pdir.mkdir(parents=True, exist_ok=True)
    for i in range(parts):
        p = pdir / f"{out.stem}-preview-part{i + 1}.mp4"
        base = FF + ["-y", "-loglevel", "error", "-ss", f"{i * seg:.3f}", "-t", f"{seg:.3f}", "-i", str(out), "-r", "30",
                     "-c:v", "libx264", "-preset", "slow", "-b:v", "4800k", "-passlogfile", str(pdir / "pass")]
        subprocess.run(base + ["-pass", "1", "-an", "-f", "null", "-"], check=True)
        subprocess.run(base + ["-pass", "2", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(p)], check=True)
        print("preview:", p, round(p.stat().st_size / 1e6, 1), "MB")
