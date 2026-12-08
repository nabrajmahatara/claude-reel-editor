"""Contact sheet of a video (one frame every N seconds) to check an edit at a glance.

Usage:  python scripts/sheet.py done/draft-v1.mp4 work/sheet.jpg [--every 2] [--cols 10]
"""
import argparse, math, subprocess

ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("out")
ap.add_argument("--every", type=float, default=2.0)
ap.add_argument("--cols", type=int, default=10)
a = ap.parse_args()
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.video], capture_output=True, text=True).stdout)
rows = math.ceil(dur / a.every / a.cols)
subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-i", a.video, "-vf",
                f"fps=1/{a.every},scale=216:-1,tile={a.cols}x{rows}", "-frames:v", "1", a.out], check=True)
print("wrote", a.out)
