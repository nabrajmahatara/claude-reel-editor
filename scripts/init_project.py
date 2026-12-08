"""Create the project folders the skill works in (safe to run again: never deletes or overwrites).

  raw/         put your raw clips here
  done/        finished drafts (draft-v1.mp4, draft-v2.mp4 ...) and edit notes
  references/  reference reels (downloaded with yt-dlp) for style analysis
  work/        scratch files: transcripts, caption scripts, previews

Usage:  python scripts/init_project.py [project folder]     (default: the current folder)
"""
import sys
from pathlib import Path

FOLDERS = {
    "raw": "Put your raw clips here (e.g. raw/my-video.mov). They are never changed.",
    "done": "Finished drafts go here: done/<clip>/draft-v1.mp4, draft-v2.mp4 ... plus edit-notes.md. Drafts are never overwritten.",
    "references": "Reference reels for style analysis. Download with: yt-dlp -o \"%(uploader_id)s_%(id)s.%(ext)s\" <url>",
    "work": "Scratch files: transcripts, caption scripts, cut lists, previews. Safe to clean after a video is delivered.",
}

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
for name, note in FOLDERS.items():
    d = root / name
    made = not d.exists()
    d.mkdir(parents=True, exist_ok=True)
    readme = d / "README.txt"
    if not readme.exists():
        readme.write_text(note + "\n", encoding="utf-8")
    print(("created " if made else "exists  ") + str(d))
print("project folders ready in", root)
