"""Collate the captured browser views and compare the on-disk scene inventory (run from project root)."""
from pathlib import Path as P
import hashlib,csv,json,shutil,os,tempfile,html
from collections import Counter
import numpy as np
from PIL import Image,ImageDraw
T=P(tempfile.gettempdir())/'QS061'
A=P('03_Model/Refined_Buildings');D=P('00_Reference/TASK06_1_VR');O=P('08_Renders/TASK06_1')
def load(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,r):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=r[0].keys());w.writeheader();w.writerows(r)
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if (D/'captures.json').exists():
    archive=load(D/'captures.json');ids=archive['ids'];views=archive['views']
else:
    ids=load(T/'ids.json')
    views={v['key']:v for v in map(json.loads,(T/'views.jsonl').read_text('utf8').splitlines())}
    (D/'captures.json').write_text(json.dumps(dict(ids=ids,views=views),ensure_ascii=False),'utf8')
subjects=[
'T02 F22 L01 T09 L03 L04|L01|校外|校外|F18 F22',
'T07 T08 T09 F23 F24 H01 H02 H03 H04 H05|T21 T02 T04 T05 T06|运动场|L03 河西宿舍|T21',
'西部运动场|西部环形广场|西部教学片区|山体|西部运动场',
'T02 F22|F22|F18|F22',
'F26 T09 T08|院路|院路|T07 T08',
'雅苑|雅苑|雅苑|雅苑',
'水杉林|水杉林|水杉林|水杉林',
'杨树林|杨树林|杨树林|杨树林',
'玉泉路|玉泉路|玉泉路|玉泉路',
'红枫路|红枫路|红枫路|红枫路',
'T20|院路|景石|院路',
'T07|T07|教学区|T07',
'敬文书院|敬文书院|敬文书院|敬文书院',
'T21|T21|景石|T21',
'实验室|T02|院路|实验室',
'田家炳工学院|院路|院路|学院侧翼',
'音乐学院|音乐学院|音乐学院|音乐学院',
'美术学院|美术学院|美术学院|美术学院',
'中俄学院|院路|院路|院路',
'T33|院路|运动场|院路',
'科文学院|山体|校外|山体',
'L01|馆前广场|馆前水渠|馆前广场',
'文科楼群|院路|T09|院路',
'宿舍区1|宿舍区1|宿舍区1|宿舍区1|宿舍区1',
'H01 H02 H03 H04 H05 F23|L03 L04|H06 H07 H08 H09|C01 H06 H07 H08 H09|河西球场']
extra=['T02 F22','L01','T09 T08 F23','F24 F23 H01 H02 H03 H04 H05 H06 H07 H08 H09','L03 L04','西部运动场','T02','F22','F18','F26 T09 T08','T09','F26 T07','T20','T07','敬文书院','T21','田家炳工学院','音乐学院','美术学院','中俄学院','科文学院','L01','文科楼群','L03 L04','L03 L04 C01 H05']
byid={'音乐学院':'T23 T24','美术学院':'T22','西部环形广场':'T31 T33 T34 T35 T36 T37 T38 T39','西部教学片区':'T31 T33 T34 T35 T36 T37 T38 T39','西部运动场':'T36 T37 T38 T39','宿舍区1':'UNKNOWN','河西球场':'UNKNOWN','敬文书院':'T04 T05 T06'}
accepted=[];codes=[];dups=[]
for name,row in sorted(views.items(),key=lambda t:(ids.index(t[1]['id']),t[0])):
    i=ids.index(row['id'])+1
    excluded=i>25
    cat='泉山菜单' if i<=25 else '云龙校区' if i<=33 else '潘安湖校区' if i==34 else '周边环境'
    obs='范围外' if excluded else extra[int(name[1:])-1] if name.startswith('A') else subjects[i-1].split('|')[int(name[-1])-1]
    tags=' '.join(t for t in obs.split() if t[0] in 'HTLCF' and t[1:].isdigit()) or byid.get(obs,'UNKNOWN')
    prob='隔离' if excluded else '无独栋对应' if tags=='UNKNOWN' else '低 · 区域候选' if obs in byid else '中 · 空间比对' if i in [1,2,5,20,25] and name not in ['A01','A02','A03','A10','A11','A12'] else '高 · 可识别主体'
    if name in ('A12','A10','A25','A04','A03','S05_4'):prob='中 · 组合画面'
    p=D/('Excluded' if excluded else 'Quanshan')/(name+'.jpg');p=p if p.exists() else T/p.name;im=Image.open(p);im.load();assert im.size==(1600,900)
    ar=np.asarray(im.convert('L').resize((25,16)),float);assert ar.std()>8
    code=ar[:,1:]>ar[:,:-1]
    match=next((k for k,c,a in codes if np.mean(c!=code)<.09 and np.mean(abs(ar-a))<12),None)
    if match:dups.append([name,match]);continue
    codes.append((name,code,ar))
    sub='Excluded' if excluded else 'Quanshan'
    out=D/sub/p.name;out.parent.mkdir(exist_ok=True)
    if not out.exists():shutil.copyfile(p,out)
    assert digest(p)==digest(out) and row['id'][2:] in row['url']
    accepted.append(dict(画面=name,菜单=cat,场景=row['title'],场景ID=row['id'][2:],来源=row['url'],播放器水平角度=round(row['h']%360,2),俯角度=round(row['v'],2),水平视场度=round(row['hf'],2),垂直视场度=round(row['vf'],2),观察对象=obs,关联编号或候选=tags,置信度=prob,漫游热点=' '.join(row['spots']) or '未识别',文件=out.relative_to(D).as_posix(),SHA256=digest(p)))
write(D/'views.csv',accepted)
scenes=[]
for sid in ids:
    g=[v for v in accepted if v['场景ID']==sid[2:]];assert len(g)>=2
    scenes.append({k:g[0][k] for k in ['菜单','场景','场景ID','来源','漫游热点']}|dict(画面数=len(g),状态='已打开' if g[0]['菜单']=='泉山菜单' else '已打开，排除'))
write(D/'scenes.csv',scenes)
print('VIEWS',len(accepted),Counter(a['菜单'] for a in accepted),dups)
page="""<!doctype html><meta charset=utf-8><title>泉山 · VR 实景档案</title><style>body{background:#10222a;color:#edf3ed;font:16px/1.55 system-ui;margin:4vw}h1{font-weight:550}h2{margin:42px 0 12px}a{color:#cce4dd;text-decoration:none}section{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(285px,1fr))}img{display:block;width:100%;margin-bottom:8px}small,p{color:#b0c7c5}figure{margin:0}summary{cursor:pointer;margin:40px 0;font-size:24px}</style><h1>泉山校区 · VR 实景档案</h1><p>李忠（江苏师大未来技术学院） · 720云　／　点击场景标题返回全景，点击画面查看原截图。水平角为播放器局部角，正俯角向下。建筑编号仅指画面关联，方位与尺寸未经测量。</p>"""
for j,sc in enumerate(scenes):
    if j==25:page+='<details><summary>其他分组 · 禁止用于泉山模型</summary>'
    page+=f'<h2><a href="{sc["来源"]}">{j+1:02}　{sc["场景"]}　<small>{sc["场景ID"]}</small></a></h2><section>'
    for r in accepted:
        if r['场景ID']==sc['场景ID']:page+=f'<figure><a href="{r["文件"]}"><img loading=lazy src="{r["文件"]}">{r["画面"]}　{r["播放器水平角度"]}° / {r["俯角度"]}°</a><br><small>{r["置信度"]}　{r["关联编号或候选"]}</small></figure>'
    page+='</section>'
(D/'index.html').write_text(page+'</details>','utf8')


inv=rows(P('03_Model/Buildings/TASK04_inventory.csv'))
data=load(A/'model.json');log=load(A/'edits.json');items=[]
db={d['id']:d for d in load(P('02_Buildings/building_inventory.json'))}
direct={
'T02':('A01 A07 S04_1','宽檐下竖肋、钟面边界和旗台原先偏弱','竖板间深槽与外机位置尚有差距','正面红板与浅色侧墙对照清楚，侧翼长度待核'),
'L01':('A02 A22 S22_1','入口压条、梯带和檐顶护栏缺失','浅色窗框密度有差异，设备位置估算','馆名可辨，绿色中庭和右侧楼翼错位量待核'),
'L03':('A05 A25 S25_2','飞檐下侧和屋顶接缝缺少层次','檐下板与幕墙透亮度有差距','波形屋顶可认，主入口方位仍为估算'),
'L04':('A05 S25_2 A24','远处拱壳边线和柱间层次弱','只有远景，窗格数不能核实','拱肋参考原照片 P26，近景未核'),
'T09':('A03 A11 S05_1','塔楼纵向折线弱，屋顶过简','窗台分层和转角分格拟合，侧窗数量待核','从院内和河东可辨同一塔楼，透视存在差异'),
'F18':('A09 S04_3 S01_5','柱脚叠层不足，低篱为矩形块','门房细节以 P06 和原模型为主','校训朝内可见，街区背景未建'),
'F26':('A10 A12 S05_1','卷边与基座分缝缺失，树位遮挡','不适用，飘带双叉形状仍有差别','保留估算落点与既有立体铭文'),
'T07':('S12_1 S12_2 A14 S02_1','原入口为小雨棚，缺双柱、横梁和三层凹廊','上层窗列与实际不完全一致','物理与电子工程学院题字可辨。与教8分界待核'),
'T08':('A03 S02_1 S05_4','河东连体楼与塔楼之间的院落边界难分','仅沿既有窗洞加深，带窗数量待复核','楼群关系可辨，未据此切分产权或楼号'),
'T20':('S11_1 A13','框形入口、浅色外墙及门头屏体不足','树挡较多，开间以原模型为准','学院可认，所见入口对应到一期为估计'),
'T21':('A16 S14_1 S02_2','原盒状体缺弧面格栅、红砖翼与成组屋面设备','格栅、双翼和檐下题字拟合，完整层数待核','铭文可辨，北侧位置按相邻道路和屋顶估算'),
}
for j in range(1,10):
    direct['H%02d'%j]=('A04 S25_1' if j<6 else 'A04 S25_3 S25_4','河西宿舍组短墙与沿窗细部偏平','端部及长向开窗有别，逐扇数量未知','按 M06 与球场、桥梁相对顺序，未直接读到楼号')
for k in ['F18','F26']:inv.append({'ID':k,'名称':{'F18':'东门','F26':'启雕塑'}[k],'定位分级':'既有地标','可混淆组':'UNKNOWN','复核说明':'沿用 TASK03'})
for r in inv:
    k=r['ID'];m=data[k];tier=r['定位分级'];loc=tier!='U'
    tags=[x['画面'] for x in accepted if k in x['关联编号或候选'].split()]
    scope='无直接画面';ref='UNKNOWN';reason=r['复核说明']
    shape='外形与比例 UNKNOWN';windows='实际开间 UNKNOWN';note=reason
    if k in direct:
        ref,shape,windows,note=direct[k];scope='按空间顺序关联' if k.startswith('H') or k in ['T08','T20'] else '独立主体可辨'
    elif tags:
        scope='仅院区或背景';ref=' '.join(tags)
        shape='可辨区域环境，单栋长宽高及分翼 UNKNOWN'
    elif tier=='C':
        ref='UNKNOWN';shape='M06 有候选屋面。无可读楼号，不能把屋顶当作身份依据'
    elif not loc:shape='无独立位置依据，审阅架不计入校园坐标'
    if k in ['H10','H11','H12','H13']:note='实训楼东四排候选屋顶。画面未提供可靠门牌与排次，编号冲突保留'
    if k=='L06':note='围护代表施工阶段。VR 与施工照片时相不一，不倒推完工外形'
    if tier=='C':
        group_notes={
        'C06':'大屋面邻接南侧房体，六食堂与五食堂的使用边界待核。',
        'H00':'河西北侧数个相邻短屋面，缺少能辨识 0 号的入口照片。',
        'H32':'不规则折线屋顶，分段边界及用途未核实。',
        'L07':'北侧狭长屋顶靠近林带，未能厘清国际公寓和 H33 的关系。',
        'T01':'钟楼南侧多段屋脊相连，无法从分缝判定楼号边界。',
        'T06':'候选点树冠遮挡明显，S02_2 的连排教学翼不足以确认该点。',
        'T12':'估算原点靠近横向屋面接合处，楼翼归属不明。',
        'T14':'南北向短翼紧贴周边屋面，未见独立门牌。',
        'T34':'扇形广场边的东西向翼与邻栋连接，未读取到楼号。',
        'T35':'广场东边平行屋面靠近连廊，独栋或分翼待核。'}
        for keys,desc in [
            ('H14 H15 H16','斜向成排屋顶，缺门牌和排次锚点。'),
            ('H17 H18 H19','三面相连，端翼同两条横向屋脊分界不明。'),
            ('H20 H21 H22 H23 H24 H25 H26 H27 H28 H29 H30 H31','可见数排重复屋脊和端部连廊，宿舍区全景不能唯一对应排次。'),
            ('H35 H36','两处红色屋面可见，邻接分区与编号缺直接证据。'),
            ('H43 H45 H46 H47','运动场东侧南排短屋面，不能从排列推定缺号。'),
            ('T04 T05','对应平行教学翼，立面可按区域比照，分翼编号未被证实。')]:
            if k in keys.split():group_notes[k]=desc
        note=group_notes.get(k,note)
    edits=[x[0] for x in log.get(k,[])]
    if not edits:grade='保留现状' if loc else '待定位'
    elif k in ('T07','T21'):grade='重点入口重建'
    elif k in ('F18','F26','L01','L03','L04','T09','T02','T20'):grade='重点局部修订'
    elif len(edits)>2:grade='按院区拟合'
    else:grade='按原洞口深化'
    items.append(dict(编号=k,名称=r['名称'],定位档=tier,地标='是' if m['tags'].get('landmark_id') else '否',当前坐标米估算=str([round(t,3) for t in m['xyz']]) if loc else 'UNKNOWN',模型轴向包围盒米含基础=str([round(d,2) for d in m['bbox_est']]) if loc else 'UNKNOWN',VR依据=ref,范围=scope,原模型与实景差异=shape,窗列与门窗=windows,已处理原窗洞数=m['openings'],模型分层估计=r.get('TASK04表现层数估算','UNKNOWN') or 'UNKNOWN',真实楼层=db.get(k,{}).get('floors','UNKNOWN'),真实高度=db.get(k,{}).get('height_m','UNKNOWN'),屋面='按实景局部深化，尺寸估算' if k in ['L01','L03','L04','T09','T21','T02'] else '原模型保留，细部 UNKNOWN',入口台阶='见修订构件' if k in ['T02','L01','T07','T20','T21','L03'] else '位置与踏步数未独立验证',颜色标识与周边=note,原资料备注=db.get(k,{}).get('note','UNKNOWN'),混淆组=r['可混淆组'],处理分级=grade,修订构件=' / '.join(edits) or '无',原面数=m['before_faces'],修订后面数=m['faces'],楼号与原点变更='无'))
assert len(items)==102
write(A/'differences.csv',items)
write(A/'unresolved.csv',[r for r in items if r['定位档'] in ['C','U']])
print(Counter(v['处理分级'] for v in items),Counter(v['范围'] for v in items))
# Read-only atlas for checking roof identities against the original, unaltered satellite image.
site=load(P('01_Site/site_plan.json'))['frame'];p0=site['origin_uv'];scale=site['ground_m_per_pixel_est']
h="""<!doctype html><meta charset=utf-8><title>泉山 · 逐栋核对</title><style>body{margin:3vw;background:#eef2f0;color:#182e35;font:16px/1.65 system-ui}article{background:white;display:flex;gap:24px;margin:16px 0;padding:18px;flex-wrap:wrap;border-left:6px solid #32765f}section{flex:1;min-width:280px}h2{margin:0 0 8px}button,input{padding:10px;margin-right:10px}a{color:#18665a}figure{margin:0;width:330px;height:216px;position:relative;overflow:hidden;background:#d9dfdb}figure img{position:absolute;max-width:none;width:7000px}svg{position:absolute;inset:0}nav{position:sticky;top:0;z-index:3;background:#eef2f0;padding:12px 0}</style><h1>泉山校区 · 逐栋核对</h1><p>M06 影像局部与原模型原点。红圈为估算点，黄线为继承的包络。原点不代表入口，候选编号仍需门牌或管理资料。无坐标记录不在图上落点。</p><nav><input placeholder="输入楼号或名称" oninput="filterRows(this.value)"><button onclick="filterRows('')">全部</button><button onclick="filterRows('候选屋面')">候选屋面</button><button onclick="filterRows('待定位')">待定位</button><button onclick="filterRows('重点')">重点</button></nav><script>function filterRows(v){for(let e of document.querySelectorAll('article'))e.hidden=false,e.style.display=e.textContent.toLowerCase().includes(v.toLowerCase())?'flex':'none'}</script>"""
for r in items:
    k=r['编号'];p=r['当前坐标米估算'];pic='<figure>待定位</figure>'
    if p!='UNKNOWN':
        x,y,z=data[k]['xyz'];u=p0[0]+x/scale[0];v=p0[1]-y/scale[1]
        poly=' '.join(f'{165+(a-x)*2/scale[0]:.1f},{108-(b-y)*2/scale[1]:.1f}' for a,b in json.loads(next((q['原轮廓估算XY米'] for q in inv if q['ID']==k and q.get('原轮廓估算XY米','').startswith('[')),'[]')))
        pic=f'<figure><img src="../../00_Reference/maps/M06_World_Imagery.jpg" style="left:{165-2*u}px;top:{108-2*v}px"><svg width="330" height="216"><polygon points="{poly}" fill="none" stroke="#ffe280" stroke-width="2"/><circle cx="165" cy="108" r="5" fill="crimson" stroke="white"/></svg></figure>'
    refs=' '.join(f'<a href="../../00_Reference/TASK06_1_VR/Quanshan/{n}.jpg">{n}</a>' for n in r['VR依据'].split() if n!='UNKNOWN')
    h+=f"""<article id="{k}">{pic}<section><h2>{k}　{r['名称']} · {r['处理分级']}</h2>{'候选屋面 · ' if r['定位档']=='C' else ''}{r['范围']}　{refs}<br>{r['原模型与实景差异']}。{r['颜色标识与周边']}<br>{r['修订构件']}<br>原点 {p}　／　{r['原面数']} → {r['修订后面数']} 面</section></article>"""
(A/'review.html').write_text(h,'utf8')


observations=[
('T02','檐口和旗台已分层。旗杆高度、钟楼两翼和雪松形态仍有差异。'),
('F22 · T02','格栅和屏体可辨，中心拼花、绿岛及乔木覆盖范围仍有差异。'),
('F18','从校内看校训石、门柱与门房。相机略高，门外街区未建。'),
('L01','对照幕墙、题字、门廊和梯段。右侧翼的前后关系与入口净宽仍待核。'),
('T09','对照折线窗带及中轴。为避开树冠抬高了机位，楼侧转角仍有差异。'),
('F26 · T09','卷页与飘带可辨。雕塑尺度、树池位置及塔楼南侧院落仍为估算。'),
('T07','对照双柱、横梁、凹廊和院名。后墙窗格与明暗关系仍有差异。'),
('T21','弧形幕墙、圆柱及双翼砖墙已重建。门厅深度、上部层数与球墩待核。'),
('T20','对照框式入口及横屏。入口与楼翼关系、前场行道树和台阶待核。'),
('F22 · T02','广场轴线和翼楼可对照，院内树冠密度偏低，远处环境简化。'),
('T09 · T08 · F23','河东屋顶与北桥可对照。院落分界和楼间距离仍为估算。'),
('F24 · H01–H09','南桥改为直梁。桥台、滨水树列和宿舍屋顶有差异，未据此改楼号。'),
('L03 · L04 · C01','以体育馆飞檐为主，泳馆仅远景。球场、低层配楼和树冠仍有缺口。'),
('T21 · T02','对照西侧红砖立面、屋面机组和采光顶。设备细节和体量仍为拟合。'),
('L01','核对中庭及阅览翼。馆前水渠、护栏与入口绿化尚未可靠落位。'),
('F22','核对环形格栅与石材分区。放射拼花和实景湿润表面仍有差异。')]
metrics=load(A/'renders.json')
proof=[]
for j,c in enumerate(rows(A/'cameras.csv'),1):
    src=next(v for v in accepted if v['画面']==c['ref']);record=metrics[str(j)]
    p=O/'Final'/record['file'];im=Image.open(p);im.load()
    assert digest(p)==record['hash'] and im.size==(1920,1080) and int(im.info['Frame'])==int(c['frame']) and im.info['Scene']=='DAY'
    assert im.info['Camera'].encode('latin1').decode()==c['camera'] and np.asarray(im.convert('L')).std()>10
    proof.append(dict(n=f'{j:02}',title=c['shot'],key=c['ref'],file=record['file'],ids=observations[j-1][0],note=observations[j-1][1],scene=src['场景ID'],heading=src['播放器水平角度'],pitch=src['俯角度'],fov=src['水平视场度'],lens=c['hfov_est'],frame=c['frame'],source=src['来源']))
write(O/'VR_Comparison'/'pairs.csv',proof)
(T/'pairs.json').write_text(json.dumps(proof,ensure_ascii=False),'utf8')

