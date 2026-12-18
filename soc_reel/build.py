"""«Соц ролик»: 1:1 по референсу — 2020 (история удалена, мысли), 2026 (набирает и стирает «Привет, может быть»,
«не хочу знакомиться», капюшон), та же музыка и тайминги; в конце призыв «ПРАЙМ»."""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
SOC = sys.argv[1]; OUT = sys.argv[2]
SRC = os.path.join(SOC, "src"); WK = os.path.join(SOC, "work"); os.makedirs(WK, exist_ok=True)
W, H, FPS = 1080, 1920, 30
PINK = (242, 90, 170)
END = 20.0; TOT = 24.6                                  # reference length + CTA tail

def font(name, size, var=None):
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True).stdout
    f = ImageFont.truetype(path, size)
    if var:
        try: f.set_variation_by_name(var)
        except Exception: pass
    return f
F_YEAR = font("Inter:style=Black", 68)
F_TOAST = font("Inter:style=Medium", 26)
F_UNDO = font("Inter:style=Regular", 30)
F_NUM = font("Inter:style=Medium", 24)
F_FIELD = font("Inter:style=Regular", 33)
F_SUB = font("Inter:style=ExtraBold", 46)
F_CTA = font("Montserrat", 60, "ExtraBold")
F_CTA2 = font("Montserrat", 44, "SemiBold")

# ---- shots: (start, end in output, src start, zoom, focus x, focus y) ----
SHOTS = [(0.0, 1.0, 0.0, 1.8, 0.50, 0.58), (1.0, 4.0, 0.4, 1.0, 0.5, 0.5), (4.0, 9.0, 4.0, 1.35, 0.56, 0.33),
         (9.0, 13.0, 21.45, 1.0, 0.5, 0.5), (13.0, 16.5, 34.85, 1.3, 0.50, 0.40), (16.5, 20.0, 30.1, 1.0, 0.5, 0.5),
         (20.0, TOT, 25.0, 1.0, 0.5, 0.5)]
SRCMAX = {1: 2.15, 3: 2.85, 5: 2.38}                   # shots cut in the source: slow down a little
FADES = {2: ",fade=t=out:st=4.85:d=0.15", 3: ",fade=t=in:st=0.15:d=0.65"}   # dip to black into «2026»                                       # bed+phone part is shorter: play it a bit slower

lst = os.path.join(WK, "list.txt")
with open(lst, "w") as L:
    for n, (a, b, s0, z, fx, fy) in enumerate(SHOTS):
        d = b - a; sd = SRCMAX.get(n, d); sp = sd / d
        cw = int(720 / z) // 2 * 2; ch = int(1280 / z) // 2 * 2
        x = int(min(max(fx * 720 - cw / 2, 0), 720 - cw)); y = int(min(max(fy * 1280 - ch / 2, 0), 1280 - ch))
        f = os.path.join(WK, f"s{n}.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s0:.3f}", "-i", os.path.join(SRC, "main.mov"), "-t", f"{sd:.3f}", "-an",
                        "-vf", f"setpts=(PTS-STARTPTS)/{sp:.4f},crop={cw}:{ch}:{x}:{y},scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS}{FADES.get(n, '')}",
                        "-t", f"{d:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", f], check=True)
        L.write(f"file 's{n}.mp4'\n")
base = os.path.join(WK, "base.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base], check=True)

# ---- overlay layers (drawn once, composed per frame) ----
def shadow_text(img, xy, text, f, fill=(255, 255, 255), sh=(0, 0, 0, 170), off=(3, 4), blur=3, anchor="mm"):
    s = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(s).text((xy[0] + off[0], xy[1] + off[1]), text, font=f, fill=sh, anchor=anchor)
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(blur))); ImageDraw.Draw(img).text(xy, text, font=f, fill=fill, anchor=anchor)

def year(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); shadow_text(im, (540, 335), t, F_YEAR, sh=(0, 0, 0, 200), off=(3, 4), blur=2); return im
YEAR20, YEAR26 = year("2020"), year("2026")

def toast(t):                                          # Telegram "history deleted" toast with countdown
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((156, 390, 924, 470), 22, fill=(24, 24, 27, 238))
    left = max(0.0, 4.0 - t); num = max(1, math.ceil(left - 1e-6))
    cx, cy, r = 204, 430, 21
    d.arc((cx - r, cy - r, cx + r, cy + r), -90, -90 + 360 * min(1, left / 4.0), fill=(255, 255, 255), width=3)
    d.text((cx, cy + 1), str(num), font=F_NUM, fill=(255, 255, 255), anchor="mm")
    d.text((250, 404), "История удалена для обоих", font=F_TOAST, fill=(255, 255, 255))
    d.text((250, 434), "участников.", font=F_TOAST, fill=(255, 255, 255))
    d.text((898, 430), "Отмена", font=F_UNDO, fill=(98, 168, 234), anchor="rm")
    return im

def field(text, cursor):                               # Telegram input bar with send button
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((198, 420, 900, 496), 38, fill=(28, 28, 31, 235))
    d.text((222, 458), text, font=F_FIELD, fill=(238, 238, 240), anchor="lm")
    if cursor:
        x = 222 + d.textlength(text, font=F_FIELD) + 3; d.rectangle((x, 438, x + 3, 478), fill=(64, 140, 255))
    ex, ey = 856, 458                                  # emoji glyph
    d.ellipse((ex - 17, ey - 17, ex + 17, ey + 17), outline=(150, 150, 155), width=3)
    d.ellipse((ex - 8, ey - 6, ex - 4, ey - 2), fill=(150, 150, 155)); d.ellipse((ex + 4, ey - 6, ex + 8, ey - 2), fill=(150, 150, 155))
    d.arc((ex - 9, ey - 6, ex + 9, ey + 10), 20, 160, fill=(150, 150, 155), width=3)
    bx, by, br = 946, 458, 38
    d.ellipse((bx - br, by - br, bx + br, by + br), fill=(52, 120, 246))
    d.polygon([(bx - 18, by - 2), (bx + 17, by - 15), (bx + 8, by + 17), (bx + 1, by + 4)], fill=(255, 255, 255))
    d.line([(bx + 17, by - 15), (bx + 1, by + 4)], fill=(52, 120, 246), width=3)
    return im

def sub(lines):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for k, l in enumerate(lines): shadow_text(im, (540, 1388 + k * 58), l, F_SUB, sh=(0, 0, 0, 210), off=(2, 3), blur=3)
    return im
SUBS = [(4.0, 6.35, sub(["- жаль что не", "получилось..."])), (6.45, 8.7, sub(["-ну в следующий раз точно", "всё получится"])),
        (13.4, 15.05, sub(["-в п*зду, не хочу", "знакомиться"]))]

MSG = "Привет, может быть"
def typed(t):                                          # how much of the message is in the field at time t
    if t < 9.2: return None
    if t < 10.0: return MSG[:max(1, int(len(MSG) * (t - 9.2) / 0.8) + 1)]
    if t < 12.35: return MSG
    k = len(MSG) - int((t - 12.35) / 0.62 * len(MSG)); return MSG[:max(0, k)]
fcache = {}

F_BUB = font("Inter:style=Medium", 42); F_BUBB = font("Inter:style=Bold", 42)

def bubble(lines, y):                                  # chat-style plaque over the video, like her earlier reel
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def w(parts): return sum(d.textlength(t, font=F_BUBB if b else F_BUB) for t, b in parts)
    bw = max(w(l) for l in lines) + 76; bh = len(lines) * 54 + 40
    x0 = 540 - bw / 2
    d.rounded_rectangle((x0, y, x0 + bw, y + bh), 36, fill=(26, 26, 30, 175))
    for k, l in enumerate(lines):
        x = 540 - w(l) / 2; yy = y + 20 + 27 + k * 54
        for t, b in l:
            d.text((x, yy), t, font=F_BUBB if b else F_BUB, fill=PINK if b else (245, 245, 247), anchor="lm"); x += d.textlength(t, font=F_BUBB if b else F_BUB)
    return im, bh
def cta():
    msgs = [[[("если сейчас проживаешь", 0)], [("период одиночества —", 0)]], [[("не проходи его одна", 0)]],
            [[("пиши ", 0), ("ПРАЙМ", 1)]], [[("вышлю доступ в закрытое", 0)], [("комьюнити поддержки", 0)]]]
    out = []; y = 470
    for m in msgs:
        im, bh = bubble(m, y); out.append(im); y += bh + 22
    return out
CTA = cta()

def overlay(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if 1.0 <= t < 4.0:
        im.alpha_composite(YEAR20); im.alpha_composite(toast(t))
    if 9.0 <= t < 13.0:
        im.alpha_composite(YEAR26)
        s = typed(t)
        if s is not None:
            blink = (t < 10.0) or (t >= 12.35) or (int((t - 10.0) / 0.5) % 2 == 0)
            key = (s, blink)
            if key not in fcache: fcache[key] = field(s, blink)
            im.alpha_composite(fcache[key])
    for a, b, s in SUBS:
        if a <= t < b: im.alpha_composite(s)
    for k, c in enumerate(CTA):                         # messages pop in one after another
        t0 = END + 0.2 + k * 0.45
        if t >= t0:
            a = min(1.0, (t - t0) / 0.25)
            if a < 1: c = c.copy(); c.putalpha(c.getchannel("A").point(lambda v: int(v * a)))
            im.alpha_composite(c)
    return im

# black dip into 2026 and darkened CTA tail are done in ffmpeg; overlay frames piped as raw RGBA
N = int(round(TOT * FPS))
music = os.path.join(WK, "music.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(SRC, "ref.mp4"), "-filter_complex",
                f"[0:a]atrim=0:{END + 0.25},asetpts=PTS-STARTPTS[a];[0:a]atrim=9.0:{9.0 + TOT - END + 0.6},asetpts=PTS-STARTPTS[b];"
                f"[a][b]acrossfade=d=0.25,atrim=0:{TOT},afade=t=out:st={TOT - 1.6}:d=1.6[o]", "-map", "[o]", "-ar", "48000", music], check=True)
fc = (f"[0:v]null[bg];"
      f"[1:v]format=rgba[ov];[bg][ov]overlay=0:0:format=auto,format=yuv420p,fade=t=out:st={TOT - 0.4}:d=0.4[v]")
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", base, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-i", music, "-filter_complex", fc, "-map", "[v]", "-map", "2:a", "-t", f"{TOT:.3f}",
                      "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                      "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for i in range(N):
    p.stdin.write(overlay(i / FPS).tobytes())
p.stdin.close(); p.wait()
print("done", OUT, TOT)
