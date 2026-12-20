"""«15 минут»: её ролик по рефу (реплики-переписка сверху, звук рефа), красивый шрифт, призыв в клуб."""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = sys.argv[1]; OUT = sys.argv[2]
SRC = os.path.join(R, "src", "main.bin"); REF = os.path.join(R, "src", "ref.bin"); WK = os.path.join(R, "work")
W, H, FPS = 1080, 1920, 30
PINK = (250, 172, 214)
TOT = 12.1                       # = reference length (its song)
CUT = 3.45                        # chorus hit in the song: the phone scene starts exactly here

def font(v, s):
    f = ImageFont.truetype(os.path.expanduser("~/.fonts/Montserrat.ttf"), s); f.set_variation_by_name(v); return f
F_M = font("Medium", 50); F_B = font("Bold", 50); F_CM = font("Medium", 48); F_CB = font("Bold", 52)

def text_img(lines, y0, step, fonts, grad=None):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if grad:
        yy = np.arange(H); a = np.clip((grad[0] - yy) / grad[1], 0, 1) * grad[2]
        g = np.zeros((H, W, 4), np.uint8); g[..., 3] = (a * 255).astype(np.uint8)[:, None]; im.alpha_composite(Image.fromarray(g))
    d = ImageDraw.Draw(im); y = y0
    for l in lines:
        if l is None: y += step * 0.45; continue
        wd = sum(d.textlength(t, font=fonts[k]) for t, k in l); x = 540 - wd / 2
        for t, k in l:
            fill = PINK if k == 2 else (255, 255, 255)
            s = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(s).text((x, y + 3), t, font=fonts[k], fill=(0, 0, 0, 190), anchor="lm")
            im.alpha_composite(s.filter(ImageFilter.GaussianBlur(7))); ImageDraw.Draw(im).text((x, y), t, font=fonts[k], fill=fill, anchor="lm")
            x += d.textlength(t, font=fonts[k])
        y += step
    return im

FC = {0: F_M, 1: F_B, 2: F_B}
CHAT = [  # (start, end, lines)
    (0.1, 1.65, [[("я: ", 1), ("да я буквально на", 0)], [("15 минут встречусь с ним", 0)]]),
    (1.8, 3.4, [[("я: ", 1), ("ты что, ку-ку?", 0)], [("да я его уже давно забыла", 0)]]),
    (3.75, 5.6, [[("был в сети", 0)], [("три часа назад", 0)]]),
]
CHAT = [(a, b, text_img(l, 330, 64, FC, grad=(620, 380, 0.35))) for a, b, l in CHAT]
CTA0 = 7.35                     # on the next strong hit of the song, after ~1.7 s without text
CTA = text_img([[("Если устала ", 0), ("страдать по мужчине", 1)], [("и хочешь наконец ", 0), ("отпустить его", 1)],
                [("и снова быть ", 0), ("счастливой", 1), (" —", 0)], [("приходи в мой ", 0), ("женский клуб", 2), (".", 0)], None,
                [("Пиши ", 0), ("ПРАЙМ", 2), (" — пришлю доступ.", 0)]],
               210, 66, {0: F_CM, 1: F_CB, 2: F_CB}, grad=(760, 360, 0.55))

def fade(img, a):
    return img if a >= 1 else Image.fromarray((np.asarray(img) * [1, 1, 1, a]).astype(np.uint8))
def overlay(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for a, b, s in CHAT:
        if a <= t < b: im.alpha_composite(fade(s, min(1, (t - a) / 0.15, (b - t) / 0.15)))
    if t >= CTA0: im.alpha_composite(fade(CTA, min(1, (t - CTA0) / 0.4)))
    return im

base = os.path.join(WK, "base.mp4")
# scene 1 = her last 3.45 s before the cut (src 4.833); scene 2 shots slowed a little so the song is filled:
# phone shot ends on the 9.1 s hit, then the short shot, then head-in-hands to the end
SH = [(4.833 - CUT, 4.833, 1.0), (4.833, 9.0, (9.1 - CUT) / 4.167), (9.0, 9.733, 1.2), (9.733, 10.9, None)]
used = sum((b - a) * k for a, b, k in SH if k); SH[-1] = (9.733, 10.9, (TOT - used) / (10.9 - 9.733) + 0.02)
vf = f"[0:v]scale={W}:{H},setsar=1,fps={FPS},split={len(SH)}" + "".join(f"[s{i}]" for i in range(len(SH))) + ";"
for i, (a, b, k) in enumerate(SH):
    vf += f"[s{i}]trim={a}:{b},setpts=(PTS-STARTPTS)*{k:.4f},framerate=fps={FPS}[v{i}];"
vf += "".join(f"[v{i}]" for i in range(len(SH))) + f"concat=n={len(SH)}:v=1:a=0[v]"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-filter_complex", vf, "-map", "[v]", "-t", f"{TOT}", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", base], check=True)
N = int(round(TOT * FPS))
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", base, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-i", REF, "-filter_complex", f"[1:v]format=rgba[ov];[0:v][ov]overlay=0:0:format=auto,format=yuv420p[v];"
                      f"[2:a]atrim=0:{TOT},asetpts=PTS-STARTPTS,afade=t=out:st={TOT - 0.6}:d=0.6[a]",
                      "-map", "[v]", "-map", "[a]", "-t", f"{TOT}", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                      "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for k in range(N): p.stdin.write(overlay(k / FPS).tobytes())
p.stdin.close(); p.wait(); print("done", OUT)
