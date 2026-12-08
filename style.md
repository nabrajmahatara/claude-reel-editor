# Reel style (v2)

This style was distilled from 16 reference reels and then refined through real client feedback. Values marked *(pref)* come from `prefs.json` and the setup interview.

Format: 9:16, 1080×1920, at the **source fps** (60 stays 60). For a talking head with voice to camera, use B-roll cutaways.

## 1. Pacing
- Cut voice pauses over 0.30 s down to about 0.18 s of air (`cut_pauses.py`). Skip cuts that would remove less than 0.20 s, because tiny jump cuts look worse than the pause.
- Keep reaction beats (tasting, laughing) at 0.45–0.7 s. Never cut inside a B-roll montage.
- **Never speed up the voice.**
- The picture changes every 2–3 s: a shot change, or a zoom flip between 1.00× and 1.12× at phrase starts and on every jump cut, which hides the cut.
- Hook: the first word is a big hero keyword at frame 1, with a visual change by about 1.5 s.

## 2. Captions
- **Word by word**, synced to Whisper word times, in **one mixed-script line** *(pref)*: Nepali words in Devanagari and English or romanized words in Latin (e.g. "आज हामी नयाँ **मोमो** पसल try गर्दैछौं").
- **Phrases:** up to 2 lines, about 3–7 words, **one big keyword each**, shown until the next phrase starts. Short phrases read as "too fast".
- **Two tiers** *(pref: font set)*. The default is "poster":

| tier | font | size | color |
|---|---|---|---|
| small words | Montserrat Bold (Latin) / Hind Bold (Devanagari) | 64 px | white, soft shadow (0 3 8 px, 65% black) |
| keyword | Anton (Latin, UPPERCASE) / Yatra One (Devanagari) | 150 px (shrinks for long words) | palette color + 26 px glow, thin dark stroke |
| hero (behind head) | the same big font | 240–260 px | palette color + glow |

- **Palette** *(pref)*: the default is pop (#FFD23F, #2E9BFF, #FF6B9E, #3DFF8A, #FF8A1F), rotating per keyword. Avoid dark red on dark clothes.
- **Entrance:** small words take 0.14 s (scale 85→100%, fade, blur 6→0). Keywords take 0.2 s (scale 60→108→100%). A phrase fades out over 0.15 s.
- **Position:** on the chest, below the face (55–60% height) for close shots. For wide shots, put it between the sign and the head (about 40%). It must never cover the mouth.
- **Text behind the subject:** 2–4 hero words per video on steady talking shots, placed just above the hairline so the bottom of the letters tucks behind the hair (rembg cutout), with a zoom pulse of 1.00→1.07→1.00 over 0.45 s.

## 3. Color
- **The default is no grade:** keep the original colors and sharpness *(pref)*.
- The options are warm cinematic and clean neutral (`presets.json` grades, applied by `cut_pauses.py --grade`). Never denoise faces.

## 4. Transitions and camera
- Hard cuts by default. Use a white flash (6 frames) going into B-roll and a warm light leak (10 frames) coming out of it. Each flash lands on the cut.
- Talking takes get a slow +3.5% push inside each take. B-roll gets a Ken Burns 1.00→1.08 move.

## 5. Graphics (only where they help)
- **Title slam** over the B-roll: two words, big font, with an overshoot pop and a trailer impact SFX.
- **Location pin pill** (white, with a red pin) when the place first appears.
- **5 stars** popping in when they say it's great ("बबाल", "amazing"), with coins and a sparkle SFX.
- **Photo cards** (a rounded square crop of their own food or product, white border, tilted) when a dish is named, about 0.8 s each, at the top.
- A card and the stars must never overlap in time.

## 6. Sound
- **Voice:** final loudness -14 LUFS integrated, true peak -1.5 dB (two-pass, `finish.py`).
- **Caption sounds** *(pref: pack)*. The default is **typing**:
  - small words get one or two keyboard taps at a -22 dBFS peak
  - keywords get a typewriter strike at -17
  - hero words get a strike at -14 plus a whoosh at -18, 0.5 s before
  - in busy endings, use one tap per word (`singleKeyAfter`)
- **Extra SFX** *(pref: full/light/none)*: whooshes into flashes, a camera shutter on B-roll cuts, a pop on cards, coins and a sparkle on the stars, and a ding on the big reaction.
- **Music** *(pref)*: a free Mixkit track at -18 dB, ducked a further 5 dB under speech. Turn it off where the clip already has music (B-roll montage). Fade in over 0.5 s and out over 1.5 s.
- If the user says anything "overlaps" the voice, lower the SFX and music first.

## 7. Delivery
- Render with lossless PNG frames at CRF 12, slow preset, yuv420p.
- Make one draft at a time, `draft-vN`, and never overwrite a delivered draft.
- Previews are 1080p, split into parts under 20 MB.
