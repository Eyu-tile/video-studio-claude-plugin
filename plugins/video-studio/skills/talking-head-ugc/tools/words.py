"""Word timestamps for a clip with faster-whisper.

Usage: python3 words.py <clip.mp4> <out_words.json>
Model: $WHISPER_MODEL (a local CTranslate2 folder or a name like "small.en"; default "small.en").
Writes [[start, end, word], ...] and prints the segments.
"""
import json, os, subprocess, sys, wave

import numpy as np
from faster_whisper import WhisperModel

src, out = sys.argv[1], sys.argv[2]
wav = out + ".wav"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-ac", "1", "-ar", "16000", wav], check=True)
model = WhisperModel(os.environ.get("WHISPER_MODEL", "small.en"), compute_type="int8", cpu_threads=4)
w = wave.open(wav)
audio = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
segs, _ = model.transcribe(audio, word_timestamps=True)
words = []
for s in segs:
    print(f"[{s.start:.2f}-{s.end:.2f}] {s.text}")
    words += [(round(float(x.start), 2), round(float(x.end), 2), x.word.strip()) for x in s.words]
json.dump(words, open(out, "w"))
