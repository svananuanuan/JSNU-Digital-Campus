"""《光影师大》TASK07.3。离线剪辑。运行 python 剪辑脚本.py，--check 复验成片。
源帧从 1 起算，时间线从 0 起算，出点不含。仅使用已存在的 PNG、乐谱及声音。
"""
import os, sys, subprocess as sp, csv, json, tempfile, math, random, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import numpy as np
from scipy.io import wavfile
from scipy import signal
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps,ImageChops
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
A=OUT.parent/'TASK07_2'
B=OUT.parent/'TASK07'/'_work'
W=A/'work'
sys.path.insert(0,str(W/'lib'))
import mido
MOV=OUT/'光影师大_电影级终剪版.mp4'
SR=48000
N=SR*60
# 起点、原片和镜号、取材首帧、画面、剪接依据
shots=[
 (0,'-',0,'黑场','远钟先行'),
 (14,'A05',309,'钟楼 · 钟面','金属尾音跨切，钟面蓝色接水色'),
 (38,'B08',897,'玉泉河 · 倒影','桥下中轴接道路消失点'),
 (57,'B03',268,'行远路 · 树影','掠过树冠，向前运动'),
 (76,'B02',199,'东门 · 门柱与钟楼','中轴推进至校名'),
 (95,'A03',160,'东门 · 校名石','金字落定，音乐留空'),
 (120,'A04',207,'主校区 · 晨光升空','从门石跳到高空，D大调展开'),
 (198,'B04',426,'钟楼 · 环绕','红色竖线从全景转入中景'),
 (252,'A09',583,'静远楼','同一高楼落回地面视角'),
 (315,'A07',425,'敬文图书馆','由竖向檐线接题字和玻璃'),
 (387,'A08',508,'西教','蓝色幕墙与树冠匹配'),
 (450,'B07',738,'教学区林荫道','树冠挡边，沿红砖教学楼前行'),
 (486,'A02',67,'河西宿舍 · 晨窗','叶丛退开，脚步先行'),
 (549,'A10',659,'泉五食堂','窗格接门厅，远处人声'),
 (612,'A11',736,'第一食堂与生活区','近门厅接生活区全貌'),
 (657,'A12',795,'河岸林荫路与球场','沿球场向前，树冠掩边'),
 (720,'A13',870,'美术学院 · 题字与外廊','承接左侧前景树叶'),
 (792,'A14',947,'音乐学院 · 23号楼南面','由廊格切窗格，正面缓推'),
 (864,'B07',798,'教学楼间 · 树梢','从窗列切入升高的树冠'),
 (900,'A15',1023,'游泳馆与体育馆','由树上跃至双馆，弧顶引向弯道'),
 (954,'A16',1100,'田径场 · 跑道','弯道接直路，球声提前'),
 (990,'B03',331,'行远路 · 穿行','阴影加速掠过'),
 (1008,'A06',368,'启 · 红色飘带','强拍落在雕塑，向上回应旋律高音'),
 (1044,'B05',524,'启 · 侧面与静远楼','以红飘带为中心，收近换到侧面'),
 (1071,'B10',1151,'体育馆与主田径场','飘带接红色跑道，反向俯看'),
 (1089,'B09',1005,'行远桥 · 侧掠','沿场边线切向桥面，横移引入树影'),
 (1116,'A01',22,'行远路 · 叶隙透光','从河道上空落入枝叶，亮处接倒影'),
 (1152,'A17',1157,'玉泉河 · 日落','乐队退下，涟漪和晚风延续'),
 (1224,'A18',1243,'行远桥 · 抬升','沿河中轴从水面抬到桥上'),
 (1278,'B11',1256,'校园 · 夕照航拍','从岸边楼群到暖色全景'),
 (1323,'A19',1306,'河西宿舍 · 亮窗','回应晨窗，调转运动方向'),
 (1377,'A20',1374,'泉山夜色','钢琴和弦下拉远，校名渐隐')]
chapters=[(0,'初见'),(120,'揭幕'),(252,'求知'),(486,'日常'),(720,'热爱'),(954,'青春'),(1152,'岁月'),(1323,'归属')]
ends=[s[0] for s in shots[1:]]+[1440]
def path(src,f):
    return A/f'Frames/{f:04}.png' if src.startswith('A') else B/f'frames/f_{f:04}.png'
def tc(n):
    return '00:%02d:%02d:%02d'%(n//1440,n//24%60,n%24)
def timeline():
    rows=list(csv.reader((A/'Shot_List.csv').open(encoding='utf-8-sig')))[1:]
    frames=[]; table=[]; used=set()
    for i,((start,src,f,name,why),end) in enumerate(zip(shots,ends)):
        count=end-start
        if f:
            j=int(src[1:])-1
            lo,hi=map(int,rows[j][3:5]) if src[0]=='A' else (120*j+1,120*j+120)
            assert lo<=f<=f+count-1<=hi,(src,start)
        for n in range(start,end):
            p=path(src,f+n-start) if f else None
            if p:
                assert p.is_file() and p not in used,p
                used.add(p)
            frames.append((n,src,p))
        chapter=[c for x,c in chapters if start>=x][-1]
        words=' / '.join(t[-1] for t in cues if t[0]<end and t[1]>start)
        table.append([i+1,chapter,tc(start),tc(end),start,end,count,round(count/24,4),src,name,f or '',f+count-1 if f else '',tc(f-1) if f else '',tc(f+count-1) if f else '',why,words])
    assert len(frames)==1440
    with (OUT/'剪辑时间轴.csv').open('w',encoding='utf-8-sig',newline='') as fh:
        writer=csv.writer(fh)
        writer.writerow('序号,章,入点24fps,出点不含,起帧0基,止帧不含,帧数,秒,源镜号A为07.2_B为07,画面,PNG首帧,PNG末帧含,原片入点,原片出点不含,剪辑与声音,文案'.split(','))
        writer.writerows(table)
    return frames

def music(tmp):
    # 保留原谱的微小时差和踏板。按绝对时间编辑，再以原曲 960 PPQ 写回。
    score=mido.MidiFile(A/'Audio/向晴.mid')
    events=[]; t=0; rng=random.Random(73)
    def put(t,msg): events.append((round(max(0,t)*1280),msg))
    def note(c,t,n,d,v):
        put(t,mido.Message('note_on',channel=c,note=n,velocity=v))
        put(t+d,mido.Message('note_off',channel=c,note=n,velocity=0))
    for msg in score:
        t+=msg.time
        if msg.is_meta:continue
        c=msg.channel
        if msg.type in ('note_on','note_off'):
            if c==5:
                if t>3.8:continue
                msg=msg.copy(velocity=int(msg.velocity*.71))
                put(t+.64,msg);continue
            if c==6 or t<8.96:continue
            if c==0 and msg.type=='note_on' and t<20:msg=msg.copy(velocity=max(1,msg.velocity-4))
        if msg.type=='control_change' and msg.control==11 and t<12:
            if t<7.65:continue
            msg=msg.copy(value=int(np.interp(t,[7.65,9.25,10.5,12],[122,66,43,64])))
        if msg.type=='control_change' and msg.control==64 and t<8.96:continue
        put(t,msg)
    for c,program,vol,pan,verb in [(7,14,88,56,90),(8,24,75,44,46),(10,47,86,66,62),(11,48,71,76,55),(12,43,68,63,39),(13,46,64,80,52),(9,0,72,63,48)]:
        if c!=9:put(0,mido.Message('program_change',channel=c,program=program))
        for ctrl,x in [(7,vol),(10,pan),(91,verb)]:
            put(0,mido.Message('control_change',channel=c,control=ctrl,value=x))
    # 远处钟声、琴弦拾音和揭幕。钢琴先奏出原曲 A–E 的上行音程。
    for c,t,n,d,v in [(7,.105,50,4.1,66),(7,.127,62,3.45,40),(0,1.58,69,2.2,43),(0,3.18,76,1.15,47),
                     (0,5,38,2.45,62),(0,5.011,74,1.36,69),(0,5.04,62,1.4,48),(0,5.38,57,.84,45),(0,5.74,66,1.04,47),
                     (0,6.36,76,.65,52),(0,6.75,78,.73,56),(0,7.51,69,.68,52),(0,7.5,35,1.4,49),(0,7.88,54,.84,38),(0,8.25,66,.73,50)]:
        note(c,t,n,d,v)
    for t,notes,d,v in [(4.99,[50,57,62,66,76],2.52,64),(7.49,[47,54,59,62,69],1.55,49)]:
        for j,n in enumerate(notes):note(1,t+j*.017,n,d,v-j*2)
    for t,notes in [(4.79,[57,62,66,69,76]),(29.73,[50,54,57,62,69]),(39.47,[50,55,59,62,67]),(47.7,[52,57,61,64,69])]:
        for i,n in enumerate(notes):note(13,t+.042*i,n,.72,37+3*i)
    # 尼龙弦加在生活区的弱拍，铜钹、定音鼓和弦乐只在关键乐句上铺开。
    for b,ch in enumerate([[54,59,62,69],[50,55,59,66],[52,57,62,69],[50,55,59,66],[54,57,62,69],[52,55,59,66],[54,59,62,69],[50,57,59,66]]):
        for k,u in enumerate([[0,2,3,6],[0,1,4,7],[0,3,5,6]][b%3]):
            t=18+b*3+u*.375+rng.uniform(-.014,.014)
            note(8,t,ch[[0,2,1,3][k]],.45+rng.random()*.44,47+b+rng.randrange(-4,5))
    for t,n,d,v in [(32.98,40,2.9,42),(36,35,2.75,53),(39,31,2.95,55),(42,38,2.85,65),(45,33,2.73,59)]:
        note(12,t,n,d,v)
    for t,n,d,v in [(35.99,66,1.48,49),(37.48,69,1.48,51),(39,71,1.41,53),(40.5,74,1.56,51),(42,78,1.46,59),(43.46,76,.76,54),(44.24,74,.77,55),(45,73,1.46,54),(46.5,69,1.58,49),(48,66,2,31)]:
        note(11,t,n,d,v)
    for t,n,v in [(5,38,68),(5.02,50,44),(29.99,42,37),(35.99,35,56),(37.5,42,42),(39,43,55),(39.74,43,65),(40.87,38,41),(41.25,43,53),(41.81,45,44),(42,38,78),(43.5,38,66),(44.62,45,51),(44.98,33,73),(45.38,40,55),(46.5,45,60),(47.25,40,37)]:
        note(10,t,n,.98,v)
    for t,n,v in [(5,49,38),(36,51,32),(39.75,36,59),(41.25,41,58),(42,36,71),(42,57,47),(43.5,43,64),(44.625,47,52),(45,36,64),(46.5,41,51)]:
        note(9,t,n,1.9,v)
    mid=mido.MidiFile(ticks_per_beat=960);tr=mido.MidiTrack();mid.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo',tempo=750000))
    previous=0
    for tick,msg in sorted(events,key=lambda e:e[0]):
        tr.append(msg.copy(time=tick-previous));previous=tick
    mid.save(tmp/'score.mid')
    sp.run([str(W/'bin/fluidsynth.exe'),'-ni','-g','0.54','-r','48000','-F',str(tmp/'band.wav'),str(W/'GS.sf2'),str(tmp/'score.mid')],check=True)
    def read(path):
        sr,x=wavfile.read(path);assert sr==SR and len(x)>=N and x.shape[1]==2
        return x[:N].astype('f')/32768
    band=read(tmp/'band.wav')
    # 从《向晴》混音中按旧版已知增益抵消钢琴弦乐，取得原有风、水、脚步、人群、球场层。
    x=np.arange(N)/SR
    prev=read(W/'p.wav')
    env=np.interp(x,[0,.32,57.5,59.45,60],[0,1,1,.26,0])
    fx=read(A/'Audio/向晴.wav')-prev*(.77/np.max(abs(prev))*30000/32768)*env[:,None]
    bed=np.zeros_like(band)
    def place(dst,src,length,g,fade=.3,source=fx,flip=False):
        n=round(SR*length);k=round(SR*src);a=round(SR*dst)
        y=source[k:k+n]
        if flip:y=y[::-1]
        w=np.sin(np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/(fade*SR))*np.pi/2)**2
        bed[a:a+n]+=y*(w*g)[:,None]
    place(.01,1,5.4,2.1,.18)
    place(1.23,50.2,1.72,1.4)
    place(4.64,9.8,6,1.7)
    place(10,15,6,1.2)
    place(17.5,21,5.2,1.6)
    place(19.56,6.46,2.33,.78,.18)
    place(22.1,26.62,4.25,.86,.46)
    place(26,32.4,5.3,.95,.45)
    place(30.1,10.2,5.2,.9)
    place(35.6,36,6.7,1.5)
    place(39.26,44.73,3.43,1.36,.27)
    place(42.7,41.9,3.1,1.35)
    place(46.13,47,8.96,1.23,.86)
    place(54,2.3,4.32,1.06)
    # 反向原琴和弦只作短吸气，钟声保留自然衰减。
    place(3.35,5.09,1.36,.43,.14,band,True)
    place(38.64,42.09,1.12,.29,.16,band,True)
    band/=np.max(abs(band))
    gain=np.interp(x,[0,3.6,4.48,4.8,4.99,5.1,7.4,9,10.6,19,25,30,35,40,42,47.5,48.4,52,56.9,57.6,59.99],
                     [.82,.8,.18,.1,.91,.92,.85,.82,.79,.81,.81,.75,.78,.8,.91,.88,.82,.88,.92,1.05,.91])
    y=band*gain[:,None]+bed
    y=signal.sosfilt(signal.butter(2,32,fs=SR,btype='highpass',output='sos'),y,axis=0)
    y*=np.interp(x,[0,.09,58.03,59.3,59.95,60],[0,1,1,.43,0,0])[:,None]
    y*=.844/np.max(abs(y))
    wavfile.write(tmp/'mix.wav',SR,np.rint(32767*y).astype('int16'))

# 24 fps，渐入和渐出以帧计。字幕按可见字面定位，避免字体基线差异。
cues=[
 (22,99,13,10,960,884,56,10,'body','如果青春有坐标……'),
 (128,195,15,13,960,469,201,0,'brush','光影师大'),
 (136,195,13,13,960,641,35,8,'latin','LIGHT AND SHADOW AT JSNU'),
 (501,609,14,13,960,895,56,9,'body','那些习以为常的日子，'),
 (619,711,14,14,960,895,56,9,'body','后来，都成了想念。'),
 (1163,1224,12,10,334,804,57,11,'body','有些风景，'),
 (1231,1317,12,12,960,891,56,9,'body','经过时未曾在意。'),
 (1323,1387,10,10,960,881,54,8,'body','后来，才发现那是青春。'),
 (1387,1438,10,12,960,482,101,21,'name','江苏师范大学'),
 (1390,1438,10,12,960,616,30,7,'latin','JIANGSU NORMAL UNIVERSITY')]
# 各机位中调增益、色温偏移、饱和度、曲线强度、暗部抬升
look={
 'A05':(1.01,1,.96,.07,6),'B08':(.956,-1,.91,.12,5),'B03':(1.02,3,.92,.08,7),
 'B02':(.98,3,.99,.13,4),'A03':(1.105,3,1.08,.04,7),'A04':(1.148,3,1.025,.04,7),
 'B04':(.985,4,.98,.12,4),'A09':(1.01,1,.94,.065,6),'A07':(1.047,1,.96,.075,6),
 'A08':(1.035,2,.94,.045,7),'B07':(1.006,4,.95,.095,6),'A02':(.986,3,.94,.066,6),
 'A10':(1.127,6,.96,.05,7),'A11':(1.053,5,.98,.06,5),'A12':(1.07,7,.92,.045,8),
 'A13':(1.067,4,.98,.076,6),'A14':(1.065,3,.96,.075,6),'A15':(1.136,3,1.04,.066,6),
 'A16':(1.075,3,1.1,.083,5),'A06':(1.054,3,1.07,.08,7),'B05':(.987,3,1.035,.128,5),'B10':(.865,4,1.12,.139,4),
 'B09':(.965,4,.96,.11,5),'A01':(.988,8,.97,.047,6),'A17':(1.01,10,1.08,.02,9),
 'A18':(1.16,11,1.14,.025,9),'B11':(1.042,7,1.07,.083,6),
 'A19':(1.11,-1,1.07,.018,5),'A20':(1.18,-1,1.105,.014,4)}
@lru_cache(None)
def lut(key):
    gain,temp,sat,s,black=look[key]
    b,g,r=np.mgrid[0:1:33j,0:1:33j,0:1:33j].astype('f')
    y=.2126*r+.7152*g+.0722*b
    green=np.clip((g-np.maximum(r,b)+.008)*4.6,0,1)
    z=y+2*(gain-1)*y*(1-y)+s*(2*y-1)*4*y*(1-y)
    toe=(1-y)**3
    z=z+black/255*toe-.026*y**5
    rgb=np.stack([r,g,b],-1)
    c=z[...,None]+(rgb-y[...,None])*(sat-.21*green-.105*y**6)[...,None]
    c+=((.3+1.02*y-.46*y**3)*temp/255)[...,None]*np.array([1,.22,-.94])
    c+=toe[...,None]*np.array([-.008,.001,.015])
    c+=green[...,None]*np.array([.013,.003,.012])
    if key in ('A19','A20'):
        warm=np.clip((y-.36)*2.5,0,1)*np.clip((r-b+.12)*5,0,1)
        c+=warm[...,None]*np.array([.048,.009,-.064])
    return ImageFilter.Color3DLUT(33,np.clip(c,0,1).ravel())
def soft(t):
    t=max(0,min(1,t));return t*t*(3-2*t)
def opacity(n,a,b,fi,fo):
    return soft((n-a+1)/fi)*soft((b-n)/fo)
size=(1920,1080)
def mask(x):
    return Image.fromarray(np.clip(x*255+.5,0,255).astype('uint8')).resize(size,Image.Resampling.BICUBIC)
Y,X=np.mgrid[-1:1:135j,-1:1:240j]
VIG=mask(.028*(X**2+Y**2)**1.98)
SIDE=mask(.19*np.exp(-((Y-.49)/.26)**2-((X+.65)/.27)**2))
SHADE=mask(.42*np.exp(-((Y-.665)/.286)**2-(X/.65)**4))
TITLE=mask(.55*np.exp(-((Y+.015)/.52)**2-(X/.68)**4))
DARK=Image.new('RGB',size,(5,13,22))
BLACK=Image.new('RGB',size)
def light(x,y,v,r):
    return mask(v*np.exp(-((Y-y)**2+((X-x)*1.65)**2)/r))
HAZE=light(1,-.58,.44,.26)
SUN=light(.18,-.24,.108,.47)
DAWN=light(-.98,-1,.084,1.02)
GOLD=light(-.64,-1,.145,1.13)
AMBER=Image.new('RGB',size,(255,209,143))
@lru_cache(None)
def font(kind,sz):
    return ImageFont.truetype('C:/Windows/Fonts/'+{'brush':'STXINGKA.TTF','latin':'BASKVILL.TTF','name':'STZHONGS.TTF','body':'STSONG.TTF'}[kind],sz)
@lru_cache(None)
def letters(k,step=0):
    a,b,fi,fo,x,y,sz,tracking,kind,text=cues[k]
    alpha=Image.new('L',(1500,340))
    d=ImageDraw.Draw(alpha)
    if kind=='brush':
        for j,c in enumerate(text):
            face=font(kind,[216,207,196,222][j])
            d.text((750+[-304,-103,104,303][j]+(j-1.5)*step,165+[4,-5,5,0][j]),c,255,font=face,anchor='mm')
    else:
        face=font(kind,sz)
        adv=[face.getlength(c)+tracking for c in text]
        left=(1500-sum(adv)+tracking)*.5
        for c,w in zip(text,adv):
            d.text((round(left),170),c,255,font=face,anchor='lm',stroke_width=1 if kind=='body' else 0,stroke_fill=175)
            left+=w
    x0,y0,x1,y1=alpha.getbbox()
    alpha=alpha.crop((x0-31,y0-32,x1+31,y1+32))
    shadow=ImageChops.offset(alpha,0,4).filter(ImageFilter.GaussianBlur(6))
    shadow=ImageChops.add(shadow,alpha.filter(ImageFilter.GaussianBlur(2)),1.62)
    return (x-alpha.width//2,y-alpha.height//2),alpha,shadow
def finish(entry):
    n,src,p=entry
    if not p:return BLACK.copy()
    with Image.open(p) as frame:
        assert frame.size==size
        # 固定取景，避免桥远端的空地，两个雕塑机位以景别区分。
        if src=='B09':frame=frame.crop((88,99,1832,1080)).resize(size,Image.Resampling.LANCZOS)
        if src=='B05':frame=frame.crop((102,104,1798,1058)).resize(size,Image.Resampling.LANCZOS)
        pic=frame.convert('RGB').filter(lut(src))
    if src=='B04':pic.paste((223,224,221),mask=HAZE)
    if src=='A01':pic.paste(AMBER,mask=SUN)
    elif src in ('A17','A18','B11'):pic.paste(AMBER,mask=GOLD)
    elif n<252 or src in ('A02','A12','A13','A15','A16'):pic.paste(AMBER,mask=DAWN)
    pic.paste(DARK,mask=VIG)
    # 低幅细粒，非循环。暗角、字幕衬底均为柔边。
    rng=np.random.default_rng(n+732)
    grain=Image.fromarray(rng.integers(126,131,(1080,1920),dtype=np.uint8))
    pic=ImageChops.add(pic,grain.convert('RGB'),offset=-128)
    if n>=1412:pic=Image.blend(pic,BLACK,soft((n-1412)/27))
    for k,(a,b,fi,fo,x,y,sz,tr,kind,txt) in enumerate(cues):
        if not a<=n<b:continue
        strength=opacity(n,a,b,fi,fo)
        def fade(m,v=strength):
            return m if v>=1 else m.point([round(u*v) for u in range(256)])
        if kind=='body':pic.paste(DARK,mask=fade(SIDE if x<900 else SHADE))
        if kind in ('brush','name'):pic.paste(DARK,mask=fade(TITLE))
        xy,m,shadow=letters(k,round(4*soft((n-a)/18)) if kind=='brush' else 0)
        pic.paste((9,14,21),xy,fade(shadow))
        pic.paste((255,242,211) if kind=='latin' else (255,249,233),xy,fade(m))
    return pic

def encode(tmp,frames,dest):
    cmd=['ffmpeg','-v','warning','-xerror','-y','-f','rawvideo','-pixel_format','rgb24',
         '-video_size','1920x1080','-framerate','24','-i','pipe:0','-i',str(tmp/'mix.wav'),
         '-map','0:v','-map','1:a','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p',
         '-c:v','libx264','-crf','16','-preset','slow','-pix_fmt','yuv420p','-r','24',
         '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',
         '-force_key_frames',','.join('%.8f'%(a/24) for a,*_ in shots if a),
         '-c:a','aac','-aac_coder','fast','-cutoff','20000','-b:a','320k','-ar','48000','-ac','2',
         '-metadata','title=光影师大','-movflags','+faststart',str(dest)]
    with sp.Popen(cmd,stdin=sp.PIPE) as proc,ThreadPoolExecutor(7) as pool:
        def raw(e):return finish(e).tobytes()
        try:
            from collections import deque
            jobs=deque()
            for i in range(len(frames)+14):
                if i<len(frames):jobs.append(pool.submit(raw,frames[i]))
                if i>=14:
                    proc.stdin.write(jobs.popleft().result())
                    if (i-13)%120==0:print(i-13,'/1440',flush=True)
        finally:proc.stdin.close()
        if proc.wait():raise RuntimeError('FFmpeg 编码失败')

def check(pathname,tmp):
    def probe(*args):
        return json.loads(sp.check_output(['ffprobe','-v','error',*args,'-of','json',str(pathname)]))
    v,a=probe('-show_streams')['streams']
    print({k:v[k] for k in ('codec_name','pix_fmt','width','height','nb_frames','r_frame_rate','duration','start_time','bit_rate')})
    print({k:a[k] for k in ('codec_name','channels','sample_rate','bit_rate','duration','start_time')})
    assert (v['codec_name'],v['pix_fmt'],v['width'],v['height'],v['nb_frames'],v['avg_frame_rate'])==('h264','yuv420p',1920,1080,'1440','24/1')
    assert (a['codec_name'],a['channels'],a['sample_rate'])==('aac',2,'48000')
    assert all(float(s['duration'])==60 and float(s['start_time'])==0 for s in (v,a))
    pts=sorted(float(p['pts_time']) for p in probe('-select_streams','v:0','-show_packets','-show_entries','packet=pts_time')['packets'])
    err=max(abs(np.array(pts)-np.arange(1440)/24));assert err<.000001
    print('PTS max error',err)
    cmd=['ffmpeg','-xerror','-v','error','-i',str(pathname)]
    dark=[];same=[];motion=[];cuts=set(s[0] for s in shots)
    with sp.Popen(cmd+['-an','-vf','scale=384:216:flags=area','-pix_fmt','gray','-f','rawvideo','-'],stdout=sp.PIPE) as p:
        for i in range(1440):
            y=np.frombuffer(p.stdout.read(384*216),np.uint8).astype('f')
            assert y.size==384*216
            if y.mean()<4:dark.append(i)
            if i>14 and i not in cuts:
                diff=abs(y-last).mean()
                if diff==0:same.append(i)
                if i<1412:motion.append((float(diff),i))
            last=y
        assert not p.stdout.read() and p.wait()==0
    print('dark',dark,'duplicates',same,'minimum change',min(motion))
    assert all(i<14 or i>=1412 for i in dark+same)
    pcm=np.frombuffer(sp.check_output(cmd+['-vn','-f','f32le','-']),'<f4').reshape(-1,2)
    peak=20*np.log10(np.max(abs(pcm)))
    print('peak dBFS',peak,'samples',len(pcm));assert peak<0 and N<=len(pcm)<N+1024
    ref=wavfile.read(tmp/'mix.wav')[1].mean(axis=1)
    delays=[]
    for sec in (0,5,12,22,32,42,48,55,58):
        start=sec*SR
        x=pcm[start:start+SR].mean(axis=1)
        r=signal.correlate(x,ref[start:start+SR],method='fft')
        delays.append(int(r.argmax()-len(x)+1))
    print('sample offsets',delays);assert max(map(abs,delays))<=1
    print('SHA256',hashlib.sha256(pathname.read_bytes()).hexdigest())

if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='post_',dir=OUT) as folder:
        tmp=Path(folder)
        if '--check' in sys.argv:
            music(tmp)
            check(MOV,tmp)
        else:
            frames=timeline()
            music(tmp)
            file=tmp/'film.mp4'
            encode(tmp,frames,file)
            check(file,tmp)
            file.replace(MOV)
