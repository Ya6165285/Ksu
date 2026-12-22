"""Говорящая голова по стандарту (CLAUDE.md): последний чистый дубль каждой фразы, без хука и наездов,
однословные строчные субтитры над головой, тихая мелодичная подложка, конец ровно на последнем слове.
usage: build.py <work dir with src/v1.mov + words.json> <out.mp4> <music.py> <cfg.py with KEEP, DISP, DISP_I, KEY>"""
import json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = sys.argv[1]; OUT = sys.argv[2]; MUSIC_PY = sys.argv[3]; CFG = sys.argv[4]
SRC = os.path.join(R, "src", "v1.mov"); WK = os.path.join(R, "work"); os.makedirs(WK, exist_ok=True)
W, H, FPS = 1080, 1920, 30
PINK = (250, 172, 214)
words = json.load(open(os.path.join(R, "words.json")))["words"]
# clean takes, as word-index ranges (inclusive); retakes, «ой», doubled words and the reviews aside are left out
START, END = {}, {}
exec(open(CFG, encoding="utf-8").read())   # KEEP, DISP, DISP_I, KEY [, START, END: word index → cut time]
HOOK = ["Никогда не снижай", "свои *стандарты* ради мужчины"]
PRE, POST, GAP = 0.10, 0.16, 0.32

idx = [i for a, b in KEEP for i in range(a, b + 1)]
# segments: split where the speaker paused or where a kept range jumps
segs = []
for k, i in enumerate(idx):
    if k and i == idx[k - 1] + 1 and words[i]["s"] - words[idx[k - 1]]["e"] <= GAP: segs[-1][1].append(i)
    else: segs.append([None, [i]])
# cut points are snapped to the real pause between words (ASR word edges are often off by 0.1–0.2 s,
# which let a syllable of the neighbouring retake leak in): the longest quiet run near each boundary
_raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
_x = np.frombuffer(_raw, np.int16).astype(np.float32); _h = 160
_db = 20 * np.log10(np.sqrt((_x[: len(_x) // _h * _h].reshape(-1, _h) ** 2).mean(1)) + 1)
_quiet = _db < np.percentile(_db, 10) + 9
def quiet_runs(t0, t1):
    f0, f1 = max(0, int(t0 * 100)), min(len(_db), int(t1 * 100)); runs = []; k = f0
    while k < f1:
        if _quiet[k]:
            j = k
            while j < f1 and _quiet[j]: j += 1
            if j - k >= 3: runs.append((k / 100, j / 100))
            k = j
        else: k += 1
    return runs
def quietest(t0, t1):
    f0, f1 = int(t0 * 100), max(int(t0 * 100) + 1, int(t1 * 100)); return (f0 + int(np.argmin(_db[f0:f1]))) / 100
cuts = []
for _, ids in segs:
    w0, w1 = words[ids[0]], words[ids[-1]]
    pe = words[ids[0] - 1]["e"] if ids[0] > 0 else 0.0
    ns = words[ids[-1] + 1]["s"] if ids[-1] + 1 < len(words) else w1["e"] + 0.6
    r = quiet_runs(max(pe, w0["s"] - 0.5), w0["s"] + 0.06)          # start: the last silence right before the first word
    a = max(r[-1][1] - 0.04, r[-1][0]) if r else quietest(max(pe, w0["s"] - 0.2), w0["s"] + 0.03)
    r = quiet_runs(w1["e"] - 0.08, min(ns - 0.02, w1["e"] + 0.4))   # end: the first silence after the last word, before the next one
    b = min(r[0][0] + 0.05, r[0][1]) if r else quietest(w1["e"] - 0.05, min(ns - 0.02, w1["e"] + 0.3))
    a = START.get(ids[0], a); b = END.get(ids[-1], b)               # hand-checked cut points where speech runs on without a pause
    cuts.append((a, b, ids))
if os.environ.get("CUTS"):
    for a, b, ids in cuts: print(f"{a:8.2f} {b:8.2f}  {ids[0]}-{ids[-1]}  {' '.join(words[i]['w'] for i in ids)[:60]}")
    sys.exit(0)
outw = {}; t = 0.0
for a, b, ids in cuts:
    for i in ids: outw[i] = (words[i]["s"] - a + t, words[i]["e"] - a + t)
    t += b - a
VT = t; TOT = VT + 0.25

# ---- picture: same framing inside a take, gentle punch-in when a cut jumps to another take ----
lst = os.path.join(WK, "list.txt"); z = 1.0
with open(lst, "w") as L:
    for n, (a, b, ids) in enumerate(cuts):
        pass  # no punch-ins: same framing all the way
        cw = int(W / z) // 2 * 2; ch = int(H / z) // 2 * 2; x = (W - cw) // 2; y = int((H - ch) * 0.3)
        f = os.path.join(WK, f"c{n:03d}.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", SRC, "-t", f"{b - a:.3f}",
                        "-vf", f"scale={W}:{H},crop={cw}:{ch}:{x}:{y},scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS}",
                        "-af", f"afade=t=in:d=0.012,afade=t=out:st={max(0, b - a - 0.025):.3f}:d=0.025,aresample=48000",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", f], check=True)
        L.write(f"file 'c{n:03d}.mp4'\n")
head = os.path.join(WK, "head.mkv")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "copy", "-c:a", "pcm_s16le", head], check=True)

# ---- text overlay ----
def font(var, size):
    f = ImageFont.truetype(os.path.expanduser("~/.fonts/Montserrat.ttf"), size); f.set_variation_by_name(var); return f
F_SUB = font("Bold", 54); F_KEY = font("Black", 80); F_HOOK = font("ExtraBold", 48)   # subs as in the «Пиши слово прайм» reel
def shadow_text(img, xy, text, f, fill=(255, 255, 255), sh=(0, 0, 0, 150), off=(0, 4), blur=7, anchor="mm"):
    s = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(s).text((xy[0] + off[0], xy[1] + off[1]), text, font=f, fill=sh, anchor=anchor)
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(blur))); ImageDraw.Draw(img).text(xy, text, font=f, fill=fill, anchor=anchor)
HOOK_END = 0.0   # no hook text on top
hook = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(hook)
lines = list(HOOK); lines[-1] = lines[-1] + ":"
for k, l in enumerate(lines):
    parts = [p for p in re.split(r"(\*[^*]+\*)", l) if p]
    segs_ = [(p.strip("*").upper(), p.startswith("*")) for p in parts]
    wd = sum(g.textlength(t, font=F_HOOK) for t, _ in segs_); x = 540 - wd / 2; y = 190 + k * 64
    for t_, pk in segs_:
        shadow_text(hook, (x, y), t_, F_HOOK, fill=PINK if pk else (255, 255, 255), sh=(0, 0, 0, 170), off=(0, 5), blur=9, anchor="lm"); x += g.textlength(t_, font=F_HOOK)
SUBS = []
sub_ids = [i for i in idx if outw[i][0] >= HOOK_END - 0.3]
for n, i in enumerate(sub_ids):
    s = outw[i][0] - 0.04; e = outw[sub_ids[n + 1]][0] - 0.04 if n + 1 < len(sub_ids) else VT
    e = min(e, outw[i][1] + 0.5)
    wv = words[i]["w"]; txt = DISP_I.get(i, DISP.get(wv, wv.lower()))
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); shadow_text(im, (540, 380), txt, F_KEY if wv in KEY else F_SUB, fill=PINK if wv in KEY else (255, 255, 255), sh=(0, 0, 0, 110), off=(0, 3), blur=6)
    SUBS.append((s, e, im))
cache = {}
def overlay(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t < HOOK_END:
        a = min(1.0, t / 0.2, (HOOK_END - t) / 0.25)
        im.alpha_composite(hook if a >= 1 else Image.fromarray((np.asarray(hook) * [1, 1, 1, a]).astype(np.uint8)))
    for s, e, si in SUBS:
        if s <= t < e:
            k = min(1.0, (t - s) / 0.09); sc = 1.0
            if sc < 1:
                small = si.resize((int(W * sc), int(H * sc))); c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                c.alpha_composite(small, (int((W - W * sc) / 2 + 540 * (1 - sc) * 0), int(350 - 350 * sc)) if False else (int(540 - 540 * sc), int(350 - 350 * sc)))
                im.alpha_composite(c)
            else: im.alpha_composite(si)
            break
    return im

# ---- sound: cleaned voice, music ducked under it ----
music = os.path.join(WK, "music.wav")
subprocess.run([sys.executable, MUSIC_PY, music, f"{TOT + 0.5:.2f}"], check=True)
fc = ("[0:a]highpass=f=75,afftdn=nr=10:nf=-48,equalizer=f=220:t=q:w=1:g=-1.5,equalizer=f=3500:t=q:w=1.2:g=2,"
      "acompressor=threshold=-22dB:ratio=3:attack=6:release=150:makeup=2,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000,"
      f"apad=whole_dur={TOT:.3f},asplit=2[va][vkey];"
      "[2:a]aresample=48000,volume=1.0[md];[vkey]anullsink;"
      f"[va][md]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95,afade=t=out:st={TOT - 0.25:.3f}:d=0.25[aout];"
      f"[1:v]format=rgba[ov];[0:v][ov]overlay=0:0:format=auto,format=yuv420p,fade=t=out:st={TOT - 0.25:.3f}:d=0.25[vout]")
N = int(round(TOT * FPS))
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", head, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-i", music, "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]", "-t", f"{TOT:.3f}",
                      "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                      "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for k in range(N): p.stdin.write(overlay(k / FPS).tobytes())
p.stdin.close(); p.wait(); print("done", OUT, f"{TOT:.1f}s", len(cuts), "cuts")
