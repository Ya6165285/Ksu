"""Manifest reel: vision-board tiles pop in around the speaker, manifest text, club ending.
run from r4/: python3 manifest.py"""
import os, math, json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
SP = "/tmp/claude-0/-home-user-Ksu/21eeb84a-cc20-5f20-881d-232b6287b2de/scratchpad"
END = 9.5          # cut of the source (after the last word)
TAIL = 0.0           # held last frame with club ending
TOTAL = END + TAIL
HEAD = (535, 770); REF_HEAD = (360, 430); K = 1.6; HX = 1.28; VY = 0.92

T = {'E': (12, 107, 652, 213, 796), 'F': (196, 193, 717, 302, 881), 'D': (22, 75, 563, 185, 680), 'C': (32, 80, 426, 185, 566),
     'B': (46, 79, 281, 196, 417), 'A': (58, 113, 183, 245, 313), 'G': (66, 473, 115, 590, 270), 'H': (81, 521, 227, 620, 362),
     'I': (86, 537, 328, 656, 368), 'J': (116, 545, 363, 660, 495), 'K': (128, 540, 473, 676, 620), 'L': (144, 527, 583, 629, 698),
     'M': (158, 492, 680, 613, 830), 'N': (172, 444, 785, 568, 853)}
ORDER = list(T)  # appearance order as in the reference
tiles = []
for i, k in enumerate(ORDER):
    f, x0, y0, x1, y1 = T[k]
    im = Image.open(f"fr/{f:04d}.png").convert("RGB").crop((x0, y0, x1, y1))
    w, h = round(im.width * K), round(im.height * K)
    im = im.resize((w, h), Image.LANCZOS).convert("RGBA")
    cx = HEAD[0] + ((x0 + x1) / 2 - REF_HEAD[0]) * K * HX; cy = HEAD[1] + ((y0 + y1) / 2 - REF_HEAD[1]) * K * VY
    cx = min(max(cx, w / 2 + 24), W - w / 2 - 24)
    # soft drop shadow
    pad = 18; sh = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh.paste((0, 0, 0, 90), (pad, pad + 6, pad + w, pad + 6 + h)); sh = sh.filter(ImageFilter.GaussianBlur(10))
    sh.alpha_composite(im, (pad, pad))
    t0 = 0.5 + i * 0.47
    tiles.append((sh, cx, cy, t0))

F = "/usr/share/fonts/opentype/inter/"
serif = ImageFont.truetype(f"{SP}/fonts/PlayfairDisplay.ttf", 92)
f1 = ImageFont.truetype(F + "Inter-Medium.otf", 66)
f2 = ImageFont.truetype(F + "Inter-Light.otf", 50)
GOLD = (246, 230, 190)

def text_block(lines):
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    for (y, txt, fnt, col) in lines: d.text((W // 2, y), txt, font=fnt, fill=col, anchor="mm")
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); a = c.split()[3]
    sh.paste((0, 0, 0, 150), (0, 4), a); sh = sh.filter(ImageFilter.GaussianBlur(9))
    sh.alpha_composite(c); return sh

TX = text_block([(1330, "Manifest", serif, GOLD), (1425, "2027 будет", f1, "white"), (1497, "офигенным!!!", f1, "white"),
                 (1578, "{перешли подружке,", f2, "white"), (1636, "чтобы сбылось}", f2, "white")])
# soft dark shade behind the text so it reads on the white t-shirt
shade = Image.new("L", (W, H), 0); ImageDraw.Draw(shade).ellipse((170, 1230, 910, 1720), fill=150)
shade = shade.filter(ImageFilter.GaussianBlur(70))
SH = Image.new("RGBA", (W, H), (20, 12, 16, 0)); SH.putalpha(shade); SH.alpha_composite(TX); TX = SH

TOP = text_block([(110, "Вступай в челлендж", ImageFont.truetype(F + "Inter-Medium.otf", 56), "white"),
                  (194, "«МОЯ ПРАЙМ-ЭРА»", ImageFont.truetype(f"{SP}/fonts/PlayfairDisplay.ttf", 80), GOLD),
                  (268, "в моём клубе", ImageFont.truetype(F + "Inter-Medium.otf", 50), "white"),
                  (336, "Задания и практики, чтобы стать", ImageFont.truetype(F + "Inter-Light.otf", 44), "white"),
                  (388, "женщиной своей мечты.", ImageFont.truetype(F + "Inter-Light.otf", 44), "white"),
                  (458, "Пиши «ПРАЙМ» — скину доступ", ImageFont.truetype(F + "Inter-Medium.otf", 50), GOLD)])
sh2 = Image.new("L", (W, H), 0); ImageDraw.Draw(sh2).ellipse((50, 20, 1030, 540), fill=160); sh2 = sh2.filter(ImageFilter.GaussianBlur(60))
S2 = Image.new("RGBA", (W, H), (20, 12, 16, 0)); S2.putalpha(sh2); S2.alpha_composite(TOP); TOP = S2
# club ending
clubsrc = Image.open(f"{SP}/r3/in/3307.bin").convert("RGB"); cw = 560
club = clubsrc.resize((cw, round(clubsrc.height * cw / clubsrc.width)), Image.LANCZOS)
mk = Image.new("L", club.size); ImageDraw.Draw(mk).rounded_rectangle((0, 0, club.width - 1, club.height - 1), 34, fill=255)
club = club.convert("RGBA"); club.putalpha(mk)
cpad = 30; cl = Image.new("RGBA", (club.width + 2 * cpad, club.height + 2 * cpad), (0, 0, 0, 0))
s2 = Image.new("RGBA", cl.size, (0, 0, 0, 0)); s2.paste((0, 0, 0, 120), (cpad, cpad + 8, cpad + club.width, cpad + 8 + club.height), mk)
cl.alpha_composite(s2.filter(ImageFilter.GaussianBlur(16))); cl.alpha_composite(club, (cpad, cpad))
CTA = text_block([(250, "Хочешь, чтобы 2027", ImageFont.truetype(F + "Inter-Medium.otf", 62), "white"),
                  (330, "стал твоим годом?", ImageFont.truetype(F + "Inter-Medium.otf", 62), "white"),
                  (455, "Напиши «ПРАЙМ»", ImageFont.truetype(f"{SP}/fonts/PlayfairDisplay.ttf", 96), GOLD),
                  (560, "и я пришлю доступ в мой клуб", f2, "white"),
                  (622, "ICON WOMAN 🦋".replace(" 🦋", ""), ImageFont.truetype(F + "Inter-SemiBold.otf", 54), "white")])

def ease_back(t):
    t = max(0.0, min(1.0, t)); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2

def put(c, im, cx, cy, sc, alpha):
    if alpha <= 0 or sc <= 0.01: return
    w, h = max(1, int(im.width * sc)), max(1, int(im.height * sc))
    x = im.resize((w, h), Image.BILINEAR) if sc != 1 else im.copy()
    if alpha < 1: x.putalpha(x.split()[3].point(lambda v: int(v * alpha)))
    c.alpha_composite(x, (int(cx - w / 2), int(cy - h / 2)))

os.makedirs("ov", exist_ok=True)
N = int(round(TOTAL * FPS))
for n in range(N):
    t = n / FPS
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fade_out = 1.0       # tiles + manifest text leave for the ending
    for im, cx, cy, t0 in tiles:
        if t < t0: continue
        p = (t - t0) / 0.35
        put(c, im, cx, cy, 0.4 + 0.6 * ease_back(p), min(1, p * 2) * fade_out)
    ta = min(1, t / 0.6) * fade_out
    if ta > 0:
        x = TX.copy() if ta >= 1 else TX.copy()
        if ta < 1: x.putalpha(x.split()[3].point(lambda v: int(v * ta)))
        c.alpha_composite(x)
    tc = min(1, max(0, (t - 6.4) / 0.5))
    if tc > 0:
        y = TOP.copy()
        if tc < 1: y.putalpha(y.split()[3].point(lambda v: int(v * tc)))
        c.alpha_composite(y)
    if TAIL > 0 and t > END - 0.1:
        p = (t - END + 0.1) / 0.5
        a = min(1, p)
        x = CTA.copy(); x.putalpha(x.split()[3].point(lambda v: int(v * a))); c.alpha_composite(x)
        put(c, cl, W / 2, 720 + cl.height / 2 + 40 * (1 - ease_back(p)), 1.0, a)
    c.save(f"ov/o{n:05d}.png", compress_level=1)
print("frames", N)

music = SP + "/r3/mus/music7.wav"
fc = (f"[0:v]trim=0:{END},setpts=PTS-STARTPTS,fps={FPS},scale={W}:{H}[base];[1:v]format=rgba[ov];[base][ov]overlay=0:0:shortest=1,format=yuv420p[vo];"
      f"[0:a]atrim=0:{END},asetpts=PTS-STARTPTS,highpass=f=80,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000,aformat=channel_layouts=stereo,afade=t=out:st={END-0.3}:d=0.3[va];"
      f"[2:a]volume=0.16,atrim=0:{END},afade=t=in:d=0.8,afade=t=out:st={END-1.2}:d=1.2[mu];[va][mu]amix=inputs=2:normalize=0:duration=first[ao]")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", "in/main.bin", "-framerate", str(FPS), "-i", "ov/o%05d.png", "-i", music,
                "-filter_complex", fc, "-map", "[vo]", "-map", "[ao]", "-t", f"{END}",
                "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                "-movflags", "+faststart", "out_manifest10.mp4"], check=True)
print("done")
