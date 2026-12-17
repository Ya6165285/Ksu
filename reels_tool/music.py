import numpy as np, wave
sr=48000; L=200; n_all=sr*L
rng=np.random.default_rng(7)
def hz(m): return 440*2**((m-69)/12)
chords=[[48,55,60,64,71],[45,52,57,60,64],[41,48,57,60,64],[43,50,55,62,67]]
dur=10.0; out=np.zeros(n_all)
for k in range(int(L/dur)+1):
    c=chords[k%4]; st=k*dur; seg=dur+6; i0=int(st*sr); n=min(int(seg*sr), n_all-i0)
    if n<=0: break
    tt=np.arange(n)/sr; env=np.minimum(1,tt/3.5)*np.clip((seg-tt)/4.5,0,1)
    s=np.zeros(n)
    for m in c:
        for det in (-0.4,0.4):
            f=hz(m)*(1+det/100); ph=rng.uniform(0,6.28)
            s+=np.sin(2*np.pi*f*tt+ph)*0.6+np.sin(2*np.pi*2*f*tt+ph)*0.1
    out[i0:i0+n]+=s*env*(1+0.15*np.sin(2*np.pi*0.1*tt))
pent=[72,74,76,79,81,84]; tb=0.0
while tb<L-13:
    tb+=rng.uniform(2.5,5.0); m=pent[rng.integers(len(pent))]
    i0=int(tb*sr); n=int(6*sr); tt=np.arange(n)/sr
    out[i0:i0+n]+=(np.sin(2*np.pi*hz(m)*tt)+0.3*np.sin(2*np.pi*hz(m)*2.01*tt))*np.exp(-tt*0.9)*np.minimum(1,tt/0.02)*0.9
ir_n=int(3*sr); ir=rng.standard_normal(ir_n)*np.exp(-np.arange(ir_n)/sr*2.2); ir[0]=4
N=1<<int(np.ceil(np.log2(n_all+ir_n)))
wet=np.fft.irfft(np.fft.rfft(out,N)*np.fft.rfft(ir,N),N)[:n_all]
y=out/np.abs(out).max()*0.45+wet/np.abs(wet).max()*0.55
y=(y/np.abs(y).max()*0.8*32767).astype(np.int16)
w=wave.open("r3/music_raw.wav","w"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(y.tobytes()); w.close()
