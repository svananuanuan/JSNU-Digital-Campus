/// <reference types="vite/client" />
type Pose=number[][]
export type Place={
 position:number[]|null,
 id:string,name:string,aliases:string[],category:string,zone:string,zoneName:string,
 description:string,confidence:string|null,status:string,note:string,landmark:boolean,
 images:{url:string,label:string}[],nearbyPlaces:string[],pinyin:string[],
 cameraTarget:number[]|null,cameraEye:number[]|null,
 walkSpawn:{position:number[],yaw:number,pitch:number}|null
}
type Campus={
 walk:{active:boolean,paused:boolean,exit:(next:()=>void)=>void,start:(id:string,p:Place['walkSpawn'])=>void},
 frameDetail:(on:boolean)=>void,mark:(id:string|null)=>void,filter:(ids:string[])=>void,clearHover:()=>void,
 pose:()=>Pose,fly:(pose:Pose)=>void
}
const $=<T extends HTMLElement=HTMLElement>(id:string)=>document.getElementById(id) as T
const btn=(id:string)=>$<HTMLButtonElement>(id)
const node=(tag:string,text='')=>{const el=document.createElement(tag);el.textContent=text;return el}
const base=import.meta.env.BASE_URL
const groups=['校园地标','教学楼','学院及实验楼','行政办公','学生宿舍','食堂及生活服务','体育设施','校园景观']
const key='cloud-jsnu.directory.v1'
const normal=(s:string)=>s.normalize('NFKC').toLowerCase().replace(/[\s·()_-]+/g,'')
function fuzzy(q:string,s:string){
 if(q.length<2||Math.abs(q.length-s.length)>1||/\d/.test(q))return false
 let i=0,j=0,edits=0
 while(i<q.length&&j<s.length){
  if(q[i]===s[j]){i++;j++;continue}
  if(++edits>1)return false
  if(q.length>=s.length)i++
  if(q.length<=s.length)j++
 }
 return edits+(q.length-i)+(s.length-j)<=1
}
export function searchIndex(rows:Place[]){
 const entries=rows.map(p=>({p,id:normal(p.id),name:normal(p.name),aliases:p.aliases.map(normal),words:[...p.pinyin,p.category,p.zoneName]}))
 return (input:string)=>{
  const q=normal(input).replace(/^([thcl])(\d)([a-z]?)$/,(_,prefix,digit,suffix)=>prefix+'0'+digit+suffix)
  if(!q)return []
  return entries.map(({p,id,name,aliases,words})=>{
   const score=q===name||q===id?0:aliases.includes(q)?1:words.includes(q)?2:
    name.startsWith(q)||id.startsWith(q)?3:name.includes(q)||aliases.some(v=>v.includes(q))?4:
    words.some(v=>v.includes(q))?5:[name,...aliases,...p.pinyin].some(v=>fuzzy(q,v))?6:9
   return {p,score}
  }).filter(x=>x.score<9).sort((a,b)=>a.score-b.score||Number(!a.p.cameraTarget)-Number(!b.p.cameraTarget)).map(x=>x.p)
 }
}
export function title(p:Place){
 const labels:Record<string,string>={T22:'美术学院',T23:'音乐学院'}
 return labels[p.id]?labels[p.id]+' · '+p.name:p.name
}
function status(p:Place){
 return p.status==='archived'?'共址留档':!p.cameraEye?'待定位':p.confidence==='U'?'位置或身份待核':''
}
export function directory(app:Campus,places:Place[],zones:{id:string,name:string}[],hideOthers:()=>void,toast:(s:string)=>void){
 const byId=new Map(places.map(p=>[p.id,p])),search=searchIndex(places)
 const query=$<HTMLInputElement>('query'),list=$('suggestions'),panel=$('info'),drawer=$('directory')
 const category=$<HTMLSelectElement>('category'),zone=$<HTMLSelectElement>('zone')
 const rows=$('placeRows'),tip=$('hoverName')
 const previous:Pose[]=[]
 let selected:Place|undefined,tab='all',cursor=-1,results:Place[]=[]
 const history={stars:[] as string[],recent:[] as string[],queries:[] as string[]}
 type Field=keyof typeof history
 try{
  const raw=JSON.parse(localStorage.getItem(key)||'{}')
  for(const k of Object.keys(history) as Field[])if(Array.isArray(raw[k])){
   history[k]=raw[k].filter((v:unknown)=>typeof v==='string'&&(k==='queries'||byId.has(v)))
  }
 }catch{}
 function persist(){
  try{localStorage.setItem(key,JSON.stringify(history))}catch{toast('当前浏览器未允许保存记录')}
 }
 function add(k:Field,val:string){
  history[k]=[val,...history[k].filter(v=>v!==val)].slice(0,k==='queries'?10:k==='recent'?24:places.length)
  persist()
 }
 function mode(value:string){
  if(value!=='detail'||app.walk.active)app.frameDetail(false)
  const changed=document.body.dataset.info!==value
  document.body.dataset.info=value
  panel.hidden=value!=='detail';drawer.hidden=value!=='list';list.hidden=value!=='search'
  query.setAttribute('aria-expanded',String(!list.hidden))
  if(list.hidden){query.blur();query.removeAttribute('aria-activedescendant')}
  for(const id of ['savedBtn','directoryBtn'])btn(id).setAttribute('aria-expanded',String(value==='list'&&(id==='savedBtn'?tab==='stars':tab!=='stars')))
  if(value!=='list')app.filter([])
  if(value!=='detail'&&changed){selected=undefined;app.mark(null)}
  if(value&&changed){hideOthers();app.clearHover()}
 }
 function close(){mode('')}
 function reset(){close();previous.length=0;$('returnView').hidden=true;query.value='';$('clearQuery').hidden=true}
 function outside(){if(!list.hidden||!drawer.hidden)close()}
 function hover(place:Place|undefined,x:number,y:number){
  tip.hidden=!place||app.walk.active||!list.hidden
  if(tip.hidden)return
  tip.textContent=title(byId.get(place!.id)!)
  tip.style.left=Math.max(8,Math.min(innerWidth-tip.offsetWidth-10,x+14))+'px'
  tip.style.top=Math.max(8,y-46)+'px'
 }
 function row(p:Place,choose:()=>void){
  const item=document.createElement('button')
  item.className='placeRow';item.dataset.id=p.id
  if(p.images.length){
   const img=new Image()
   img.alt='';img.loading='lazy';img.decoding='async';img.src=base+p.images[0].url
   item.append(img)
  }else item.append(node('i',p.id))
  const label=node('span')
  label.append(node('b',title(p)),node('small',p.category+' · '+p.zoneName))
  item.append(label,node('em',status(p)||p.id))
  item.onclick=choose
  return item
 }
 function showStars(){
  if(!selected)return
  const saved=history.stars.includes(selected.id),button=btn('favorite')
  button.title=saved?'取消收藏':'收藏地点'
  button.setAttribute('aria-label',button.title)
  button.setAttribute('aria-pressed',String(saved))
 }
 function inspect(id:string){
  const p=byId.get(id)
  if(!p)return
  mode('detail');selected=p;app.mark(p.status==='placed'?id:null)
  add('recent',id)
  const cover=panel.querySelector<HTMLElement>('.cover')!
  cover.hidden=!p.images.length
  const img=cover.querySelector('img')!
  if(p.images.length){
   img.src=base+p.images[0].url;img.alt=p.name+' · '+p.images[0].label
   img.onerror=()=>{cover.hidden=true}
  }else img.removeAttribute('src')
  $('placeTitle').textContent=title(p)
  $('meta').textContent=p.id+'　/　'+p.category
  $('kind').textContent=(p.cameraEye?'所属区域':'资料分区')+'　'+p.zoneName
  $('about').textContent=p.description
  const details=$<HTMLDetailsElement>('evidence')
  details.open=false
  const levels:Record<string,string>={B:'有实景依据，局部估算',C:'基本体量，细节待核',U:status(p)}
  details.querySelector('summary')!.textContent=p.confidence?'真实性 '+p.confidence+' · '+levels[p.confidence]:'校园观察点 · 非单栋建筑'
  details.querySelector('p')!.textContent=p.note
  const near=$('near');near.replaceChildren()
  if(p.nearbyPlaces.length)near.append(node('h3','周边地点'))
  for(const id of p.nearbyPlaces){
   const other=byId.get(id)!,b=document.createElement('button')
   b.textContent=title(other);b.onclick=()=>go(other);near.append(b)
  }
  btn('panHere').disabled=!p.cameraEye
  btn('navigateHere').dataset.placeId=p.id
  btn('navigateHere').disabled=btn('walkHere').disabled=!p.walkSpawn
  $('why').textContent=!p.cameraEye?p.status==='archived'?'与第五食堂共楼，暂无独立定位。':'位置尚未确认，暂不提供定位及步行。':
    !p.walkSpawn?'附近暂无可验证的安全步行点。':p.confidence==='U'?'仅可查看原模型的候选位置。':''
  showStars()
  panel.style.removeProperty('height')
  $('infoBody').scrollTop=0
 }
 function afterWalk(action:()=>void){
  if(app.walk.active){close();app.walk.exit(action)}
  else action()
 }
 function remember(){
  previous.push(app.pose())
  if(previous.length>16)previous.shift()
  $('returnView').hidden=false
 }
 function go(p:Place){
  if(!p.cameraEye||!p.cameraTarget){app.frameDetail(false);inspect(p.id);return}
  afterWalk(()=>{
   remember()
   const target=p.cameraTarget!,factor=Math.min(2.65,Math.max(1,1.22*innerHeight/innerWidth))
   const eye=p.cameraEye!.map((n,i)=>target[i]+(n-target[i])*factor)
   inspect(p.id);app.frameDetail(true);app.fly([eye,target])
  })
 }
 btn('panHere').onclick=()=>{if(selected)go(selected)}
 btn('walkHere').onclick=()=>{
  const p=selected
  if(!p?.walkSpawn)return
  close()
  afterWalk(()=>app.walk.start(p.id,p.walkSpawn))
 }
 btn('returnView').onclick=()=>{
  const pose=previous.pop()
  close();$('returnView').hidden=!previous.length
  if(pose)app.fly(pose)
 }
 btn('favorite').onclick=()=>{
  if(!selected)return
  const id=selected.id
  if(history.stars.includes(id)){history.stars=history.stars.filter(v=>v!==id);persist();toast('已取消收藏')}
  else{add('stars',id);toast('已加入我的收藏')}
  showStars()
 }
 function renderList(){
  mode('list')
  document.querySelectorAll<HTMLElement>('[data-tab]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.tab===tab)))
  $('filters').hidden=tab!=='all'
  $('clearVisits').hidden=tab!=='recent'||!history.recent.length
  const matches=tab==='all'?places.filter(p=>(!zone.value||zone.value===p.zone)&&
   (!category.value||p.category===category.value||category.value===groups[0]&&p.landmark)):
   (tab==='stars'?history.stars:history.recent).map(id=>byId.get(id)!)
  $('count').textContent=matches.length+' 个地点'
  const filter=tab==='stars'||tab==='all'&&(zone.value||category.value)
  app.filter(filter?matches.filter(p=>p.status==='placed').map(p=>p.id):[])
  rows.replaceChildren(...matches.map(p=>row(p,()=>go(p))))
  if(!matches.length)rows.append(node('p',tab==='stars'?'点击地点详情中的星标即可收藏':tab==='recent'?'暂无访问记录':'此分区暂无该类地点'))
  rows.scrollTop=0
 }
 function browse(which='all'){
  if(!drawer.hidden&&which===tab){close();return}
  tab=which;renderList()
 }
 category.add(new Option('全部分类',''));zone.add(new Option('所有区域',''))
 for(const name of groups)category.add(new Option(name,name))
 for(const z of zones)zone.add(new Option(z.name,z.id))
 category.onchange=zone.onchange=renderList
 btn('browse').onclick=btn('directoryBtn').onclick=()=>browse()
 btn('savedBtn').onclick=()=>browse('stars')
 drawer.querySelector<HTMLElement>('[data-dismiss]')!.onclick=close
 drawer.querySelectorAll<HTMLButtonElement>('[data-tab]').forEach(b=>b.onclick=()=>{tab=b.dataset.tab!;renderList()})
 btn('clearVisits').onclick=()=>{history.recent=[];persist();renderList()}
 function choose(p:Place){
  const s=query.value.trim()
  if(s)add('queries',s)
  query.value='';$('clearQuery').hidden=true;go(p)
 }
 function suggest(){
  mode('search')
  const q=query.value.trim()
  $('clearQuery').hidden=!q
  list.replaceChildren();cursor=-1;query.removeAttribute('aria-activedescendant')
  if(!q&&history.queries.length){
   const header=node('div');header.className='listHead'
   const clear=document.createElement('button')
   clear.id='clearHistory';clear.textContent='清空搜索历史'
   clear.onclick=()=>{history.queries=[];persist();query.focus();suggest()}
   header.append(node('span','最近搜索'),clear);list.append(header)
   const chips=node('div');chips.className='chips'
   for(const s of history.queries){
    const chip=document.createElement('button');chip.textContent=s
    chip.onclick=()=>{query.value=s;query.focus();suggest()};chips.append(chip)
   }
   list.append(chips)
  }
  results=q?search(q):['L01','T02','F18','F06','T22'].map(id=>byId.get(id)!)
  if(!q)list.append(node('h3','常用地点'))
  if(!results.length)list.append(node('p','没有匹配的地点，请尝试楼号或简称'))
  results.forEach((p,i)=>{
   const b=row(p,()=>choose(p))
   b.id='result-'+i;b.setAttribute('role','option');list.append(b)
  })
  list.scrollTop=0
 }
 query.onfocus=suggest
 query.oninput=e=>{if(!(e as InputEvent).isComposing)suggest()}
 query.addEventListener('compositionend',suggest)
 query.onkeydown=e=>{
  e.stopPropagation()
  if(e.isComposing)return
  if(e.key==='Escape'){close();return}
  if(!results.length)return
  if(e.key==='Enter'){e.preventDefault();choose(results[Math.max(0,cursor)])}
  if(e.key==='ArrowUp'||e.key==='ArrowDown'){
   e.preventDefault()
   if(cursor>=0)$('result-'+cursor).setAttribute('aria-selected','false')
   cursor=(cursor<0&&e.key==='ArrowUp')?results.length-1:(cursor+results.length+(e.key==='ArrowDown'?1:-1))%results.length
   const el=$('result-'+cursor)
   el.setAttribute('aria-selected','true');query.setAttribute('aria-activedescendant',el.id)
   el.scrollIntoView({block:'nearest'})
  }
 }
 btn('clearQuery').onclick=()=>{query.value='';query.focus();suggest()}
 // Chrome can suppress the first compatibility click after dragging the drawer.
 const dismiss=btn('closeInfo')
 dismiss.addEventListener('touchend',e=>{
  const t=e.changedTouches[0]
  if(e.touches.length||!t||!dismiss.contains(document.elementFromPoint(t.clientX,t.clientY)))return
  e.preventDefault()
  dismiss.click()
 },{passive:false})
 const grip=$('grip')
 let drag=-1,top=0,height=0
 grip.onpointerdown=e=>{
  drag=e.pointerId;top=e.clientY;height=panel.offsetHeight;grip.setPointerCapture(drag)
 }
 grip.onpointermove=e=>{
  if(drag===e.pointerId)panel.style.height=Math.max(200,Math.min(innerHeight*.86,height+top-e.clientY))+'px'
 }
 grip.onpointerup=e=>{
  if(drag===e.pointerId&&height+top-e.clientY<145)close()
  drag=-1
 }
 grip.onpointercancel=()=>drag=-1
 window.addEventListener('resize',()=>{drag=-1;panel.style.removeProperty('height')})
 return {inspect,close,reset,outside,hover,remember}
}
