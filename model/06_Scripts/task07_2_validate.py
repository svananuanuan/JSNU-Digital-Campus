from task07_2_edit import *
from concurrent.futures import ThreadPoolExecutor
from scipy.ndimage import gaussian_filter
def metrics(x):
 return [round(float(a),4) for a in [np.min(x),np.median(x),np.mean(x),np.max(x)]]
def digest(path):
 with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(file,data):
 (A/file).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
def tests():
 rows=[json.loads(line) for line in (W/'timing.jsonl').read_text().splitlines()]
 gpu=np.loadtxt(W/'gpu.csv',delimiter=',',usecols=(0,2,3,4),ndmin=2)
 report={};sheet=Image.new('RGB',(1024,6*235))
 for k,i in enumerate((2,4,12,13,17,20)):
  result=[];test=[]
  for j,sp in enumerate((32,64)):
   t,_,_,_,_,duration=next(row for row in rows[::-1] if row[1:3]==['bench',i] and row[4]==sp)
   part=gpu[(gpu[:,0]>=t-duration)&(gpu[:,0]<=t)]
   im=Image.open(W/f'b{i:02}_{sp}.png').convert('RGB')
   assert im.size==(1920,1080)
   test.append(np.asarray(im,dtype=np.float32))
   left,top=[(410,300),(810,260),(170,265),(395,180),(410,560),(672,300)][k]
   sheet.paste(im.crop((left,top,left+512,top+235)),(512*j,235*k))
   result.append([sp,duration,int(part[:,1].max()) if len(part) else None,round(part[:,2].max(),1) if len(part) else None])
  report[str(i)]=dict(measures=result,avg_absolute_error=float(np.mean(abs(test[0]-test[1]))))
 sheet.save(P/'样本对比_左32右64.png')
 save('Preview/bench.json',report)
 print(json.dumps(report))
 ts=sorted(W.glob('t[0-9][0-9][0-9][0-9].png'))
 if len(ts)==24:
  sheet=Image.new('RGB',(6*244,4*150))
  series=[];luma=[];dev=[];last=None
  for j,path in enumerate(ts):
   im=Image.open(path).convert('RGB');im.load();assert im.size==(1920,1080)
   sheet.paste(im.crop((700,310,944,460)),((j%6)*244,(j//6)*150))
   y=np.asarray(im.convert('L'),np.float32);luma.append(y.mean())
   if last is not None:
    series.append(np.abs(y-last).mean());dev.append(np.abs(y[:145,710:865]-last[:145,710:865]).mean())
   last=y
  sheet.save(P/'连续24帧.png');summary=dict(frames=len(ts),mad=metrics(series),sky_mad=metrics(dev),luma=metrics(luma),seconds=metrics([x[-1] for x in rows if x[1]=='series']))
  save('Preview/series.json',summary);print(summary)
def checkpng(f):
 path=FR/f'{f:04}.png'
 if not path.exists():return f
 try:
  with Image.open(path) as img:
   assert img.size==(1920,1080) and img.format=='PNG'
   img.verify()
  with Image.open(path) as img:
   x=np.asarray(img.resize((160,90))).astype('f')
   assert x.std()>3 and x.mean()>5 and ((x[:,:,0]>215)&(x[:,:,1]<45)&(x[:,:,2]>215)).mean()<.008
 except Exception:
  quarantine=W/'rejected';quarantine.mkdir(exist_ok=True)
  os.replace(path,quarantine/f'{f}_{time.time_ns()}.png')
  return f
def scan(ids):
 numbers=[f for i,l,r,_ in cuts() if i in ids for f in range(l,r+1)]
 with ThreadPoolExecutor(4) as ex:return list(filter(None,ex.map(checkpng,numbers)))
def inspect(preview=False,old=False):
 movie=(R/'09_Animations/TASK07/光影泉山_1080P.mp4') if old else (P/'全片动态预览.mp4' if preview else FILM)
 label='old' if old else 'preview' if preview else 'film'
 probe=json.loads(subprocess.check_output(['ffprobe','-loglevel','error','-show_streams','-show_format','-of','json',movie]))
 video,audio=probe['streams'][:2]
 assert video['codec_name']=='h264' and video['r_frame_rate']=='24/1' and int(video['nb_frames'])==1440
 assert abs(float(video['duration'])-60)<.001 and abs(float(audio['duration'])-60)<.03
 assert int(audio['sample_rate'])==48000 and audio['channels']==2
 if not preview:assert video['width']==1920 and video['height']==1080
 raw=subprocess.Popen(['ffmpeg','-v','error','-xerror','-i',movie,'-filter:v','scale=320:180','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE)
 shots2=[(j,j*120-119,j*120,None) for j in range(1,13)] if old else list(cuts())
 sheet=Image.new('RGB',(960,len(shots2)*180));montage=Image.new('RGB',(1280,900))
 report={};bad=[];jumps=[];last=None
 for i,l,r,row in shots2:
  lum=[];diff=[];flick=[];prev=None
  for f in range(l,r+1):
   b=raw.stdout.read(320*180*3);assert len(b)==320*180*3
   im=Image.frombytes('RGB',(320,180),b);x=np.array(im,dtype='f')
   samples=(max(l,13),(l+r)//2,min(r,1414))
   if f in samples:
    sheet.paste(im,(samples.index(f)*320,(i-1)*180))
    if f==samples[1]:montage.paste(im,((i-1)%4*320,(i-1)//4*180))
   lum.append(float(x.mean()))
   if (x.std()<3 or x.mean()<4 or ((x[:,:,0]>215)&(x[:,:,1]<45)&(x[:,:,2]>215)).mean()>.01) and 14<f<1414:bad.append(f)
   if f>l:
    delta=x-last;diff.append(float(np.mean(abs(delta))))
    if prev is not None:flick.append(float(np.mean(abs(delta-prev))))
    prev=delta
   last=x
  if not preview:
   for j,d in enumerate(diff):
    if (d==0 or d>max(8,np.median(diff)*3)) and 16<l+j<1413 and i not in (4,20):jumps.append([l+j+1,round(d,3)])
  report[i]=dict(luma=metrics(lum),mad=metrics(diff),temporal=metrics(flick))
 assert raw.wait()==0
 rawaudio=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',movie,'-vn','-ar','48000','-ac','2','-f','f32le','-'])
 sound=np.frombuffer(rawaudio,dtype='<f4').reshape(-1,2)
 assert len(sound)>=60*48000-1024
 rms=[round(float(20*np.log10(np.sqrt(np.mean(seg**2))+1e-9)),1) for seg in np.array_split(sound[:60*48000],60)]
 sheet.save(P/f'{label}_首中末.jpg',quality=94);montage.save(P/f'{label}_20.jpg',quality=95)
 data=dict(sha256=digest(movie),shots=report,abnormal=bad,jumps=jumps,audio_db=rms,audio_peak=float(abs(sound).max()),format=[video['width'],video['height'],video['nb_frames'],video['duration'],audio['duration']])
 save(f'Preview/{label}.json',data);print(label,len(bad),jumps[:10],rms[::5],data['format'],flush=True)
 if not old:assert not bad and max(rms)>-33
def source():
 assert digest(R/'03_Model/JSNU_Campus_TASK06_2.blend')=='c400f780b1e3e3041eee0c172497a563d9b7bac855a8ccd3ab6a5c0f8250494e'
if __name__=='__main__':
 source()
 if 'tests' in sys.argv:tests()
 if 'old' in sys.argv:inspect(old=True)
 if 'preview' in sys.argv:inspect(preview=True)
 if 'film' in sys.argv:inspect()

