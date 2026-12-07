# Склеивает tr0..N.json (whisper -ojf) в segs.json / words.json с абсолютным временем и tx.txt для чтения.
import json, os, glob
M = os.environ.get('M', os.path.expanduser('~/Downloads/montage'))
L = float(open(f'{M}/part_len.txt').read())
segs, words = [], []
for k in range(len(glob.glob(f'{M}/tr*.json'))):
    d = json.load(open(f'{M}/tr{k}.json', encoding='utf-8')); off = L * k
    for s in d['transcription']:
        a = s['offsets']['from'] / 1000 + off; b = s['offsets']['to'] / 1000 + off
        segs.append([round(a, 2), round(b, 2), s['text'].strip()])
        for t in s.get('tokens', []):
            if t['text'].startswith('[_') or not t['text'].strip(): continue
            words.append([round(t['offsets']['from'] / 1000 + off, 2), round(t['offsets']['to'] / 1000 + off, 2), t['text']])
json.dump(segs, open(f'{M}/segs.json', 'w'), ensure_ascii=False)
json.dump(words, open(f'{M}/words.json', 'w'), ensure_ascii=False)
with open(f'{M}/tx.txt', 'w', encoding='utf-8') as f:
    for a, b, t in segs: f.write(f'{int(a)//60}:{a%60:04.1f}-{int(b)//60}:{b%60:04.1f} {t}\n')
print(len(segs), 'фраз,', len(words), 'слов → tx.txt')
