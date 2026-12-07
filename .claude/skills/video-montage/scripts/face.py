# Шаг 3. Где лицо в кадре: 2 кадра/с, Haar-каскад OpenCV (<5).
# Пишет face.json [[t, cx, cy, w] | [t, None, None, None]] и контактные листы sheets/sNN.jpg (кадр раз в 10 с, 8x6).
# Красный таймкод на листе = лица нет. Прогоны «лица нет» ≥ 1.5 с печатаются в конце — кандидаты на вырез.
import subprocess, json, numpy as np, cv2, os
M = os.environ.get('M', os.path.expanduser('~/Downloads/montage')); SRC = os.environ['SRC']
W, H = 480, 270
p = subprocess.Popen([M + '/bin/ffmpeg', '-v', 'error', '-i', SRC, '-vf', f'fps=2,scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
cc = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
cp = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_profileface.xml')
res, thumbs, i = [], [], 0
os.makedirs(M + '/sheets', exist_ok=True)
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    f = np.frombuffer(b, np.uint8).reshape(H, W, 3); g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    fs = cc.detectMultiScale(g, 1.1, 5, minSize=(30, 30))
    if len(fs) == 0: fs = cp.detectMultiScale(g, 1.1, 5, minSize=(30, 30))
    t = i / 2
    if len(fs):
        x, y, w, h = max(fs, key=lambda r: r[2] * r[3]); res.append([t, round((x + w / 2) / W, 3), round((y + h / 2) / H, 3), round(w / W, 3)])
    else: res.append([t, None, None, None])
    if i % 20 == 0:
        th = cv2.resize(f, (240, 135)); cv2.putText(th, f'{int(t)//60}:{int(t)%60:02d}', (4, 16), 0, 0.5, (0, 255, 255) if len(fs) else (0, 0, 255), 1); thumbs.append(th)
    i += 1
json.dump(res, open(M + '/face.json', 'w'))
for k in range(0, len(thumbs), 48):
    ch = thumbs[k:k + 48]; ch += [np.zeros_like(thumbs[0])] * (48 - len(ch))
    cv2.imwrite(f'{M}/sheets/s{k // 48:02d}.jpg', np.vstack([np.hstack(ch[r * 8:(r + 1) * 8]) for r in range(6)]), [cv2.IMWRITE_JPEG_QUALITY, 70])
run = None
for t, x, *_ in res + [[1e9, 1]]:
    if x is None: run = t if run is None else run
    else:
        if run is not None and t - run >= 1.5: print(f'нет лица {int(run)//60}:{run%60:04.1f} – {int(t)//60}:{t%60:04.1f} ({t-run:.1f} с)')
        run = None
