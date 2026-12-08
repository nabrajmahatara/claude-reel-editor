"""Setup interview helper: make labelled comparison images from the user's OWN clip, so they can
pick a font style and a keyword color palette by looking, not by reading names.

It renders Remotion stills of 1-2 frames with each option (via --props overrides) and stacks
them side by side with a number label.

Needs: remotion/src/data.json + config.json for the clip (a first rough pass is enough).
Usage:
  python scripts/preview_options.py fonts   --frames 100,460 --out work/font_options.jpg
  python scripts/preview_options.py palettes --frames 460 --out work/color_options.jpg
  python scripts/preview_options.py zoom --frames 0-360 --out work/zoom_options      (short mp4 per zoom style)
"""
import argparse, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RM = ROOT / "remotion"
ap = argparse.ArgumentParser()
ap.add_argument("kind", choices=["fonts", "palettes", "zoom"])
ap.add_argument("--frames", default="60")
ap.add_argument("--out", required=True)
a = ap.parse_args()
P = json.load(open(ROOT / "presets.json", encoding="utf-8"))
if a.kind == "zoom":  # short clips, one per zoom style, so the user can SEE the movement
    tmp = Path(a.out).resolve(); tmp.mkdir(parents=True, exist_ok=True)
    npx = "npx.cmd" if sys.platform == "win32" else "npx"
    f0, f1 = (int(x) for x in a.frames.split("-")) if "-" in a.frames else (int(a.frames), int(a.frames) + 360)
    for i, (key, o) in enumerate(P["zoomStyles"].items(), 1):
        pf = tmp / f"{key}.props.json"; pf.write_text(json.dumps({"zoom": {k: v for k, v in o.items() if k != "label"}}), encoding="utf-8")
        mp4 = tmp / f"{i}_{key}.mp4"
        subprocess.run([npx, "remotion", "render", "src/index.jsx", "Draft", str(mp4), f"--frames={f0}-{f1}", f"--props={pf}",
                        "--crf=23", "--scale=0.5", "--timeout=120000", "--concurrency=3"], cwd=RM, check=True, capture_output=True)
        pf.unlink(); print("made", mp4.name, "-", o["label"])
    print("send these clips to the user and ask for a number")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "clean_remotion_temp.py")]); sys.exit(0)
opts = P["fontSets"] if a.kind == "fonts" else P["palettes"]
frames = [int(f) for f in a.frames.split(",")]
tmp = Path(a.out).resolve().parent / "_opt"; tmp.mkdir(parents=True, exist_ok=True)
npx = "npx.cmd" if sys.platform == "win32" else "npx"
cols = []
for i, (key, o) in enumerate(opts.items(), 1):
    props = {"fonts": {k: v for k, v in o.items() if k != "label"}} if a.kind == "fonts" else {"palette": o["colors"]}
    pf = tmp / f"{key}.props.json"; pf.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    shots = []
    for fr in frames:
        png = tmp / f"{key}_{fr}.png"
        subprocess.run([npx, "remotion", "still", "src/index.jsx", "Draft", str(png), f"--frame={fr}", f"--props={pf}", "--timeout=120000"],
                       cwd=RM, check=True, capture_output=True)
        shots.append(png)
    col = tmp / f"col_{key}.png"
    label = f"{i} - {o['label']}".replace(":", " -").replace("'", "")
    inputs = sum([["-i", str(s)] for s in shots], [])
    fc = "".join(f"[{j}]scale=432:-1[s{j}];" for j in range(len(shots))) + "".join(f"[s{j}]" for j in range(len(shots)))
    fc += f"vstack=inputs={len(shots)}," if len(shots) > 1 else "null,"
    fc += f"pad=iw:ih+64:0:64:color=black,drawtext=fontfile=Montserrat.ttf:text='{label}':fontcolor=white:fontsize=15:x=(w-tw)/2:y=22"
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc, str(col)],
                   cwd=RM / "public" / "fonts", check=True)  # drawtext font path must be relative
    cols.append(col)
    print("made option", i, key)
inputs = sum([["-i", str(c)] for c in cols], [])
subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *inputs, "-filter_complex", f"hstack=inputs={len(cols)}", a.out], check=True)
print("wrote", a.out, "- show it to the user and ask for a number")
subprocess.run([sys.executable, str(ROOT / "scripts" / "clean_remotion_temp.py")])
