from pathlib import Path
import random,subprocess,sys
import numpy as np
from scipy import signal
from scipy.io import wavfile
A=Path(__file__).resolve().parents[1]/'09_Animations/TASK07_2';W=A/'work';O=A/'Audio';sys.path.insert(0,str(W/'lib'))
import mido
rng=random.Random(720);random.seed(720)
mid=mido.MidiFile(ticks_per_beat=960)
track=mido.MidiTrack();mid.tracks.append(track)
track.append(mido.MetaMessage('set_tempo',tempo=750000))
events=[]
def event(t,k,ch,**p):events.append((int(max(0,t)*960),mido.Message(k,channel=ch,**p)))
def cc(t,ch,n,v):event(t,'control_change',ch,control=n,value=int(v))
for c,(pr,pan,vol) in enumerate([(0,59,105),(49,74,72),(48,47,54),(42,78,48),(45,52,66),(123,36,42),(126,85,26)]):
 event(0,'program_change',c,program=pr);cc(0,c,10,pan);cc(0,c,7,vol);cc(0,c,91,42)
def note(c,t,n,d,v):
 t+=rng.uniform(-.022,.022);v+=rng.randint(-3,3)
 event(t,'note_on',c,note=n,velocity=v);event(t+d,'note_off',c,note=n,velocity=0)
chords=[(38,57,62,66,76),(33,52,59,61,69),(35,54,59,62,69),(31,50,57,59,66),
(38,57,62,66,76),(37,52,57,61,69),(35,54,59,62,69),(31,50,55,59,66),(33,52,57,62,69),
(31,50,55,59,66),(42,54,57,62,69),(40,52,55,59,66),(35,54,59,62,69),(31,50,57,59,66),
(38,54,57,62,69),(33,52,57,61,69),(35,54,59,62,69),(31,50,57,59,66),(33,52,57,61,69),(38,50,57,62,66)]
# D major, independent phrases over the five chapters. Times in eighth notes.
mel=[
[(2,69,3),(6,76,2)],[(0,74,4),(5,71,2)],[(1,69,2),(3,66,4)],[(0,67,3),(4,69,2),(6,73,2)],
[(0,74,3),(3,76,1),(4,78,2),(7,81,1)],[(0,76,4),(5,73,1),(6,69,2)],[(0,71,3),(3,73,1),(4,74,2),(6,78,2)],[(0,76,2),(2,74,1),(4,71,3),(7,69,1)],[(0,73,3),(3,71,1),(4,69,2),(6,64,1),(7,66,1)],
[(0,67,2),(2,71,1),(3,74,2),(6,78,2)],[(0,76,1),(1,74,2),(4,69,2),(6,66,1),(7,69,1)],[(0,71,2),(2,74,1),(3,76,2),(5,78,1),(6,81,2)],
[(0,83,3),(3,81,1),(4,78,2),(6,74,2)],[(0,76,3),(3,74,1),(4,71,2),(6,74,2)],[(0,78,2),(2,81,2),(4,86,3),(7,85,1)],[(0,81,3),(3,76,1),(4,78,2),(6,76,2)],
[(0,74,4),(5,71,2)],[(0,69,3),(4,67,3)],[(0,64,3),(4,69,2),(6,73,2)],[(0,74,5)]]
dynamics=[48,44,47,52,61,53,59,56,52,61,56,62,67,63,72,67,57,49,46,40]
for b,(ch,phrase,v) in enumerate(zip(chords,mel,dynamics)):
 t=b*4
 cc(t+.04,0,64,105);cc(t+3.91,0,64,0)
 note(0,t,ch[0]+(12 if b in (0,1,3) else 0),3,v-12)
 for j,(u,n,h) in enumerate(phrase):
  note(0,t+.5*u,n,h*.45,v+(3 if not j else -3))
  if b in [12,14,15] and not j:note(0,t+.5*u,n-12,1.22,v-14)
 pattern=[1,2,3] if b<4 or b>=16 else [1,2,3,2,4,3,2]
 if b==19:pattern=[1,2,3,4]
 for j,a in enumerate(pattern):
  dt=.035*j if b==19 else .5*(j+1)+(.14 if b<4 else 0)
  note(0,t+dt,ch[a],.89 if b<9 else .52,v-21+(j%3)*2)
 if 3<=b<19:
  for j,n in enumerate(ch[1:4]):note(1,t+.065*j,n,3.92,40+int((v-45)*.88))
  note(3,t,ch[0]+12,3.83,44)
  if b>=11:note(2,t+.03,ch[4],3.85,46 if b<16 else 35)
 if 9<=b<16:
  for j in [0,1.5,2.5,3.5]:note(4,t+j,ch[[0,2,1,3][[0,1.5,2.5,3.5].index(j)]]+ (12 if not j else 0),.32,49)
for c in [1,2,3]:
 for i in range(320):
  u=i/4
  cc(u,c,11,np.interp(u,[0,12,16,24,36,44,49,59,64,74,77,80],[0,6,64,82,66,82,92,112,88,44,0,0])*(.95-.05*np.cos(1.57*u)))
for t,n,d in [(.4,74,1.3),(2.3,68,.75),(5.5,77,.74),(9.2,64,.6),(42.1,73,.64),(65.4,69,.7)]:note(5,t,n,d,58)
note(6,59,59,3.2,52)
last=0
for t,msg in sorted(events,key=lambda y:y[0]):msg.time=t-last;last=t;track.append(msg)
mid.save(O/'向晴.mid')
subprocess.run([str(W/'bin/fluidsynth.exe'),'-ni','-g','0.65','-r','48000','-F',str(W/'p.wav'),str(W/'GS.sf2'),str(O/'向晴.mid')],check=True)
sr,p=wavfile.read(W/'p.wav');N=60*sr;v=p[:N].astype('f')/32768
print(sr,v.shape,abs(v).max());v*=.77/abs(v).max()
r=np.random.default_rng(7);fx=np.zeros_like(v);s=np.arange(N)/sr
def layer(t,d,band,amp,pan=.5,decay=None):
 a=int(t*sr);n=min(int(d*sr),N-a);x=np.arange(n)/sr
 h=signal.sosfilt(signal.butter(3,band,btype='bandpass',fs=sr,output='sos'),r.normal(size=n))
 h=h/(h.std()+1e-6)*amp*(np.sin(np.pi*x/d)**.62 if not decay else np.exp(-x/decay)*(1-np.exp(-x/.006)))
 fx[a:a+n]+=h[:,None]*np.sqrt([1-pan,pan])
for ch in (.16,.82):
 for t in (0,3.6,9.7,21,32,40,46,51):layer(t,8,[140,1120],.004 if t<5 or t>=46 else .002,ch)
 for t in (48,49.5,51):layer(t,4,[980,4500],.0026,ch)
for t in [6.74,7.28,7.81,8.34,27.23,27.82,28.42,29.03,29.57,30.08,34.21,34.78]:
 layer(t,.28,[70,210],.03,.44,.052);layer(t+.045,.31,[750,4600],.009,.49,.063)
for t in [45.1,45.74,46.33,46.84,47.24]:
 layer(t,.38,[90,142],.047,.64,.084);layer(t,.14,[900,2400],.011,.64,.03)
# Inaudible words, distant campus hubbub with overlapping formant-filtered voices.
for t in [26.8,30.1,43.5]:
 for j in range(78):
  onset=t+r.uniform(0,3.9);dur=r.uniform(.2,.78);a=int(sr*onset);x=np.arange(int(dur*sr))/sr
  phase=2*np.pi*r.uniform(105,231)*(x+.005*np.sin(12*x))
  h=signal.sawtooth(phase,.72)*np.sin(np.pi*x/dur)**2
  h=signal.sosfilt(signal.butter(2,[420,1180],btype='bandpass',fs=sr,output='sos'),h)
  fx[a:a+len(x),j%2]+=h*.011
mix=v+fx;mix*=np.interp(s,[0,.32,57.5,59.45,60],[0,1,1,.26,0])[:,None]
wavfile.write(O/'向晴.wav',sr,(mix*30000).clip(-32767,32767).astype('int16'))
