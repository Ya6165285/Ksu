# Шаг 4. Монтажный план → edl.json. Берёт план из plan.json (см. examples/plan_week2.json).
#   cut   — что вырезать целиком: [["мм:сс.с", "мм:сс.с"], ...] (выход из кадра, оговорки, «это не надо», хвост)
#   plan  — с какого момента какой режим: ["мм:сс.с", "F"|"S", номер_слайда]; F = на весь кадр, S = слева + слайд справа
#   end   — где закончить
#   keep_pauses_from — с этого момента паузы НЕ режем (медитация)
# Паузы в лекции длиннее 0.7 с сжимаются (по 0.2 с остаётся с каждой стороны).
import json, subprocess, os, sys
M = os.environ.get('M', os.path.expanduser('~/Downloads/montage'))
PL = json.load(open(sys.argv[1] if len(sys.argv) > 1 else M + '/plan.json'))
def T(s):
    m, x = s.split(':'); return int(m) * 60 + float(x)
END = T(PL['end']); MED = T(PL.get('keep_pauses_from', PL['end']))
NOISE = PL.get('silence_db', -54)   # порог тишины: шум комнаты ≈ -70 дБ, речь ≈ -45. Проверь на своём звуке!
r = subprocess.run([M + '/bin/ffmpeg', '-nostats', '-i', M + '/audio16.wav', '-af', f'silencedetect=noise={NOISE}dB:d=0.7', '-f', 'null', '-'], capture_output=True, text=True).stderr
sil, st = [], None
for l in r.splitlines():
    if 'silence_start' in l: st = float(l.split('silence_start:')[1].split()[0])
    if 'silence_end' in l and st is not None: sil.append((st, float(l.split('silence_end:')[1].split()[0]))); st = None
holes = [(T(a), T(b)) for a, b in PL['cut']] + [(END, 1e9)]
holes += [(a + 0.2, b - 0.2) for a, b in sil if b < MED and b - a > 0.7]
holes.sort()
keep, t = [], 0.0
for a, b in holes:
    if a > t: keep.append([t, min(a, END)])
    t = max(t, b)
keep = [k for k in keep if k[1] - k[0] > 0.12 and k[0] < END]
P = [(T(a), m, s) for a, m, s in PL['plan']]
clips = []
for a, b in keep:
    for i, (pa, m, s) in enumerate(P):
        pb = P[i + 1][0] if i + 1 < len(P) else 1e9
        x, y = max(a, pa), min(b, pb)
        if y - x > 0.05: clips.append(dict(a=round(x, 3), b=round(y, 3), m=m, s=s))
json.dump(clips, open(M + '/edl.json', 'w'))
tot = sum(c['b'] - c['a'] for c in clips)
print(len(clips), 'кусков, итог', round(tot / 60, 2), 'мин, вырезано', round((END - tot) / 60, 2), 'мин')
