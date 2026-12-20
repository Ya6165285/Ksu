"""«Не будешь усложнять»: её ролик по рефу — переписка поверх кадра с телефоном, потом крупный план и «…», призыв в клуб, звук рефа."""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = sys.argv[1]; OUT = sys.argv[2]
SRC = os.path.join(R, "src", "main.bin"); REF = os.path.join(R, "src", "ref.bin"); WK = os.path.join(R, "work")
W, H, FPS = 1080, 1920, 30
PINK = (250, 172, 214); BLUE = (58, 148, 232)
TOT = 14.45                      # ref song (11.75 s) with its wordless 5.29–6.70 bar played twice more → longer «…» and club
CUT = 4.97                       # ref cuts from the phone scene to the close-up here (music hit 4.95)
def font(v, s):
    f = ImageFont.truetype(os.path.expanduser("~/.fonts/Montserrat.ttf"), s); f.set_variation_by_name(v); return f
F_MSG = font("Medium", 34); F_TIME = font("Medium", 21); F_CM = font("Medium", 48); F_CB = font("Bold", 52)

def rrect(img, box, r, fill):
    m = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(m).rounded_rectangle(box, r, fill=fill); img.alpha_composite(m)
def bubble(lines, right, y, color, tcol, tm, ticks):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); lh = 46
    tw = max(d.textlength(l, font=F_MSG) for l in lines); last = d.textlength(lines[-1], font=F_MSG)
    stamp = d.textlength(tm, font=F_TIME) + (34 if ticks else 0) + 14
    bw = max(tw, last + stamp) + 48; bh = 28 + lh * len(lines)
    x0 = (W - 110 - bw) if right else 200; y0 = y - bh / 2
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 5, x0 + bw, y0 + bh + 5), 30, fill=(0, 0, 0, 70))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)))
    rrect(im, (x0, y0, x0 + bw, y0 + bh), 30, color)
    for k, l in enumerate(lines): d.text((x0 + 24, y0 + 14 + lh / 2 + lh * k), l, font=F_MSG, fill=tcol, anchor="lm")
    sc = (225, 238, 252) if right else (150, 150, 158); by = y0 + bh - 22; tx = x0 + bw - 20 - (30 if ticks else 0)
    d.text((tx, by), tm, font=F_TIME, fill=sc, anchor="rm")
    if ticks:   # double check mark
        for dx in (0, 9):
            cx = x0 + bw - 46 + dx; d.line((cx, by, cx + 6, by + 6, cx + 17, by - 7), fill=sc, width=3)
    return im
B1 = bubble(["Давай обсудим, что между нами.", "Я устала от неопределённости"], True, 1160, BLUE + (255,), (255, 255, 255), "00:18", True)
B2 = bubble(["Давай ты просто не будешь усложнять"], False, 1275, (255, 255, 255, 255), (20, 20, 24), "00:19", False)
T_B1, T_B2 = 1.3, 3.3            # as in the ref

DOTS = Image.new("RGBA", (W, H), (0, 0, 0, 0))
s = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(s); dd = ImageDraw.Draw(DOTS)
for x in (510, 540, 570):
    ds.ellipse((x - 8, 362, x + 8, 378), fill=(0, 0, 0, 160)); dd.ellipse((x - 7, 353, x + 7, 367), fill=(255, 255, 255, 255))
DOTS = Image.alpha_composite(s.filter(ImageFilter.GaussianBlur(4)), DOTS)

def text_img(lines, y0, step, fonts, grad=None):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if grad:
        yy = np.arange(H); a = np.clip((grad[0] - yy) / grad[1], 0, 1) * grad[2]
        if len(grad) > 3: a = np.clip((yy - grad[0]) / grad[1], 0, 1) * grad[2]   # bottom gradient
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
DOTS0, DOTS1, CTA0 = 5.15, 8.6, 8.82      # «…» on the close-up, then the club on the 2nd repeat of the 6.0 hit
CTA = text_img([[("Если устала ", 0), ("страдать по мужчине", 1)], [("и хочешь наконец ", 0), ("отпустить его", 1)],
                [("и снова быть ", 0), ("счастливой", 1), (" —", 0)], [("приходи в мой ", 0), ("женский клуб", 2), (".", 0)]],
               130, 64, {0: F_CM, 1: F_CB, 2: F_CB}, grad=(640, 300, 0.5))
# «Пиши ПРАЙМ» on its own, low (above Instagram's caption area), so the top is not overloaded
PRIME = text_img([[("Пиши ", 0), ("ПРАЙМ", 2), (" — пришлю доступ.", 0)]], 1440, 64, {0: font("Medium", 52), 2: font("Black", 60)},
                 grad=(1180, 260, 0.55, "bottom"))
CTA = Image.alpha_composite(CTA, PRIME)

def splice_song(ref, pieces, out, sr=48000, xf=0.04):
    """Decode the ref audio and join [(a, b), ...] pieces with short equal-power crossfades."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", ref, "-vn", "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2); n = int(xf * sr); r = np.linspace(0, np.pi / 2, n)[:, None]
    y = None
    for a, b in pieces:
        p = x[int(a * sr): len(x) if b is None else int(b * sr)].copy()
        if y is None: y = p; continue
        y[-n:] = y[-n:] * np.cos(r) + p[:n] * np.sin(r); y = np.concatenate([y, p[n:]])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", "-", out], input=y.astype(np.float32).tobytes(), check=True)
def fade(img, a): return img if a >= 1 else Image.fromarray((np.asarray(img) * [1, 1, 1, max(0, a)]).astype(np.uint8))
def overlay(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if T_B1 <= t < CUT: im.alpha_composite(fade(B1, min(1, (t - T_B1) / 0.3)))
    if T_B2 <= t < CUT: im.alpha_composite(fade(B2, min(1, (t - T_B2) / 0.15)))
    if DOTS0 <= t < DOTS1: im.alpha_composite(fade(DOTS, min(1, (t - DOTS0) / 0.2, (DOTS1 - t) / 0.2)))
    if t >= CTA0: im.alpha_composite(fade(CTA, min(1, (t - CTA0) / 0.35)))
    return im

# ---- picture: her phone shot (src 0–4.13) slowed to fill to the ref cut, then her close-up looking at camera (src 4.167→) ----
SH = [(0.0, 4.1, CUT / 4.1), (4.167, 11.03, (TOT - CUT + 0.05) / (11.03 - 4.167))]
vf = f"[0:v]scale={W}:{H},setsar=1,fps={FPS},split=2[s0][s1];"
for i, (a, b, k) in enumerate(SH):
    interp = f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1" if k > 1.25 else f"framerate=fps={FPS}"
    vf += f"[s{i}]trim={a}:{b},setpts=(PTS-STARTPTS)*{k:.4f},{interp}[v{i}];"
vf += "[v0][v1]concat=n=2:v=1:a=0[v]"
base = os.path.join(WK, "base.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-filter_complex", vf, "-map", "[v]", "-t", f"{TOT}", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", base], check=True)
song = os.path.join(WK, "song_ext.wav")   # 0–6.70, then 5.29–6.70 twice, then 5.29 → end (seamless: same wordless bar)
splice_song(REF, [(0, 6.70), (5.29, 6.70), (5.29, None)], song)
N = int(round(TOT * FPS))
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", base, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-i", song, "-filter_complex", f"[1:v]format=rgba[ov];[0:v][ov]overlay=0:0:format=auto,format=yuv420p[v];"
                      f"[2:a]atrim=0:{TOT},asetpts=PTS-STARTPTS,afade=t=out:st={TOT - 0.4}:d=0.4[a]",
                      "-map", "[v]", "-map", "[a]", "-t", f"{TOT}", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                      "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for k in range(N): p.stdin.write(overlay(k / FPS).tobytes())
p.stdin.close(); p.wait(); print("done", OUT)
