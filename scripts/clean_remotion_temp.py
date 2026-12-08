"""Remotion copies the whole public/ folder (big video files!) into the system temp folder on
EVERY render and still, and does not always delete it. On a small drive this fills the disk
(ENOSPC errors). Run this after rendering. It only deletes Remotion's own temp asset folders.

Usage:  python scripts/clean_remotion_temp.py
"""
import shutil, tempfile
from pathlib import Path

freed = 0
for d in Path(tempfile.gettempdir()).glob("remotion-v*-assets*"):
    if d.is_dir():
        freed += sum(f.stat().st_size for f in d.rglob("*") if f.is_file())
        shutil.rmtree(d, ignore_errors=True)
print(f"freed {freed / 1e9:.1f} GB")
