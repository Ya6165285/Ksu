"""«Тот самый день»: её ролик по рефу — полупрозрачный хук, набор сообщения, пузыри переписки, тонкое рукописное «не любила?», призыв в клуб, музыка рефа."""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = sys.argv[1]; OUT = sys.argv[2]
SRC = os.path.join(R, "src", "main.bin"); REF = os.path.join(R, "src", "ref.bin"); WK = os.path.join(R, "work")
W, H, FPS = 1080, 1920, 30
PINK = (250, 172, 214); PURPLE = (150, 80, 245)
TOT = 16.3                       # ref song (14.13 s) with one 2.25 s phrase repeated (splice 12.9 ← 10.65), so «не любила?» can sink in
def font(v, s, f="Montserrat.ttf"):
    ft = ImageFont.truetype(os.path.expanduser("~/.fonts/" + f), s)
    if v: ft.set_variation_by_name(v)
    return ft
F_HOOK = font("Black", 76); F_MSG = font("Medium", 33); F_HW = font(None, 140, "BadScript.ttf")   # thin hand-drawn line, like the ref
F_CM = font("Medium", 48); F_CB = font("Bold", 52)

def shadow(img, xy, text, f, fill, sh=(0, 0, 0, 150), blur=7, off=(0, 3), anchor="mm"):
    s = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(s).text((xy[0] + off[0], xy[1] + off[1]), text, font=f, fill=sh, anchor=anchor)
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(blur))); ImageDraw.Draw(img).text(xy, text, font=f, fill=fill, anchor=anchor)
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

# ---- hook ----
HOOK = Image.new("RGBA", (W, H), (0, 0, 0, 0)); shadow(HOOK, (540, 370), "ТОТ САМЫЙ ДЕНЬ:", F_HOOK, PINK, sh=(0, 0, 0, 120), blur=9)

# ---- chat ----
MSG = "Я тебя люблю, но, прости, так будет лучше для нас обоих…"
REPLY = "да ты и не любила меня наверное)"
def wrap(t, f, maxw):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1))); out, cur = [], ""
    for w in t.split(" "):
        c = (cur + " " + w).strip()
        if d.textlength(c, font=f) <= maxw: cur = c
        else: out.append(cur); cur = w
    return out + [cur]
def rrect(img, box, r, fill):
    m = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(m).rounded_rectangle(box, r, fill=fill); img.alpha_composite(m)
BAR_Y = 385
def bar(typed):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); x0, x1 = 120, 960
    lines = wrap(typed, F_MSG, 620) if typed else [""]
    h = max(84, 40 + 42 * len(lines)); y0 = BAR_Y - h / 2
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 6, x1, y0 + h + 6), 42, fill=(0, 0, 0, 90))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    rrect(im, (x0, y0, x1, y0 + h), 42, (38, 38, 44, 215))
    d = ImageDraw.Draw(im); cy = BAR_Y
    d.ellipse((x0 + 34, cy - 16, x0 + 58, cy + 8), outline=(235, 235, 240), width=4); d.line((x0 + 55, cy + 5, x0 + 66, cy + 16), fill=(235, 235, 240), width=4)
    rrect(im, (x1 - 104, cy - 26, x1 - 26, cy + 26), 26, PURPLE + (255,))
    d.polygon([(x1 - 80, cy - 12), (x1 - 48, cy - 12), (x1 - 64, cy + 14)], outline=(255, 255, 255), width=4)
    ty = cy - 21 * (len(lines) - 1)
    for k, l in enumerate(lines):
        d.text((x0 + 92, ty + 42 * k), l, font=F_MSG, fill=(245, 245, 250), anchor="lm")
    if typed and len(typed) < len(MSG):  # caret
        cx = x0 + 92 + d.textlength(lines[-1], font=F_MSG) + 4; d.line((cx, ty + 42 * (len(lines) - 1) - 18, cx, ty + 42 * (len(lines) - 1) + 18), fill=PURPLE, width=3)
    return im
def bubble(text, right, y, color, tcol):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lines = wrap(text, F_MSG, 640); d = ImageDraw.Draw(im)
    tw = max(d.textlength(l, font=F_MSG) for l in lines); bw, bh = tw + 56, 30 + 42 * len(lines)
    x0 = (W - 60 - bw) if right else 60; y0 = y - bh / 2
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 6, x0 + bw, y0 + bh + 6), 34, fill=(0, 0, 0, 80))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    rrect(im, (x0, y0, x0 + bw, y0 + bh), 34, color)
    for k, l in enumerate(lines): d.text((x0 + 28, y0 + 15 + 21 + 42 * k), l, font=F_MSG, fill=tcol, anchor="lm")
    return im
B1 = bubble(MSG, True, 262, PURPLE + (245,), (255, 255, 255))
B2 = bubble(REPLY, False, 378, (44, 46, 52, 225), (235, 236, 240))
T_TYPE0, T_TYPE1, T_SEND, T_REPLY, T_OUT = 2.7, 4.8, 4.95, 6.25, 8.45

# ---- handwriting «не любила?» written on, left to right ----
HW = Image.new("RGBA", (W, H), (0, 0, 0, 0)); shadow(HW, (540, 470), "не любила?", F_HW, (255, 255, 255, 235), sh=(0, 0, 0, 120), blur=6, off=(0, 2))
bb = HW.getbbox(); HW0, HW1 = 8.95, 10.35
def handwriting(t):
    p = np.clip((t - HW0) / (HW1 - HW0), 0, 1); xe = bb[0] + (bb[2] - bb[0]) * p
    a = np.asarray(HW).copy(); xs = np.arange(W)
    a[..., 3] = (a[..., 3] * np.clip((xe - xs) / 18, 0, 1)[None, :]).astype(np.uint8)
    return Image.fromarray(a)

# ---- club CTA above the head, after the handwriting has been read ----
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
HW_OUT, CTA0 = 12.55, 12.65   # «не любила?» holds ~2.2 s after it is written, then the club
CTA = text_img([[("Если устала ", 0), ("страдать по мужчине", 1)], [("и хочешь наконец ", 0), ("отпустить его", 1)],
                [("и снова быть ", 0), ("счастливой", 1), (" —", 0)], [("приходи в мой ", 0), ("женский клуб", 2), (".", 0)]],
               170, 66, {0: F_CM, 1: F_CB, 2: F_CB}, grad=(720, 360, 0.55))
# «Пиши ПРАЙМ» on its own, low (above Instagram's caption area), so the top is not overloaded
PRIME = text_img([[("Пиши ", 0), ("ПРАЙМ", 2), (" — пришлю доступ.", 0)]], 1440, 64, {0: font("Medium", 52), 2: font("Black", 60)},
                 grad=(1180, 260, 0.55, "bottom"))
CTA = Image.alpha_composite(CTA, PRIME)

def overlay(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t < 2.05: im.alpha_composite(fade(HOOK, 0.72 * min(1, t / 0.2, (2.05 - t) / 0.25)))   # slightly see-through, like the ref
    if T_TYPE0 - 0.2 <= t < T_SEND:
        n = int(len(MSG) * np.clip((t - T_TYPE0) / (T_TYPE1 - T_TYPE0), 0, 1))
        im.alpha_composite(fade(bar(MSG[:n]), min((t - T_TYPE0 + 0.2) / 0.2, (T_SEND - t) / 0.1)))
    if T_SEND <= t < T_OUT + 0.3:
        k = min(1, (t - T_SEND) / 0.25); b = B1
        if k < 1:   # flies up from the bar
            off = int((1 - k) ** 2 * (BAR_Y - 262)); b = Image.new("RGBA", (W, H), (0, 0, 0, 0)); b.alpha_composite(B1, (0, off))
        im.alpha_composite(fade(b, min(k * 1.5, (T_OUT + 0.3 - t) / 0.3)))
    if T_REPLY <= t < T_OUT + 0.3:
        k = min(1, (t - T_REPLY) / 0.2)
        im.alpha_composite(fade(B2, min(k, (T_OUT + 0.3 - t) / 0.3)))
    if HW0 <= t < HW_OUT: im.alpha_composite(fade(handwriting(t), min(1, (HW_OUT - t) / 0.2)))
    if t >= CTA0: im.alpha_composite(fade(CTA, min(1, (t - CTA0) / 0.35)))
    return im

# ---- picture: wide 1.4 s → phone close-up (slowed to fill to the 8.8 s cut) → portrait from her head turn (src 9.6) to the end ----
SH = [(0.2, 1.6, 1.0), (3.567, 9.6, (8.8 - 1.4) / (9.6 - 3.567)), (9.6, 16.6, (TOT - 8.8 + 0.05) / 7.0)]
vf = f"[0:v]scale={W}:{H},setsar=1,fps={FPS},split=3[s0][s1][s2];"
for i, (a, b, k) in enumerate(SH): vf += f"[s{i}]trim={a}:{b},setpts=(PTS-STARTPTS)*{k:.4f},framerate=fps={FPS}[v{i}];"
vf += "[v0][v1][v2]concat=n=3:v=1:a=0[v]"
base = os.path.join(WK, "base.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-filter_complex", vf, "-map", "[v]", "-t", f"{TOT}", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", base], check=True)
# song lengthened: the 10.65–12.9 phrase plays twice (best spectral match for a seamless splice)
song = os.path.join(WK, "song_ext.wav")
splice_song(REF, [(0, 12.9), (10.65, None)], song)
N = int(round(TOT * FPS))
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", base, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-i", song, "-filter_complex", f"[1:v]format=rgba[ov];[0:v][ov]overlay=0:0:format=auto,format=yuv420p[v];"
                      f"[2:a]atrim=0:{TOT},asetpts=PTS-STARTPTS,afade=t=out:st={TOT - 0.5}:d=0.5[a]",
                      "-map", "[v]", "-map", "[a]", "-t", f"{TOT}", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                      "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for k in range(N): p.stdin.write(overlay(k / FPS).tobytes())
p.stdin.close(); p.wait(); print("done", OUT)
