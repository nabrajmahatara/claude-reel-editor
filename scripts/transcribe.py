"""Word-level transcription with faster-whisper (CPU). Writes JSON and prints `word@start` lines
so you can fix spellings by hand.

Tips learned the hard way:
- Force the language (`--lang ne` for Nepali; auto-detect calls it Bengali/Hindi).
- If the clip has music under the voice, separate the voice first (rea-video stems) and transcribe vocals.
- large-v3 is clearly better for Nepali than medium. It needs ~3 GB RAM: don't run it beside other heavy jobs.
- If a stretch comes back empty, re-run just that stretch with --start/--end (and try without --vad).

Usage:
  ffmpeg -i clip.mov -vn -ac 1 -ar 16000 speech.wav
  python scripts/transcribe.py speech.wav --model large-v3 --lang ne --vad --out work/transcript.json
  python scripts/transcribe.py speech.wav --model large-v3 --lang ne --start 48.5 --end 56 --out work/part.json
"""
import argparse, json, subprocess, sys, tempfile, time
from pathlib import Path
from faster_whisper import WhisperModel

ap = argparse.ArgumentParser()
ap.add_argument("audio")
ap.add_argument("--model", default="large-v3", help="large-v3 | medium | small | a local model folder")
ap.add_argument("--lang", default="ne")
ap.add_argument("--start", type=float, default=0.0)
ap.add_argument("--end", type=float, default=None)
ap.add_argument("--vad", action="store_true", help="voice-activity filter (skips silence/music)")
ap.add_argument("--threads", type=int, default=8)
ap.add_argument("--out", required=True)
a = ap.parse_args()
sys.stdout.reconfigure(encoding="utf-8")

src = a.audio
if a.start or a.end:
    tmp = Path(tempfile.gettempdir()) / "rea_clip.wav"
    cmd = ["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-ss", str(a.start), "-i", a.audio]
    if a.end: cmd += ["-t", str(a.end - a.start)]
    subprocess.run(cmd + ["-ac", "1", "-ar", "16000", str(tmp)], check=True)
    src = str(tmp)

t0 = time.time()
m = WhisperModel(a.model, device="cpu", compute_type="int8", cpu_threads=a.threads)
kw = dict(language=a.lang, word_timestamps=True, beam_size=5, condition_on_previous_text=False)
if a.vad:
    kw.update(vad_filter=True, vad_parameters=dict(min_silence_duration_ms=300))
segs, _ = m.transcribe(src, **kw)
out = []
for s in segs:
    words = [dict(w=w.word.strip(), s=round(w.start + a.start, 2), e=round(w.end + a.start, 2), p=round(w.probability, 2)) for w in s.words]
    out.append(dict(start=round(s.start + a.start, 2), end=round(s.end + a.start, 2), text=s.text.strip(), words=words))
    print(" ".join(f"{w['w']}@{w['s']}" for w in words), flush=True)
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"done in {time.time() - t0:.0f}s -> {a.out}")
