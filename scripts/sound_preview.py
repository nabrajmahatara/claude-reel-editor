"""Setup interview helper: let the user HEAR each caption sound pack on their own voice.
Mixes the first N seconds of the cut clip's audio with each pack's sounds at the real word
times from data.json, and writes one short mp3 per pack.

Usage:  python scripts/sound_preview.py --seconds 8 --out work/sound_options
        python scripts/sound_preview.py --music --seconds 12 --out work/music_options   (voice + each music track)
"""
import argparse, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "remotion" / "public"
ap = argparse.ArgumentParser()
ap.add_argument("--seconds", type=float, default=8)
ap.add_argument("--start", type=float, default=0)
ap.add_argument("--out", required=True)
ap.add_argument("--music", action="store_true", help="preview the background music tracks instead of caption sounds")
a = ap.parse_args()
D = json.load(open(ROOT / "remotion" / "src" / "data.json", encoding="utf-8"))
C = json.load(open(ROOT / "remotion" / "src" / "config.json", encoding="utf-8"))
PK = json.load(open(ROOT / "remotion" / "src" / "sfx_peaks.json"))
PACKS = {  # same as the template
    "typing": (["key1", "key2", "key3", "key4"], ["type_hard"], "type_hard"),
    "pops": (["click_tone", "click_box"], ["pop_dry", "pop_long"], "pop_hard"),
    "bubbles": (["click_bubble"], ["pop_bubble"], "pop_hard"),
    "clicks": (["click_tone", "click_box"], ["click_tech"], "pop_hard"),
    "keywords": ([], ["pop_dry", "pop_long"], "pop_hard"),
}
lv = C.get("sound", {})
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
if a.music:  # the user's voice with each track at the edit's level (music ducked under speech)
    P = json.load(open(ROOT / "presets.json", encoding="utf-8"))["music"]
    gain = lv.get("bgmDb", -18) + lv.get("duckDb", -5)
    for i, (name, label) in enumerate(P.items(), 1):
        if name == "none": continue
        trk = PUB / "music" / f"{name}.mp3"
        f = out / f"{i}_{name}.mp3"
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-ss", str(a.start), "-t", str(a.seconds), "-i", str(PUB / C.get("video", "cut.mov")),
                        "-ss", "15", "-i", str(trk), "-filter_complex",
                        f"[1:a]volume={gain}dB,afade=t=in:d=0.5[b];[0:a][b]amix=inputs=2:duration=first:normalize=0[m]",
                        "-map", "[m]", "-b:a", "192k", str(f)], check=True)
        print("wrote", f, "-", label)
    print("Send these to the user and ask which music number they like (or 'none')."); raise SystemExit
words = [(w, b) for b in D["blocks"] for w in b["words"] if a.start <= w["s"] < a.start + a.seconds]
for i, (pack, (sm, kw, hero)) in enumerate(PACKS.items(), 1):
    hits, si, ki = [], 0, 0
    for w, _ in words:
        if w.get("h"): n, pk = hero, lv.get("heroDb", -14)
        elif w.get("k"): n, pk = kw[ki % len(kw)], lv.get("keywordDb", -17); ki += 1
        elif sm: n, pk = sm[si % len(sm)], lv.get("keyDb", -22); si += 1
        else: continue
        hits.append((n, w["s"] - a.start, pk - PK.get(n, 0)))
    args = ["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-ss", str(a.start), "-t", str(a.seconds), "-i", str(PUB / C.get("video", "cut.mov"))]
    fc = []
    for j, (n, t, g) in enumerate(hits, 1):
        args += ["-i", str(PUB / "sfx" / f"{n}.wav")]
        fc.append(f"[{j}]volume={g:.1f}dB,adelay={int(max(0, t) * 1000)}:all=1[h{j}]")
    fc.append("[0:a]" + "".join(f"[h{j}]" for j in range(1, len(hits) + 1)) + f"amix=inputs={len(hits) + 1}:normalize=0[m]")
    f = out / f"{i}_{pack}.mp3"
    subprocess.run(args + ["-filter_complex", ";".join(fc), "-map", "[m]", "-b:a", "192k", str(f)], check=True)
    print("wrote", f)
print("Send these to the user and ask which number they like (or 'none').")
