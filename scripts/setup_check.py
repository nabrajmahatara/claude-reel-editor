"""Check that every tool the skill needs is installed and working.

Usage:  python scripts/setup_check.py
"""
import importlib, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ok = True


def check(name, cond, fix):
    global ok
    print(f"[{'OK' if cond else 'MISSING'}] {name}" + ("" if cond else f"\n        -> {fix}"))
    ok &= bool(cond)


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout
    except Exception:
        return ""


ff = run(["ffmpeg", "-hide_banner", "-version"])
check("ffmpeg", ff, "Windows: winget install Gyan.FFmpeg | macOS: brew install ffmpeg")
check("ffprobe", shutil.which("ffprobe"), "comes with ffmpeg")
check("ffmpeg filters (loudnorm, silencedetect, ebur128)",
      all(f in run(["ffmpeg", "-hide_banner", "-filters"]) for f in ["loudnorm", "silencedetect", "ebur128"]),
      "install a full ffmpeg build")
print(("[OK] " if shutil.which("yt-dlp") else "[optional] ") + "yt-dlp (only for analysis/ reference reels: winget install yt-dlp.yt-dlp | brew install yt-dlp)")
check("node (18+)", shutil.which("node"), "https://nodejs.org (LTS)")
check("remotion installed", (ROOT / "remotion" / "node_modules" / "remotion").exists(), "cd remotion && npm install")
check(f"python {sys.version.split()[0]} (3.10+)", sys.version_info >= (3, 10), "https://python.org")
for mod, pip in [("faster_whisper", "faster-whisper"), ("rembg", "rembg[cpu]"), ("av", "av"), ("numpy", "numpy"), ("PIL", "pillow")]:
    try:
        importlib.import_module(mod); check(f"python: {pip}", True, "")
    except Exception:
        check(f"python: {pip}", False, f"pip install {pip}   (or: pip install -r requirements.txt)")
check("optional: rea-video (voice/music separation)", shutil.which("rea-video"),
      'pip install "rea-video @ git+https://github.com/JuneYaooo/rea-video"  (only needed if your clip has music under the voice)')
pub = ROOT / "remotion" / "public"
check("fonts downloaded", (pub / "fonts" / "YatraOne.ttf").exists(), "python scripts/download_assets.py")
check("sfx downloaded", (pub / "sfx" / "type_hard.wav").exists(), "python scripts/download_assets.py")
print("\nAll good." if ok else "\nFix the MISSING items above, then run this again.")
sys.exit(0 if ok else 1)
