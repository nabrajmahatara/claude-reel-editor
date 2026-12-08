---
name: claude-reel-editor
description: Edit a raw vertical talking-head / food / vlog clip into a finished 9:16 reel. It has word-by-word mixed-script captions (Devanagari + romanized/English in one line) with caption sounds, text behind the head, zooms, title, location-pin, rating and photo-card graphics, flash transitions, ducked background music and SFX, all at the source's original quality. Starts with a setup interview (font style, colors, caption sounds, SFX, grade, music) using previews made from the user's own clip, and checks the captions with the user before rendering. Use when the user asks to edit a reel/short/TikTok from raw footage, or to set up or change their reel style.
---

# Claude reel editor

You edit a raw clip into a reel with the template in `remotion/` and the scripts in `scripts/`. The style defaults are in `style.md`, the choices offered to users are in `presets.json`, and the user's picks are saved in `prefs.json`.

## Rules (from real feedback)
- **Never lower quality.** Keep the source resolution and fps (60 stays 60). Don't denoise or sharpen. The intermediate is CRF 6, the render uses lossless PNG frames at CRF 12, and the final pass only re-encodes the audio.
- **No color grade** unless the user picked one in prefs.
- **One draft at a time.** Make the next version only when the user asks for changes. Never overwrite a delivered draft; name drafts `done/<clip>/draft-vN.mp4`.
- **Never speed up the voice.** Tighten only by cutting pauses.
- **Captions must match the speech.** Always run the caption check (step 6) and ask the user before rendering. Never guess a name or slang word silently: list it as a question.
- **The voice comes first.** Caption sounds stay well under the voice (keystrokes about -22 dBFS peak), and the music is ducked under speech. If the user says something "overlaps" the voice, lower the SFX and music before anything else.
- **Previews:** send full 1080p in parts under 20 MB (`finish.py` does this), never a 720p file.
- Don't copy anyone's footage, logos or text from reference videos; take technique only.

## Step 0: first-time setup (once per machine)
1. `python scripts/setup_check.py`. Install anything MISSING using the hints it prints. README.md has the full setup. The required tools are: FFmpeg with libass (on macOS `ffmpeg-full`, which is keg-only, so use its full path or put `/opt/homebrew/opt/ffmpeg-full/bin` on PATH), faster-whisper for word-level subtitles, yt-dlp for reference reels, Remotion, and HyperFrames (npm package `hyperframes`, installed with Remotion by `npm install` in `remotion/`).
2. `python scripts/download_assets.py` downloads every font, sound and music option (free licences, see THIRD_PARTY.md) and measures the sound peaks.

Then, in the user's video project folder (the folder they opened, not this skill folder), run `python <skill>/scripts/init_project.py`. It creates `raw/` (their clips), `done/` (drafts and notes), `references/` (reference reels) and `work/` (scratch), and never deletes or overwrites anything. Tell the user to put their clip in `raw/`. Every path below is relative to that project folder.

## Step 1: setup interview (first video, or whenever the user wants to change style)
Ask one thing at a time, show the preview, and wait for the user's number. Recommend a default each time. Save the answers to `prefs.json` (copy `prefs.example.json`).
1. **Caption language mix:** for Nepali speakers, mix scripts in ONE line (Nepali words in Devanagari, English or romanized words in Latin, e.g. "आज म खुसी chu"), not two stacked lines. Ask whether they want this or all-Devanagari or all-romanized.
2. **Font style:** once steps 2–5 below give you a rough data.json/config.json, run `python scripts/preview_options.py fonts --frames <2 frames with captions> --out work/font_options.jpg`. Send the image and ask "which number?".
3. **Keyword colors:** run `preview_options.py palettes` the same way.
4. **Caption sounds:** run `python scripts/sound_preview.py --seconds 8 --out work/sound_options`. Send the mp3s (their own voice with each pack) and ask which one, or none.
5. **Zoom in / zoom out style:** run `python scripts/preview_options.py zoom --frames <a 6 s stretch with a jump cut, e.g. 0-360> --out work/zoom_options`. Send the short clips (strong / normal / subtle / none) and ask which one. Put the pick in config.json as `"zoom": {...}` from presets.json `zoomStyles`.
6. **Motion graphics:** full (text behind the head, title slam, location pin, stars, photo cards, flash transitions), light (title, cards, flashes) or captions only (presets.json `graphics`). Show the sample stills from a draft or describe each, and only add the items they picked to config.json.
7. **Background music:** run `python scripts/sound_preview.py --music --seconds 12 --out work/music_options`. Send the mp3s (their own voice with each track, at the real edit level) and ask which number, or none. Set config.json `"bgm": "music/<name>.mp3"` (or leave `bgm` out for none).
8. **Extra SFX amount** (full / light / none), **color grade** (none is the default; warm or neutral are options), and **caption position** (default: on the chest, below the face).
9. Download is already done (fonts, SFX, caption sounds, music), so just confirm all the picks back in one line, then follow them in every edit until the user changes them.

## Step 2: look at the clip
`ffprobe` it for size, fps, duration and audio. Make a contact sheet with `python scripts/sheet.py raw/clip.mov work/sheet.jpg --every 1`. Find the shot changes (`ffmpeg -i clip -vf scdet=threshold=10 -f null -`), note any B-roll montage, and note where the face is in each shot (the captions must never cover the mouth). If the clip already has music somewhere, find where: `rea-video stems clip -o work/stems` gives vocals/music, and you can compare loudness per section with `ebur128`.

## Step 3: transcribe
`ffmpeg -i clip -vn -ac 1 -ar 16000 work/speech.wav` (or use `stems/vocals.wav` if there's music under the voice), then:
`python scripts/transcribe.py work/speech.wav --model large-v3 --lang ne --vad --out work/transcript.json`
Re-run any empty or garbled stretch with `--start/--end`, and try without `--vad`. Use about 8 GB RAM machines carefully: run one heavy job at a time.

## Step 4: write the caption script by hand
Write `work/script.json` (format in `examples/script.example.json`), with times from the raw clip:
- Correct the spelling. Use Devanagari for Nepali words and Latin for English words (Whisper often turns "मम/मोमो", "बबाल", "पछिल्लो समय" etc. into nonsense).
- **Readable pacing:** phrases of up to 2 lines with one big keyword (`k`) each, each phrase ending where the next starts. Phrases that are too short read as "too fast".
- 2–4 hero words (`kh`) only on steady talking shots. These go behind the head.

## Step 5: cut pauses, build data
- `python scripts/cut_pauses.py --video raw/clip.mov --voice work/speech.wav --out remotion/public/cut.mov --cuts work/cuts.json --skip <broll A-B> --beat <reaction start:0.5> [--grade warm]`
- `python scripts/make_data.py --script work/script.json --cuts work/cuts.json --out remotion/src/data.json`
- `cp remotion/src/config.example.json remotion/src/config.json` and fill in the following on the CUT timeline:
  - shots, using the face positions from step 2
  - cuts, which make_data prints
  - cards (crop square frames of their food or product from the B-roll into `public/cards/`)
  - title, pin, stars, flashes and shutters
  - the prefs: fonts, palette, captionPack, sfx and bgm
- `python scripts/matte.py --video remotion/public/cut.mov --data remotion/src/data.json --out remotion/public/matte`

## Step 6: caption check (always, before the full render)
`python scripts/caption_check.py --script work/script.json --transcript work/transcript*.json --out work/caption_check.md`
Send the table and ask: "Do these captions match what you said? Reply with any line numbers that are wrong." Ask specifically about names, slang, unsure words, and any "speech with no caption" ranges. Apply the fixes and re-run make_data.

## Step 7: check stills, render, finish
- Stills: from `remotion/`, run `npx remotion still src/index.jsx Draft ../work/s.png --frame=N --timeout=120000` on a hero word, a keyword, a card and the title. Check that the hero word tucks behind the hair, nothing covers the mouth, and long keywords fit the width. Then run `python scripts/clean_remotion_temp.py`, because Remotion copies `public/` to temp on every still or render and can fill the disk.
- Render (about 30 min for 60 s at 60 fps on a laptop): `npm run render` in `remotion/`, run in the background.
- Finish: `python scripts/finish.py --render remotion/out/render.mp4 --out done/<clip>/draft-v1.mp4 --preview-dir work/<clip>`. Then run `scripts/sheet.py` on the result and look at it.
- Deliver: the path, a short list of what's in it, and the preview parts. Write `done/<clip>/edit-notes.md` covering what was done, the sources and licences of the music and SFX, and how to rebuild it.

## Extra motion graphics with HyperFrames (optional)
The Remotion template draws the captions and graphics. For a one-off HTML/CSS graphic the template doesn't have (an animated list, a price tag, a map line), build it as a HyperFrames composition (`cd remotion; npx hyperframes init work/gfx`), render it (`npx hyperframes render --help` lists the formats; use a transparent WebM when you can), put the file in `remotion/public/`, and overlay it at the right time. `npx hyperframes beats <music>` finds music beats if you want cuts or pops on the beat. Run `scripts/clean_remotion_temp.py` afterwards as usual.

## Changing a draft
Re-render only what's needed: data.json for caption text or pacing, config.json for levels, graphics or fonts. Save the previous `src/` as `src_vN/` first. For a timing complaint ("too fast"), lengthen the phrases. For sound complaints, change the pack or lower the levels.

## Analysing reference videos
To derive a new style from example reels, follow `analysis/SKILL.md` (contact sheets, cut/color/speech measurement, SFX timing, and a `style.md` with core vs. accent elements).
