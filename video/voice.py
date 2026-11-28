"""Synthesize each beat with Kokoro (open-source TTS) and write timing.json plus narration.wav.

Usage: python voice.py <dir holding kokoro-v1.0.onnx and voices-v1.0.bin> <work dir>
"""
import hashlib, json, pathlib, sys
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from script import SCENES

VOICE, FPS, TARGET, SPEED = "af_heart", 30, 180.0, 1.03
SCENE_LEAD, SCENE_TAIL = 0.25, 0.19
# Phoneme corrections for words the engine misreads.
FIX = {"nˈɪɾeɪzˌiːn": "nˈaɪɾəzˌiːn", "nˈæləksˌoʊn": "nəlˈɑːksoʊn",
       "kˈɑːɹfəntˌænɪl": "kɑːɹfˈɛntənˌɪl", "nækˈɑːdə": "nɑːkˈɑːdɑː",
       "pˈeɪŋkɪlɚz": "pˈeɪnkˌɪlɚz", "fˈɛntɐnˌaɪl": "fˈɛntənˌɪl"}


def trim(a, rate):
    loud = np.flatnonzero(np.abs(a) > 0.004)
    pad = int(0.04 * rate)
    return a[max(0, loud[0] - pad): loud[-1] + pad]


def synth(k, cache):
    """One clip per beat, cached on disk by its phonemes so edits only redo changed lines."""
    clips, rate = [], 24000
    for _, beats in SCENES:
        for _, caption, spoken in beats:
            ph = k.tokenizer.phonemize(spoken or caption, "en-us")
            for a, b in FIX.items():
                ph = ph.replace(a, b)
            path = cache / (hashlib.sha1(f"{VOICE}|{SPEED}|{ph}".encode()).hexdigest() + ".wav")
            if not path.exists():
                audio, rate = k.create(ph, voice=VOICE, speed=SPEED, is_phonemes=True)
                sf.write(path, trim(audio, rate), rate, subtype="FLOAT")
            audio, rate = sf.read(path, dtype="float32")
            clips.append(audio)
    return clips, rate


def main(models, work):
    models, work = pathlib.Path(models), pathlib.Path(work)
    (work / "clips").mkdir(parents=True, exist_ok=True)
    k = Kokoro(str(models / "kokoro-v1.0.onnx"), str(models / "voices-v1.0.bin"))
    clips, rate = synth(k, work / "clips")
    speech = sum(len(c) for c in clips) / rate
    n = len(clips)
    gap = (TARGET - speech - (SCENE_LEAD + SCENE_TAIL) * len(SCENES)) / n
    gap = min(0.65, max(0.13, gap))     # pauses absorb the difference
    print(f"speech {speech:.1f}s over {n} beats, pause {gap:.2f}s")
    scenes, track, i = [], [], 0
    for name, beats in SCENES:
        out = []
        for j, (step, caption, _) in enumerate(beats):
            lead = SCENE_LEAD if j == 0 else 0.0
            tail = gap + (SCENE_TAIL if j == len(beats) - 1 else 0.0)
            clip = clips[i]; i += 1
            frames = round((lead + len(clip) / rate + tail) * FPS)
            samples = frames * rate // FPS
            buf = np.zeros(samples, dtype=np.float32)
            start = int(lead * rate)
            end = min(samples, start + len(clip))
            buf[start:end] = clip[: end - start]
            track.append(buf)
            out.append({"step": step, "caption": caption, "frames": frames,
                        "speech_start": start / rate, "speech_len": len(clip) / rate})
        scenes.append({"name": name, "beats": out})
    audio = np.concatenate(track)
    sf.write(work / "narration.wav", audio, rate)
    (work / "timing.json").write_text(json.dumps(scenes, indent=1))
    print("final length", round(len(audio) / rate, 2), "s,", rate, "Hz")


if __name__ == "__main__":
    main(*sys.argv[1:3])
