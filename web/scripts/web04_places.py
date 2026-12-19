"""Join the WEB01 manifest with TASK06.2 evidence and browser-checked poses."""
from pathlib import Path
from collections import Counter
import csv,json,math,re,subprocess
root=Path('../model')
def table(path,key):
 with (root/path).open(encoding='utf-8-sig',newline='') as f:return {row[key]:row for row in csv.DictReader(f)}
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def data(name):return read('public/data/'+name+'.json')
grades=table('03_Model/Refined_Buildings_TASK06_2/grades.csv','编号')
index=table('00_Reference/TASK06_2/buildings.csv','编号')
vr=table('00_Reference/TASK06_2/vr.csv','画面')
inventory=table('02_Buildings/building_inventory.csv','id')
presets=read('reports/web04/presets.json')
records={b['id']:b for b in data('buildings')+data('landmarks')}
zones={z['id']:z['name'] for z in data('zones')}
categories=['校园地标','教学楼','学院及实验楼','行政办公','学生宿舍','食堂及生活服务','体育设施','校园景观']
extra={
'T02':['钟楼','档案馆'],'L01':['图书馆','敬文'],'F18':['校园东门','上海路东门','东大门','1号门'],
'F26':['启','雕塑启'],'C03':['第四食堂','四食堂','教工食堂','学生四食堂'],
'T09':['静远'],'T36':['医院'],'L04':['泳馆']}
text={
'C03':'校图将学生三食堂、四食堂与教工食堂标在同一楼内。模型展示共用的楼体。',
'C05':'校图将学生五食堂和六食堂标在同一楼内，两个食堂的具体分界仍待核实。',
'C06':'校图显示第六食堂与第五食堂共楼。原独立候选已归档，尚未确认单独入口。',
'F18':'校园东侧的上海路入口。沿校内道路向西可望见钟楼。',
'F26':'校园雕塑《启》采用展开的书页造型。模型中的位置和朝向仍待核实。',
'L01':'泉山校区的图书馆。模型可见入口台阶、中庭与两侧阅览翼。',
'L03':'校园体育场馆。模型可见弧形屋顶与环廊。','L04':'校园游泳场馆，屋面呈连续的拱壳形态。',
'L06':'服务于师范实训的教学建筑。现有资料含施工和封顶照片，建筑现状待核实。',
'T02':'教学 2 号楼，校图标注为档案馆。中央钟面与两侧楼翼是校园的标志性轮廓。',
'T09':'教学 9 号楼，兼有教学和办公功能。建筑以折角窗带和首层架空空间为特征。',
'T22':'校图将教学 22 号楼标注为美术学院。模型展示楼体与内院的空间关系。',
'T23':'校图将教学 23 号楼标注为音乐学院。模型仅覆盖院落的一部分。',
'T36':'校图将教学 36 号楼标注为校医院。现有资料仅能确认建筑组团。'}
def build(b):
 i=b['id'];n=b['name'];typ=b['type'];r=index[i];g=grades[i];inv=inventory.get(i,{})
 assert g['真实性']==b['grade']
 aliases=[*extra.get(i,[])]
 label=r['校图名称']
 match=re.search('（(.+?)）',label);title=match.group(1) if match else ''
 if title:aliases.append(title)
 if label:aliases.append(label)
 desc=''
 if i[0]=='T':
  num=str(int(i[1:]))
  aliases+=['教学'+num+'号楼','教'+num,'教'+num+'楼','教'+num+'号楼',num+'号教学楼',num+'号楼','教学楼'+num]
  cat=3 if i in ['T14','T18'] else 5 if i=='T36' else 2 if title and title not in ['阶梯教室','静远楼','档案馆','文科综合楼'] else 1
  desc=('校图将这栋楼标注为“'+title+'”。' if title else '')+'楼号为教'+num+'，原建筑清单将其归入'+typ+'类。'
 elif i[0]=='H':
  cat=4;num=i[1:].lstrip('0') or '0'
  aliases+=['学宿'+num,'宿舍'+num,'宿'+num,num+'号宿舍',num+'号楼',num+'号宿舍楼','宿舍'+num+'号楼']
  desc='学生住宿用楼，楼号为学宿'+num+'。'+('校图使用“'+label+'”这一名称。' if label and label!=n else '')
 elif i[0]=='C':
  cat=5;num=int(i[1:]);han='零一二三四五六七'[num]
  aliases+=[han+'食堂','学生'+han+'食堂',str(num)+'食堂',str(num)+'号食堂','食堂'+str(num)]
  desc='校内学生用餐地点，校图标注为“'+label+'”。'
 else:
  cat={'L03':6,'L04':6,'L05':2,'L06':2,'L07':4,'L09':5,'L10':5,'L11':2,'L12':5,'L13':2,'F26':7}.get(i,0)
  desc='原建筑清单将'+n+'列为'+typ+'类地点。'
 if i in ['T02','L01']:cat=0
 if b['status']=='unlocated':desc=n+'已列入资料清单，尚未确认独立位置。'+('校图标注为“'+title+'”。' if title else '')
 if i in text:desc=text[i]
 src=['TASK06.2 grades.csv#'+i,'TASK06.2 buildings.csv#'+i]
 if inv:src+=['building_inventory.csv#'+i]+[k for k in inv['sources'].split() if k!='UNKNOWN']
 for path in r['影像路径'].split(' | '):
  if not path:continue
  key=Path(path).stem
  if key in vr:src.append('VR '+key+' · '+vr[key]['场景'])
  else:src.append('参考影像 '+Path(path).name)
 return dict(id=i,name=n,aliases=list(dict.fromkeys(a for a in aliases if a and a!=n)),category=categories[cat],
  zone=b['zone'],description=desc,status=b['status'],position=b['position'] if b['status']=='placed' else None,
  confidence=b['grade'],note=g['待核'],sources=src,landmark=bool(b['landmark']))
places=[build(b) for b in records.values()]
for i,name,aliases,zone,cat,desc,source in [
 ('F17','玉泉河',['行远路跨河桥','行远路桥'],'F04',7,'穿过校园的河道。此处以行远路跨河桥作为观察点。','navigation_sources.json#F17,F24'),
 ('F06','西教',['西部教学区','西部教学组团'],'F06',1,'西部教学组团的全景观察点。步行入口位于组团附近的连接线上。','zones.json#F06'),
 ('dorm','河西宿舍区',['宿舍区','河西学生宿舍组团'],'F03',4,'河西学生宿舍组团的观察点。可按具体宿舍楼号检索单栋建筑。','zones.json#F03')]:
 places.append(dict(id=i,name=name,aliases=aliases,category=categories[cat],zone=zone,description=desc,status='viewpoint',
  position=presets[i]['pose'][1],confidence=None,note='组团或景观观察点，无单栋真实性评级。',sources=[source,'WEB02 places.js#'+i],landmark=False))
for p in places:
 i=p['id'];preset=presets.get(i)
 p.update(zoneName=zones[p['zone']],cameraTarget=preset['pose'][1] if preset else None,cameraEye=preset['pose'][0] if preset else None,
  walkSpawn=preset['walkSpawn'] if preset else None,images=[dict(url=preset['image'],kind='model',label='三维模型截图')] if preset else [],nearbyPlaces=[])
 if p['position']:
  assert preset
  def dist(q):return math.dist(p['position'][::2],q['position'][::2])
  p['nearbyPlaces']=[q['id'] for q in sorted((q for q in places if q['position'] and q['id']!=i and q['confidence']!='U' and dist(q)<200),key=dist)[:3]]
assert len(places)==105 and len(set(p['id'] for p in places))==105
js="""
import {pinyin} from 'pinyin-pro'
import fs from 'node:fs'
const rows=JSON.parse(fs.readFileSync(0,'utf8'))
for(const p of rows){
 const words=new Set()
 for(const term of [p.name,...p.aliases,p.category]){
  const syllables=pinyin(term,{toneType:'none',type:'array'}).filter(x=>/[a-z0-9]/i.test(x))
  words.add(syllables.join('').toLowerCase())
  words.add(syllables.map(s=>s[0]).join('').toLowerCase())
 }
 p.pinyin=[...words].filter(Boolean)
}
fs.writeFileSync('public/data/places.json',JSON.stringify(rows,null,1)+'\\n')
"""
subprocess.run(['node','--input-type=module','-e',js],input=json.dumps(places,ensure_ascii=False).encode(),check=True)
print(Counter(p['status'] for p in places),Counter(p['category'] for p in places))

