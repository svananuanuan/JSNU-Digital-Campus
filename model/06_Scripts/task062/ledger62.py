"""Reference ledger and conservative grades, generated from reviewed evidence."""
from pathlib import Path as P
import json,csv,hashlib,collections,sys,os
from PIL import Image
R=P.cwd();D=P('00_Reference/TASK06_2');W=D/'Web';V=D.parent/'TASK06_1_VR';A=P('03_Model/Refined_Buildings_TASK06_2');B=A.parent/'Refined_Buildings';O=P('08_Renders/TASK06_2')
def data(p):return json.loads(p.read_text('utf8'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=1),'utf8')
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def table(p,li):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(li[0]));w.writeheader();w.writerows(li)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sources():
    os.chdir(W);sys.path.insert(0,str(P('_work').resolve()))
    from seek import images,loc
    items=[];GIS='https://gis.jsnu.edu.cn/#/'
    def add(k,source,web,desc,p):
        im=Image.open(p);im.verify()
        items.append(dict(索引=k,文件=p.name,描述=desc,页面=source,原图=web,宽=im.width,高=im.height,SHA256=sha(p)))
    g=[json.loads(x) for x in P('_work/data.jsonl').read_text('utf8').splitlines() if x.strip()]
    byurl={};records=[]
    for r in g:
        k={'H45':'H46','H46':'H47'}.get(r['k'],r['k'])
        name=r['t'].split('所属大楼：')[1].splitlines()[0]
        pos=P('_work/ref'+r['k']+'.png')
        keys=[]
        for j,u in enumerate(r['imgs']):
            key=r['k']+('_'+str(j+1) if j else '')
            p=P(key+P(u).suffix.lower())
            if p.exists() and u not in byurl:byurl[u]=(key,p)
            key,p=byurl[u];keys.append(key)
            add(k,GIS,u,name+(' · 共用影像' if sum(u in o['imgs'] for o in g)>1 else ''),p)
        records.append(dict(编号=k,地图名称=name,实景文件索引=' '.join(keys),定位截图=pos.as_posix() if pos.exists() else '',来源=GIS))
    for i,(k,n,t) in enumerate([('A19',43,'泉山校区航拍'),('g',4,'河西宿舍旧照'),('g2',15,'苏师印象手绘地图'),('A19',56,'传媒与影视学院，未定号'),('w4',1,'文学院门厅'),('w4',3,'文学院门厅侧面'),('A13','i-jgj/34.jpg','师大蓝调时刻'),('A13','i-cgj/19.jpg','体育场看台，图集对应项推定'),('A13','i-jgj/0.jpg','春分'),('A19',46,'玉泉河'),('w3',15,'校友活动合照')],1):
        key='W%02d'%i
        add(key,loc(k),images(k)[n] if isinstance(n,int) else loc(k).rsplit('/',1)[0]+'/'+n,t,next(P().glob(key+'.*')))
    table(P('web.csv'),items);table(P('locations.csv'),records)
    os.chdir(R)
def run():
    allweb=rows(W/'web.csv');gis={r['编号']:r for r in rows(W/'locations.csv')};ed=data(A/'edits.json')
    vr={r['画面']:r for r in rows(V/'views.csv') if r['菜单']=='泉山菜单'}
    assert len(vr)==130
    for r in vr.values():assert sha(V/r['文件']).lower()==r['SHA256'].lower()
    table(D/'vr.csv',[dict(画面=k,场景=r['场景'],源地址=r['来源'],文件='../TASK06_1_VR/'+r['文件'],SHA256=r['SHA256']) for k,r in vr.items()])
    extra={'T01':'W07 S02_2','T02':'W07','T07':'A03','T20':'S02_2','T21':'W07','T37':'W01','T38':'W01','T39':'W01','T36':'W01','T33':'S03_2','T40':'W03 W05 W06 W11','L03':'W09 W01','L04':'W01','T09':'W07','T23':'T24_2','H34A':'A03','H34B':'A03','H34C':'A03','C06':'C05','H45':'H37','T24':'S02_3','L07':'S03_2'}
    notes={'T02':'钟面、双翼及竖向构件延用，旗台位置另修。侧后翼及檐口标高未实测。','T09':'静远楼折角窗带保留，首层架空比例及与阶梯教室交界待核。','L01':'中庭、双阅览翼及台阶已分开，东翼窗列和水渠比例待核。','L03':'曲顶、环廊形态保留。体育馆外平台梯段及曲率待核。','L04':'泳馆拱壳结构保留，屋面条带间距和入口近景不足。','F18':'门房、柱脚及校训石保留，修正前区铺装。门外街区未补。','F26':'卷页形体可辨，位置及转角不能独立确认。','L06':'已有施工及封顶照片，不同年代，未取得建成立面。','C06':'校图五、六同楼，原独立候选网格移入关闭的集合03。未证实分区。','T01':'南翼在航拍可见，与教4及钟楼接合处分号未明。','T24':'校图琴房楼与原候选轴向不一致，未据院内共用图确定单栋。','T23':'校图音乐学院院落多翼，原候选只含其中一部分。','T34':'校图与32、33及35共用图，独立分缝不能据此确认。','T35':'校图与32、33及34共用图，主体和相邻连通体难分。','H45':'地图搜索该号返回46号，保留疑点，未将46号定位截图算作45。','T18':'校图可查后勤办公楼，不在90个落位对象中，本期不另行落位。'}
    group=set('H18 H21 H24 H27'.split());legacy=set('L01 L03 L04 T02 T09 T07 T21 F18'.split())
    uncertain=set('H14 H15 H16 H29 H30 H31 H43 H45 H46 H47 T01 T04 T05 T06 T34 T35 T24 L07 C06 F26'.split())
    controls=rows(B/'differences.csv');grades=[];refs=[]
    for row in controls:
        k=row['编号'];prev=row['定位档'];scope='另计地标' if k.startswith('F') else '待落位' if prev=='U' else '90栋'
        current=k in ed;u=prev=='U' or k in uncertain
        grade='U' if u else 'C' if k in group else 'B' if current or k in legacy else 'C'
        mode='连接翼体量' if k in group else '本期单栋重建' if current else '共址留档' if k=='C06' else '保留'
        info=gis.get(k,{})
        links=[]
        for v in row['VR依据'].split()+extra.get(k,'').split()+info.get('实景文件索引','').split()+[ed.get(k,{}).get('ref','')]+ed.get(k,{}).get('extra','').split():
            if v in vr:links.append((V/vr[v]['文件']).as_posix())
            else:
                if v=='H36':v='H35'
                f=next(iter(W.glob(v+'.*')),None) if v and v!='M06' else None
                if f:links.append(f.as_posix())
        if k in ('L01','T02','T09','L03','L04','F26','F18','L06','T22','T23','T24'):
            for pre in {'T02':['N2','P13'],'T09':['P01'],'L01':['P40','N7'],'L03':['P15','P25'],'L04':['P26'],'F26':['P21'],'F18':['P06'],'L06':['C0','C1','C5'],'T22':['P19'],'T23':['P41'],'T24':['P39']}[k]:
                links.extend(p.as_posix() for p in (D.parent/'photos').glob(pre+'_*'))
        links=list(dict.fromkeys(links))
        direct=(current and k not in group and k not in ('H36','T38','T39')) or k in legacy or k in ['T20','F26','T23','T24'] or k in ['H0'+str(i) for i in range(1,6)]
        cover='可辨单体' if direct and links else '组团或局部' if links else '缺少立面'
        if k in ['H14','H15','H16','H29','H30','H31','H45','L07','H34A','H34B','H34C','C06']:cover='缺少立面'
        if k in ['T23','T24','H35','H36']:cover='组团或局部'
        comment=ed[k]['limit'] if current else notes.get(k,row['原资料备注'])
        if not comment or comment=='UNKNOWN':comment='无可用于重建的独立立面，层数与窗列未核。'
        if not current and k in ['H01','H02','H03','H04','H05']:comment='河东视角与球场次序可见，原端窗与错位阳台仍需逐层复核。'
        if k in ('H34A','H34B','H34C'):comment='仅有远处体块，手绘图与官网分号名称未能逐一对应。'
        if k in ['H14','H15','H16','H29','H30','H31']:comment='校图共用泉南全景，未确认图中该楼轮廓；保留候选。'
        if k in ['H43','H46','H47']:comment='牛山后排楼号序列与旧表有冲突，不按对称关系推断。'
        if k in ['T04','T05','T06']:comment='可见红色廊翼，连续楼群中单栋边界未确认。'
        if k in ['T07','T21','T20']:comment=row['原模型与实景差异']+'。上期主要修门厅，未核各翼全立面。'
        record=' '.join(P(z).stem for z in links)
        grades.append(dict(编号=k,名称=row['名称'],统计组=scope,地标=row['地标'],原66栋='是' if row['处理分级']=='按原洞口深化' else '否',真实性=grade,本期处理=mode,参考级别=cover,证据=record or '仅地图或文本',改动=ed.get(k,{}).get('change','未计单栋重建'),待核=comment,对照=ed.get(k,{}).get('ref','')))
        refs.append(dict(编号=k,校图名称=info.get('地图名称',''),校图位置=('00_Reference/TASK06_2/Web/'+info['定位截图']) if info.get('定位截图') else '',影像路径=' | '.join(links),原落位=row['当前坐标米估算'],原证据=row['VR依据'],核对=comment))
    assert len(grades)==102 and sum(r['原66栋']=='是' for r in grades)==66
    table(A/'grades.csv',grades);table(D/'buildings.csv',refs)
    results={}
    for category in ['90栋','原66栋','地标','另计地标','待落位','合计']:
        li=[r for r in grades if r['统计组']==category or category=='原66栋' and r[category]=='是' or category=='地标' and r['地标']=='是' or category=='合计']
        results[category]={a:dict(collections.Counter(r[a] for r in li)) for a in ['真实性','本期处理','参考级别']}
    results['web_images']=len({r['SHA256'] for r in allweb});results['positions']=sum(bool(x['定位截图']) for x in gis.values())
    save(A/'counts.json',results);print(results)
if __name__=='__main__':
    if not (W/'web.csv').exists():sources()
    run()
