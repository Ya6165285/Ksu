"""«Если бы любил»: по референсу — фраза по одному слову, музыка вступает после «оправдание»,
чёрная карточка «ЛЮБОВЬ НЕ ИЩЕТ ПРИЧИН», затем призыв ПРАЙМ поверх видео. Наш шрифт."""
import json, os, subprocess, sys
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = sys.argv[1]; OUT = sys.argv[2]
SRC = os.path.join(R, "src"); WK = os.path.join(R, "work")
W, H, FPS = 1080, 1920, 30
PINK = (248, 168, 204)            # soft pink
OFF = 2.04                     # her first word lands where the reference's does (0.57 s)
A1 = 5.80                      # she finishes «оправдание» at 5.74 → black card + chorus hit
CARD = 9.0                    # card ends, CTA over the video starts
TOT = 16.7
MUS0 = A1 - 0.02                   # music enters right after «оправдание», as in the reference

def font(var, size):
    f = ImageFont.truetype(os.path.expanduser("~/.fonts/Montserrat.ttf"), size); f.set_variation_by_name(var); return f
F_SUB = font("ExtraBold", 80); F_CARD = font("ExtraBold", 74); F_C = font("Medium", 48); F_CB = font("Bold", 50); F_CQ = font("Bold", 54)

def shadow_text(img, xy, text, f, fill=(255, 255, 255), sh=(0, 0, 0, 150), off=(0, 3), blur=6, anchor="mm"):
    s = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(s).text((xy[0] + off[0], xy[1] + off[1]), text, font=f, fill=sh, anchor=anchor)
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(blur))); ImageDraw.Draw(img).text(xy, text, font=f, fill=fill, anchor=anchor)

# ---- subtitles: one word at a time, from her own timing ----
ws = json.load(open(os.path.join(WK, "words.json")))["words"]
DISP = {"любил": "ЛЮБИЛ,", "нашелся": "НАШЁЛСЯ.", "все": "ВСЁ", "оправдание": "ОПРАВДАНИЕ."}
KEY = {"любил", "оправдание"}
subs = []
for w in ws:
    s, e = w["s"] - OFF, w["e"] - OFF
    if w["w"] == "способы":                      # she says «способ бы»
        m = s + (e - s) * 0.68; subs += [(s, "СПОСОБ", False), (m, "БЫ", False)]
    else: subs.append((s, DISP.get(w["w"], w["w"].upper()), w["w"] in KEY))
SUBS = []
for k, (s, t, key) in enumerate(subs):
    e = subs[k + 1][0] if k + 1 < len(subs) else s + 1.2
    e = min(e, s + 1.3, A1 - 0.04)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); shadow_text(im, (540, 380), t, F_SUB, fill=PINK if key else (255, 255, 255), blur=7)
    SUBS.append((max(0, s - 0.05), e - 0.05, im))

CARDIM = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(CARDIM)
for k, (t, c) in enumerate([("ЛЮБОВЬ НЕ ИЩЕТ", (255, 255, 255)), ("ПРИЧИН", PINK)]):
    d.text((540, 920 + k * 92), t, font=F_CARD, fill=c, anchor="mm")

def cta():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(im)
    yy = np.arange(H)
    a = np.clip((720 - yy) / 300, 0, 1) * 0.45 + np.clip((yy - 1200) / 260, 0, 1) * 0.5   # soft dark top + bottom, no hard edge
    grad = np.zeros((H, W, 4), np.uint8); grad[..., 3] = (np.clip(a, 0, 1) * 255).astype(np.uint8)[:, None]; im.alpha_composite(Image.fromarray(grad))
    top = [[("Если ты ", 0), ("устала страдать", 2), (" по мужчине", 0)], [("и хочешь наконец ", 0), ("отпустить его", 2), (",", 0)],
           [("снова быть ", 0), ("счастливой", 2), (" —", 0)], [("приходи в мой ", 0), ("женский клуб", 2), (".", 0)]]
    bot = [[("Пиши ", 0), ("ПРАЙМ", 2), (" — пришлю доступ.", 0)], [("Ты ждала знак — вот он.", 0)]]
    fonts = {0: F_C, 2: F_CB}
    def draw(lines, y, step):
        for l in lines:
            wd = sum(g.textlength(t, font=fonts[k]) for t, k in l); x = 540 - wd / 2
            for t, k in l:
                shadow_text(im, (x, y), t, fonts[k], sh=(0, 0, 0, 190), off=(0, 2), blur=6, anchor="lm"); x += g.textlength(t, font=fonts[k])
            y += step
    draw(top, 200, 66)
    draw(bot, 1400, 72)
    return im
CTA = cta()

def overlay(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for a, b, s in SUBS:
        if a <= t < b: im.alpha_composite(s)
    if A1 <= t < CARD:
        a = min(1.0, (t - A1 - 0.03) / 0.2)
        if a > 0:
            c = CARDIM if a >= 1 else Image.fromarray((np.asarray(CARDIM) * [1, 1, 1, a]).astype(np.uint8))
            im.alpha_composite(c)
    if t >= CARD + 0.25:
        a = min(1.0, (t - CARD - 0.25) / 0.45)
        im.alpha_composite(CTA if a >= 1 else Image.fromarray((np.asarray(CTA) * [1, 1, 1, a]).astype(np.uint8)))
    return im

# ---- picture ----
src = os.path.join(SRC, "main.mov")
def cut(name, s0, d, extra=""):
    f = os.path.join(WK, name)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s0:.3f}", "-i", src, "-t", f"{d:.3f}", "-an",
                    "-vf", f"scale={W}:{H},setsar=1,fps={FPS}{extra}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", f], check=True)
    return f
p1 = cut("p1.mp4", OFF, A1)
blk = os.path.join(WK, "blk.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=black:s={W}x{H}:r={FPS}:d={CARD - A1:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", blk], check=True)
p3 = cut("p3.mp4", 11.0, TOT - CARD, ",fade=t=in:st=0:d=0.35")
lst = os.path.join(WK, "list.txt"); open(lst, "w").write("".join(f"file '{os.path.basename(f)}'\n" for f in (p1, blk, p3)))
base = os.path.join(WK, "base.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base], check=True)

# ---- sound: her voice cleaned + the reference's music from where his voice ends ----
voice = os.path.join(WK, "voice.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{OFF:.3f}", "-i", src, "-t", f"{A1:.3f}", "-vn",
                "-af", "highpass=f=80,afftdn=nr=12:nf=-50,acompressor=threshold=-24dB:ratio=3:attack=5:release=120,loudnorm=I=-15:TP=-1.5,"
                "afade=t=in:d=0.03,afade=t=out:st=" + f"{A1 - 0.05:.3f}" + ":d=0.05,aresample=48000",
                "-ac", "2", voice], check=True)
ref, sr = sf.read(os.path.join(WK, "ref48.wav"))
seg = lambda a, b: ref[int(a * sr):int(b * sr)]
need = TOT - MUS0; xf = int(0.35 * sr)
mus = seg(6.72, 11.2)              # 6.74 = a clean chorus hit (6.38 still has his voice)
while len(mus) < need * sr:
    nxt = seg(7.9, 11.2); r = np.linspace(0, 1, xf)[:, None]
    mus = np.concatenate([mus[:-xf], mus[-xf:] * (1 - r) + nxt[:xf] * r, nxt[xf:]])
mus = mus[:int(need * sr)].copy(); n = len(mus); t = np.arange(n) / sr
mus *= np.clip(t / 0.12, 0, 1)[:, None] * np.clip((need - t) / 1.2, 0, 1)[:, None]
v, _ = sf.read(voice); out = np.zeros((int(TOT * sr) + sr, 2))
i = 0; out[i:i + len(v)] += v[:, :2] if v.ndim == 2 else np.stack([v, v], 1)
i = int(MUS0 * sr); out[i:i + n] += mus * 0.9
out = out[:int(TOT * sr)]; out /= max(1.0, np.abs(out).max() / 0.97)
mix = os.path.join(WK, "mix.wav"); sf.write(mix, out, sr)

N = int(round(TOT * FPS))
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", base, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-i", mix, "-filter_complex", f"[1:v]format=rgba[ov];[0:v][ov]overlay=0:0:format=auto,format=yuv420p,fade=t=out:st={TOT - 0.4}:d=0.4[v]",
                      "-map", "[v]", "-map", "2:a", "-t", f"{TOT:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                      "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for k in range(N): p.stdin.write(overlay(k / FPS).tobytes())
p.stdin.close(); p.wait(); print("done", OUT, TOT)
