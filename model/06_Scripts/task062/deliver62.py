"""Validate the complete offline delivery, links, file digests and comparison tables."""
from ledger62 import *
import re
from html import unescape
from statistics import median
from PIL import ImageStat
C=O/'Comparison';F=O/'Final';master=A.parent/'JSNU_Campus_TASK06_2.blend'
v=data(A/'validation.json');ed=data(A/'edits.json');views=data(A/'shots.json');ortho=data(A/'orthographic.json')
assert v['master_sha256']==sha(master) and v['library_sha256']==sha(A/'QS62_Architecture.blend')
assert not any(v[k] for k in ['source_changes','missing_materials','missing_images','near_zero_area','positive_base_clearance'])
assert len(ed)==58 and set(ed)==set(ortho)=={r['编号'] for r in rows(C/'by_id.csv')}
assert len(rows(C/'cameras.csv'))==len(views)==len(list(F.glob('*.png')))==38
assert len(rows(A/'geometry.csv'))==len(rows(A/'grades.csv'))==len(rows(D/'buildings.csv'))==102
assert len(rows(D/'vr.csv'))==130
assets=set()
for root,db,col in [(D,D/'vr.csv','文件'),(W,W/'web.csv','文件'),(W,W/'locations.csv','定位截图')]:
    for r in rows(db):
        if r[col]:
            p=(root/r[col]).resolve().relative_to(R)
            if 'SHA256' in r:assert sha(p)==r['SHA256'].lower(),p
            assets.add(p)
for r in rows(D/'buildings.csv'):
    for x in r['影像路径'].split(' | '):
        if x:assets.add(P(x))
for p in assets:
    with Image.open(p) as im:im.verify()
for r in rows(C/'cameras.csv'):
    k=r['机位']
    assert sha(F/(k+'.png'))==r['新版SHA256'] and sha(C/'Before'/(k+'.png'))==r['旧版SHA256'] and sha(C/(k+'.jpg'))==r['三联图SHA256']
for key,fit in data(A/'poses.json').items():
    assert next(r for r in views if r['key']==key)['target']==fit['target']
for k in ed:
    for tag in ('61','62'):
        p=C/'Isolated'/(k+'_'+tag+'.png')
        with Image.open(p) as im:
            assert im.size==(720,480) and im.mode=='RGBA' and im.getbbox(),p
            left,top,right,bottom=im.getbbox()
            assert left>0 and top>0 and right<720 and bottom<480,p
            assert ImageStat.Stat(im.getchannel('A')).mean[0]>1,p
links=0
for html in list(C.rglob('*.html'))+[F/'index.html']:
    for rel in re.findall(r'(?:href|src)="([^"]*)"',html.read_text('utf8')):
        rel=unescape(rel).split('#')[0]
        if rel:
            path=(html.parent/rel).resolve()
            assert path.is_relative_to(R) and path.is_file(),(html,rel)
            links+=1
controls=rows(C/'S24_controls.csv');assert len(controls)==30
output=dict(总装=v['master_sha256'],建筑库=v['library_sha256'],实景及位置文件=len(assets),逐栋页面=len(ed),相机=len(views),正式图=38,原版图=38,单体视图=116,本地链接=links,控制点=len(controls),初始中位像素=median(float(q['初始偏差像素']) for q in controls),复核中位像素=median(float(q['偏差像素']) for q in controls),状态='通过')
save(A/'delivery.json',output)
paths=assets|{P('TASK06_2_Report.md'),master}
for folder in (A,D,F,C,P('06_Scripts/task062')):
    paths.update(p for p in folder.rglob('*') if p.is_file() and p.suffix in ('.md','.csv','.png','.jpg','.py','.json','.blend','.html') and p.name!='manifest.csv' and ('_work' not in p.parts or p.name.startswith('ref')))
table(A/'manifest.csv',[dict(工程相对路径=p.as_posix(),字节数=p.stat().st_size,SHA256=sha(p)) for p in sorted(paths)])
for link in re.findall(r'\]\(([^)]+)\)',P('TASK06_2_Report.md').read_text('utf8')):
    if not link.startswith('http'):assert P(link).exists(),link
print('OK',len(paths),output)
