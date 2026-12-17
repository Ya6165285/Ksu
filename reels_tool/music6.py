"""Six different soft meditative tracks (synthesized, royalty-free). usage: python3 music6.py OUTDIR"""
import sys, wave, numpy as np
OUT = sys.argv[1]; sr = 48000; L = 120
def hz(m): return 440 * 2 ** ((m - 69) / 12)

def pad(chords, dur, rng, bright=0.1, det=0.4, swell=0.1):
    n_all = sr * L; out = np.zeros(n_all)
    for k in range(int(L / dur) + 1):
        c = chords[k % len(chords)]; seg = dur + 6; i0 = int(k * dur * sr); n = min(int(seg * sr), n_all - i0)
        if n <= 0: break
        tt = np.arange(n) / sr; env = np.minimum(1, tt / 3.5) * np.clip((seg - tt) / 4.5, 0, 1)
        s = np.zeros(n)
        for m in c:
            for d in (-det, det):
                f = hz(m) * (1 + d / 100); ph = rng.uniform(0, 6.28)
                s += np.sin(2 * np.pi * f * tt + ph) * 0.6 + np.sin(2 * np.pi * 2 * f * tt + ph) * bright
        out[i0:i0 + n] += s * env * (1 + swell * np.sin(2 * np.pi * 0.08 * tt))
    return out

def notes(out, scale, rng, gap, kind, amp, dur=6.0):
    t = 1.0
    while t < L - dur - 1:
        m = scale[rng.integers(len(scale))]; i0 = int(t * sr); n = int(dur * sr); tt = np.arange(n) / sr; f = hz(m)
        if kind == "bell":
            x = (np.sin(2*np.pi*f*tt) + 0.3*np.sin(2*np.pi*f*2.01*tt)) * np.exp(-tt*0.9) * np.minimum(1, tt/0.02)
        elif kind == "bowl":   # singing bowl: inharmonic partials, long decay, slow beating
            x = sum(a*np.sin(2*np.pi*f*r*tt)*(1+0.3*np.sin(2*np.pi*0.7*tt)) for r, a in ((1,1),(2.76,0.4),(5.4,0.15))) * np.exp(-tt*0.45) * np.minimum(1, tt/0.05)
        elif kind == "pluck":  # soft piano-like
            x = (np.sin(2*np.pi*f*tt) + 0.4*np.sin(2*np.pi*2*f*tt)*np.exp(-tt*3) + 0.15*np.sin(2*np.pi*3*f*tt)*np.exp(-tt*5)) * np.exp(-tt*1.6) * np.minimum(1, tt/0.008)
        elif kind == "box":    # music box
            x = (np.sin(2*np.pi*f*tt) + 0.5*np.sin(2*np.pi*f*4.0*tt)*np.exp(-tt*6)) * np.exp(-tt*2.5) * np.minimum(1, tt/0.004)
        elif kind == "flute":  # long breathy sine note
            env = np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 1.5
            x = (np.sin(2*np.pi*f*tt + 0.004*np.sin(2*np.pi*5*tt)*f/5) + 0.2*np.sin(2*np.pi*2*f*tt)) * env
        out[i0:i0 + n] += x * amp
        t += gap() if callable(gap) else gap
    return out

def reverb(x, rng, secs=3.0, decay=2.2, mix=0.55):
    ir_n = int(secs * sr); ir = rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / sr * decay); ir[0] = 4
    N = 1 << int(np.ceil(np.log2(len(x) + ir_n)))
    wet = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:len(x)]
    return x / np.abs(x).max() * (1 - mix) + wet / np.abs(wet).max() * mix

def save(y, name):
    y = (y / np.abs(y).max() * 0.8 * 32767).astype(np.int16)
    w = wave.open(f"{OUT}/{name}.wav", "w"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(y.tobytes()); w.close()

# 1 — warm C major, gentle bells
r = np.random.default_rng(1)
x = pad([[48,55,60,64,71],[45,52,57,60,64],[41,48,57,60,64],[43,50,55,62,67]], 10, r)
save(reverb(notes(x, [72,74,76,79,81,84], r, lambda: r.uniform(2.5,5), "bell", 0.9), r), "m1")
# 2 — deep A minor drone + singing bowls
r = np.random.default_rng(2)
x = pad([[33,45,52,57,60],[33,45,52,57,64]], 16, r, bright=0.05, det=0.25, swell=0.2)
save(reverb(notes(x, [57,60,64,69], r, lambda: r.uniform(5,8), "bowl", 1.4, dur=9), r, secs=4, decay=1.6), "m2")
# 3 — D major soft piano arpeggios
r = np.random.default_rng(3)
x = pad([[50,57,62,66],[47,54,59,62],[43,50,55,59],[45,52,57,61]], 8, r, bright=0.08) * 0.7
arp = [62,66,69,74,69,66]; t = 0.8; i = 0
while t < L - 7:
    m = arp[i % len(arp)] + (0 if (i // 24) % 2 == 0 else -3); i0 = int(t*sr); n = int(4*sr); tt = np.arange(n)/sr
    x[i0:i0+n] += (np.sin(2*np.pi*hz(m)*tt) + 0.35*np.sin(2*np.pi*2*hz(m)*tt)*np.exp(-tt*3)) * np.exp(-tt*1.8) * np.minimum(1, tt/0.008) * 0.55
    t += 0.66; i += 1
save(reverb(x, r, secs=2.5, decay=2.6, mix=0.5), "m3")
# 4 — F lydian airy shimmer, breathing swells
r = np.random.default_rng(4)
x = pad([[41,53,60,64,67,71],[43,55,62,67,71,74]], 12, r, bright=0.18, det=0.7, swell=0.35)
save(reverb(x, r, secs=4.5, decay=1.4, mix=0.65), "m4")
# 5 — E minor drone + slow flute melody
r = np.random.default_rng(5)
x = pad([[40,52,59,64],[40,52,59,62]], 14, r, bright=0.05, det=0.3) * 0.8
save(reverb(notes(x, [64,67,69,71,74,76], r, lambda: r.uniform(3.5,5.5), "flute", 0.7, dur=5), r, secs=3.5, decay=1.8), "m5")
# 6 — G major music box
r = np.random.default_rng(6)
x = pad([[43,55,59,62],[40,52,55,59],[36,48,55,64],[38,50,57,62]], 9, r, bright=0.06) * 0.75
save(reverb(notes(x, [79,81,83,86,88,91], r, lambda: r.choice([0.75,1.5,1.5,2.25]), "box", 0.6, dur=3), r, secs=2.8, decay=2.0), "m6")
