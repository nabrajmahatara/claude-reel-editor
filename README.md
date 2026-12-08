# claude-reel-editor

A Claude Code skill that edits a raw talking-head clip into a vertical reel (9:16). It produces:

- word-by-word captions in mixed Devanagari and Latin script (it works for any language Whisper knows)
- keyword pops, and text behind the head
- zoom punch-ins
- photo cards, a location pin and stars
- caption sounds (typing, pops and others), SFX and background music
- original quality: no forced grade, source fps, CRF 12

The first time you use it, Claude **interviews you** about your style: fonts, caption colors, caption sounds, SFX amount, color grade and music. For each question it **shows you previews** (a font grid image, a palette grid, and short audio clips of your own voice with each caption-sound pack). Your answers are saved to `prefs.json`. Before every render it **asks you to check that the captions match the spoken words**.

```
raw clip ──► transcribe (Whisper large-v3) ──► caption check with you ──► cut pauses
        ──► Remotion template (captions, zooms, graphics, sound) ──► loudness finish ──► draft-v1.mp4
```

---

## 1. Install the tools

| Tool | What it's for | Windows | macOS |
|---|---|---|---|
| **FFmpeg with libass** (full build) | cutting, loudness, subtitles, previews | `winget install Gyan.FFmpeg` (the full build includes libass) | `brew install ffmpeg-full`, then put it on PATH (see below) |
| **Python 3.10–3.12** | scripts, faster-whisper | `winget install Python.Python.3.12` | `brew install python@3.12` |
| **faster-whisper** | word-level subtitles (installed in step 3) | `pip install -r requirements.txt` | same |
| **yt-dlp** | downloading reference reels | `winget install yt-dlp.yt-dlp` | `brew install yt-dlp` |
| **Node.js 18+** | Remotion and HyperFrames | `winget install OpenJS.NodeJS.LTS` | `brew install node` |
| **Remotion** | the video template (installed in step 4) | `cd remotion; npm install` | same |
| **HyperFrames** (npm package `hyperframes`) | HTML motion-graphics renderer (installed in step 4) | `cd remotion; npm install` | same |
| Git | getting the skill | `winget install Git.Git` | `brew install git` |

**macOS note:** Homebrew's plain `ffmpeg` has no libass, so install `ffmpeg-full` instead. It is "keg-only", which means it doesn't go on PATH by itself. Add it once (Apple Silicon path shown; Intel Macs use `/usr/local/opt/ffmpeg-full/bin`):

```bash
echo 'export PATH="/opt/homebrew/opt/ffmpeg-full/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
which ffmpeg     # should print /opt/homebrew/opt/ffmpeg-full/bin/ffmpeg
```

Open a new terminal afterwards so the tools are on PATH.

## 2. Get the skill

```powershell
git clone https://github.com/<your-user>/claude-reel-editor.git
cd claude-reel-editor
```

## 3. Python environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1        # macOS: source .venv/bin/activate
pip install -r requirements.txt
```

The first transcription downloads the Whisper large-v3 model (~3 GB). The first cutout downloads the rembg model (~170 MB).

## 4. Remotion and HyperFrames

```powershell
cd remotion
npm install
cd ..
```

## 5. Download fonts, SFX and music

```powershell
python scripts/download_assets.py
```

This puts the Google Fonts (OFL) and the Mixkit sounds into `remotion/public/`. They are free to use in your videos but are **not** stored in the repository (see [THIRD_PARTY.md](THIRD_PARTY.md)).

## 6. Check everything

```powershell
python scripts/setup_check.py
```

Every line should say OK.

## 7. Install it as a Claude Code skill

Copy or link the folder into your skills folder:

```powershell
# Windows: personal skills
New-Item -ItemType Junction -Path "$HOME\.claude\skills\claude-reel-editor" -Target (Resolve-Path .)
```

```bash
# macOS / Linux
ln -s "$(pwd)" ~/.claude/skills/claude-reel-editor
```

Restart Claude Code. The skill shows up as **claude-reel-editor**.

### Other agents (same folder, same SKILL.md)

The skill follows the open Agent Skills format, so it also works in agents that run commands on your computer:

- **Codex CLI / Codex app (OpenAI):** link the folder into `~/.agents/skills/` (or `.agents/skills/` inside your video project), restart Codex, then type `$claude-reel-editor` or just ask it to edit a reel.
- **Gemini CLI:** link the folder into `~/.gemini/skills/` (or run `gemini skills link <path>`). Skills may need to be turned on in Gemini CLI settings (experimental). Check with `/skills list`.

The ChatGPT and Gemini **websites** can't run it: they can't use FFmpeg, Python or Remotion on your machine.

---

## Using it

Make a folder for your videos (e.g. `Videos/reels`), open Claude Code there, and set it up once:

```powershell
python "$HOME\.claude\skills\claude-reel-editor\scripts\init_project.py"
```

This creates the project folders (Claude also does it by itself the first time you use the skill):

```
reels/
├── raw/          your raw clips go here
├── done/         finished drafts: done/<clip>/draft-v1.mp4, draft-v2.mp4 ... + edit notes
├── references/   reference reels (yt-dlp) for style analysis
└── work/         scratch: transcripts, caption scripts, previews
```

Put your clip in `raw/`, e.g. `raw/clip.mov`, and say:

> Edit raw/clip.mov into a reel with the claude-reel-editor skill.

On the first run Claude will:

1. **Set up your style.** It asks one question at a time and shows a preview for each:
   - caption script (Devanagari + Latin, Latin only, or native only)
   - font set: poster, clean, rounded, condensed or modern. You get a grid image of each, rendered on a frame of **your** video.
   - caption colors: pop, warm, neon, mono or white, as a palette grid
   - caption sounds: typing, pops, bubbles, clicks, keywords only, or none. You get short audio clips of your own voice with each pack.
   - zoom in / zoom out style: strong, normal, subtle or none. You get short video clips of each.
   - motion graphics: full (text behind the head, title, location pin, stars, photo cards, flash transitions), light, or captions only
   - extra SFX: full, light or none
   - color grade: none (the default), warm or neutral
   - background music: four free tracks or none. You get short clips of your own voice with each track.
   - caption position

   Your answers go into `prefs.json`. Next time Claude reuses them; say "change my style" to redo them.
2. **Transcribe** the clip and write the caption script.
3. **Caption check:** you get a table of each caption next to what Whisper heard, with uncertain words flagged. Fix any word (e.g. "it's पछिल्लो समय, not पहिलो पटक") and Claude updates the script. Nothing is rendered until you say the captions match.
4. **Render one draft** (`done/<name>/draft-v1.mp4`) plus 1080p preview parts and edit notes.
5. **Revise on request:** "captions too fast", "lower the music", "different sounds" and so on produce `draft-v2`. Drafts are never overwritten.

### Running the scripts yourself

| Command | What it does |
|---|---|
| `python scripts/sheet.py raw/clip.mov work/sheet.jpg --every 1` | contact sheet of the clip |
| `python scripts/transcribe.py work/speech.wav --lang ne --vad --out work/transcript.json` | Whisper word times |
| `python scripts/cut_pauses.py --video raw/clip.mov --out remotion/public/cut.mov --cuts work/cuts.json --dry` | lists the pauses it would cut (drop `--dry` to cut) |
| `python scripts/make_data.py --script work/script.json --cuts work/cuts.json --out remotion/src/data.json` | builds the caption/timing data |
| `python scripts/caption_check.py --script work/script.json --transcript work/transcript.json --out work/caption_check.md` | caption vs. heard table |
| `python scripts/preview_options.py fonts --frames 100,460 --out work/font_options.jpg` | font set grid (`palettes` for colors) |
| `python scripts/sound_preview.py --seconds 8 --out work/sound_options` | one audio clip per caption-sound pack |
| `python scripts/matte.py --video remotion/public/cut.mov --data remotion/src/data.json --out remotion/public/matte` | person cutouts for text behind the head |
| `cd remotion; npm run render` | renders `remotion/out/render.mp4` |
| `python scripts/finish.py --render remotion/out/render.mp4 --out done/clip/draft-v1.mp4 --preview-dir work/clip` | -14 LUFS loudness and preview parts |
| `python scripts/clean_remotion_temp.py` | deletes Remotion's temp copies (they fill the disk) |

See [SKILL.md](SKILL.md) for the full workflow, [style.md](style.md) for the default style, and `examples/` for a sample caption script.

---

## Publishing your copy on GitHub

```powershell
cd claude-reel-editor
git init
git add .
git commit -m "claude-reel-editor skill"
gh repo create claude-reel-editor --public --source . --push
```

Without the GitHub CLI: create an empty repository on github.com, then run:

```powershell
git remote add origin https://github.com/<your-user>/claude-reel-editor.git
git branch -M main
git push -u origin main
```

`.gitignore` already keeps out footage, renders, downloaded fonts and sounds, `prefs.json`, `node_modules` and `.venv`. Run `git status` before your first commit to make sure no video files are listed.

## Notes and limits

- On 8 GB of RAM, run one heavy job at a time (Whisper, cutouts or render).
- Remotion copies `public/` to your temp folder on every render. Run `scripts/clean_remotion_temp.py` afterwards.
- Whisper can mishear names and slang, which is why the caption check exists.
- Remotion is free for individuals and small teams. See its licence.

## Licence

MIT for the code in this repository (see [LICENSE](LICENSE)). The fonts, sounds and models keep their own licences ([THIRD_PARTY.md](THIRD_PARTY.md)).
