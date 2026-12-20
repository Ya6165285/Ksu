"""«2020 / 2026»: её ролик по рефу — «2020» + плашка удалённой истории, реплики, затемнение, «2026» + набор/стирание «Привет, может быть»,
«в п*зду, не хочу знакомиться», капюшон, призыв в клуб. Звук рефа, шрифт Montserrat, все надписи над головой."""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = sys.argv[1]; OUT = sys.argv[2]
SRC = os.path.join(R, "src", "main.bin"); REF = os.path.join(R, "src", "ref.bin"); WK = os.path.join(R, "work")
W, H, FPS = 1080, 1920, 30
PINK = (250, 172, 214); TGBLUE = (64, 140, 245)
TOT = 19.95                      # = reference length (its song)
def font(v, s):
    f = ImageFont.truetype(os.path.expanduser("~/.fonts/Montserrat.ttf"), s); f.set_variation_by_name(v); return f
F_YEAR = font("ExtraBold", 64); F_BAN = font("Medium", 27); F_BANB = font("SemiBold", 30); F_BAR = font("Medium", 34)
F_SUB = font("ExtraBold", 50); F_CM = font("Medium", 48); F_CB = font("Bold", 52)

def shadow_text(img, xy, text, f, fill=(255, 255, 255), sh=(0, 0, 0, 170), blur=7, anchor="mm"):
    s = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(s).text((xy[0], xy[1] + 3), text, font=f, fill=sh, anchor=anchor)
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(blur))); ImageDraw.Draw(img).text(xy, text, font=f, fill=fill, anchor=anchor)
def rrect(img, box, r, fill, shadow=True):
    if shadow:
        s = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((box[0], box[1] + 6, box[2], box[3] + 6), r, fill=(0, 0, 0, 90))
        img.alpha_composite(s.filter(ImageFilter.GaussianBlur(10)))
    m = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(m).rounded_rectangle(box, r, fill=fill); img.alpha_composite(m)

# ---- 2020: year + "history deleted" banner with an undo countdown ----
def scene2020(n):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); shadow_text(im, (540, 335), "2020", F_YEAR)
    rrect(im, (140, 385, 940, 470), 26, (28, 28, 32, 235)); d = ImageDraw.Draw(im)
    d.ellipse((168, 405, 212, 449), outline=(235, 235, 240), width=3); d.text((190, 427), str(n), font=F_BANB, fill=(240, 240, 245), anchor="mm")
    d.text((236, 410), "История удалена для обоих", font=F_BAN, fill=(240, 240, 245), anchor="lm")
    d.text((236, 443), "участников.", font=F_BAN, fill=(240, 240, 245), anchor="lm")
    d.text((912, 427), "Отмена", font=F_BANB, fill=(110, 175, 255), anchor="rm")
    return im
S2020 = {n: scene2020(n) for n in (5, 4, 3)}
T20A, T20B = 1.1, 3.8

# ---- speech lines (ref: under the face; ours: above the head) ----
def sub(lines, y):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for k, l in enumerate(lines): shadow_text(im, (540, y + 62 * k), l, F_SUB)
    return im
SUBS = [(3.9, 5.95, sub(["– жаль, что не", "получилось…"], 560)),
        (6.45, 8.55, sub(["– ну в следующий раз точно", "всё получится"], 560)),
        (13.3, 15.0, sub(["– в п*зду, не хочу", "знакомиться"], 520))]

# ---- 2026: year + message bar, typed then erased ----
MSG = "Привет, может быть"
def scene2026(txt, caret):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); shadow_text(im, (540, 335), "2026", F_YEAR)
    x0, x1, y0, y1 = 140, 940, 410, 490; cy = (y0 + y1) / 2
    rrect(im, (x0, y0, x1 - 100, y1), 26, (30, 30, 34, 238)); d = ImageDraw.Draw(im)
    d.text((x0 + 28, cy), txt, font=F_BAR, fill=(245, 245, 248), anchor="lm")
    if caret:
        cx = x0 + 30 + d.textlength(txt, font=F_BAR); d.line((cx, cy - 20, cx, cy + 20), fill=TGBLUE, width=3)
    ex = x1 - 150; d.ellipse((ex - 20, cy - 20, ex + 20, cy + 20), outline=(170, 170, 178), width=3)   # smiley
    d.ellipse((ex - 9, cy - 8, ex - 4, cy - 3), fill=(170, 170, 178)); d.ellipse((ex + 4, cy - 8, ex + 9, cy - 3), fill=(170, 170, 178))
    d.arc((ex - 11, cy - 6, ex + 11, cy + 12), 20, 160, fill=(170, 170, 178), width=3)
    bx = x1 - 40; rrect(im, (bx - 40, cy - 40, bx + 40, cy + 40), 40, TGBLUE + (255,), shadow=False)
    d.polygon([(bx - 20, cy + 2), (bx + 20, cy - 16), (bx + 6, cy + 20), (bx + 1, cy + 6)], fill=(255, 255, 255))   # paper plane
    return im
T26A, T_TYPE1, T_DEL0, T_DEL1, T26B = 9.2, 9.8, 12.3, 13.1, 13.2
def msg_at(t):
    if t < T_TYPE1: return MSG[:int(len(MSG) * np.clip((t - T26A - 0.1) / (T_TYPE1 - T26A - 0.1), 0, 1))]
    if t < T_DEL0: return MSG
    return MSG[:int(len(MSG) * (1 - np.clip((t - T_DEL0) / (T_DEL1 - T_DEL0), 0, 1)))]

# ---- club CTA ----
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
CTA0 = 15.45
CTA = text_img([[("Если устала ", 0), ("страдать по мужчине", 1)], [("и хочешь наконец ", 0), ("отпустить его", 1)],
                [("и снова быть ", 0), ("счастливой", 1), (" —", 0)], [("приходи в мой ", 0), ("женский клуб", 2), (".", 0)]],
               150, 64, {0: F_CM, 1: F_CB, 2: F_CB}, grad=(660, 320, 0.5))
# «Пиши ПРАЙМ» on its own, low (above Instagram's caption area), so the top is not overloaded
PRIME = text_img([[("Пиши ", 0), ("ПРАЙМ", 2), (" — пришлю доступ.", 0)]], 1440, 64, {0: font("Medium", 52), 2: font("Black", 60)},
                 grad=(1180, 260, 0.55, "bottom"))
CTA = Image.alpha_composite(CTA, PRIME)

def fade(img, a): return img if a >= 1 else Image.fromarray((np.asarray(img) * [1, 1, 1, max(0, a)]).astype(np.uint8))
def overlay(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if T20A <= t < T20B:
        n = 5 - int((t - T20A) / 0.9); im.alpha_composite(fade(S2020[max(3, n)], min(1, (t - T20A) / 0.15)))
    for a, b, s in SUBS:
        if a <= t < b: im.alpha_composite(fade(s, min(1, (t - a) / 0.15, (b - t) / 0.2)))
    if T26A <= t < T26B:
        caret = int(t * 2.5) % 2 == 0 or T26A + 0.1 < t < T_TYPE1 or T_DEL0 < t < T_DEL1
        im.alpha_composite(fade(scene2026(msg_at(t), caret), min(1, (t - T26A) / 0.3)))
    if t >= CTA0: im.alpha_composite(fade(CTA, min(1, (t - CTA0) / 0.35)))
    return im

# ---- picture: her six shots placed on the ref's cuts (1.1, 3.8, dip to black ~9.0, 13.2, 16.83) ----
#   (src a, src b, out start, out end, fade-out, fade-in)
SH = [(0.0, 1.30, 0.0, 1.1, 0, 0),        # phone screen
      (1.367, 3.50, 1.1, 3.8, 0, 0),       # couch, with the phone — «2020»
      (3.50, 7.53, 3.8, 9.1, 0.5, 0),      # couch, thinking — the two lines, dip to black
      (7.60, 9.90, 9.1, 13.2, 0, 0.35),    # table, phone up — «2026», message typed and erased, phone goes down
      (9.90, 11.83, 13.2, 16.83, 0, 0),    # hood on — «в п*зду…»
      (11.867, 15.10, 16.83, TOT, 0, 0)]   # in the hood to the end — club
vf = f"[0:v]fps={FPS},split={len(SH)}" + "".join(f"[s{i}]" for i in range(len(SH))) + ";"
for i, (a, b, o0, o1, fo, fi) in enumerate(SH):
    k = (o1 - o0) / (b - a); d = o1 - o0
    interp = f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1" if k > 1.15 else f"framerate=fps={FPS}"
    vf += f"[s{i}]trim={a}:{b},setpts=(PTS-STARTPTS)*{k:.4f},{interp},trim=0:{d:.3f},scale={W}:{H},setsar=1"
    if fo: vf += f",fade=t=out:st={d - fo:.3f}:d={fo}"
    if fi: vf += f",fade=t=in:st=0:d={fi}"
    vf += f",setpts=PTS-STARTPTS[v{i}];"
vf += "".join(f"[v{i}]" for i in range(len(SH))) + f"concat=n={len(SH)}:v=1:a=0[v]"
base = os.path.join(WK, "base.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-filter_complex", vf, "-map", "[v]", "-t", f"{TOT}", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", base], check=True)
N = int(round(TOT * FPS))
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", base, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-i", REF, "-filter_complex", f"[1:v]format=rgba[ov];[0:v][ov]overlay=0:0:format=auto,format=yuv420p[v];"
                      f"[2:a]atrim=0:{TOT},asetpts=PTS-STARTPTS,afade=t=out:st={TOT - 0.4}:d=0.4[a]",
                      "-map", "[v]", "-map", "[a]", "-t", f"{TOT}", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                      "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for k in range(N): p.stdin.write(overlay(k / FPS).tobytes())
p.stdin.close(); p.wait(); print("done", OUT)
