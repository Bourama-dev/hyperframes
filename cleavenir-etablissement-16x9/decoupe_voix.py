"""Découpe la prise ElevenLabs en répliques, dans les silences (assets/voix-elevenlabs/lXX.wav)."""
import subprocess as sp,numpy as np,scipy.io.wavfile as wf
R=48000; V='assets/voix-elevenlabs/'
a=np.frombuffer(sp.run(['ffmpeg','-v','error','-i',V+'ophelie-prise1.mp3','-ac','1','-ar',str(R),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32)
e=np.sqrt(np.convolve(a**2,np.ones(960)/960,'same')); db=20*np.log10(e/e.max()+1e-6)
# frontière approximative (Whisper) -> milieu du plus long silence autour
B=dict(l01=5.9,l02=7.6,l03=10.3,l04=12.85,l05=18.6,l06=20.15,l07=25.75,l08a=28.95,l08b=31.32,l09=36.65,l10=41.0,l11=44.1)
cuts=[0]
for k,t in B.items():
    i0,i1=int((t-.45)*R),int((t+.45)*R); q=db[i0:i1]<-38; best=(0,0); s=None
    for i,x in enumerate(np.append(q,False)):
        if x and s is None: s=i
        if not x and s is not None:
            if i-s>best[0]: best=(i-s,s)
            s=None
    c=i0+best[1]+best[0]//2; print(k,'coupe',round(c/R,2),'silence',round(best[0]/R,2)); cuts.append(c)
cuts.append(len(a))
for k,x,y in zip(['l00',*B],cuts,cuts[1:]): wf.write(V+k+'.wav',R,a[x:y])
