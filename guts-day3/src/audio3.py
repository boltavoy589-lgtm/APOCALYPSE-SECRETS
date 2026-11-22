import json,subprocess,numpy as np,wave,os
SR=44100; TL=json.load(open('web/timeline.json')); T=TL['total']+1
N=int(SR*T); rs=np.random.RandomState(3)
def mix(buf,x,t,g=1.0):
    i=int(t*SR); 
    if i<0 or i>=N: return
    x=x[:N-i]; buf[i:i+len(x)]+=x*g
def env(n,a=.01,r=.2):
    e=np.ones(n); na=max(1,int(a*SR)); nr=max(1,int(r*SR)); e[:na]=np.linspace(0,1,na); e[-nr:]=np.minimum(e[-nr:],np.linspace(1,0,nr)); return e
def tt(d): return np.arange(int(d*SR))/SR
def lp(x,k):
    return np.convolve(x,np.ones(k)/k,mode='same') if k>1 else x
def noise(d): return rs.randn(int(d*SR))
def boom(d=1.6):
    t=tt(d); f=70*np.exp(-t*2.2)+28; return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*2.6)+lp(noise(d),40)*np.exp(-t*5)*.6
def hit(d=.8):
    t=tt(d); return (noise(d)*np.exp(-t*7)*.8+np.sin(2*np.pi*np.cumsum(120*np.exp(-t*9)+40)/SR)*np.exp(-t*5))
def knock(d=.25):
    t=tt(d); return np.sin(2*np.pi*np.cumsum(95*np.exp(-t*20)+55)/SR)*np.exp(-t*22)+lp(noise(d),6)*np.exp(-t*40)*.5
def riser(d=3):
    t=tt(d); f=200+1800*(t/d)**2; return (np.sin(2*np.pi*np.cumsum(f)/SR)*.5+lp(noise(d),3)*.5)*(t/d)**1.6*env(len(t),.05,.05)
def whoosh(d=.8):
    t=tt(d); return lp(noise(d),12)*np.sin(np.pi*t/d)**2*1.4
def heart(d,bpm0=60,bpm1=130):
    out=np.zeros(int(d*SR)); t=0
    while t<d:
        b=bpm0+(bpm1-bpm0)*t/d; mix_=boom(.3)*.8; i=int(t*SR); x=mix_[:len(out)-i]; out[i:i+len(x)]+=x
        j=int((t+.18)*SR); 
        if j<len(out): y=mix_[:len(out)-j]*.6; out[j:j+len(y)]+=y
        t+=60/b
    return out
def drone(d,f=48):
    t=tt(d); x=np.sin(2*np.pi*f*t)+.5*np.sin(2*np.pi*f*1.5*t+np.sin(t*.7))+.3*np.sin(2*np.pi*f*2.01*t); return x*(.7+.3*np.sin(t*.4))
def creak(d=1.2):
    t=tt(d); f=180+60*np.sin(t*9)+40*rs.randn(len(t)).cumsum()/ (SR**.5)*20; return np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*.2*np.sin(np.pi*t/d)
def footstep(d=.25):
    t=tt(d); return lp(noise(d),30)*np.exp(-t*30)*1.5+np.sin(2*np.pi*60*t)*np.exp(-t*25)
def growl(d=1.5):
    t=tt(d); f=55+12*np.sin(t*14)+8*np.sin(t*5.3); x=np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*.4+lp(noise(d),5)*.8; return lp(x,6)*np.sin(np.pi*t/d)**.7*1.6
def ping(d=.5,f=1800):
    t=tt(d); return np.sin(2*np.pi*f*t)*np.exp(-t*8)
def whisper(d=1.5):
    t=tt(d); x=noise(d); x=x-lp(x,30); x=lp(x,3); return x*np.abs(np.sin(t*np.pi*5))*np.sin(np.pi*t/d)*.9
def scream(d=1.2):
    t=tt(d); f=900+700*np.sin(t*7)+400*t; x=np.sin(2*np.pi*np.cumsum(f)/SR)+.5*np.sign(np.sin(2*np.pi*np.cumsum(f*1.01)/SR)); return x*np.exp(-t*2)*.5*env(len(t),.01,.3)
def tick(d=.06):
    t=tt(d); return np.sin(2*np.pi*3000*t)*np.exp(-t*80)
bed=np.zeros(N); sfx=np.zeros(N)
S={s['id']:s for s in TL['scenes']}
# bed: drone per scene
for s in TL['scenes']:
    d=s['end']-s['start']+.5; f={'hook':41,'promise':46,'listen':38,'light':43,'stairs':36,'pack':52,'trap':34,'run':58,'end':44}[s['id']]
    x=drone(d,f)*.16; x*=env(len(x),1,1); mix(bed,x,s['start']-.1)
    mix(bed,lp(noise(d),200)*.05*env(int(d*SR),1,1),s['start']-.1)
    mix(sfx,whoosh(.7)*.9,s['start']-.05); mix(sfx,boom(1.4)*1.1,s['start'])
h=S['hook']; mix(sfx,heart(h['end']-h['start']-1.5,55,120)*.9,h['start']+1.7)
mix(sfx,tick(),h['start']+.2)
for k in range(8): mix(sfx,tick()*.6,h['start']+.2+k*.2)
mix(sfx,boom(2.5)*1.6,h['start']+1.7); mix(sfx,riser(2)*.7,h['start']+1.7-.3)
for dt in (.05,.5): mix(sfx,knock()*1.6,h['cues'][3]['start']+dt)
mix(sfx,knock()*1.6,h['cues'][3]['start']+1.0)
mix(sfx,whisper(2)*.9,h['cues'][0]['start']+2.4); mix(sfx,creak(1.5)*.8,h['cues'][2]['start']+.3)
for i in range(5): mix(sfx,footstep()*.8,h['cues'][2]['end']+.2+i*.55)
mix(sfx,riser(3)*1.0,h['end']-3.0); mix(sfx,hit(1)*1.8,h['end']-.35); mix(sfx,scream(1)*.6,h['end']-.35)
p=S['promise']; mix(sfx,hit(.9)*1.5,p['start']+.15); mix(sfx,growl(2)*.8,p['cues'][1]['start']+3.6)
for i in range(6): mix(sfx,footstep()*.4,p['start']+1+i*1.8)
mix(sfx,ping(.6,900)*.5,p['cues'][2]['start'])
l=S['listen']; 
for i in range(int((l['end']-l['start'])/1.1)): mix(sfx,tick(.08)*.5,l['start']+1+i*1.1)
mix(sfx,whisper(2)*.7,l['start']+4); mix(sfx,knock()*1.0,l['start']+8); mix(sfx,creak(1.2)*.7,l['start']+10)
mix(sfx,heart(l['end']-l['start'],60,90)*.6,l['start'])
li=S['light']; mix(sfx,tick(.1)*3,li['cues'][2]['start']+1.2); mix(sfx,boom(1.5)*1.2,li['cues'][2]['start']+1.2); mix(sfx,riser(3)*.8,li['cues'][2]['start']+1.2); mix(sfx,growl(2.2)*.9,li['cues'][2]['start']+2.4)
for i in range(8): mix(sfx,footstep()*.5,li['start']+1+i*1.3)
st=S['stairs']; sc=st['cues'][3]['end']+.7; stop=st['cues'][3]['start']-.3
for i in range(int(stop/.6)): mix(sfx,footstep()*.9,st['start']+.4+i*.6)
mix(sfx,boom(1.5)*1.5,stop+st['start']); 
mix(sfx,riser(sc-(st['cues'][3]['start']+1.5)+.3)*.8,st['start']+st['cues'][3]['start']-st['start']+1.5)
for i in range(7): mix(sfx,tick(.08)*.6,st['cues'][3]['start']+1.3+i*.8)
mix(sfx,boom(2.5)*2.2,sc+.3); mix(sfx,scream(1.3)*1.0,sc+.3); mix(sfx,hit(1)*2,sc+.3)
pk=S['pack']; 
for i in range(5): mix(sfx,ping(.4,1200+i*200)*.6,pk['start']+pk['cues'][0]['start']-pk['start']+3.7+i*.6)
for i in range(3): mix(sfx,whoosh(.5)*.8,pk['cues'][1]['start']+.2+i*.5); mix(sfx,boom(.8)*.7,pk['cues'][1]['start']+.9+i*.5)
tr=S['trap']; mix(sfx,whisper(2)*.9,tr['cues'][0]['start']+2.3); mix(sfx,hit(1)*1.4,tr['cues'][1]['start']);
mix(sfx,growl(2)*.8,tr['cues'][2]['start']+2)
for i in range(6): mix(sfx,footstep()*(.5+i*.1),tr['cues'][3]['start']+i*.7)
mix(sfx,riser(3)*.9,tr['cues'][4]['start']+.3); mix(sfx,hit(1)*2,tr['cues'][4]['start']+3.0); mix(sfx,scream(1.5)*.9,tr['cues'][4]['start']+3.0); mix(sfx,growl(3)*1.1,tr['cues'][4]['start']+3.2)
ru=S['run']; i=0
while ru['start']+i*.25<ru['end']: mix(sfx,footstep()*1.0,ru['start']+i*.25); i+=1
mix(sfx,growl(3)*1.0,ru['start']+.5); mix(sfx,growl(3)*.9,ru['start']+5); mix(sfx,heart(ru['end']-ru['start'],130,170)*.9,ru['start']); mix(sfx,riser(2)*1,ru['end']-2); mix(sfx,whoosh(.8)*1.5,ru['end']-.5)
en=S['end']; mix(sfx,ping(2,600)*.6,en['start']+1.2); mix(sfx,growl(2.5)*.8,en['start']+4.5); mix(sfx,boom(2)*1.0,en['cues'][1]['start']); mix(sfx,whisper(2)*.9,en['start']+6.5)
sfx*=.45; bed*=1.0
# voice
voice=np.zeros(N)
for s in TL['scenes']:
    for c in s['cues']:
        f=f"voice/cue{c['n']:02d}.mp3"; r=subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout
        x=np.frombuffer(r,dtype=np.float32).astype(np.float64); x=x[:int((c['dur'])*SR)]; mix(voice,x,c['start'])
def norm(x,p): return x/(np.percentile(np.abs(x[np.abs(x)>1e-4]),99.5)+1e-9)*p
voice=norm(voice,.8)
# sidechain-ish duck
envv=lp(np.abs(voice),int(.15*SR)+1); envv=np.pad(envv,(0,N-len(envv))); duck=1-.5*np.clip(envv*6,0,1)
out=voice+(bed+sfx)*duck*1.0
out=np.tanh(out*1.1)*.95
pcm=(out*32767).astype(np.int16)
with wave.open('mix.wav','wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok',T, np.abs(out).max())
