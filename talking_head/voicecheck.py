"""Check a talking-head cut by ear-equivalent: concatenate only the kept voice (no music) and transcribe it, marking cut points with ‖.
usage (from the scratchpad): python3 voicecheck.py <work dir> <cfg.py>"""
import subprocess, sys, numpy as np, json
r, cfg = sys.argv[1], sys.argv[2]
out = subprocess.run(["python3", "/home/user/Ksu/talking_head/build.py", r, "/dev/null", "piano/bed_ref.py", cfg], capture_output=True, text=True, env={"CUTS": "1", "PATH": "/usr/bin:/bin:/usr/local/bin"}).stdout
cuts = [tuple(map(float, l.split()[:2])) for l in out.strip().splitlines()]
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{r}/src/x.bin", "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
x = np.frombuffer(raw, np.int16)
y = np.concatenate([x[int(a * 16000):int(b * 16000)] for a, b in cuts])
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", "16000", "-ac", "1", "-i", "-", f"{r}/work/voice.wav"], input=y.tobytes())
subprocess.run(["python3", "asr/tr.py", f"{r}/work/voice.wav", f"{r}/work/voice.json"], capture_output=True)
w = json.load(open(f"{r}/work/voice.json"))["words"]
# mark each cut boundary in the transcript
bounds = np.cumsum([b - a for a, b in cuts]); s = []; k = 0
for x_ in w:
    while k < len(bounds) and x_["s"] >= bounds[k]: s.append("‖"); k += 1
    s.append(x_["w"])
print(" ".join(s))
