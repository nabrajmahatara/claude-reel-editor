"""Turn your hand-corrected caption script (times from the RAW clip) into remotion/src/data.json
on the CUT timeline.

script.json format (see examples/script.example.json):
{
  "blocks": [
    [1.54, [["नमस्ते", 0.0, "kh"], ["साथीहरू", 0.6, ""]]],
    ...
  ]
}
Each block = [end_time, [[text, start_time, flags], ...]]. flags: "k" big keyword (one per block),
"h" hero word drawn behind the head (2-4 per video, only on steady talking shots).
Write a block as a short phrase (up to 2 lines) and end it where the next one starts, so captions
are easy to read. Mix scripts freely: Devanagari for Nepali words, Latin for English/romanized ones.

Usage:  python scripts/make_data.py --script work/script.json --cuts work/cuts.json --out remotion/src/data.json
"""
import argparse, json, sys

ap = argparse.ArgumentParser()
ap.add_argument("--script", required=True)
ap.add_argument("--cuts", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
sys.stdout.reconfigure(encoding="utf-8")
C = json.load(open(a.cuts))
cuts = [tuple(c) for c in C["cuts"]]


def m(t):  # raw time -> cut time
    d = 0.0
    for c0, c1 in cuts:
        if t >= c1: d += c1 - c0
        elif t > c0: return round(c0 - d, 3)
    return round(t - d, 3)


S = json.load(open(a.script, encoding="utf-8"))["blocks"]
blocks = []
for end, words in S:
    ws = []
    for text, s, flags in words:
        w = dict(t=text, s=m(s))
        if "k" in flags: w["k"] = True
        if "h" in flags: w["h"] = True
        ws.append(w)
    blocks.append(dict(end=m(end), words=ws))
dur = round(C["duration"] - sum(c1 - c0 for c0, c1 in cuts), 3)
old = {}
try:
    old = json.load(open(a.out, encoding="utf-8"))
except Exception:
    pass
json.dump(dict(dur=dur, blocks=blocks, matte=old.get("matte", [])), open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len(blocks)} blocks, duration {dur}s -> {a.out}")
print("hero words (run matte.py next):", [(w['t'], w['s'], b['end']) for b in blocks for w in b['words'] if w.get('h')])
print("useful cut-time marks:", {t: m(t) for t in sorted({c for c in sum(cuts, ())})})
