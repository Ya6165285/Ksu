# Шаг 6. Проверка: длительность, громкость и лист из 13 кадров check.jpg по всему ролику.
import subprocess, os, sys
from PIL import Image
M = os.environ.get('M', os.path.expanduser('~/Downloads/montage')); F = sys.argv[1]
d = float(subprocess.run([M + '/bin/ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', F], capture_output=True, text=True).stdout)
print('длительность', round(d / 60, 2), 'мин')
r = subprocess.run([M + '/bin/ffmpeg', '-nostats', '-i', F, '-map', '0:a', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
print([l.strip() for l in r.splitlines() if l.strip().startswith('I:')][-1])
s = Image.new('RGB', (480 * 4, 270 * 4), 'white')
for i in range(13):
    t = d * (i + 0.5) / 13
    b = subprocess.run([M + '/bin/ffmpeg', '-v', 'error', '-ss', f'{t:.1f}', '-i', F, '-frames:v', '1', '-vf', 'scale=480:270', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    if len(b) == 480 * 270 * 3: s.paste(Image.frombytes('RGB', (480, 270), b), ((i % 4) * 480, (i // 4) * 270))
s.save(M + '/check.jpg', quality=75); print('кадры →', M + '/check.jpg')
