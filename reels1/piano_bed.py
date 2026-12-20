import sys, numpy as np, soundfile as sf
out, dur = sys.argv[1], float(sys.argv[2])
x, sr = sf.read("/tmp/claude-0/s/072878575030/scratchpad/piano/music_piano.wav")
a = x[:int(73.0 * sr)]; loop = x[int(0.3 * sr):int(73.0 * sr)]; xf = int(1.0 * sr); r = np.linspace(0, 1, xf)[:, None]
y = a
while len(y) < dur * sr:
    y = np.concatenate([y[:-xf], y[-xf:] * (1 - r) + loop[:xf] * r, loop[xf:]])
y = y[:int(dur * sr)]
import subprocess; sf.write(out + ".tmp.wav", y, sr)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out + ".tmp.wav", "-ar", "48000", out], check=True)
