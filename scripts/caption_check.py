"""Caption check BEFORE rendering: writes a readable list of every caption line with its time,
marks words Whisper was unsure about (probability < 0.6) and time ranges where speech was heard
but no caption exists, so the user can confirm the captions match what they actually said.

Usage:  python scripts/caption_check.py --script work/script.json --transcript work/transcript.json --out work/caption_check.md
"""
import argparse, json, sys

ap = argparse.ArgumentParser()
ap.add_argument("--script", required=True)
ap.add_argument("--transcript", nargs="+", required=True, help="one or more transcribe.py outputs")
ap.add_argument("--out", required=True)
a = ap.parse_args()
sys.stdout.reconfigure(encoding="utf-8")
S = json.load(open(a.script, encoding="utf-8"))["blocks"]
W = [w for f in a.transcript for seg in json.load(open(f, encoding="utf-8")) for w in seg["words"]]
unsure = [w for w in W if w.get("p", 1) < 0.6]
lines = ["# Caption check: please confirm every line matches what you said", "",
         "| # | time | caption | heard (Whisper) | check |", "|---|---|---|---|---|"]
covered = []
for i, (end, words) in enumerate(S, 1):
    start = words[0][1]
    covered.append((start, end))
    cap = " ".join(f"**{t}**" if "k" in fl else t for t, _, fl in words)
    heard = " ".join(w["w"] for w in W if start - 0.05 <= w["s"] < end)
    flag = "⚠ unsure words" if any(start <= w["s"] < end for w in unsure) else ""
    lines.append(f"| {i} | {start:.1f}–{end:.1f}s | {cap} | {heard} | {flag} |")
gaps = []
for w in W:
    if not any(s - 0.1 <= w["s"] < e for s, e in covered):
        if gaps and w["s"] - gaps[-1][1] < 1.0: gaps[-1][1] = w["e"]; gaps[-1][2].append(w["w"])
        else: gaps.append([w["s"], w["e"], [w["w"]]])
if gaps:
    lines += ["", "## Speech with no caption (missing words?)"] + [f"- {s:.1f}–{e:.1f}s: {' '.join(ws)}" for s, e, ws in gaps]
lines += ["", "Reply with the line numbers that are wrong and the correct words. Names, slang and mixed Nepali/English words are the usual mistakes."]
open(a.out, "w", encoding="utf-8").write("\n".join(lines))
print("\n".join(lines))
