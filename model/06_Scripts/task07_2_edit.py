from task07_2_render import *
from PIL import Image, ImageDraw, ImageFont,ImageFilter
import numpy as np,csv
from scipy.io import wavfile
P=A/'Preview';B=A/'Storyboard';O=A/'Audio';FILM=A/'光影泉山_电影重制版.mp4'
sections=['晨光初醒']*4+['求知时光']*5+['校园日常']*3+['青春与艺术']*4+['日落与归途']*4
layers=[
'叶尖 枝梢 云层 冠缘 右移','树梢 宿舍窗台 天光 窗格 右移揭示','石台 校名 钟楼 字列 侧滑','钟楼 广场 玉泉河 道路 升高',
'挑檐 钟面 云层 立柱 抬升','石座 启 教学楼 红色飘带 侧移','行道树 雨棚与题字 幕墙 台阶 斜推','树冠 弧形幕墙 教学翼 弧面 斜移','树梢 静远楼 天际线 檐口 侧移',
'台阶 泉五食堂 玻璃门厅 双柱 步行推进','树冠 第一食堂 河西宿舍 场边道路 侧升','树列 球场 宿舍 道路 纵深推进',
'叶片 美院题字 外廊 挑檐 右移','树梢 音乐学院南面 天空 中轴 缓进','河岸 游泳馆 体育馆 河道 斜移','圆弧 跑道 内场 弯道 高位横移',
'涟漪 行远桥 校舍 倒影 低掠','桥栏 河面 宿舍 河岸 升高','树冠 亮窗 楼间灯火 窗台 回望','楼群 校园中轴 河西灯光 道路 拉远']
def assets():
 for idx,a,b in [(4,'光影师大','JIANGSU NORMAL UNIVERSITY'),(20,'江苏师范大学','泉山校区')]:
  im=Image.new('RGBA',(3840,2160));d=ImageDraw.Draw(im)
  def title(text,y,size,gap,font):
   f=ImageFont.truetype('C:/Windows/Fonts/'+font,size*2)
   lengths=[f.getlength(c)+2*gap for c in text];x=1920-(sum(lengths)-2*gap)/2
   for c,dx in zip(text,lengths):
    d.text((x,y*2),c,(255,250,231,255),font=f,anchor='lm');x+=dx
  title(a,490,118 if idx==4 else 97,32 if idx==4 else 21,'STSONG.TTF')
  title(b,628,26 if idx==4 else 43,6 if idx==4 else 22,'times.ttf' if idx==4 else 'STSONG.TTF')
  under=Image.new('RGBA',im.size,(12,18,26,0));under.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(15)))
  Image.alpha_composite(under,im).resize((1920,1080),Image.Resampling.LANCZOS).save(B/f'title{idx}.png')
 sheet=Image.new('RGB',(1600,5*268),(15,24,31));draw=ImageDraw.Draw(sheet)
 font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
 with (A/'Shot_List.csv').open('w',newline='',encoding='utf-8-sig') as csvf:
  cw=csv.writer(csvf);cw.writerow('镜号 章节 画面 首帧 尾帧 时长秒 全幅mm 中点 三维目标 机位位移 前景 中景 背景 引导 方向 太阳方位 仰角 强度 天空 曝光'.split())
  for i,l,r,row in cuts():
   mm,p,q=row[3+choice[i-1]];cw.writerow([i,sections[i-1],row[1],l,r,round(row[0]/24,3),mm,p,q,row[2],*layers[i-1].split(),*row[-1]])
   x=(i-1)%4*400;y=(i-1)//4*268
   shot=Image.open(W/f'k{i:02}0.png');shot.save(B/f'{i:02}.png');sheet.paste(shot,(x+8,y+8))
   draw.text((x+12,y+230),f'{i:02}   {row[1]}   /   {mm} mm',font=font,fill='#f3e4cd')
 sheet.save(B/'分镜板.jpg',quality=95)
def encode(preview=False):
 out=P/'全片动态预览.mp4' if preview else FILM
 tmp=out.with_suffix('.pending.mp4')
 cmd=['ffmpeg','-nostdin','-v','error','-y']
 if preview:cmd+=['-f','rawvideo','-pix_fmt','rgb24','-s','384x216','-framerate','24','-i','-']
 else:cmd+=['-framerate','24','-start_number','1','-i',str(FR/'%04d.png')]
 cmd+=['-i',str(O/'向晴.wav')]
 for idx in [4,20]:cmd+=['-loop','1','-framerate','24','-i',str(B/f'title{idx}.png')]
 scale='384:216' if preview else '1920:1080'
 flt=f"""[2:v]scale={scale},format=rgba,fade=in:s=210:n=18:alpha=1,fade=out:s=266:n=20:alpha=1[opening];
 [3:v]scale={scale},format=rgba,fade=in:s=1367:n=18:alpha=1,fade=out:s=1417:n=21:alpha=1[closing];
 [0:v]format=gbrp,eq=brightness=0:contrast=1[base];
 [base]eq=brightness=-0.037:enable='between(n,203,287)'[plate];
 [plate][opening]overlay=format=auto:shortest=1[p1];[p1][closing]overlay=format=auto:shortest=1,
 fade=in:s=0:n=13,fade=out:s=1414:n=25,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]"""
 flt=flt.replace('[0:v]format=gbrp,eq=brightness=0:contrast=1[base];','[0:v]format=gbrp[base];').replace("eq=brightness=-0.037:enable","colorchannelmixer=rr=0.77:gg=0.77:bb=0.77:enable")
 cmd+=['-filter_complex',flt,'-map','[v]','-map','1:a:0','-t','60','-c:v','libx264','-crf','17' if preview else '16','-preset','fast' if preview else 'slow','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','320k','-ar','48000','-ac','2','-movflags','+faststart',str(tmp)]
 if preview:
  p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
  for i,l,r,row in cuts():
   for f in range(l,r+1,4):
    rgb=Image.open(W/f'm{f:04}.png').convert('RGB').tobytes()
    p.stdin.write(rgb*min(4,r-f+1))
  p.stdin.close();assert p.wait()==0
 else:subprocess.run(cmd,check=True)
 os.replace(tmp,out)
if __name__=='__main__':
 assets()
 if 'preview' in sys.argv:encode(True)
 if 'film' in sys.argv:encode(False)
