# Шаг 5. Сборка по edl.json. F: человек на весь кадр (зум 1.12 по лицу); S: человек слева 780px + фон со слайдом (canvas/SNN.png).
# Запуск: venv/bin/python render.py [выход.mp4] [тест_сек]   — второй аргумент: собрать только первые N секунд для проверки.
# Сегменты кэшируются в $M/seg (*.done) — если процесс прервался (сон Mac, лимит 30 мин), просто запусти снова.
import json, subprocess, os, hashlib, statistics, sys, math, platform
from concurrent.futures import ThreadPoolExecutor
import numpy as np
M = os.environ.get('M', os.path.expanduser('~/Downloads/montage')); FF = M + '/bin/ffmpeg'; FP = M + '/bin/ffprobe'
SRC = os.environ['SRC']; CV = os.environ.get('CANVAS', M + '/canvas')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('OUT', os.path.expanduser('~/Downloads/Монтаж.mp4'))
ONLY = float(sys.argv[2]) if len(sys.argv) > 2 else None
MAC = platform.system() == 'Darwin'
# На Mac — аппаратное кодирование (VideoToolbox): 35 мин 1080p собираются за ~20 мин на Intel. Иначе libx264.
HW = ['-hwaccel', 'videotoolbox'] if MAC else []
ENC = ['-c:v', 'h264_videotoolbox', '-b:v', '9M', '-maxrate', '14M', '-bufsize', '20M', '-profile:v', 'high'] if MAC else ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20']
edl = json.load(open(M + '/edl.json')); FA = json.load(open(M + '/face.json'))
os.makedirs(M + '/seg', exist_ok=True)
PW = 780                       # ширина колонки с человеком в режиме S (совпадает с canvas.js L.PW)
ZF, ZS = 1.12, 1.08            # зум в режимах F и S
def face(a, b):
    fs = [f for f in FA if a - 1 <= f[0] <= b + 1 and f[1] is not None] or [f for f in FA if a - 30 <= f[0] <= b + 30 and f[1] is not None]
    return (statistics.median(f[1] for f in fs), statistics.median(f[2] for f in fs)) if fs else (0.5, 0.26)
def luma(t):
    r = subprocess.run([FF, '-v', 'error', '-ss', f'{t:.2f}', '-i', SRC, '-frames:v', '1', '-vf', 'scale=160:90,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    return float(np.frombuffer(r, np.uint8).mean()) / 255 if r else 0.3
def blocks(cl):
    out = []
    for c in cl:
        k = (c['m'], c['s'])
        if out and out[-1][0] == k and c['a'] - out[-1][1][-1]['b'] < 120: out[-1][1].append(c)
        else: out.append((k, [c]))
    return out
if ONLY:
    acc, cl = 0, []
    for c in edl:
        if acc >= ONLY: break
        cl.append(c); acc += c['b'] - c['a']
    edl = cl
REF = luma(60)   # эталон яркости — 1-я минута; если свет «уплывает», блоки подтягиваются гаммой к нему
def job(blk):
    (m, s), cl = blk
    a0, b0 = cl[0]['a'], cl[-1]['b']; dur = f'{b0 - a0 + 0.1:.3f}'
    out = M + '/seg/' + hashlib.md5(json.dumps(['v1', SRC, m, s, cl]).encode()).hexdigest()[:16]
    if os.path.exists(out + '.done'): return out
    sel = '+'.join(f"between(t,{c['a'] - a0:.3f},{c['b'] - a0:.3f})" for c in cl)
    g = statistics.mean(luma(a0 + (b0 - a0) * k) for k in (0.2, 0.5, 0.8))
    gm = min(1.5, max(0.9, math.log(max(g, .05)) / math.log(max(REF, .05))))
    pre = f"fps=30,select='{sel}',setpts=N/30/TB,setsar=1,eq=gamma={gm:.3f}"
    fx, fy = face(a0, b0)
    if m == 'F':
        ch = int(1080 / ZF) // 2 * 2; cw = int(ch * 16 / 9) // 2 * 2
        x = int(min(max(fx * 1920 - cw / 2, 0), 1920 - cw)); y = int(min(max(fy * 1080 - ch * 0.3, 0), 1080 - ch))
        inp = ['-ss', f'{a0:.3f}', '-t', dur, '-i', SRC]
        fc = f"[0:v]{pre},crop={cw}:{ch}:{x}:{y},scale=1920:1080:flags=lanczos,setsar=1,format=yuv420p[v]"
    else:
        ch = int(1080 / ZS) // 2 * 2; cw = int(ch * PW / 1080) // 2 * 2
        x = int(min(max(fx * 1920 - cw / 2, 0), 1920 - cw)); y = int(min(max(fy * 1080 - ch * 0.3, 0), 1080 - ch))
        inp = ['-ss', f'{a0:.3f}', '-t', dur, '-i', SRC, '-loop', '1', '-framerate', '30', '-i', f'{CV}/S{s:02d}.png']
        fc = f"[0:v]{pre},crop={cw}:{ch}:{x}:{y},scale={PW}:1080:flags=lanczos,setsar=1[p];[1:v]setsar=1,format=yuv420p[c];[c][p]overlay=0:0:shortest=1,format=yuv420p[v]"
    subprocess.run([FF, '-v', 'error', '-y', *HW, *inp, '-filter_complex', fc, '-map', '[v]', '-an', *ENC, '-r', '30', out + '.mp4'], check=True)
    n = int(subprocess.run([FP, '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', out + '.mp4'], capture_output=True, text=True).stdout.strip())
    # звук режем тем же select и подгоняем точно под число кадров (1600 сэмплов на кадр при 48 кГц/30 fps) — без рассинхрона
    subprocess.run([FF, '-v', 'error', '-y', '-ss', f'{a0:.3f}', '-t', dur, '-i', SRC, '-map', '0:a:0', '-af',
                    f"aselect='{sel}',asetpts=N/SR/TB,aresample=48000,highpass=f=70,afade=t=in:d=0.02,apad,atrim=end_sample={1600 * n}", '-ac', '2', '-c:a', 'pcm_s16le', out + '.wav'], check=True)
    open(out + '.done', 'w').write(str(n)); print('seg', m, s, round(b0 - a0), flush=True); return out
with ThreadPoolExecutor(int(os.environ.get('J', 2))) as ex: segs = list(ex.map(job, blocks(edl)))
open(M + '/seg/vl.txt', 'w').write(''.join(f"file '{x}.mp4'\n" for x in segs)); open(M + '/seg/al.txt', 'w').write(''.join(f"file '{x}.wav'\n" for x in segs))
# итоговый звук: шумодав, мягкий компрессор, громкость -16 LUFS (стандарт YouTube/Telegram)
subprocess.run([FF, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', M + '/seg/vl.txt', '-f', 'concat', '-safe', '0', '-i', M + '/seg/al.txt', '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                '-af', 'afftdn=nf=-60,acompressor=threshold=-28dB:ratio=2.5:attack=10:release=200,loudnorm=I=-16:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', OUT], check=True)
print('done', OUT)
