"""Word-level Russian transcription: silero VAD segments -> GigaAM v2 CTC (sherpa-onnx), char timestamps -> words.
usage: tr.py audio16k.wav out.json"""
import json, os, sys
import numpy as np, soundfile as sf, sherpa_onnx
D = os.path.dirname(os.path.abspath(__file__)); M = os.path.join(D, "sherpa-onnx-nemo-ctc-giga-am-v2-russian-2025-04-19")
rec = sherpa_onnx.OfflineRecognizer.from_nemo_ctc(model=os.path.join(M, "model.int8.onnx"), tokens=os.path.join(M, "tokens.txt"), num_threads=4)
x, sr = sf.read(sys.argv[1], dtype="float32"); assert sr == 16000
cfg = sherpa_onnx.VadModelConfig(); cfg.silero_vad.model = os.path.join(D, "silero_vad.onnx")
cfg.silero_vad.min_silence_duration = 0.25; cfg.silero_vad.min_speech_duration = 0.15; cfg.silero_vad.max_speech_duration = 20; cfg.sample_rate = sr
vad = sherpa_onnx.VoiceActivityDetector(cfg, buffer_size_in_seconds=600)
segs = []
for i in range(0, len(x), 512):
    vad.accept_waveform(x[i:i + 512])
    while not vad.empty(): segs.append((vad.front.start, np.array(vad.front.samples))); vad.pop()
vad.flush()
while not vad.empty(): segs.append((vad.front.start, np.array(vad.front.samples))); vad.pop()
words = []
for st, smp in segs:
    pad = np.zeros(int(0.2 * sr), np.float32); smp = np.concatenate([pad, smp, pad]); off = st / sr - 0.2
    s = rec.create_stream(); s.accept_waveform(sr, smp); rec.decode_stream(s)
    r = s.result; toks, tss = r.tokens, r.timestamps
    cur = None
    for t, ts in zip(toks, tss):
        if t.strip() == "":
            if cur: words.append(cur); cur = None
            continue
        if cur is None: cur = {"w": "", "s": off + ts, "e": off + ts + 0.06}
        cur["w"] += t; cur["e"] = off + ts + 0.06
    if cur: words.append(cur)
for w in words: w["s"] = round(float(w["s"]), 3); w["e"] = round(float(w["e"]), 3)
json.dump({"words": words}, open(sys.argv[2], "w"), ensure_ascii=False)
print(len(words), "words;", " ".join(w["w"] for w in words)[:3000])
