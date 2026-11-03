"""Narration that follows its punctuation.

The series voice (festival, cmu_us_slt_arctic_hts) reads a line straight
through: it leaves 50-85 ms at a comma and often nothing at a full stop, and
a line synthesised on its own ends on a falling pitch even when the sentence
carries on in the next caption. Both made episode 02 sound recited.

So the narrator here speaks whole sentences and rests where the text says:

1. Consecutive cues are grouped into sentences (a group ends at . ? ! or the
   end of a scene) and each sentence is synthesised once, so its intonation
   runs across caption breaks.
2. festival reports where every word starts and ends. At each punctuation
   mark the gap between the two words is replaced by a rest of the length in
   REST, so a comma is a breath, a colon a beat, a full stop a full stop.
3. The sentence is cut back into its cues at word boundaries. The rest after
   a cue's last word becomes that boundary's pause on the timeline, so
   picture and captions stay locked to the voice.

Between sentences the rest comes from the closing punctuation too, with
SCENE_BREATH added when a new scene begins.

A recorded take in assets/audio/narration/human/<cue>.wav still wins, as in
episode 01; its pause before it is then the punctuation rest.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from gsv.narration import SR, read, write

# rest after a mark, seconds (at the series rate, 1.2x)
REST = {",": 0.22, ";": 0.30, ":": 0.32, "—": 0.32, "…": 0.50, ".": 0.45, "!": 0.45, "?": 0.50}
NO_MARK = 0.06  # between words with no punctuation: festival's own joins are kept
SCENE_BREATH = 0.25  # added before the first line of a new scene
FIRST = 0.33  # before the opening line (episode 01's first-line offset)
TAIL = 0.03  # kept after a word's measured end, so final consonants are not clipped
VERSION = "punct-v2"  # part of every cache key

_MARK = re.compile(r"([,;:—…\.!\?]+)[\"')\]]*$")


def mark(token: str) -> str:
    """The punctuation a token ends with ('' if none): 'falling,' -> ','; 'up?' -> '?'."""
    m = _MARK.search(token)
    if not m:
        return ""
    s = m.group(1)
    return "…" if "…" in s or "..." in s else s[-1]


def tokenize(text: str) -> list[str]:
    """Whitespace tokens; a mark standing alone ('out — yet') joins the word before it."""
    out: list[str] = []
    for tok in text.split():
        if out and not letters(tok):
            out[-1] += tok
        else:
            out.append(tok)
    return out


def letters(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def festival_words(text: str, rate: float, wav: Path) -> list[tuple[str, float, float]]:
    """Synthesise `text`; return its words as (name, start s, end s)."""
    esc = text.replace("\\", " ").replace('"', '\\"')
    scm = f"""(voice_cmu_us_slt_arctic_hts)
(set! hts_engine_params (append hts_engine_params (list '("-r" {rate}))))
(set! utt (utt.synth (Utterance Text "{esc}")))
(utt.save.wave utt "{wav}" 'riff)
(mapcar (lambda (w) (format t "W\\t%s\\t%s\\t%s\\n" (item.name w) (item.feat w "word_start") (item.feat w "word_end"))) (utt.relation.items utt 'Word))
"""
    with tempfile.NamedTemporaryFile("w", suffix=".scm", delete=False) as f:
        f.write(scm)
    out = subprocess.run(
        ["festival", "-b", f.name], capture_output=True, text=True, check=True
    ).stdout
    Path(f.name).unlink()
    words = []
    for ln in out.splitlines():
        p = ln.split("\t")
        if len(p) == 4 and p[0] == "W" and letters(p[1]):
            words.append((p[1], float(p[2]), float(p[3])))
    return words


def align(tokens: list[str], words: list[tuple[str, float, float]]) -> list[tuple[float, float]]:
    """(start, end) of each text token, from festival's words. A token can be
    several words ('sixty-nine' -> sixty, nine); letters must match exactly."""
    spans, k = [], 0
    for tok in tokens:
        want, got, start = letters(tok), "", None
        while k < len(words) and len(got) < len(want):
            if start is None:
                start = words[k][1]
            got += letters(words[k][0])
            end = words[k][2]
            k += 1
        if got != want:
            raise ValueError(f"festival read {got!r} where the script says {tok!r}")
        spans.append((start, end))
    return spans


def resample(a: np.ndarray, sr: int, tmp: Path) -> np.ndarray:
    raw, res = tmp / "in.wav", tmp / "out.wav"
    write_at(raw, a, sr)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-ac", "1", "-ar", str(SR),
         "-af", "aresample=resampler=soxr", str(res)],
        check=True,
    )
    return read(res)


def write_at(path: Path, a: np.ndarray, sr: int) -> None:
    import wave

    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())


def read_any(path: Path) -> tuple[np.ndarray, int]:
    import wave

    with wave.open(str(path)) as w:
        sr = w.getframerate()
        a = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32767
        if w.getnchannels() > 1:
            a = a.reshape(-1, w.getnchannels()).mean(axis=1)
    return a, sr


def sentences(cues: list[dict]) -> list[list[int]]:
    """Indices of cues, grouped into sentences: a group closes after a cue whose
    text ends in . ? ! (or …), and before a new scene."""
    groups, cur = [], []
    for i, c in enumerate(cues):
        if cur and c["scene"] != cues[cur[-1]]["scene"]:
            groups.append(cur)
            cur = []
        cur.append(i)
        if mark(c["_text"]) in ".?!…":
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def speak_group(
    texts: list[str], rate: float, tmp: Path
) -> tuple[list[np.ndarray], list[float], list[list[float]]]:
    """One sentence, spoken once. Returns each cue's audio (48 kHz) and the rest
    that follows each cue inside the sentence (the last is unused)."""
    tokens_per = [tokenize(t) for t in texts]
    tokens = [tok for ts in tokens_per for tok in ts]
    wav = tmp / "s.wav"
    # festival hears dashes and ellipses as commas; the rests come from REST
    said = " ".join(" ".join(ts) for ts in tokens_per).replace("—", ",").replace("…", ",")
    words = festival_words(said, rate, wav)
    a, sr = read_any(wav)
    spans = align(tokens, words)
    # rebuild: each word's sound; where the text has a mark, festival's gap is
    # replaced by the rest the mark asks for; elsewhere festival's join is kept as is
    cue_audio, rests, starts = [], [], []
    fade = max(1, int(0.004 * sr))  # 4 ms at every splice, so no cut clicks
    ramp_in = np.linspace(0.0, 1.0, fade)
    t_i = 0
    for ts in tokens_per:
        parts = []
        word_at: list[float] = []  # each spoken word's start, seconds into the cue
        after_cut = True  # the cue's first word starts at a cut
        for j, tok in enumerate(ts):
            s, e = spans[t_i]
            m = mark(tok)
            last_of_cue = j == len(ts) - 1
            if m or last_of_cue:  # a rest or a cut follows: keep a short tail
                piece = a[int(s * sr) : int((e + TAIL) * sr)].copy()
                piece[-fade:] *= ramp_in[::-1][-len(piece[-fade:]) :]
            else:  # run straight on to the next word, through festival's own join
                piece = a[int(s * sr) : int(spans[t_i + 1][0] * sr)].copy()
            if after_cut:
                piece[:fade] *= ramp_in[: len(piece[:fade])]
            word_at.append(round(sum(len(x) for x in parts) / sr, 3))
            parts.append(piece)
            after_cut = bool(m or last_of_cue)
            if m and not last_of_cue:
                parts.append(np.zeros(int(REST[m] * sr)))
            t_i += 1
        cue_audio.append(np.concatenate(parts))
        rests.append(REST.get(mark(ts[-1]), NO_MARK))
        starts.append(word_at)
    return [resample(x, sr, tmp) for x in cue_audio], rests, starts


KOKORO_DIR = Path(__file__).resolve().parents[4] / ".cache" / "kokoro"  # apps/video/.cache/kokoro
KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
_kokoro = None


def kokoro():
    """Kokoro-82M (Apache-2.0), run locally through kokoro-onnx. The model files
    are fetched once from the kokoro-onnx GitHub release into apps/video/.cache."""
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro

        KOKORO_DIR.mkdir(parents=True, exist_ok=True)
        for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
            if not (KOKORO_DIR / f).exists():
                subprocess.run(["curl", "-sSLf", "-o", str(KOKORO_DIR / f), KOKORO_URL + f], check=True)
        _kokoro = Kokoro(str(KOKORO_DIR / "kokoro-v1.0.onnx"), str(KOKORO_DIR / "voices-v1.0.bin"))
    return _kokoro


def trim(a: np.ndarray, sr: int, keep: float = 0.03) -> np.ndarray:
    """Cut leading and trailing silence, keeping a short margin."""
    loud = np.flatnonzero(np.abs(a) > 0.01)
    if not len(loud):
        return a
    k = int(keep * sr)
    return a[max(0, loud[0] - k) : loud[-1] + k]


def speak_group_kokoro(
    texts: list[str], v: dict, tmp: Path
) -> tuple[list[np.ndarray], list[float], list[list[float]]]:
    """The neural narrator. Each cue is spoken on its own (Kokoro phrases a
    sentence naturally inside a line and reports no word times), so a cue's
    audio starts and ends exactly at the cue. Word starts, used only to light
    caption words, are spread by letter count across the spoken line."""
    k = kokoro()
    lang = v.get("lang") or ("en-gb" if v["voice"].startswith("b") else "en-us")
    cue_audio, rests, starts = [], [], []
    for t in texts:
        a, sr = k.create(t.replace("—", ","), voice=v["voice"], speed=v.get("speed", 1.0), lang=lang)
        a = trim(np.asarray(a, float), sr)
        fade = int(0.004 * sr)
        a[:fade] *= np.linspace(0, 1, fade)
        a[-fade:] *= np.linspace(1, 0, fade)
        toks = tokenize(t)
        sizes = [max(1, len(letters(x))) + 1 for x in toks]
        dur = len(a) / sr
        acc, at = 0, []
        for n in sizes:
            at.append(round(dur * acc / sum(sizes), 3))
            acc += n
        cue_audio.append(resample(a, sr, tmp))
        rests.append(REST.get(mark(toks[-1]), NO_MARK))
        starts.append(at)
    return cue_audio, rests, starts


def build(script: dict, audio_dir: Path) -> tuple[dict[str, dict], dict[str, float]]:
    """cue id -> {path, seconds, source}, and cue id -> pause before it (s)."""
    v = script["voice"]
    rate = v.get("rate")
    cues = script["cues"]
    for c in cues:
        c["_text"] = c.get("speak") or c["caption"].replace("**", "")
    human = audio_dir / "human"
    audio_dir.mkdir(parents=True, exist_ok=True)
    nar: dict[str, dict] = {}
    pause: dict[str, float] = {}
    for gi, group in enumerate(sentences(cues)):
        texts = [cues[i]["_text"] for i in group]
        neural = v.get("engine") == "kokoro"
        tag = f"kokoro|{v['voice']}|{v.get('speed', 1.0)}" if neural else f"{VERSION}|{rate}"
        key = hashlib.sha256(f"{tag}|{'|'.join(texts)}".encode()).hexdigest()[:10]
        paths = [audio_dir / f"{cues[i]['id']}-{key}.wav" for i in group]
        rests_file = audio_dir / f"{cues[group[0]]['id']}-{key}.rests.json"
        fresh = rests_file.exists() and isinstance(json.loads(rests_file.read_text()), dict)
        if not (all(p.exists() for p in paths) and fresh):
            for i in group:
                for old in audio_dir.glob(f"{cues[i]['id']}-*"):
                    old.unlink()
            with tempfile.TemporaryDirectory() as td:
                if neural:
                    audio, rests, starts = speak_group_kokoro(texts, v, Path(td))
                else:
                    audio, rests, starts = speak_group(texts, rate, Path(td))
            for p, x in zip(paths, audio, strict=True):
                write(p, x)
            rests_file.write_text(json.dumps({"rests": rests, "word_starts": starts}))
        saved = json.loads(rests_file.read_text())
        rests, starts = saved["rests"], saved["word_starts"]
        for k, i in enumerate(group):
            c = cues[i]
            h = human / f"{c['id']}.wav"
            path = h if h.exists() else paths[k]
            x = read(path)
            nar[c["id"]] = {
                "path": str(path),
                "seconds": round(len(x) / SR, 4),
                "source": "human" if h.exists() else (
                    f"kokoro-82m {v['voice']}, line-level, punctuation rests" if neural
                    else "festival cmu_us_slt_arctic_hts, sentence-level, punctuation rests"),
                "word_starts": [] if h.exists() else starts[k],
            }
            if i == 0:
                pause[c["id"]] = FIRST
            elif k > 0:  # inside a sentence: the rest its punctuation asked for
                pause[c["id"]] = round(rests[k - 1] * v.get("rest_scale", 1.0), 3)
            else:  # a new sentence: the closing mark of the last one, and a breath at a scene change
                prev = cues[i - 1]
                p = REST.get(mark(prev["_text"]), NO_MARK)
                pause[c["id"]] = round((p + (SCENE_BREATH if prev["scene"] != c["scene"] else 0.0)) * v.get("rest_scale", 1.0), 3)
    for c in cues:
        del c["_text"]
    return nar, pause
