"""Person cutouts for the "text behind the head" hero words. Reads hero words from data.json,
renders an RGBA cutout (rembg u2net_human_seg) for every frame they are on screen, and writes
the frame ranges back into data.json so the template knows which frames have a cutout.

Usage:  python scripts/matte.py --video remotion/public/cut.mov --data remotion/src/data.json --out remotion/public/matte
"""
import argparse, json, time
from pathlib import Path
import av
from PIL import Image
from rembg import new_session, remove

ap = argparse.ArgumentParser()
ap.add_argument("--video", required=True)
ap.add_argument("--data", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()

D = json.load(open(a.data, encoding="utf-8"))
c = av.open(a.video)
fps = float(c.streams.video[0].average_rate)
ranges = []
for b in D["blocks"]:
    for w in b["words"]:
        if w.get("h"):
            ranges.append([int(w["s"] * fps), int(b["end"] * fps)])
frames = {n for r0, r1 in ranges for n in range(r0, r1 + 1)}
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
sess = new_session("u2net_human_seg"); t0 = time.time()
for i, fr in enumerate(c.decode(video=0)):
    if i in frames and not (out / f"f_{i:05d}.png").exists():
        img = fr.to_image()
        mask = remove(img.resize((img.width // 2, img.height // 2)), session=sess, only_mask=True).resize(img.size, Image.BILINEAR)
        rgba = img.convert("RGBA"); rgba.putalpha(mask); rgba.save(out / f"f_{i:05d}.png")
    if frames and i > max(frames):
        break
D["matte"] = ranges
json.dump(D, open(a.data, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len(frames)} cutouts in {time.time() - t0:.0f}s, ranges {ranges}")
