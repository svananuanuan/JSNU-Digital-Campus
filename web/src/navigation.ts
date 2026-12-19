import {Vector3 as V,PerspectiveCamera,Scene} from 'three'
import {createElement,Map as MapIcon,MapPin,Navigation2,Plus,Minus,ChevronDown,ArrowUpDown,LocateFixed,Maximize,Route as RouteIcon,ArrowUp,CornerUpLeft,CornerUpRight,Pause,Play,RotateCw,X,ArrowLeft,Flag} from 'lucide'
import {type Place,searchIndex,title} from './directory'
import {Network,type Endpoint,type Route} from './routing'
import {CampusMap,matches,view} from './campusMap'
import {ribbon} from './ribbon'
import type {walker} from './walk'
import type {Ground} from './ground'

type App={quality:()=>number,walk:ReturnType<typeof walker>,camera:PerspectiveCamera,scene:Scene,target:V,
 state:{mode:string},prepare:()=>Promise<Ground>,pause:(b:boolean)=>void,clearHover:()=>void}
const $=<T extends HTMLElement=HTMLElement>(id:string)=>document.getElementById(id) as T
const button=(id:string)=>$<HTMLButtonElement>(id)
const icons={MapIcon,MapPin,Navigation2,Plus,Minus,ChevronDown,ArrowUpDown,LocateFixed,Maximize,RouteIcon,ArrowUp,CornerUpLeft,CornerUpRight,Pause,Play,RotateCw,X,ArrowLeft,Flag}
function tool(id:string,text:string,icon:keyof typeof icons,caption=''){
 return '<button id="'+id+'" title="'+text+'" aria-label="'+text+'"><i data-nav-icon="'+icon+'"></i>'+caption+'</button>'
}
function mount(){
 $('explore').insertAdjacentHTML('beforeend',`
 <aside id="mini" class="glass">
  <button id="expandMap" title="校园地图 (M)"><canvas id="miniCanvas"></canvas><span>校园地图　M</span></button>
  <div>${tool('miniOut','缩小地图','Minus')}${tool('miniIn','放大地图','Plus')}${tool('follow','切换行进方向朝上','Navigation2')}${tool('fold','收起小地图','ChevronDown')}</div>
 </aside>
 <button id="unfold" class="glass" hidden title="显示小地图"><i data-nav-icon="MapIcon"></i></button>
 <aside id="navHud" class="glass" hidden>
  <div class="navLine"><i id="turn"></i><div><strong id="instruction"></strong><small id="remaining"></small></div></div>
  <div class="navBar">${tool('hold','暂停导航','Pause')}${tool('overviewRoute','路线总览','MapIcon')}${tool('replan','重新规划','RotateCw')}${tool('stopNav','结束导航','X','结束')}</div>
 </aside><div id="destination" hidden><i data-nav-icon="MapPin"></i><span></span></div>`)
 document.body.insertAdjacentHTML('beforeend',`
 <dialog id="bigMap" aria-label="全屏校园地图">
  <canvas id="mapCanvas"></canvas>
  <aside class="glass" id="mapPanel">
   <div class="navLine"><i data-nav-icon="MapIcon"></i><h2>泉山校园地图</h2>${tool('plannerToggle','路线规划','RouteIcon','路线')}</div>
   <div id="mapBrowse">
    <div class="mapRow"><input type="search" id="mapSearch" aria-label="地图搜索" placeholder="搜索地点、楼号或简称" autocomplete="off"><select id="mapCategory" aria-label="地图分类"><option value="">全部分类</option></select></div>
    <div id="mapInfo" hidden><strong></strong><p></p><div class="mapRow"><button id="asFrom">设为起点</button><button class="primary" id="asTo">导航到这里</button></div></div>
   </div>
   <div id="planner" hidden>
    <div class="mapRow"><div id="endpoints"><input id="fromPlace" placeholder="搜索起点" aria-label="起点" autocomplete="off"><input id="toPlace" placeholder="搜索终点" aria-label="终点" autocomplete="off"></div>${tool('swap','交换起终点','ArrowUpDown')}</div>
    <div class="mapRow options"><button id="fromHere">当前位置</button><button id="fromGate">东门出发</button><button id="pickFrom">地图选点</button></div>
    <div id="estimate" aria-live="polite"></div>
    <div class="mapRow"><button id="clearRoute">清除</button><button id="preview">重新规划</button><button class="primary" id="startNav">开始导航</button></div>
   </div>
   <div id="mapResults" hidden></div>
   <small id="accessNote" hidden>虚线为室外接入段，按模型净空校验，现场入口及铺装待核。</small>
   <small>模型和地图依据 AI 在网上搜集的资料制作，未进行实景拍摄建模。与实际校园有很多出入，请勿用于实地导航。</small>
  </aside>
  <div id="mapNotice" hidden></div>
  <div id="mapTools" class="glass">${tool('mapPlus','放大','Plus')}${tool('mapMinus','缩小','Minus')}${tool('mapLocate','查看当前位置','LocateFixed')}${tool('mapFit','全图','Maximize')}</div>
  <button id="back3D" class="glass"><i data-nav-icon="ArrowLeft"></i>返回三维校园</button>
 </dialog>`)
 document.querySelectorAll<HTMLElement>('[data-nav-icon]').forEach(el=>el.append(createElement(icons[el.dataset.navIcon as keyof typeof icons])))
}
const fmt=(m:number)=>m>=1000?(m/1000).toFixed(2)+' 公里':Math.round(m)+' 米'
const duration=(m:number)=>m<84?Math.ceil(m/1.4)+' 秒':Math.ceil(m/84)+' 分钟'
const reduced=matchMedia('(prefers-reduced-motion: reduce)')
const clamp=(n:number,a:number,b:number)=>Math.max(a,Math.min(b,n))
export function navigation(app:App,rows:Place[],reveal:()=>void,toast:(s:string)=>void){
 mount()
 const {walk,camera}=app,mini=$<HTMLCanvasElement>('miniCanvas'),canvas=$<HTMLCanvasElement>('mapCanvas')
 const dialog=$<HTMLDialogElement>('bigMap'),category=$<HTMLSelectElement>('mapCategory')
 const places=rows.filter(p=>p.walkSpawn&&p.position),byId=new Map(places.map(p=>[p.id,p])),search=searchIndex(places)
 const fields=['fromPlace','toPlace','mapSearch'].map(id=>$<HTMLInputElement>(id))
 const miniView=view(),full=view(),dir=new V(),marker=new V(),results=$('mapResults')
 const state={focus:app.target,walking:false,heading:0,category:'',selected:undefined as Place|undefined}
 let map:CampusMap,network:Network,ground:Ground,route:Route|undefined,line:ReturnType<typeof ribbon>|undefined
 let active=false,paused=false,picking=false,following=false,miniZoom=1,lastDraw=0,lastTrack=0,lastPlan=0,offSince=0,replans=0
 let planning=false,editing=2,failed=false,revision=0
 const ends:(Endpoint|undefined)[]=[]
 async function fetchData(name:string){
  const r=await fetch(import.meta.env.BASE_URL+'data/navigation/'+name+'.json')
  if(!r.ok)throw Error('导航数据不可用')
  return r.json()
 }
 const ready=fetchData('map').then(data=>{
  map=new CampusMap(data,places);return data.junctions
 }).catch(()=>{toast('地图加载失败，请刷新重试')})
 let routing:Promise<void>|undefined
 function prepareNetwork(){
  return routing??=Promise.all([ready,fetchData('graph'),fetchData('entrances')]).then(([junctions,graph,entries])=>{
   network=new Network(graph,entries,junctions)
  }).catch(e=>{routing=undefined;throw e})
 }
 function endpoint(id:string):Endpoint{
  const p=byId.get(id)!
  return {id,name:title(p)+(p.confidence==='U'?'（待核）':''),pos:new V().fromArray(p.walkSpawn!.position)}
 }
 const current=():Endpoint=>({name:'当前步行位置',pos:walk.pos.clone(),current:true})
 const narrow=()=>innerWidth<=720&&innerHeight>innerWidth
 function draw(){
  if(dialog.open&&map)map.draw(canvas,full,{...state,route})
 }
 function fit(points?:V[]){
  const xs=points?.map(p=>p.x)||[-1630,116],zs=points?.map(p=>p.z)||[-415,796]
  const box=$('mapPanel').getBoundingClientRect()
  const left=narrow()?0:box.right+12,top=narrow()?72:0,bottom=narrow()?innerHeight-box.top+10:0
  const dx=Math.max(...xs)-Math.min(...xs),dz=Math.max(...zs)-Math.min(...zs)
  full.scale=clamp(Math.min((innerWidth-left-70)/(dx+32),(innerHeight-top-bottom-70)/(dz+32)),.12,5)
  full.x=Math.min(...xs)+dx/2-left/(2*full.scale)
  full.z=Math.min(...zs)+dz/2+(bottom-top)/(2*full.scale)
  draw()
 }
 function zoom(f:number,x=innerWidth/2,y=innerHeight/2){
  const k=clamp(full.scale*f,.1,12)
  full.x+=(x-innerWidth/2)*(1/full.scale-1/k);full.z+=(y-innerHeight/2)*(1/full.scale-1/k)
  full.scale=k;draw()
 }
 function notice(msg=''){$('mapNotice').textContent=msg;$('mapNotice').hidden=!msg}
 function mode(plan:boolean){
  planning=plan
  $('planner').hidden=!plan;$('mapBrowse').hidden=plan
  $('plannerToggle').lastChild!.textContent=plan?'浏览':'路线'
  $('plannerToggle').title=plan?'浏览地图':'路线规划'
  results.hidden=true;editing=plan?1:2;picking=false;notice()
  if(plan){state.category=category.value='';state.selected=undefined;$('mapInfo').hidden=true;fields[2].value=''}
  button('fromHere').disabled=walk.phase!=='walk'
 }
 function resetRoute(){
  revision++;route=undefined;active=paused=failed=false;offSince=0
  line?.dispose();line=undefined
  $('navHud').hidden=$('destination').hidden=true
  document.body.classList.remove('navigating')
  $('accessNote').hidden=true
  $('startNav').textContent='开始导航'
  button('startNav').disabled=true;$('estimate').textContent='请选择起点和终点'
 }
 function sync(){
  for(let i=0;i<2;i++)fields[i].value=ends[i]?.name||''
 }
 async function plan(){
  resetRoute();sync();results.hidden=true;notice();picking=false;draw()
  const [a,b]=ends
  if(!a||!b)return
  if(a.pos.distanceTo(b.pos)<.1){$('estimate').textContent='起点与终点相同';return}
  const request=revision
  $('estimate').textContent='正在核对步行路面…'
  try{
   ;[ground]=await Promise.all([app.prepare(),prepareNetwork()])
   if(request!==revision)return
   route=network.route(a,b,ground)??undefined
   if(!route||!Number.isFinite(route.length)){route=undefined;throw Error()}
   $('estimate').textContent=fmt(route.length)+'　·　步行约 '+duration(route.length)+'（估算）'
   $('accessNote').hidden=!route.access.size
   button('startNav').disabled=false
   fit(route.points)
  }catch{if(request===revision)$('estimate').textContent='无法验证路线连通性，请更换起点或终点'}
 }
 function choose(p:Place){
  setFolded(false)
  results.hidden=true
  if(planning){
   ends[editing===0?0:1]=endpoint(p.id);editing=1
   void plan();return
  }
  fields[2].value=title(p);state.selected=p
  const info=$('mapInfo')
  info.hidden=false;info.querySelector('strong')!.textContent=title(p)
  info.querySelector('p')!.textContent=[p.zoneName,p.category,p.confidence==='U'?'位置或身份待核':p.description].join(' · ')
  fit([new V().fromArray(p.position!)])
 }
 function startPlan(to?:Place,from?:Place){
  mode(true);ends[0]=from?endpoint(from.id):walk.phase==='walk'?current():endpoint('F18');ends[1]=to?endpoint(to.id):undefined
  void plan()
 }
 for(const key of new Set(['校园地标',...places.map(p=>p.category)]))category.add(new Option(key,key))
 function suggest(i:number,input:string){
  editing=i;results.replaceChildren();results.hidden=false
  const list=(input?search(input):places).filter(p=>matches(p,state.category))
  if(!list.length)results.textContent='没有可导航的匹配地点'
  for(const p of list){
   const b=document.createElement('button')
   b.textContent=title(p)+'　'+p.id+(p.confidence==='U'?' · 待核':'')
   b.onclick=()=>choose(p);results.append(b)
  }
  results.scrollTop=0
 }
 fields.forEach((field,i)=>{
  field.onfocus=()=>{field.select();suggest(i,'')}
  field.oninput=()=>{
   if(i!==2){ends[i]=undefined;resetRoute();draw()}
   else{$('mapInfo').hidden=true;state.selected=undefined}
   suggest(i,field.value)
  }
  field.onkeydown=e=>{
   if(e.key==='Enter'&&!e.isComposing){e.preventDefault();results.querySelector('button')?.click();field.blur()}
  }
 })
 category.onchange=()=>{
  state.category=category.value;fields[2].value='';state.selected=undefined;$('mapInfo').hidden=true
  if(state.category)suggest(2,'');else results.hidden=true
  draw()
 }
 $('plannerToggle').onclick=()=>{
  setFolded(false)
  if(planning)mode(false)
  else if(route){mode(true);sync()}
  else startPlan(state.selected)
  draw()
 }
 $('asFrom').onclick=()=>startPlan(undefined,state.selected)
 $('asTo').onclick=()=>startPlan(state.selected)
 $('fromGate').onclick=()=>{ends[0]=endpoint('F18');void plan()}
 $('fromHere').onclick=()=>{ends[0]=current();void plan()}
 $('pickFrom').onclick=()=>{
  picking=!picking;results.hidden=true;notice(picking?'点击地图选择安全的步行起点':'')
 }
 $('swap').onclick=()=>{[ends[0],ends[1]]=[ends[1],ends[0]];void plan()}
 $('preview').onclick=()=>{
  if(active&&walk.phase==='walk')ends[0]=current()
  void plan()
 }
 $('clearRoute').onclick=()=>{ends.length=0;void plan()}
 async function open(to?:Place){
  if(dialog.open||!['idle','walk'].includes(walk.phase))return
  if(walk.active)walk.pause(true)
  reveal();app.clearHover();app.pause(true);dialog.showModal()
  setFolded(false)
  mode(!!route||!!to);sync();fit(route?.points)
  if(active&&route){
   $('startNav').textContent='继续导航'
   $('estimate').textContent='剩余 '+fmt(route.remaining)+' · 约 '+duration(route.remaining)+'（估算）'
  }
  if(to)startPlan(to)
  await ready
  if(!map)notice('导航数据加载失败，请刷新重试')
  draw()
 }
 function close(){
  if(!dialog.open)return
  pointers.clear();dialog.close();app.pause(false);revision++
  if(walk.phase==='walk'&&!paused)walk.pause(false)
 }
 $('navigateHere').onclick=()=>{
  const p=byId.get($('navigateHere').dataset.placeId!)
  if(p)void open(p)
 }
 $('expandMap').onclick=()=>void open()
 $('back3D').onclick=close
 dialog.oncancel=e=>{e.preventDefault();close()}
 window.addEventListener('keydown',e=>{
  if(document.body.classList.contains('touring'))return
  if(dialog.open){
   if((e.target instanceof HTMLInputElement||e.target instanceof HTMLSelectElement)&&e.key!=='Escape')return
   e.stopPropagation()
   if(!e.isComposing&&(e.key==='Escape'||e.code==='KeyM'&&!e.repeat&&!(e.target instanceof HTMLInputElement))){
    e.preventDefault();close()
   }
  }else if(e.code==='KeyM'&&app.state.mode==='explore'&&!e.repeat&&!e.isComposing&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&
   !(e.target as Element).closest('input,textarea,select,[contenteditable]')){
   e.preventDefault();e.stopPropagation();void open()
  }
 },true)
 $('mapPlus').onclick=()=>zoom(1.5)
 $('mapMinus').onclick=()=>zoom(1/1.5)
 $('mapFit').onclick=()=>fit()
 $('mapLocate').onclick=()=>fit([state.focus])
 const foldMap=document.createElement('button')
 foldMap.id='foldMap';foldMap.append(createElement(ChevronDown))
 const panel=$('mapPanel')
 panel.querySelector('.navLine')!.append(foldMap)
 function setFolded(value:boolean){
  panel.classList.toggle('folded',value)
  foldMap.title=value?'展开地图面板':'收起地图面板'
  foldMap.setAttribute('aria-label',foldMap.title)
  foldMap.setAttribute('aria-expanded',String(!value))
 }
 setFolded(false)
 foldMap.onclick=()=>{setFolded(!panel.classList.contains('folded'));results.hidden=true;fit(route?.points)}
 let portrait=innerHeight>innerWidth
 window.addEventListener('resize',()=>{
  const next=innerHeight>innerWidth
  pointers.clear();dragged=true
  if(dialog.open){
   if(next!==portrait&&!fields.includes(document.activeElement as HTMLInputElement)){setFolded(false);fit(route?.points)}
   else draw()
  }
  portrait=next
 })
 window.addEventListener('blur',()=>{pointers.clear();dragged=true})
 canvas.onwheel=e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*.0016),e.clientX,e.clientY)}
 const pointers=new Map<number,{x:number,y:number}>()
 let dragged=false,origin={x:0,y:0}
 canvas.onpointerdown=e=>{
  results.hidden=true
  origin={x:e.clientX,y:e.clientY};pointers.set(e.pointerId,origin)
  canvas.setPointerCapture(e.pointerId);dragged=pointers.size>1
 }
 canvas.onpointermove=e=>{
  const old=pointers.get(e.pointerId)
  if(!old)return
  const x=e.clientX,y=e.clientY
  if(Math.hypot(x-origin.x,y-origin.y)>4)dragged=true
  const other=[...pointers.values()].find(p=>p!==old)
  const n=other?2:1
  full.x-=(x-old.x)/n/full.scale;full.z-=(y-old.y)/n/full.scale
  if(other)zoom(Math.hypot(x-other.x,y-other.y)/Math.max(1,Math.hypot(old.x-other.x,old.y-other.y)),(x+other.x)/2,(y+other.y)/2)
  else draw()
  pointers.set(e.pointerId,{x,y})
 }
 canvas.onpointercancel=e=>{pointers.delete(e.pointerId);dragged=true}
 canvas.onpointerup=async e=>{
  pointers.delete(e.pointerId)
  if(dragged||!map)return
  const {clientX:x,clientY:y}=e
  if(picking){
   const a=full.x+(x-innerWidth/2)/full.scale,b=full.z+(y-innerHeight/2)/full.scale
   try{
    ground=await app.prepare()
    if(!dialog.open||!picking)return
    if(!ground.clear(a,b)){notice('此处无法安全落脚，请选择开阔路面');return}
    ends[0]={name:'地图选点',pos:new V(a,ground.height(a,b),b)}
    void plan()
   }catch{notice('暂时无法校验地面')}
  }else{
   const p=map.pick(canvas,full,x,y)
   if(p)choose(p)
  }
 }
 $('miniIn').onclick=()=>miniZoom=Math.min(5,miniZoom*1.45)
 $('miniOut').onclick=()=>miniZoom=Math.max(.24,miniZoom/1.45)
 $('follow').onclick=()=>{
  following=!following
  $('follow').setAttribute('aria-pressed',String(following))
  $('follow').title=following?'切换正北朝上':'切换行进方向朝上'
 }
 $('fold').onclick=()=>{$('mini').hidden=true;$('unfold').hidden=false}
 $('unfold').onclick=()=>{$('mini').hidden=false;$('unfold').hidden=true}

 function renderLine(){
  line?.dispose()
  line=ribbon(app.scene,ground,route!)
  line.mesh.visible=!paused
  $('destination').querySelector('span')!.textContent=route!.end.name
  $('navHud').hidden=false;document.body.classList.add('navigating')
  lastPlan=performance.now();offSince=0;failed=false
 }
 function launch(){
  if(!route||!ends[0])return
  if(active){paused=false;if(line)line.mesh.visible=true;close();updateHud();return}
  const a=ends[0],b=route.points[1]
  paused=false;close()
  active=true;renderLine()
  const enter=()=>void walk.start(a.id,{position:a.pos.toArray(),yaw:Math.atan2(a.pos.x-b.x,a.pos.z-b.z),pitch:-.18})
  if(!walk.active)enter()
  else if(!a.current||walk.pos.distanceTo(a.pos)>.1)walk.exit(enter)
  updateHud()
 }
 function replan(){
  if(!route||walk.phase!=='walk')return
  const from=current(),next=network.route(from,route.end,ground)
  lastPlan=performance.now();replans++
  if(next){
   ends[0]=from;route=next;renderLine();toast('已从当前位置重新规划')
  }else{failed=true;toast('当前位置无法接入路网，请返回道路')}
  updateHud()
 }
 function updateHud(){
  if(!route)return
  const next=route.next,at=route.junctions.find(s=>s>route!.progress+3)
  const junction=at!==undefined&&(!next||at<next.at-10)
  const d=junction?at-route.progress:next?next.at-route.progress:route.remaining
  const turn=!junction&&next&&d<40?next.dir:'straight'
  const text=route.arrived?'已到达目的地':failed?'无法接入，请返回道路':paused?'导航已暂停':route.off?'已偏离路线':
   (turn==='left'?'前方左转':turn==='right'?'前方右转':'继续直行')+' · '+fmt(d)+(junction?' 至路口':'')
  if($('instruction').textContent!==text){
   $('instruction').textContent=text
   $('turn').replaceChildren(createElement(route.arrived?Flag:turn==='left'?CornerUpLeft:turn==='right'?CornerUpRight:ArrowUp))
  }
  $('remaining').textContent=route.end.name+(route.arrived?'':' · 剩余 '+fmt(route.remaining)+' · 约 '+duration(route.remaining))
  const hold=button('hold'),label=paused?'继续导航':'暂停导航'
  if(hold.title!==label){
   hold.title=label;hold.setAttribute('aria-label',label);hold.replaceChildren(createElement(paused?Play:Pause))
  }
  hold.hidden=route.arrived
 }
 $('startNav').onclick=launch
 $('overviewRoute').onclick=()=>void open()
 $('replan').onclick=replan
 $('stopNav').onclick=()=>{resetRoute();ends.length=0}
 $('hold').onclick=()=>{
  paused=!paused
  if(line)line.mesh.visible=!paused
  if(!paused&&walk.paused)walk.pause(false)
  updateHud()
 }
 let lastKey='',lastHeading=0,lastDistance=0,lastRoute:Route|undefined
 function tick(now:number){
  if(app.state.mode!=='explore'||!map)return
  state.walking=walk.phase==='walk'
  state.focus=state.walking?walk.pos:app.target
  if(active&&walk.phase==='idle'){resetRoute();ends.length=0}
  if(active&&route&&line){
   const live=state.walking&&!paused&&!walk.paused&&!route.arrived
   if(live&&now-lastTrack>180){
    lastTrack=now;route.track(walk.pos)
    if(route.off){
     offSince||=now
     if(now-offSince>1300&&now-lastPlan>5000)replan()
    }else{offSince=0;failed=false}
    updateHud()
   }
   line.update(reduced.matches?0:now*.0015)
   const el=$('destination')
   camera.updateMatrixWorld()
   marker.copy(route.end.pos);marker.y+=2.6;marker.project(camera)
   el.hidden=!state.walking||paused||marker.z>1||marker.z< -1||Math.abs(marker.x)>1||Math.abs(marker.y)>1
   if(!el.hidden)el.style.transform='translate('+((marker.x+1)*innerWidth/2)+'px,'+((1-marker.y)*innerHeight/2)+'px) translate(-50%,-100%)'
  }
  const quality=app.quality()
  if(now-lastDraw<(quality===2?90:quality===1?130:190))return
  lastDraw=now
  camera.getWorldDirection(dir);state.heading=Math.atan2(dir.x,-dir.z)
  if($('mini').hidden||$('explore').hidden)return
  const key=[mini.clientWidth,mini.clientHeight,quality,following,miniZoom,state.walking].join()
  if(!mini.clientWidth||!mini.clientHeight)return
  if(key===lastKey&&route===lastRoute&&Math.abs(state.focus.x-miniView.x)+Math.abs(state.focus.z-miniView.z)<.04&&
    Math.abs(state.heading-lastHeading)<.003&&Math.abs(camera.position.distanceTo(app.target)-lastDistance)<.2)return
  lastKey=key;lastRoute=route;lastHeading=state.heading;lastDistance=camera.position.distanceTo(app.target)
  miniView.x=state.focus.x;miniView.z=state.focus.z
  miniView.scale=miniZoom*(state.walking?1.25:clamp(240/camera.position.distanceTo(app.target),.24,1.6))
  miniView.rotation=following?-state.heading:0
  map.draw(mini,miniView,{...state,route},true,quality)
 }
 return {tick,ready,endpoint,miniView,full,get route(){return route},get network(){return network},get replans(){return replans}}
}

