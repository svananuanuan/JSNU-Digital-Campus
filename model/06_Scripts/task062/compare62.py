"""Assemble an offline, source-linked comparison catalogue without altering originals."""
from ledger62 import *
from PIL import ImageDraw, ImageFont, ImageStat, ImageOps
from html import escape as esc
import math
C=O/'Comparison';Y=C/'ByBuilding';Y.mkdir(exist_ok=True)
grades={r['编号']:r for r in rows(A/'grades.csv')};refs={r['编号']:r for r in rows(D/'buildings.csv')}
shots=data(A/'shots.json');ed=data(A/'edits.json')
before,after=[data(A/(k+'.json')) for k in ['before','final']]
preview='--draft' in sys.argv
fonts={i:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',i) for i in (24,28,36,44)}
def links(k,prefix):
    rr=refs[k];paths=([rr['校图位置']] if rr['校图位置'] else [])+[t for t in rr['影像路径'].split(' | ') if t]
    for p in paths:assert P(p).is_file(),p
    return ' '.join(f'<a href="{prefix}{esc(p)}">{esc(P(p).stem)}</a>' for p in paths)
def wrap(draw,x,y,txt,width):
    line=''
    for c in txt:
        if draw.textlength(line+c,font=fonts[28])>width:
            draw.text((x,y),line,'#20334A',font=fonts[28]);line='';y+=45
        line+=c
    draw.text((x,y),line,'#20334A',font=fonts[28])
    return y+45
style="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>泉山校区 · 实景核对</title>
<style>*{box-sizing:border-box}body{margin:3vw auto;padding:0 3vw;max-width:1700px;font:16px/1.65 "Microsoft YaHei",sans-serif;background:#f0f3f4;color:#193042}h1{line-height:1.3}a{color:#036e6b;text-underline-offset:4px}p{max-width:78em}img{width:100%;display:block}nav{background:#183649;padding:14px;color:white;position:sticky;top:0}nav a{color:#a3ebe3}input,select{border:0;border-radius:4px;padding:8px;font:inherit;max-width:44%;margin-right:8px}article{display:grid;grid-template-columns: minmax(175px,1fr) 2.4fr 1.6fr;gap:1em;background:white;padding:18px;margin-bottom:6px;scroll-margin-top:110px}strong{color:#9a452a}article:target{outline:2px solid #12675c}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}section a{background:white;padding:12px}small{font-size:14px;color:#536879}h2{margin-top:35px}@media(max-width:740px){article{display:block}article div{margin:8px 0}}</style><body>"""
index=[style,'<small>江苏师范大学　 /　泉山校区　 /　 TASK06.2</small><h1>建筑与场地实景核对</h1><p>90 栋落位建筑与 7 项地标有 5 项重合。下表含去重后的 92 项及另列的 10 项待落位记录。点击编号可看本期三联图，点击右侧证据可查看原图。组团共用视角，遮挡或画外部分不能独立验证。</p><p><a href="#site">查看六组场地对照</a>　<a href="../../../TASK06_2_Report.md">项目报告</a>　<a href="../../../03_Model/Refined_Buildings_TASK06_2/grades.csv">逐栋分级</a>　<a href="../../../00_Reference/TASK06_2/Web/web.csv">照片来源</a></p><nav><input id="q" placeholder="编号、楼名或参考"><select id="sel"><option value="">所有记录</option>'+''.join(f'<option>{x}</option>' for x in ['原66栋','本期单栋重建','连接翼体量','地标','待落位','B级','C级','U级','缺少立面'])+'</select><span id="num"></span></nav>']
catalog=[];seen=set();checks=[];site=[]
for shot in shots:
    key=shot['key'];ids=shot['ids'];src=P(shot['path']);b=C/'Before'/(key+'.png');f=O/'Final'/(key+'.png')
    if preview and key not in after:continue
    assert src.is_file() and key in before and key in after,key
    hashes=[]
    for p,meta,scale in [(b,before[key],.62),(f,after[key],1)]:
        with Image.open(p) as im:
            assert all(abs(a-scale*z)<1.1 for a,z in zip(im.size,shot['size'])),(p,im.size)
            im.load();gray=im.convert('L');assert ImageStat.Stat(gray).stddev[0]>6
        assert math.dist(meta['camera'],shot['eye'])<.002 and abs(meta['lens']-18/math.tan(math.radians(shot['hfov']/2)))<.001,key
        digest=sha(p);assert digest==meta['hash'] and digest not in seen,key
        hashes.append(digest);seen.add(digest)
    assert before[key]['camera']==after[key]['camera'] and before[key]['lens']==after[key]['lens']
    x,y=shot['size'];w=960 if x>=y else 780;h=round(w*y/x)
    width=w*3+128;ytop=185
    board=Image.new('RGB',(width,h+580),'#f0f4f4');d=ImageDraw.Draw(board)
    d.rectangle((0,0,width,102),fill='#163448')
    label='  /  '.join(ids) if ids else '场地核对'
    d.text((34,18),f"泉山校区    {key}      |      {label}",'#ffffff',font=fonts[44])
    d.text((width-550,30),f"DAY    {shot['frame']} 帧      水平视场  {shot['hfov']:.1f}°",'#b8e9de',font=fonts[28])
    for i,(t,p) in enumerate(zip(['01    实景     '+src.name,'02    TASK06.1     原模型','03    TASK06.2     本期模型'],[src,b,f])):
        left=32+i*(w+32);d.text((left,117),t,'#006b65',font=fonts[36])
        with Image.open(p) as im:
            im=ImageOps.contain(ImageOps.exif_transpose(im),(w,h),Image.Resampling.LANCZOS)
            board.paste(im,(left+(w-im.width)//2,ytop+(h-im.height)//2))
    y0=ytop+h+32
    y0=wrap(d,32,y0,'本期处理　'+shot['change'],width-64)
    y0=wrap(d,32,y0+10,'复核事项　'+shot['limit'],width-64)
    y0=wrap(d,32,y0+10,'实景按透视近似匹配。两版模型使用相同相机，采样及分辨率不同。'+('本组共用视角，部分楼栋可能被遮挡或在画外。' if len(ids)>1 else ''),width-64)
    assert y0+18<=board.height
    out=C/(key+'.jpg');board.crop((0,0,width,y0+18)).save(out,quality=94,subsampling=0)
    checks.append(dict(机位=key,编号=' '.join(ids),帧=shot['frame'],实景=src.as_posix(),实景SHA256=sha(src),旧版SHA256=hashes[0],新版SHA256=hashes[1],三联图SHA256=sha(out),宽=x,高=y,焦距毫米=round(after[key]['lens'],4),相机坐标=after[key]['camera'],前后机位一致='是'))
    if not ids:site.append(f'<a href="{key}.jpg"><img loading="lazy" src="{key}.jpg">{key} · {esc(shot["change"])}</a>')
    for k in ids:
        r=grades[k];assert r['对照']==key
        name=esc(k+'　'+r['名称']);tag=('组团共用' if len(ids)>1 else '近似匹配')
        iso=[C/'Isolated'/(k+'_'+v+'.png') for v in ('61','62')]
        if not preview:assert all(p.is_file() for p in iso)
        html=style+f"""<a href="../index.html#{k}">← 返回逐栋目录</a><h1>{name}　{r['真实性']} 级</h1>
<p>{r['本期处理']}　·　{tag}　·　{key}　·　DAY 第 {shot['frame']} 帧</p>
<p>{esc(r['改动'])}</p><p><strong>仍待核对　</strong>{esc(r['待核'])}</p>
<a href="../{key}.jpg"><img src="../{key}.jpg"></a><p><a href="../../../../{src.as_posix()}">实景原图</a>　<a href="../Before/{key}.png">原版渲染</a>　<a href="../../Final/{key}.png">新版渲染</a></p><p>相关证据　{links(k,'../../../../')}</p>
<h2>{k}　单体几何对照</h2><section><a href="../Isolated/{k}_61.png">TASK06.1<img src="../Isolated/{k}_61.png"></a><a href="../Isolated/{k}_62.png">TASK06.2<img src="../Isolated/{k}_62.png"></a></section>
<p>两版按各自包围盒居中，使用相同正交比例和角度。移除场地遮挡后能看见埋入地面的基础。图中只显示该编号及其子网格，跨楼共用部分见总装。此视图只供比较结构，不能作为定位或照片匹配依据。</p></body></html>"""
        if k=='C05':
            road='<h2>泉五食堂与 R122 南区东侧路</h2><section><a href="../C05_R122_prior.png">TASK06.2 朝向修正前<img src="../C05_R122_prior.png"></a><a href="../C05_R122_corrected.png">TASK06.2 朝向修正后<img src="../C05_R122_corrected.png"></a></section><p>两图从道路上方同一机位观察。主体占地不变，门头和台阶转到临路一面，三处估算树位已避开通道。</p>'
            html=html.replace('<h2>C05',road+'<h2>C05')
        (Y/(k+'.html')).write_text(html,'utf8')
        catalog.append(dict(编号=k,机位=key,类型=tag,画面关联=label,实景=src.as_posix(),旧版=b.as_posix(),新版=f.as_posix(),对比=out.as_posix(),逐栋页=(Y/(k+'.html')).as_posix(),原单体=iso[0].as_posix(),新单体=iso[1].as_posix()))
if preview:print('draft',len(checks));exit()
assert len(checks)==38 and len(seen)==76 and {r['编号'] for r in catalog}==set(ed)
for k,r in grades.items():
    n=esc(k+'　'+r['名称']);tag=(' 原66栋' if r['原66栋']=='是' else '')+(' 地标' if r['地标']=='是' else '')
    link=f'<a href="ByBuilding/{k}.html">{n} ↗</a>' if k in ed else n
    index.append(f"""<article id="{k}"><div><b>{link}</b><br>{r['真实性']}级　{r['本期处理']}<br><small>{r['统计组']}{tag}</small></div><div>{esc(r['改动'])}<br><small>{esc(r['待核'])}</small></div><div>{r['参考级别']}<br>{links(k,'../../../') or '仅位置或文字线索'}</div></article>""")
index.append('<h2 id="site">场地与地标</h2><section>'+''.join(site)+'</section><p><a href="#">回到顶部</a></p>')
index.append("""<script>const get=id=>document.getElementById(id);function filter(){let n=0;document.querySelectorAll('article').forEach(a=>{let yes=a.textContent.toLowerCase().includes(get('q').value.toLowerCase().trim())&&a.textContent.includes(get('sel').value);a.style.display=yes?'':'none';if(yes)n++});get('num').textContent=' '+n+' 项'}get('q').oninput=get('sel').onchange=filter;filter()</script></body></html>""")
index.insert(1,'<p><a href="../Final/index.html">正式渲染图集 ↗</a></p>')
(C/'index.html').write_text('\n'.join(index),'utf8')
gallery=[style,'<a href="../Comparison/index.html">← 逐栋对照与证据</a><h1>泉山校区　 /　日景图集</h1><p>38 个机位　·　Blender 5.0.1　·　Cycles　·　长边 1920 像素</p><section>']
for shot in sorted(shots,key=lambda t:dict(A17=-6,S18_3=-5,T31=-4,A01=-3,C02=-2,S03_3=-1).get(t['key'],t['frame'])):
    key=shot['key'];label=' / '.join(shot['ids']) or shot['change']
    gallery.append(f'<div style="background:white;padding:14px"><a style="padding:0" href="{key}.png"><img style="height:240px;object-fit:contain;background:#edf1f1" loading="lazy" src="{key}.png"></a><b>{key}　{esc(label)}</b><br><small>DAY　{shot["frame"]} 帧</small>　<a href="../Comparison/{key}.jpg">三联图</a></div>')
(O/'Final/index.html').write_text('\n'.join(gallery)+'</section></body></html>','utf8')
table(C/'by_id.csv',catalog);table(C/'cameras.csv',checks)
print('compared',len(checks),len(catalog),len(seen))
