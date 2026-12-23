"""Voix + musique + bruitages -> build/master.wav (48 kHz), build/voix.json (fenêtres de parole)."""
import subprocess as sp, numpy as np, json, os, scipy.io.wavfile as wf
from scipy.signal import butter, sosfilt
R=48000; D=82; os.makedirs('build',exist_ok=True)
MUS=os.environ.get('MUSIQUE','build/atlas.mp3')
def dec(f,af=None,ch=1):
    c=['ffmpeg','-v','error','-i',f]+(['-af',af] if af else [])+['-ac',str(ch),'-ar',str(R),'-f','f32le','-']
    a=np.frombuffer(sp.run(c,capture_output=True,check=True).stdout,np.float32).astype(np.float64)
    return a.reshape(-1,ch)
START={'l00':.6,'l01':6.3,'l02':8.4,'l03':11.5,'l04':16.35,'l05':23.3,'l06':25.2,'lcv':31.15,'l07':39.15,'l08a':43.4,'l08b':45.85,'l09':53.3,'lrg':59.3,'l10':74.5,'l11':77.8}
# ElevenLabs « Ophélie » (débit naturel) ; VOIX=assets/voix TEMPO=.86 pour l'ancienne voix pocket-tts
VOIX=os.environ.get('VOIX','assets/voix-elevenlabs'); TEMPO=float(os.environ.get('TEMPO',1))
v=np.zeros((D*R,1)); win={}
for k,t in START.items():
    a=dec(f'{VOIX}/{k}.wav')
    e=np.convolve(abs(a[:,0]),np.ones(480)/480,'same'); i=np.where(e>10**(-45/20)*max(1e-9,e.max())*2)[0]
    a=a[max(0,i[0]-3600):i[-1]+2400]
    wf.write('build/_t.wav',R,a.astype(np.float32))
    a=dec('build/_t.wav',('' if TEMPO==1 else f'rubberband=tempo={TEMPO}:formant=preserved:pitchq=quality,')+'highpass=f=75')
    loud=np.sqrt(np.mean(a[abs(a)>.02]**2)); a=a*(.13/loud)
    n=int(.03*R); a[:n]*=np.linspace(0,1,n)[:,None]; a[-n:]*=np.linspace(1,0,n)[:,None]
    s=int(t*R); v[s:s+len(a)]+=a; win[k]=[t,round(t+len(a)/R,2)]
print(win); json.dump(win,open('build/voix.json','w'))
wf.write('build/voix_brute.wav',R,v.astype(np.float32))
v=dec('build/voix_brute.wav','acompressor=threshold=0.12:ratio=2:attack=10:release=160:makeup=1.2')[:D*R]
# musique : 120 BPM, temps à n+0,21 s ; coupe de 2 s (1 mesure) à 74 s
m=dec(MUS,ch=2); o=int(.21*R); A=m[o:]; cut=74*R; sk=2*R; x=int(.03*R)
mm=np.zeros((D*R,2)); mm[:cut]=A[:cut]; tail=A[cut+sk:cut+sk+8*R]; mm[cut:cut+len(tail)]=tail
f=np.linspace(0,1,x)[:,None]; mm[cut-x:cut]=mm[cut-x:cut]*(1-f)+A[cut+sk-x:cut+sk]*f
g=np.full(D*R,.42)                      # niveau hors voix
for a,b in win.values(): g[int(max(0,a-.25)*R):int((b+.3)*R)]=.17
k=np.hanning(int(.45*R)); g=np.convolve(np.pad(g,len(k)//2,'edge'),k/k.sum(),'same')[len(k)//2:][:D*R]
g*=1+.5*np.clip((8-np.arange(D*R)/R)/.6,0,1)          # intro douce : un peu remontée
g[-int(1.2*R):]*=np.linspace(1,0,int(1.2*R))**1.5
mix=mm*g[:,None]+np.repeat(v,2,1)
def fx(n,t,db,af=None,pan=0,hit=None):
    a=dec(f'assets/sfx/sfx-{n}.mp3',af); a=a/abs(a).max()*10**(db/20)
    h=int(np.argmax(abs(a[:,0])>.6*abs(a).max())) ; s=int(t*R)-h; q=max(0,-s); s=max(0,s)
    l=min(len(a)-q,D*R-s); st=np.hstack([a*np.sqrt((1-pan)/2*1.0)*1.41,a*np.sqrt((1+pan)/2)*1.41])
    mix[s:s+l]+=st[q:q+l]
for c in json.load(open('sfx.json')): fx(*c[:3],**(c[3] if len(c)>3 else {}))
wf.write('build/mix.wav',R,mix.astype(np.float32))
r=sp.run(['ffmpeg','-hide_banner','-i','build/mix.wav','-af','loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True).stderr
j=json.loads(r[r.rindex('{'):r.rindex('}')+1])
sp.run(['ffmpeg','-v','error','-y','-i','build/mix.wav','-af',f"loudnorm=I=-15:TP=-1.5:LRA=11:linear=true:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']},alimiter=limit=0.84:level=false",'-ar','48000','-c:a','pcm_s24le','build/master.wav'],check=True)
print(j['input_i'],j['input_tp'])
