"""Download the fonts, sound effects and background music the template uses, trim the sounds,
and measure each sound's peak so levels in config.json can be written as target peaks.

Fonts: Google Fonts (SIL Open Font License). Sounds and music: Mixkit (Mixkit Free License:
free to use in videos, no attribution; do not redistribute the files themselves, so they are
downloaded here rather than committed to git).

Usage:  python scripts/download_assets.py [--public remotion/public]
"""
import argparse, json, re, subprocess, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GF = "https://github.com/google/fonts/raw/main/ofl/"
FONTS = {  # file name -> path in github.com/google/fonts
    "Montserrat.ttf": "montserrat/Montserrat%5Bwght%5D.ttf",   # small Latin
    "Hind-Bold.ttf": "hind/Hind-Bold.ttf",                     # small Devanagari
    "Anton.ttf": "anton/Anton-Regular.ttf",                    # big Latin
    "YatraOne.ttf": "yatraone/YatraOne-Regular.ttf",           # big Devanagari
    # alternative sets (swap them in config.json "fonts" if you prefer)
    "Baloo2.ttf": "baloo2/Baloo2%5Bwght%5D.ttf",
    "Mukta-ExtraBold.ttf": "mukta/Mukta-ExtraBold.ttf",
    "Teko.ttf": "teko/Teko%5Bwght%5D.ttf",
    "Poppins-SemiBold.ttf": "poppins/Poppins-SemiBold.ttf",
    "Poppins-ExtraBold.ttf": "poppins/Poppins-ExtraBold.ttf",
}
MIX = "https://assets.mixkit.co/active_storage/sfx/{0}/{0}-preview.mp3"
# name -> (mixkit id, max length s, fade-out start s)
SFX = {
    "type_hard": (1119, 0.3, 0.2), "type_soft": (1125, 0.3, 0.2),
    "whoosh_fast": (1490, 1.4, 0.8), "whoosh_air": (1489, 1.4, 0.8), "whoosh_sparkle": (2350, 1.4, 0.9),
    "impact_whoosh": (2903, 1.4, 0.8), "trailer_whoosh_impact": (2918, 2.0, 1.4),
    "pop_bubble": (2357, 0.5, 0.3), "pop_dry": (2356, 0.5, 0.3), "pop_hard": (2364, 0.5, 0.3),
    "camera_shutter": (1133, 0.6, 0.4), "coin": (216, 0.6, 0.4), "sparkle": (2350, 1.4, 0.9),
    "ding_positive": (265, 1.2, 0.7),
    # caption sound packs (see presets.json "captionSounds")
    "pop_long": (2358, 0.5, 0.3), "click_tone": (2568, 0.3, 0.2), "click_box": (1120, 0.3, 0.2),
    "click_bubble": (1124, 0.3, 0.2), "click_tech": (3124, 0.4, 0.3),
}
TYPING = 2531                                          # "Typing on a laptop keyboard": 4 single keystrokes are cut from it
KEY_SLICES = [0.105, 0.212, 0.328, 0.490]
BGM = {  # Mixkit Free License music
    "sweet_september": 282, "hip_hop_02": 738, "like_a_loop_machine": 876, "pop_track_03": 729,
}
UA = {"User-Agent": "Mozilla/5.0"}


def get(url, dest):
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        dest.write_bytes(r.read())
    print("  got", dest.name)


def ff(*a):
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *a], check=True)


def peak(f):
    out = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(f), "-af",
                          "astats=measure_overall=Peak_level:measure_perchannel=none", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.findall(r"Peak level dB: (-?[\d.]+|-inf)", out)
    return round(float(m[-1]), 1) if m and m[-1] != "-inf" else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--public", default=str(ROOT / "remotion" / "public"))
    a = ap.parse_args()
    pub = Path(a.public); raw = ROOT / "assets_src"
    print("fonts"); [get(GF + p, pub / "fonts" / n) for n, p in FONTS.items()]
    print("sfx"); (pub / "sfx").mkdir(parents=True, exist_ok=True)
    for n, (i, L, S) in SFX.items():
        src = raw / f"{n}.mp3"; get(MIX.format(i), src)
        ff("-i", str(src), "-af", f"silenceremove=start_periods=1:start_threshold=-45dB,atrim=0:{L},afade=t=out:st={S}:d={L - S:.2f},aresample=48000",
           str(pub / "sfx" / f"{n}.wav"))
    src = raw / "typing_laptop.mp3"; get(MIX.format(TYPING), src)
    for k, s in enumerate(KEY_SLICES, 1):
        ff("-ss", str(s), "-t", "0.07", "-i", str(src), "-af", "afade=t=out:st=0.05:d=0.02,aresample=48000", str(pub / "sfx" / f"key{k}.wav"))
    print("music")  # every track, so the user can pick by listening (sound_preview.py --music)
    for name, i in BGM.items():
        get(f"https://assets.mixkit.co/music/{i}/{i}.mp3", pub / "music" / f"{name}.mp3")
    peaks = {p.stem: peak(p) for p in sorted((pub / "sfx").glob("*.wav"))}
    (ROOT / "remotion" / "src" / "sfx_peaks.json").write_text(json.dumps(peaks, indent=1))
    print("peaks written to remotion/src/sfx_peaks.json:", peaks)


if __name__ == "__main__":
    main()
