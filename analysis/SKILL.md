---
name: reel-style-breakdown
description: Reverse-engineer the editing style of short vertical reference videos (TikTok/Reels/Shorts), including Before/After showcases, into exact reusable parameters (captions, pacing, color, transitions, SFX, music) and a style.md. Use when given reference reels to study, or when asked to derive or refresh an editing style from examples.
---

# Reel style breakdown

The output is a frame-accurate, audio-confirmed breakdown per video plus a synthesized `style.md` that has exact values and marks each element core vs. accent. Extract technique only, never shots, text, logos or brand elements.

## Tools (verify first)
FFmpeg with libass (drawtext needs an explicit `fontfile=`), yt-dlp, faster-whisper in `.venv` (`device='cpu'` if there's no CUDA), the rea-video CLI (`pip install "rea-video[ocr,asr] @ git+https://github.com/JuneYaooo/rea-video"`), and Python with numpy and av.

## Steps

1. **Collect.** `yt-dlp -o "%(uploader_id)s_%(id)s.%(ext)s" <url>` into `references/`. Rename files to `<creator>_<id>.mp4`. Probe the size, fps and duration of each.

2. **Contact sheets (whole video).** 2 fps, 8×4 tiles with timestamps:
   `ffmpeg -i in.mp4 -vf "fps=2,scale=200:-2,drawtext=fontfile=font.ttf:text='%{pts\:hms}':x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=8x4" sheet_%02d.jpg`
   Look at every sheet. Classify each video as **Before/After showcase** or **standalone**.

3. **Before/After: crop the AFTER panel only.** Find the panel box from one full-res frame and write `name|path|w:h:x:y` (FFmpeg crop order is **w:h:x:y**) to `crops.txt`. Test-render one crop of each, side by side, and check it. Then make 10×2 sheets at 420 px height from the crop. Ignore the BEFORE footage entirely.

4. **Read the sheets frame by frame** and note the 9 dimensions for each video: layout, pacing (and the first 3 s), captions (mode, fonts, sizes, colors, keyword rule, position, entrance/exit), camera movement, transitions (with times), motion graphics, color, sound, and B-roll. Zoom into specific seconds with `rea-video tiles <video> --start A --end B --every 0.1`.

5. **Measure; don't eyeball.**
   - Cuts: `ffmpeg -i in.mp4 -vf "[crop=...,]scdet=t=12" -f null -` and parse `lavfi.scd.time`. Scene detection misses soft cuts, so cross-check with the sheets.
   - Color: sample 1 fps on the AFTER crop and compute mean luma, p5/p95, std (contrast), mean saturation, shadow/mid/high RGB (bottom 15% / middle / top 15% luma), and midtone R−B warmth (`color_stats.py`).
   - Speech: faster-whisper with `word_timestamps=True, vad_filter=True` gives language, words/s, gaps over 0.3 s and the max gap (`speech.py`).
   - Audio: `rea-video --lang en decompose <video> -o out/<name>` gives voice/music stems, music BPM and key, and SFX hits with times (in `video/sound.md`). It is slow (~13 min per 20 s clip), so run 3 workers with `mkdir` lock dirs (`worker.sh`). **Do not trust its picture classification** (it tags live footage as "3D render"). Use your own eyes for that, and use it for the audio.
   - Music level: `ffmpeg -i stems/vocals.wav -af ebur128` vs `stems/music.wav` gives the voice-to-music gap in LU.

6. **Sourcing check, per item:** for each font, name the closest free (Google Fonts / OFL) match or say it needs a licence. For each SFX type, try synthesizing it in FFmpeg (whoosh = band-passed pink noise with a swell; pop = a fast downward sine chirp; click = a 30 ms high-passed noise burst; ding = 1568 Hz plus harmonics with exponential decay; riser = noise plus a rising sine with a squared envelope; impact = a low sine drop plus brown noise). Report made vs. needs-supplying.

7. **Song recommendation per reference:** one well-known popular song matching the mood, **in the same language as the voiceover**. Title and artist only.

8. **Synthesize `style.md`:** count how many references use each element. Mark 3 or more as **core** and single uses as **accent**. Write exact values: font names and px sizes at 1080 width, hex colors, caption timing (ms), position (% of height), the cut rule (pause threshold, words/s target), the grade as an FFmpeg filter chain, transition types and frequency, SFX map with dB levels, music level relative to the voice, and sourcing notes. Show it to the user and ask what to change before editing.

## Pitfalls learned
- Whisper auto-detects Nepali as Bengali, so force `language='ne'` for Nepali speakers.
- FFmpeg `drawtext` with a Windows `C:` path breaks filter parsing; copy the font next to the script and use a relative path.
- An interrupted batch leaves stale `.lock` dirs; remove only those, by name, before restarting.
