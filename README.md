# Gyaan Studio

**Turn a short script into an animated educational video, in English and Hindi, for free and offline.**

Gyaan Studio is a Python engine that draws flat 2D cartoon explainers (cel-style characters with ink
outlines, animated diagrams, maps and word animations), voices them in English and Hindi, adds
karaoke-style captions, music and sound effects, and exports vertical 1080×1920 videos for
YouTube Shorts and Instagram Reels.

Episodes (series *How It Started*):
1. **"The surprising story of ZERO"** (`stories/zero.yaml`)
2. **"The first photo took 8 HOURS"** (`stories/first_photo.yaml`)

## Features

- **Script to video:** a story is a small YAML file. Each *shot* picks a scene type and has narration
  lines in `en` and `hi`.
- **Two languages from one script:** each language gets its own voice, timing and captions (Devanagari is shaped correctly).
- **Cartoon characters** with blinking eyes, a mouth that moves with the voice, gestures and period costumes.
- **Scene types:** phone hook, ancient village, number confusion, early "zeros" around the world, scholar writing rules, big word,
  world-map journey (land only, no political borders), word-evolution chain, binary world, outro with a globe.
- **Karaoke captions:** the word being spoken lights up.
- **Expressive voices:** [Chatterbox Multilingual](https://huggingface.co/ResembleAI/chatterbox) (MIT, offline)
  with an emotion per line (`calm`, `warm`, `curious`, `excited`, `dramatic`, `mysterious`, `proud`, `sad`, `funny`),
  one consistent voice across English and Hindi (copied from a short reference clip, which can be your own voice),
  and an automatic check: every line is transcribed with Whisper and regenerated if words are missing.
  Kokoro-82M (fast, lighter) is used as a fallback (`engine: kokoro`).
- **Audio:** generated music and UI sounds, loudness-normalised mix.
- **Website** (Gradio): load or edit a story, check it, render both languages, watch and download.

## Quick start

```bash
python -m venv venv
venv\Scripts\activate          # Windows   (macOS/Linux: source venv/bin/activate)
python setup.py                # installs packages + voice models (Python 3.13 recommended)
python app.py                  # opens http://127.0.0.1:7862
```

On Windows you can just double-click `run_windows.bat`.

Command line:

```bash
python -m gyaan.render stories/zero.yaml --lang en hi --out output
```

## Voices

```yaml
engine: chatterbox            # or kokoro
emotion: warm                 # default for every line
voice_ref: my_voice.wav       # optional: ~10 s of clean speech to give the channel its own voice
shots:
  - scene: phone_hook
    lines:
      - en: "But zero took the whole world over a thousand years to invent."
        hi: "लेकिन ज़ीरो को बनाने में पूरी दुनिया को हज़ार साल से भी ज़्यादा लगे।"
        emotion: excited
```

With an NVIDIA graphics card, `setup.py` installs the CUDA build of PyTorch so Chatterbox runs fast.
The first render downloads the Chatterbox model (~3 GB) and the Whisper checker (~0.5 GB) once.

## Story format

```yaml
title: {en: "The surprising story of ZERO", hi: "ज़ीरो की हैरान कर देने वाली कहानी"}
series: {en: "HOW IT STARTED #1", hi: "शुरुआत कैसे हुई #1"}
voice: {en: af_heart, hi: hf_alpha}
music: curious
shots:
  - scene: phone_hook
    lines:
      - en: "Every photo, every message... runs on one number."
        hi: "आपके फ़ोन की हर फ़ोटो, हर मैसेज... एक ही नंबर पर चलता है।"
```

## Project layout

| Path | What it is |
|---|---|
| `gyaan/paint.py` | Cairo drawing helpers: ink-outlined shapes, glows, easing, Pillow text (Hindi shaping) |
| `gyaan/rig.py` | Cartoon character rig and costumes |
| `gyaan/scenes.py` | Scene types and their sound cues |
| `gyaan/audio.py` | TTS, music, sound effects, mixer |
| `gyaan/render.py` | Timeline, captions, transitions, frame rendering, ffmpeg export |
| `app.py` | Website |
| `stories/` | Story scripts |

## Credits and licences

- Voices: [Chatterbox](https://huggingface.co/ResembleAI/chatterbox) by Resemble AI (MIT; its audio carries an
  inaudible Perth watermark), [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) via kokoro-onnx (Apache-2.0).
- Line checking: [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT) with OpenAI Whisper weights (MIT).
- Fonts: Baloo 2, Inter, Anton, Noto Sans Devanagari from Google Fonts (SIL Open Font License).
- Map outlines: [Natural Earth](https://www.naturalearthdata.com/) 1:110m (public domain).
- Built with AI-assisted development (Claude Code).
