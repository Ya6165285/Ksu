"""Cut a talking-head clip into a reel: drop takes/pauses, burn subtitles, hook, club + PRAIM overlays.
usage: python3 reelmake.py SPEC_ID   (specs in r3/specs.json, run from r3/)"""
import sys, json, wave, re, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sid = sys.argv[1]
SP = json.load(open("specs.json"))[sid]
W, H = 1080, 1920
words = json.load(open(f"a/{SP['src']}.json"))
F = "/usr/share/fonts/opentype/inter/"
def font(n, s): return ImageFont.truetype(F + n, s)
EMO = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)

# ---------- which words are kept ----------
drop = set()
for a, b in SP.get("drop", []): drop.update(range(a, b + 1))
lo, hi = SP.get("range", [0, len(words) - 1])
keep = [i for i in range(lo, hi + 1) if i not in drop]

# ---------- speech activity from audio energy ----------
w = wave.open(f"a/{SP['src']}.wav"); sr = w.getframerate()
a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
hop = int(sr * 0.02)
rms = np.sqrt(np.mean(a[: len(a) // hop * hop].reshape(-1, hop) ** 2, axis=1) + 1e-12)
db = 20 * np.log10(rms)
floor = np.percentile(db, 10)
voiced = db > floor + SP.get("thr", 11)

def silences(t0, t1, minlen=0.32):
    """silent stretches inside [t0,t1] longer than minlen."""
    i0, i1 = int(t0 / 0.02), int(t1 / 0.02)
    out, run = [], None
    for i in range(i0, min(i1, len(voiced))):
        if not voiced[i]:
            run = i if run is None else run
        else:
            if run is not None and (i - run) * 0.02 >= minlen: out.append((run * 0.02, i * 0.02))
            run = None
    if run is not None and (i1 - run) * 0.02 >= minlen: out.append((run * 0.02, i1 * 0.02))
    return out

# contiguous runs of kept words -> source intervals
runs, cur = [], None
for i in keep:
    s, e = words[i][0], words[i][1]
    if cur and i == cur[2] + 1: cur[1] = e; cur[2] = i
    else:
        if cur: runs.append(cur)
        cur = [s, e, i]
runs.append(cur)
PAD0, PAD1, KEEPSIL = 0.10, 0.14, 0.12
iv = []
for s, e, _ in runs:
    s, e = max(0, s - PAD0), e + PAD1
    pos = s
    for a0, a1 in silences(s, e):
        if a0 + KEEPSIL > pos: iv.append([pos, a0 + KEEPSIL])
        pos = max(pos, a1 - KEEPSIL)
    if e > pos: iv.append([pos, e])
# remove explicit source-time drops
for d0, d1 in SP.get("drop_t", []):
    nv = []
    for s0, e0 in iv:
        if e0 <= d0 or s0 >= d1: nv.append([s0, e0]); continue
        if s0 < d0: nv.append([s0, d0])
        if e0 > d1: nv.append([d1, e0])
    iv = nv
# merge tiny gaps / tiny pieces
m = []
for s, e in iv:
    if m and s - m[-1][1] < 0.05: m[-1][1] = max(m[-1][1], e)
    elif e - s > 0.06: m.append([s, e])
iv = m

def out_t(t):
    acc = 0.0
    for s, e in iv:
        if t < s: return acc
        if t <= e: return acc + t - s
        acc += e - s
    return acc
TOTAL = sum(e - s for s, e in iv)

# ---------- subtitles ----------
GLOB = {"prime": "ПРАЙМ", "прайм": "ПРАЙМ", "air": "ЭРУ", "эру": "ЭРУ", "праймеру": "ПРАЙМ-ЭРУ", "праймэру": "ПРАЙМ-ЭРУ",
        "наторо": "на таро", "мациональных": "эмоциональных", "потрясающей": "потрясающий", "светлечки": "светлячки",
        "бедитаций": "медитаций", "торологам": "тарологам", "ясной": "ясным", "качеля": "качели",
        "преврешается": "превращается", "блокировке": "блокировки", "разблокировке": "разблокировки", "дни": "одни и",
        "просирать": "прос*рать"}
OV = {int(k): v for k, v in SP.get("fix", {}).items()}
def txt(i):
    if i in OV: return OV[i]
    t = words[i][2].strip().strip("«»")
    mm = re.match(r"^(.*?)([.,!?…:;]*)$", t)
    core, p = mm.group(1), mm.group(2)
    rep = GLOB.get(core.lower())
    if rep: core = rep
    return core + p

def norm(t):
    t = t.strip().strip("«»"); mm = re.match(r"^(.*?)([.,!?…:;]*)$", t)
    core, p = mm.group(1), mm.group(2); rep = GLOB.get(core.lower())
    return (rep or core) + p
def inside(t): return any(s0 <= t <= e0 for s0, e0 in iv)
SUB = []
pf = f"a/{SP['src']}_patch.json"
PR = json.load(open(pf)) if os.path.exists(pf) else None
FT = SP.get("fixt", {})
for i in keep:
    if PR and PR["region"][0] <= words[i][0] < PR["region"][1]: continue
    SUB.append((words[i][0], words[i][1], txt(i)))
if PR:
    for s0, e0, t in PR["words"]:
        k = f"{s0:.1f}"; SUB.append((s0, e0, FT[k] if k in FT else norm(t)))
SUB = sorted(x for x in SUB if x[2] and inside((x[0] + x[1]) / 2))
chunks, cur = [], []
for x in SUB:
    t = x[2]
    cur.append(x)
    L = sum(len(x[2]) + 1 for x in cur)
    if re.search(r"[.!?…]$", t) or (re.search(r"[,:;]$", t) and L > 8) or len(cur) >= 4 or L > 19:
        chunks.append(cur); cur = []
if cur: chunks.append(cur)

def tc(t):
    t = max(0, t); h = int(t // 3600); mi = int(t % 3600 // 60); s = t % 60
    return f"{h}:{mi:02d}:{s:05.2f}"

cta = SP.get("cta")  # [prime_word_idx, cta_end_word_idx] or {"tail": seconds}
if cta and "tail" not in cta:
    T_P = out_t(words[cta[0]][0]); T_E = out_t(words[cta[1]][1]) + 0.3
elif cta:
    T_E = TOTAL; T_P = TOTAL - cta["tail"]
HOOK_T = SP.get("hook_t", 3.6)

ass = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
       "Style: S,Inter ExtraBold,74,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,0,0,1,5,3,5,60,60,0,1",
       "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
for k, ch in enumerate(chunks):
    s = out_t(ch[0][0]); e = out_t(ch[-1][1])
    if k + 1 < len(chunks): e = min(max(e, s + 0.35) + 0.25, out_t(chunks[k + 1][0][0]))
    if s < HOOK_T - 0.05 and SP.get("hook"): pass
    y = 1430
    if cta and T_P - 0.2 <= s <= T_E: y = 560  # move up while club overlays cover the lower half
    text = " ".join(x[2] for x in ch).upper()
    text = text.replace("ПРАЙМ ЭРУ", "ПРАЙМ-ЭРУ").replace(" -", "-")
    ass.append(f"Dialogue: 0,{tc(s)},{tc(e)},S,,0,0,0,,{{\\pos({W//2},{y})\\fad(60,60)}}{text}")
open(f"out/{sid}.ass", "w").write("\n".join(ass))

# ---------- overlay images ----------
def emoji(ch, size):
    im = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((70, 70), ch, font=EMO, embedded_color=True, anchor="mm")
    im = im.crop(im.getbbox()); return im.resize((size, round(im.height * size / im.width)), Image.LANCZOS)
def with_shadow(im, pad=36, alpha=160):
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, alpha), (pad, pad + 10, pad + im.width, pad + 10 + im.height), im.split()[3])
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20))); out.alpha_composite(im, (pad, pad)); return out
def canvas(im, cx, y):
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0)); c.alpha_composite(im, (int(cx - im.width / 2), int(y))); return c

def hook_img(lines):
    f = font("Inter-ExtraBold.otf", 66); lh = 84
    tw = max(f.getlength(l) for l in lines)
    pw, ph = int(tw + 90), lh * len(lines) + 56
    im = Image.new("RGBA", (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), 34, fill=(255, 255, 255, 245))
    for k, l in enumerate(lines):
        d.text((pw / 2, 28 + lh * k + lh / 2), l, font=f, fill=(20, 14, 18), anchor="mm")
    return with_shadow(im)

def club_card():
    src = Image.open("in/3307.bin").convert("RGB")
    sc0 = src.width / 1170 if src.width != 1170 else 1
    rows = (22, 250, 478, 934, 1162, 706)
    strips = [src.crop((30, y + 6, 920, y + 62)) for y in rows]
    def flat(x):
        q = np.asarray(x).copy(); q[q.min(axis=2) > 225] = 247; return Image.fromarray(q)
    strips = [flat(x) for x in strips]
    cw = 900; sc = cw / 890
    sh_ = [s.resize((cw, round(56 * sc)), Image.LANCZOS) for s in strips]
    gap = 9; inner_h = sum(x.height for x in sh_) + gap * (len(sh_) - 1) + 42
    pw, ph = 975, 225 + inner_h + 33
    im = Image.new("RGBA", (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), 60, fill=(28, 18, 26, 238), outline=(255, 255, 255, 40), width=3)
    d.text((pw / 2, 75), "Что внутри клуба ICON WOMAN", font=font("Inter-Bold.otf", 54), fill="white", anchor="mm")
    d.text((pw / 2, 153), "вера · самоценность · отношения", font=font("Inter-SemiBold.otf", 45), fill=(255, 120, 185), anchor="mm")
    x0, y0 = (pw - cw - 30) // 2, 210
    card = Image.new("RGBA", (cw + 30, inner_h), (247, 247, 247, 255))
    mk = Image.new("L", card.size); ImageDraw.Draw(mk).rounded_rectangle((0, 0, cw + 29, inner_h - 1), 33, fill=255)
    y = 21
    for x in sh_: card.paste(x, (21, y)); y += x.height + gap
    card.putalpha(mk); im.alpha_composite(card, (x0, y0))
    return with_shadow(im)

def panel():
    pw, ph = 975, 600
    im = Image.new("RGBA", (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), 60, fill=(28, 18, 26, 238), outline=(255, 255, 255, 40), width=3)
    d.text((pw / 2, 87), "Хочешь в мой клуб", font=font("Inter-Light.otf", 60), fill="white", anchor="mm")
    d.text((pw / 2, 162), "ICON WOMAN?", font=font("Inter-Bold.otf", 69), fill="white", anchor="mm")
    d.text((pw / 2, 258), "Напиши в комментариях", font=font("Inter-SemiBold.otf", 48), fill=(235, 235, 235), anchor="mm")
    fp = font("Inter-Black.otf", 99); bw, bh = int(fp.getlength("ПРАЙМ") + 135), 156
    bx0, by0 = (pw - bw) / 2, 378 - bh / 2
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle((bx0 - 9, by0 - 9, bx0 + bw + 9, by0 + bh + 9), 90, fill=(255, 92, 170, 170))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(24))); d = ImageDraw.Draw(im)
    d.rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), 82, fill=(255, 79, 163))
    d.text((pw / 2, 381), "ПРАЙМ", font=fp, fill="white", anchor="mm")
    f2 = font("Inter-Regular.otf", 45); t2 = "и я пришлю тебе доступ"; e = emoji("🤍", 45)
    tw = f2.getlength(t2); x = (pw - tw - e.width - 15) / 2
    d.text((x, 525), t2, font=f2, fill=(235, 235, 235), anchor="lm")
    im.alpha_composite(e, (int(x + tw + 15), int(525 - e.height / 2)))
    return with_shadow(im)

layers = []  # (png, t0, t1)
if SP.get("hook"):
    hk = hook_img(SP["hook"]); canvas(hk, W / 2, SP.get("hook_y", 170)).save(f"out/{sid}_hook.png")
    layers.append((f"out/{sid}_hook.png", 0, HOOK_T))
if cta:
    pn = panel(); cc = club_card()
    T_C = T_P + SP.get("panel_s", 3.2)
    canvas(pn, W / 2, H - pn.height - 110).save(f"out/{sid}_panel.png")
    canvas(cc, W / 2, H - cc.height - 90).save(f"out/{sid}_club.png")
    if T_C < T_E - 0.8:
        layers.append((f"out/{sid}_panel.png", T_P, T_C)); layers.append((f"out/{sid}_club.png", T_C, T_E))
    else:
        layers.append((f"out/{sid}_panel.png", T_P, T_E))

# ---------- render ----------
sel = "+".join(f"between(t,{s:.3f},{e:.3f})" for s, e in iv)
open(f"out/{sid}_sel.txt", "w").write(sel)
inputs = ["-i", f"in/{SP['src']}.bin"]
for p, _, _ in layers: inputs += ["-loop", "1", "-framerate", "30", "-i", p]
fc = [f"[0:v]fps=30,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},select='{sel}',setpts=N/30/TB,format=yuv420p[v0]",
      f"[0:a]aselect='{sel}',asetpts=N/SR/TB,highpass=f=80,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000[ao]"]
last = "v0"
for k, (p, t0, t1) in enumerate(layers):
    fc.append(f"[{k+1}:v]format=rgba,trim=0:{t1+0.5:.3f},fade=t=in:st={t0:.3f}:d=0.3:alpha=1,fade=t=out:st={t1-0.3:.3f}:d=0.3:alpha=1,setpts=PTS-STARTPTS[l{k}]")
    fc.append(f"[{last}][l{k}]overlay=0:0:enable='between(t,{t0:.3f},{t1:.3f})':eof_action=pass[v{k+1}]"); last = f"v{k+1}"
fc.append(f"[{last}]ass=out/{sid}.ass:fontsdir={F}[vo]")
cmd = ["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[vo]", "-map", "[ao]",
       "-t", f"{TOTAL:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", f"out/{sid}.mp4"]
subprocess.run(cmd, check=True)
print(sid, f"{TOTAL:.1f}s", len(iv), "cuts")
