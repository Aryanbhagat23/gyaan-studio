"""Expressive narration with Chatterbox Multilingual (MIT licence, runs offline).

- One consistent voice for every language: Chatterbox copies the timbre of a short reference clip
  (gyaan/assets/voice_ref_female.wav, or your own recording).
- Emotion per line: calm, warm, curious, excited, dramatic, mysterious, proud, sad.
- Quality check: every generated line is transcribed with Whisper; if words are missing or the
  line was cut short, it is regenerated (up to 4 tries) and the best take is kept.
"""
import difflib
import hashlib
import os
import re

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "cache", "voice_cb")
DEFAULT_REF = os.path.join(ROOT, "gyaan", "assets", "voice_ref_female.wav")
SR = 24000

# emotion -> (exaggeration, cfg_weight).  Higher exaggeration = more expressive (and faster);
# lower cfg = slower, more deliberate delivery.
EMOTIONS = {
    "calm": (0.40, 0.50), "warm": (0.55, 0.45), "curious": (0.62, 0.42), "excited": (0.80, 0.35),
    "dramatic": (0.75, 0.30), "mysterious": (0.50, 0.32), "proud": (0.68, 0.40), "sad": (0.45, 0.35),
    "funny": (0.75, 0.40),
}

_MODEL = None
_ASR = None


def available():
    try:
        import chatterbox  # noqa: F401
        import torch  # noqa: F401
        return True
    except Exception:
        return False


def _device():
    import torch
    if torch.cuda.is_available():
        return "cuda"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def model():
    global _MODEL
    if _MODEL is None:
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        _MODEL = ChatterboxMultilingualTTS.from_pretrained(device=_device())
    return _MODEL


def asr():
    global _ASR
    if _ASR is None:
        try:
            from faster_whisper import WhisperModel
            dev = "cuda" if _device() == "cuda" else "cpu"
            _ASR = WhisperModel("small", device=dev, compute_type="float16" if dev == "cuda" else "int8")
        except Exception:
            _ASR = False
    return _ASR


def _norm(s):
    s = s.lower()
    s = re.sub(r"[^\wऀ-ॿ ]+", " ", s)
    s = s.replace("़", "")          # nukta: ज़ / ज are spelled both ways
    return re.sub(r"\s+", " ", s).strip()


_NUMWORDS = set("""zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen
seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million and""".split())


def _strip_numbers(s):
    """Whisper writes numbers as digits ('205') while scripts spell them out - ignore both."""
    s = re.sub(r"\d+", " ", s)
    s = " ".join(w for w in s.split() if w.replace("-", "") not in _NUMWORDS and not all(
        p in _NUMWORDS for p in w.split("-")))
    return re.sub(r"\s+", " ", s).strip()


def check(wav, text, lang):
    """Returns (score 0..1, transcript).  score combines overall match and whether the ending was spoken."""
    a = asr()
    if not a:
        return 1.0, ""
    segs, _ = a.transcribe(wav.astype(np.float32), language=lang, beam_size=1, vad_filter=False)
    heard = " ".join(s.text for s in segs)
    want, got = _norm(text), _norm(heard)
    if re.search(r"\d", got):
        want, got = _strip_numbers(want), _strip_numbers(got)
    if not want:
        return 1.0, heard
    overall = difflib.SequenceMatcher(None, want, got).ratio()
    # stutter / repetition: the same letter 3+ times in a row, or a word repeated back-to-back
    words = got.split()
    stutter = bool(re.search(r"(\w)\1\1", got)) and not re.search(r"(\w)\1\1", want)
    stutter = stutter or any(a == b and len(a) > 2 for a, b in zip(words, words[1:]))
    tail = want[-max(8, len(want) // 4):]
    end = difflib.SequenceMatcher(None, tail, got[-len(tail) * 2:]).ratio() if got else 0.0
    # extra sounds/words after the line ended (a common TTS artefact) also fail the check
    extra = max(0, len(got) - len(want)) / max(1, len(want))
    penalty = 1.0 - min(0.5, extra * 2.0) if extra > 0.06 else 1.0
    return (0.7 * overall + 0.3 * end) * (0.6 if stutter else 1.0) * penalty, heard


_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen " \
        "seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def _under_1000(n):
    out = []
    if n >= 100:
        out.append(_ONES[n // 100] + " hundred")
        n %= 100
        if n:
            out.append("and")
    if n >= 20:
        out.append(_TENS[n // 10] + ("-" + _ONES[n % 10] if n % 10 else ""))
    elif n or not out:
        out.append(_ONES[n])
    return " ".join(out)


def number_words(n, year=False):
    """English words for an integer; years read the natural way (1202 -> twelve hundred and two)."""
    if year and 1100 <= n <= 2099 and n % 100 != 0 and not (2000 <= n <= 2009):
        hi, lo = divmod(n, 100)
        if lo < 10:                                   # 1202 -> twelve hundred and two
            return _under_1000(hi) + " hundred and " + _under_1000(lo)
        return _under_1000(hi) + " " + _under_1000(lo)  # 1838 -> eighteen thirty-eight
    if n < 1000:
        return _under_1000(n)
    if n < 1_000_000:
        th, rest = divmod(n, 1000)
        return _under_1000(th) + " thousand" + ((" " + _under_1000(rest)) if rest else "")
    return str(n)


def speakable(text, lang):
    """What the voice should say: digits spelled out (captions keep the digits)."""
    if lang != "en":
        return text
    t = re.sub(r"\b(\d{1,4})\s*(CE|BCE|AD|BC)\b",
               lambda m: number_words(int(m.group(1)), True) + " " + ".".join(m.group(2)) + ".", text)
    t = re.sub(r"\b(?:in|year|around|by)\s+(\d{3,4})\b",
               lambda m: m.group(0).split()[0] + " " + number_words(int(m.group(1)), True), t, flags=re.I)
    t = re.sub(r"\b\d+\b", lambda m: number_words(int(m.group(0))), t)
    t = re.sub(r"(\b[A-Z]\.)\.(?!\.)", r"\1", t)        # "C.E.." -> "C.E."
    return t


def _resample(x, sr_in, sr_out=SR):
    if sr_in == sr_out:
        return x
    idx = np.linspace(0, len(x) - 1, int(len(x) * sr_out / sr_in))
    return np.interp(idx, np.arange(len(x)), x).astype(np.float32)


def say(text, lang="en", emotion="warm", ref=None, tries=4, log=None):
    """Generate one line.  Cached on disk; returns float32 mono at 24 kHz."""
    ref = ref or DEFAULT_REF
    ex, cfg = EMOTIONS.get(emotion, EMOTIONS["warm"])
    with open(ref, "rb") as fh:
        ref_id = hashlib.sha1(fh.read()).hexdigest()[:10]
    text = speakable(text, lang)
    key = hashlib.sha1(("v2|%s|%s|%s|%s" % (text, lang, emotion, ref_id)).encode()).hexdigest()[:20]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, key + ".npy")
    if os.path.exists(path):
        return np.load(path)
    import torch
    m = model()
    best, best_score = None, -1.0
    for k in range(tries):
        torch.manual_seed(1234 + k * 977)
        wav = m.generate(text, language_id=lang, audio_prompt_path=ref, exaggeration=ex, cfg_weight=cfg)
        x = wav.squeeze().detach().cpu().numpy().astype(np.float32)
        x = _resample(x, m.sr)
        x16 = _resample(x, SR, 16000)
        score, heard = check(x16, text, lang)
        if log:
            log("voice try %d: score %.2f  heard: %s" % (k + 1, score, heard[:80]))
        if score > best_score:
            best, best_score = x, score
        if score >= (0.82 if lang == "en" else 0.62):     # Whisper spells Hindi loosely
            break
    x = best
    nz = np.where(np.abs(x) > 0.012)[0]
    if len(nz):
        x = x[max(0, nz[0] - 600): nz[-1] + 1800]
    x = x / (np.abs(x).max() + 1e-6) * 0.9
    np.save(path, x)
    return x
