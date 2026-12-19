"""Blender -b --factory-startup -P 06_Scripts/task07_render.py -- render [first last]
Blender (windowed) --factory-startup -P ... -- viewport
Python 3 + numpy/scipy/Pillow + ffmpeg/ffprobe: python 06_Scripts/task07_render.py finish
"""
import sys, os, json, time, math, subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[1]
O=R/'09_Animations/TASK07'; W=O/'_work';A=O/'Assets';A.mkdir(parents=True,exist_ok=True);FR=W/'frames';FR.mkdir(parents=True,exist_ok=True)
import numpy as np

def blender(args):
    import bpy
    from mathutils import Vector as V
    bpy.ops.wm.open_mainfile(filepath=str(R/'03_Model/JSNU_Campus_TASK07.blend'),load_ui=False)
    D=bpy.data; win=bpy.context.window or bpy.context.window_manager.windows[0]
    mode=args[0];view=mode=='viewport'
    scenes=[D.scenes[k] for k in ('DAY','SUNSET','NIGHT')]
    print('OPEN',bpy.app.version_string,[(s.name,s.frame_start,s.frame_end,len(s.timeline_markers)) for s in scenes],flush=True)
    assert sum(len(s.timeline_markers) for s in scenes)==12
    vegetation=[(o,o.data,o.matrix_world.translation.copy(),o.dimensions.z) for o in scenes[0].objects if o.type=='MESH' and o.get('kind') in ('灌木','林冠','行道乔木','庭荫乔木','小乔木','草丛','花丛','红叶灌木','垂枝树','常绿塔形树') and not o.hide_render]
    cache={}
    def lod(me,kind):
        if me in cache:return cache[me]
        # Distant clumps use the original crown positions and palette, no leaf cards.
        if 'QS06_sprays' not in me or len(me.polygons)<1000:return me
        verts=[];faces=[];ids=[]
        def clump(center,r,mat):
            x,y,z=center;u,v,w=r
            j=len(verts);verts.extend([(x-u,y,z),(x,y-v,z),(x+u,y,z),(x,y+v,z),(x,y,z-w),(x,y,z+w)])
            for i in range(4):
                a,b=j+i,j+(i+1)%4;faces.extend([(a,b,j+5),(b,a,j+4)]);ids.extend([mat,mat])
        # Loft end caps for leaf clusters have five or seven corners.
        v=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',v);v=v.reshape(-1,3)
        bark=next((i for i,m in enumerate(me.materials) if '树皮' in m.name),-1)
        end=len(me.polygons)-me['QS06_sprays']
        prev=-1
        for i in range(end):
            f=me.polygons[i];n=f.loop_total
            if n not in (5,7) or f.material_index==bark:continue
            start=min(f.vertices)
            if start<=prev:continue
            block=v[start:start+4*n];prev=start+4*n-1
            low,high=block.min(0),block.max(0)
            clump((high+low)*.5,(high-low)*.59,f.material_index)
        if not verts:return me
        if bark>=0:clump((0,0,.33),(.065,.065,.44),bark)
        m=D.meshes.new('07远景 '+me.name);m.from_pydata(verts,[],faces)
        for mat in me.materials:m.materials.append(mat)
        m.polygons.foreach_set('material_index',ids);m.polygons.foreach_set('use_smooth',[True]*len(ids));m.update()
        cache[me]=m;return m
    def prepare(j):
        s=scenes[max(0,j-9)];win.scene=s;start=j*120+1
        poses=[]
        for f in (start,start+30,start+60,start+90,start+119):
            s.frame_set(f);bpy.context.view_layer.update()
            cam=s.camera;assert cam.name.startswith('CAM_07_%02d'%(j+1)),(f,cam.name)
            poses.append(cam.matrix_world.inverted())
        slope=18/cam.data.lens;count=0
        for o,me,pos,h in vegetation:
            margin=28+max(h,1)
            distance=1e9
            for mat in poses:
                x,y,z=mat@pos
                if -z>-margin and abs(x)<-z*slope+margin*1.5 and abs(y)<-z*slope*.5625+margin*1.5:
                    distance=min(distance,-z)
            skip=distance>4000 or (h<1.8 and distance>330)
            if o.hide_render!=skip:o.hide_render=skip
            if view and o.hide_viewport!=skip:o.hide_viewport=skip
            if skip:continue
            coarse=distance>(60 if view else 102)*max(.6,cam.data.lens/36)
            wanted=lod(me,o['kind']) if coarse else me
            if o.data!=wanted:o.data=wanted
            count+=len(o.data.polygons)
        print('SHOT',j+1,cam.name,'plant faces',count,'LOD',len(cache),flush=True)
        s.frame_set(start);bpy.context.view_layer.update()
        return s
    if view:
        import gpu
        print('GPU',gpu.platform.renderer_get(),flush=True)
        path=W/'viewport';path.mkdir(exist_ok=True)
        for j in ([int(v)-1 for v in args[1:]] or range(12)):
            s=prepare(j);r=s.render;r.resolution_percentage=25;r.use_compositing=False
            s.display.render_aa='FXAA';s.display.shading.color_type='MATERIAL'
            for d in [0,30,60,90,119]:
                f=j*120+1+d;s.frame_set(f);r.filepath=str(path/('%04d.png'%f))
                area=next(a for a in win.screen.areas if a.type=='VIEW_3D')
                region=next(rg for rg in area.regions if rg.type=='WINDOW')
                with bpy.context.temp_override(window=win,area=area,region=region):
                    bpy.ops.render.opengl(write_still=True,view_context=False)
        print('VIEW DONE',flush=True)
        def close_preview():
            with bpy.context.temp_override(window=win):bpy.ops.wm.quit_blender()
        bpy.app.timers.register(close_preview,first_interval=.5)
        return
    if mode=='audit':
        return audit(bpy,scenes)
    lo,hi=(map(int,args[1:3]) if len(args)>=3 else (1,1440))
    def valid(f):
        p=FR/('f_%04d.png'%f)
        if not p.exists() or p.stat().st_size<2000:return False
        with p.open('rb') as fp:
            fp.seek(16);size=fp.read(8);fp.seek(-8,2)
            return size==bytes.fromhex('0000078000000438') and fp.read()==b'IEND\xaeB\x60\x82'
    def done(s,*_):
        print('FRAME',s.frame_current,round(time.time(),2),flush=True)
    bpy.app.handlers.render_write.append(done)
    for j in range(12):
        a=max(lo,1+j*120);b=min(hi,(j+1)*120)
        if b<a:continue
        test=mode in ('proof','test')
        if not test and all(valid(f) for f in range(a,b+1)):continue
        s=prepare(j);r=s.render;e=s.eevee
        e.taa_render_samples=32 if mode=='test' else 3 if mode=='proof' else SAMPLES
        if j in (7,8):
            e.use_raytracing=True;e.ray_tracing_method='SCREEN'
            e.ray_tracing_options.resolution_scale='2'
        if test:
            r.resolution_percentage=25 if mode=='proof' else 100
            p=W/mode;p.mkdir(exist_ok=True)
            for d in ([0,60,119] if mode=='proof' else [60,61]):
                f=j*120+1+d;s.frame_set(f);r.filepath=str(p/('%04d.png'%f))
                t=time.perf_counter();bpy.ops.render.render(write_still=True,scene=s.name)
                print('SAMPLE',f,round(time.perf_counter()-t,3),flush=True)
            continue
        r.filepath=str(FR/'f_')
        while a<=b:
            if valid(a):a+=1;continue
            k=a
            while k<b and not valid(k+1):k+=1
            s.frame_start=a;s.frame_end=k;s.frame_set(a)
            bpy.ops.render.render(animation=True,scene=s.name)
            assert all(valid(t) for t in range(a,k+1))
            a=k+1
    print('COMPLETE',mode,flush=True)

SAMPLES=8

def audit(bpy,scenes):
    from mathutils import Vector as V
    from mathutils.bvhtree import BVHTree
    # Evaluate both world-space action curves independently of viewport playback speed.
    def path(o,start):
        a=o.animation_data.action
        curves=sorted(a.layers[0].strips[0].channelbag(o.animation_data.action_slot).fcurves,key=lambda c:c.array_index)
        return np.array([[c.evaluate(f) for c in curves] for f in range(start,start+120)])
    meshes=[]
    for o in scenes[0].objects:
        if o.type!='MESH' or o.hide_render or o.hide_viewport or not o.visible_get():continue
        mat=o.matrix_world.copy()
        pts=np.array([tuple(mat@V(p)) for p in o.bound_box])
        meshes.append((o,mat,pts.min(0),pts.max(0)))
    report=[]
    for s in scenes:
        for marker in sorted(s.timeline_markers,key=lambda t:t.frame):
            c=marker.camera;eye=path(c,marker.frame);aim=path(c.constraints[0].target,marker.frame)
            u=aim-eye;u/=np.linalg.norm(u,axis=1)[:,None]
            speed=np.linalg.norm(np.diff(eye,axis=0),axis=1)
            rot=np.degrees(np.arccos(np.clip((u[1:]*u[:-1]).sum(1),-1,1)))
            closest=3.;near='';collisions=[]
            el=eye.min(0)-3;eh=eye.max(0)+3
            for o,mat,low,high in meshes:
                if (low>eh).any() or (high<el).any():continue
                candidates=np.flatnonzero(((eye>=low-3)&(eye<=high+3)).all(1))
                if not len(candidates):continue
                me=o.data
                if not me.polygons:continue
                tree=BVHTree.FromPolygons([mat@vv.co for vv in me.vertices],[list(p.vertices) for p in me.polygons])
                for ix in candidates:
                    a,b,cidx,dist=tree.find_nearest(V(eye[ix]),3.)
                    if dist is not None and dist<closest:closest=dist;near=o.name
                    if ix<119:
                        delta=V(eye[ix+1]-eye[ix])
                        if tree.ray_cast(V(eye[ix]),delta.normalized(),delta.length)[0] is not None:
                            collisions.append([int(ix+marker.frame),o.name])
            row=dict(shot=marker.name,first=marker.frame,min_step=round(float(speed.min()),5),max_step=round(float(speed.max()),4),max_deg=round(float(rot.max()),4),clearance_capped_m=round(closest,3),near=near,hits=collisions)
            print(row,flush=True);report.append(row)
    (W/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')

def score():
    """泉水回声. Original instrumental, 24 bars, 96 bpm. All oscillators and room responses synthesized here."""
    from scipy.signal import fftconvolve,butter,sosfilt
    from scipy.io.wavfile import write
    rng=np.random.default_rng(701)
    sr=48000;beat=.625;N=60*sr
    mix=np.zeros((N,2),dtype=np.float64)
    def note(start,key,gain,dur,pad=False):
        i=round(sr*max(0,start));n=min(N-i,round(sr*dur))
        if n<=0:return
        t=np.arange(n)/sr
        hz=440*2**((key-69)/12);p=2*np.pi*t*hz
        y=np.zeros(n)
        if pad:
            for j in (-1,1):
                q=p*(1+j*.0017)+.16*np.sin(t*2*np.pi*4.3+j)
                y+=.42*np.sin(q)+.15*np.sin(2*q)+.06*np.sin(3*q)+.031*np.sin(4*q)
            y*=np.sin(np.minimum(1,t/.85)*np.pi*.5)**2*np.sin(np.minimum(1,(dur-t)/1.35)*np.pi*.5)**2
        else:
            for h,w in enumerate([1,.46,.23,.108,.063,.043,.024,.013],1):
                b=p*h*(1+.000095*h*h)
                y+=w*(.57*np.sin(b)+.43*np.sin(b*1.00095+.09))*np.exp(-t*(.59+.235*h)*2**((key-62)/32))
            hammer=sosfilt(butter(2,[410,3300],fs=sr,btype='bandpass',output='sos'),rng.normal(size=n))
            y=(y+.065*hammer*np.exp(-t*37))*(1-np.exp(-t*160))*np.minimum(1,(dur-t)/.38)
        pan=.47+.18*np.tanh((key-60)/14)+rng.uniform(-.07,.07)
        mix[i:i+n]+=y[:,None]*gain*np.array([(1-pan)**.5,pan**.5])
    # D major; recurring rising fourth, widening register through the water sequence.
    chords=[(38,45,54,61,64),(37,45,52,57,64),(35,42,50,57,61),(31,38,47,54,59),
            (40,47,55,59,66),(33,40,52,59,62),(38,45,54,57,64),(42,49,57,61,66),
            (31,38,47,57,62),(33,40,49,57,64),(35,42,50,57,66),(42,49,52,57,61),
            (31,38,47,54,62),(38,45,54,61,66),(40,47,55,59,66),(33,40,52,59,64),
            (35,42,50,57,61),(31,38,47,54,59),(38,45,54,61,64),(33,40,49,57,64),
            (31,38,47,54,62),(33,40,52,59,61),(38,45,54,61,64),(38,45,54,57,62)]
    tune=[[(.5,69),(2,74),(3.5,76)],[(0,73),(2.5,69)],[(0,71),(1.5,73),(2,74)],[(.5,69),(2,66)],
          [(0,67),(1,71),(2.5,76)],[(0,74),(2,73),(3,69)],[(0,66),(1.5,69),(2,74)],[(1,73),(2.5,69)],
          [(0,71),(1,74),(2.5,78)],[(0,76),(1.5,73),(3,69)],[(0,74),(2,73),(3,71)],[(.5,69),(2,66)],
          [(0,67),(2,71),(3.5,73)],[(0,74),(2.5,69)],[(0,71),(1.5,74),(2,78),(3,79)],[(0,76),(2,73)],
          [(0,74),(1.5,78),(2,81)],[(.5,79),(2,78),(3,74)],[(0,76),(1,78),(2.5,74)],[(0,73),(2,69)],
          [(0,71),(1.5,74),(3,69)],[(0,64),(2,69),(3.5,73)],[(0,74),(2.5,69)],[(0,62),(.12,66),(.25,74)]]
    for bar,ch in enumerate(chords):
        t=bar*2.5;g=.8+.18*np.sin(np.pi*bar/23)+.06*np.sin(bar*1.51)
        for j in (0,2,3,4):
            note(t+.04*j,ch[j],g*(.095 if j==0 else .053),4.05,True)
        pattern=[0,1,2,3,4,3,2,1] if bar%2==0 else [0,2,3,4,3,2,1,3]
        for k,ix in enumerate(pattern):
            if k in (3,7) and bar%4!=2 or bar>19 and k%2 or bar==23 and k>2:continue
            note(t+k*.5*beat+rng.uniform(.004,.024),ch[ix],g*(.31 if k==0 else (.115 if k%2 else .16))*rng.uniform(.87,1.05),3.5)
        for ix,(dt,key) in enumerate(tune[bar]):
            note(t+dt*beat+.025*rng.random(),key,g*(.375 if not ix else .31),4.2)
    for k in range(2):
        t=np.arange(3*sr)/sr
        ir=rng.normal(size=len(t))*np.exp(-t*2.68)*(1-np.exp(-t*20))
        ir=sosfilt(butter(2,5600,fs=sr,output='sos'),ir);ir/=np.linalg.norm(ir)
        for dt,g in [(.032,.34),(.071,.21),(.127,.11)]:ir[int((dt+.004*k)*sr)]+=g
        mix[:,k]+=.295*fftconvolve(mix[:,k],ir)[:N]
    env=np.minimum(1,np.arange(N)/(.38*sr))*np.minimum(1,np.arange(N)[::-1]/(2.36*sr))**1.45
    mix=np.tanh(mix*1.32)*env[:,None]
    write(A/'score.wav',sr,(mix/np.max(np.abs(mix))*27000).astype('<i2'))

def titles():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    fonts=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
    for end in [False,True]:
        y,x=np.ogrid[-1:1:1080j,-1:1:1920j]
        a=(.16 if end else .23)+(.23 if end else .29)*np.exp(-1.6*x*x-3.7*y*y)
        bg=Image.new('RGBA',(1920,1080),(7,20,30,0));bg.putalpha(Image.fromarray((a*255).astype('uint8')))
        S=2;txt=Image.new('RGBA',(1920*S,1080*S));d=ImageDraw.Draw(txt)
        def line(t,y,size,spacing,english=False):
            f=ImageFont.truetype(str(fonts/('times.ttf' if english else 'NotoSerifSC-VF.ttf')),size*S)
            if not english:f.set_variation_by_axes([530 if size>55 else 460])
            advances=[f.getlength(ch)+spacing*S for ch in t]
            tx=960*S-(sum(advances)-spacing*S)/2
            l,top,r,bottom=f.getbbox(t)
            for ch,dx in zip(t,advances):
                d.text((tx,y*S-(top+bottom)/2),ch,font=f,fill=(255,251,237,255));tx+=dx
        line('江苏师范大学' if end else '光影泉山',487 if end else 470,88 if end else 147,17 if end else 40)
        yy=566 if end else 593
        for sign in [-1,1]:
            d.line([(S*(960+sign*i),S*yy) for i in (14,116)],(242,211,146,226),width=2)
        d.polygon([(S*(960+i),S*(yy+j)) for i,j in [(0,-6),(5,0),(0,6),(-5,0)]],fill=(255,224,155,248))
        if end:line('泉山校区',631,43,21)
        else:line('JIANGSU NORMAL UNIVERSITY',654,32,6,True)
        txt=txt.resize(bg.size,Image.Resampling.LANCZOS)
        shadow=Image.new('RGBA',bg.size,(0,8,14,0));shadow.putalpha(txt.getchannel('A').filter(ImageFilter.GaussianBlur(6)).point(lambda a:int(a*.65)))
        bg.alpha_composite(shadow);bg.alpha_composite(txt)
        bg.save(A/('outro.png' if end else 'intro.png'))

def verify(path):
    def info(*args):
        return json.loads(subprocess.check_output(['ffprobe','-v','error',*args,'-of','json',str(path)]))
    data=info('-show_streams','-show_format','-count_frames')
    video,audio=data['streams']
    assert (video['codec_name'],video['width'],video['height'],video['avg_frame_rate'],video['nb_read_frames'])==('h264',1920,1080,'24/1','1440')
    assert video['r_frame_rate']=='24/1' and float(video['duration'])==60 and abs(float(data['format']['duration'])-60)<.001
    assert audio['codec_name']=='aac' and abs(float(audio['duration'])-60)<.03
    pts=sorted(float(x['pts_time']) for x in info('-select_streams','v','-show_packets','-show_entries','packet=pts_time')['packets'])
    assert len(pts)==1440 and np.max(np.abs(np.array(pts)-np.arange(1440)/24))<.000002
    proc=subprocess.Popen(['ffmpeg','-v','error','-xerror','-i',str(path),'-map','0:v','-vf','scale=320:180:flags=area','-pix_fmt','rgb24','-f','rawvideo','pipe:1','-map','0:a','-f','null','-'],stdout=subprocess.PIPE)
    prev=None;stats=[];bad=[]
    for i in range(1440):
        raw=proc.stdout.read(320*180*3)
        im=np.frombuffer(raw,dtype=np.uint8).reshape(180,320,3).astype('i2')
        diff=np.mean(np.abs(im-prev)) if prev is not None else 0
        magenta=np.mean((im[:,:,0]>210)&(im[:,:,1]<55)&(im[:,:,2]>185))
        if (i%120 and diff==0) or magenta>.002 or (20<i<1400 and im.std()<3):bad.append(i+1)
        stats.append([i+1,round(float(im.mean()),3),round(float(diff),4),round(float(magenta),6)])
        prev=im
    assert not proc.stdout.read(1) and proc.wait()==0
    data.update(flagged=bad,frames=stats)
    (W/'quality.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print('Decoded',len(stats),'flags',bad,'max within-shot delta',max((r[2],r[0]) for r in stats if (r[0]-1)%120),flush=True)
    assert not bad,bad

def finish():
    from PIL import Image
    for f in range(1,1441):
        with Image.open(FR/('f_%04d.png'%f)) as im:
            assert im.size==(1920,1080)
            im.verify()
    titles()
    if not (A/'score.wav').exists():score()
    haze();river_haze()
    temp=W/'mux.mp4'
    graph=('[1:v]format=rgba,fade=t=in:st=0.35:d=1:alpha=1,fade=t=out:st=3.73:d=0.92:alpha=1[title];'
           '[2:v]format=rgba,fade=t=in:st=55.65:d=1:alpha=1[credit];'
           '[4:v]format=rgba,setpts=PTS-STARTPTS+15/TB[veil];'
           '[5:v]format=rgba,setpts=PTS-STARTPTS+35/TB[river];'
           '[0:v]format=rgb24[orig];[orig][veil]overlay=x=960:y=96:format=rgb:eof_action=pass[far];'
           "[far][river]overlay=x=0:y='if(lt(t,40),460,0)':format=rgb:eof_action=pass[base];[base][title]overlay=format=rgb:eof_action=pass[v];"
           '[v][credit]overlay=format=rgb:eof_action=pass,fade=t=in:s=0:n=15,fade=t=out:s=1413:n=26,'
           'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[out]')
    cmd=['ffmpeg','-hide_banner','-loglevel','warning','-xerror','-y','-framerate','24','-start_number','1','-i',str(FR/'f_%04d.png')]
    for name in ('intro','outro'):cmd+=['-loop','1','-framerate','24','-t','5' if name=='intro' else '60','-i',str(A/(name+'.png'))]
    subprocess.run(cmd+['-i',str(A/'score.wav'),'-framerate','24','-start_number','361','-i',str(W/'mist/%04d.png'),'-framerate','24','-start_number','841','-i',str(W/'river/%04d.png'),'-filter_complex',graph,'-map','[out]','-map','3:a','-t','60','-c:v','libx264','-crf','16','-preset','medium','-profile:v','high','-pix_fmt','yuv420p','-g','120','-force_key_frames','expr:gte(t,n_forced*5)','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-af','volume=-5dB','-c:a','aac','-b:a','256k','-ar','48000','-metadata','title=光影泉山','-movflags','+faststart',str(temp)],check=True)
    verify(temp)
    temp.replace(O/'光影泉山_1080P.mp4')

def haze():
    """Shot 04 only. Track the distant horizon band, feather a thin veil into the original sky.
    Produces crop-sized RGBA mattes for the finishing pass, leaves the RGB renders intact."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter, binary_dilation, binary_closing
    path=W/'mist';path.mkdir(exist_ok=True)
    for n in range(361,481):
        y0=np.interp(n,[361,366,376,391,406,421,436,451,461,470,480],[320,317,306,291,274,257,239,222,211,201,192])
        crop=np.asarray(Image.open(FR/('f_%04d.png'%n)).crop((960,96,1920,480)),dtype=np.float32)[:,:,:3]
        y=np.arange(96,480)[:,None]-y0
        r,g,b=crop.transpose(2,0,1)
        sky=(b>r+4)&(g>r+1)&(r>155)&(r<205)&(y<3)
        edge=(b>r+15)&(g>r+6)&(b>135)&(g>108)&(b<208)&(y>=-19)&(y<5)
        field=(g>r+1)&(g<r+14)&(b<r-6)&(b>r-37)&(r>=130)&(r<164)&(y>=-6)
        # Only columns with the background strip. Exclude blue windows and foreground silhouettes.
        active=(edge.sum(axis=0)>4)&(sky.sum(axis=0)>9)
        active=gaussian_filter(binary_dilation(active,iterations=1).astype(float),.9)
        a=gaussian_filter(binary_closing(sky|edge|field,structure=np.ones((5,1))).astype(float),.66)*active
        a*=np.exp(-(np.maximum(0,y-3)/42)**2)*np.clip((y+46)/26,0,1)
        a*=np.clip((471-n)/5,0,1)
        rgba=np.empty((384,960,4),dtype=np.uint8)
        rgba[:,:,:3]=np.clip(np.array([183,187,193])-np.maximum(y+12,0)[:,:,None]*np.array([.19,.16,.13]),0,255)
        rgba[:,:,3]=np.round(255*np.clip(a,0,1)).astype('uint8')
        Image.fromarray(rgba).save(path/('%04d.png'%n),compress_level=2)

def river_haze():
    from PIL import Image
    from scipy.ndimage import gaussian_filter,binary_closing
    path=W/'river';path.mkdir(exist_ok=True)
    for n in range(841,1059):
        bridge=n>960
        yc=np.interp(n,[841,861,881,901,921,941,960,961,971,981,991,1001,1011,1021,1031,1041,1058],
                    [524,534,546,558,571,583,592,91,82,71,61,50,37,23,8,-10,-45])
        xc=442+9.15*(n-961) if bridge else 900
        yoff=0 if bridge else 460
        crop=np.asarray(Image.open(FR/('f_%04d.png'%n)).crop((0,yoff,1920,yoff+180)),dtype='f')[:,:,:3]
        r,g,b=crop.transpose(2,0,1)
        y=np.arange(180)[:,None]+yoff-yc;x=np.abs(np.arange(1920)-xc)
        sky=(b>r+3)&(g>r)&(r>103)&(b>160)&(b<=208)&(y<5)
        ground=(g>r-1)&(g<r+14)&(b<r-7)&(b>r-43)&(r>=130)&(r<168)&(y>-6)
        ok=binary_closing(sky|ground,structure=np.ones((5,1)),border_value=1)
        a=gaussian_filter(ok.astype(float),.63)*np.clip((246-x)/45,0,1)
        a*=np.exp(-(np.maximum(0,y-2)/(28 if bridge else 14))**2)*np.clip((y+30)/20,0,1)
        rgba=np.empty((180,1920,4),dtype='uint8')
        rgba[:,:,:3]=np.array([183,188,195] if bridge else [188,193,198])-np.maximum(y,0)[:,:,None]*.23
        rgba[:,:,3]=np.round(255*a)
        Image.fromarray(rgba).save(path/('%04d.png'%n),compress_level=2)

if __name__=='__main__':
    if '--' in sys.argv:blender(sys.argv[sys.argv.index('--')+1:])
    elif 'assets' in sys.argv:titles();score()
    elif 'verify' in sys.argv:verify(O/'光影泉山_1080P.mp4')
    else:finish()

