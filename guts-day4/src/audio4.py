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
def phone(d=1.2):
    t=tt(d); f=np.where((t%.4)<.18,1320,0)+np.where((t%.4)<.18,880,0); return np.sin(2*np.pi*np.cumsum(f)/SR)*.4*(1-(t%.4>.18))
def static(d=1.5):
    t=tt(d); return lp(noise(d),2)*(.6+.4*np.sin(t*40))*np.sin(np.pi*t/d)
bed=np.zeros(N); sfx=np.zeros(N)
S={s['id']:s for s in TL['scenes']}
for s in TL['scenes']:
    d=s['end']-s['start']+.5; f={'hook':41,'promise':46,'voice':38,'chase':58,'tank':36,'reveal':44,'end':50}[s['id']]
    x=drone(d,f)*.16; x*=env(len(x),1,1); mix(bed,x,s['start']-.1)
    mix(bed,lp(noise(d),200)*.05*env(int(d*SR),1,1),s['start']-.1)
    mix(sfx,whoosh(.7)*.9,s['start']-.05); mix(sfx,boom(1.4)*1.1,s['start'])
h=S['hook']; mix(sfx,boom(2.5)*1.6,h['start']+1.7); mix(sfx,riser(2)*.7,h['start']+1.4)
for k in range(8): mix(sfx,tick()*.6,h['start']+.2+k*.2)
mix(sfx,whisper(2)*.8,h['cues'][0]['start']+3)
for i in range(4): mix(sfx,phone(1.0)*1.2,h['cues'][1]['start']-1.0+i*1.0) if i<1 else None
mix(sfx,phone(1.6)*1.0,h['cues'][1]['start']-.1+3.4); mix(sfx,static(1.5)*.8,h['cues'][1]['start']-.05)
mix(sfx,hit(1)*1.5,h['cues'][1]['start']-.05); mix(sfx,growl(2)*.8,h['cues'][2]['start']+2.8)
mix(sfx,riser(3)*1.0,h['end']-3.0); mix(sfx,hit(1)*1.8,h['end']-.35); mix(sfx,scream(1)*.6,h['end']-.35)
for i in range(12): mix(sfx,footstep()*.7,h['start']+2+i*1.4)
p=S['promise']; mix(sfx,hit(.9)*1.5,p['start']+.15)
for i in range(10): mix(sfx,footstep()*.5,p['start']+1+i*1.6)
mix(sfx,growl(2)*.8,p['cues'][2]['start']+1.5); mix(sfx,ping(.6,900)*.5,p['cues'][2]['start']+3.2); mix(sfx,riser(2)*.7,p['cues'][2]['start']+2)
v=S['voice']; vc=v['cues']
for i in range(18): mix(sfx,footstep()*.7,v['start']+.5+i*1.5)
mix(sfx,whisper(2)*.7,vc[0]['start']+3); mix(sfx,phone(1.2)*1.0,vc[1]['start']-.2); mix(sfx,ping(.3,1500)*.8,vc[1]['start']+5.0)
mix(sfx,ping(.4,1000)*.7,vc[2]['start']+.4); mix(sfx,hit(1)*1.6,vc[2]['start']+.8); mix(sfx,riser(2.5)*.8,vc[2]['start']+.3)
mix(sfx,growl(2.5)*.9,vc[3]['start']+1); mix(sfx,creak(1.5)*.7,vc[3]['start']+3); mix(sfx,whisper(2)*.8,vc[3]['start']+4)
c=S['chase']; i=0
while c['start']+i*.25<c['end']: mix(sfx,footstep()*1.0,c['start']+i*.25); i+=1
i=0
while c['start']+i*.2<c['end']: mix(sfx,footstep()*.7,c['start']+.1+i*.2+ (0 if i%2 else .03)); i+=1 if c['start']+i*.2<c['end']-10 else 1
mix(sfx,heart(c['end']-c['start'],110,170)*.9,c['start']); mix(sfx,growl(3)*1.0,c['start']+.5); mix(sfx,scream(1.2)*.6,c['start']+6)
mix(sfx,riser(3)*.9,c['cues'][2]['start']-.5); mix(sfx,hit(1)*1.8,c['cues'][2]['start']+1.5); mix(sfx,growl(3)*1.1,c['cues'][2]['start']+1.5); mix(sfx,whoosh(.8)*1.5,c['end']-.5)
t_=S['tank']; tc=t_['cues']; stop=tc[3]['start']-.2; sc=tc[3]['end']+.7
for i in range(int((stop-t_['start'])/.6)): mix(sfx,footstep()*.9,t_['start']+.4+i*.6)
mix(sfx,boom(1.5)*1.5,tc[0]['end']-.5); mix(sfx,creak(1.5)*.8,tc[1]['start']+.5); mix(sfx,growl(3)*.9,tc[2]['start']+.5)
mix(sfx,heart(sc-tc[2]['start'],60,130)*.8,tc[2]['start'])
mix(sfx,riser(sc-tc[3]['start'])*.8,tc[3]['start']+.2)
for i in range(6): mix(sfx,tick(.08)*.7,tc[3]['end']+i*.1) if False else None
mix(sfx,boom(2.5)*2.2,sc); mix(sfx,scream(1.3)*1.0,sc); mix(sfx,hit(1)*2,sc)
r=S['reveal']; rc=r['cues']
mix(sfx,static(2.5)*1.0,rc[0]['start']+3.0); mix(sfx,static(1.2)*.9,rc[1]['start']-.3); mix(sfx,hit(1)*1.4,rc[1]['start']-.05); mix(sfx,riser(2)*.7,rc[1]['start']-1.5)
mix(sfx,whisper(2)*.9,rc[2]['start']+.5); mix(sfx,growl(2.5)*.8,rc[2]['start']+3)
mix(sfx,heart(rc[3]['end']-rc[3]['start'],70,100)*.7,rc[3]['start']); mix(sfx,ping(2.5,660)*.6,rc[4]['start']+.4); mix(sfx,ping(2.5,990)*.5,rc[4]['start']+.9)
e=S['end']; mix(sfx,ping(2,600)*.6,e['start']+1.0); mix(sfx,growl(2.5)*.8,e['start']+4.5); mix(sfx,boom(2)*1.0,e['cues'][1]['start']); mix(sfx,whisper(2)*.9,e['start']+7)
for i in range(8): mix(sfx,footstep()*.5,e['start']+.5+i*1.2)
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
