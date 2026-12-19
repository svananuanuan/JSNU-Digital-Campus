import './brand.css'
import './style.css'
import './walk.css'
import './directory.css'
import './navigation.css'
import {mobile} from './mobile.js'
import {environment} from './environment.js'
import {navigation} from './navigation.ts'
import {directory} from './directory.ts'
import './mobile.css'
import './finish.css'
import {createElement,Info,Search,LayoutGrid,Star,Footprints,ChevronsUp,Undo2,MapPin,ChevronLeft,ChevronRight,ArrowRight,ArrowLeft,Play,Pause,Maximize,Minimize,Landmark,Layers,Plus,Minus,RotateCcw,Navigation2,EyeOff,Eye,Camera,Settings,Focus,Mouse,X,Scan} from 'lucide'
import {campus} from './campus.js'
import {homeViews,panorama,scenes,areas} from './places.js'

const $=s=>document.querySelector(s),all=s=>document.querySelectorAll(s)
const icons={info:Info,search:Search,browse:LayoutGrid,star:Star,walk:Footprints,fast:ChevronsUp,recover:Undo2,pin:MapPin,left:ChevronLeft,right:ChevronRight,arrow:ArrowRight,back:ArrowLeft,play:Play,pause:Pause,max:Maximize,min:Minimize,landmark:Landmark,layers:Layers,plus:Plus,minus:Minus,reset:RotateCcw,north:Navigation2,hide:EyeOff,show:Eye,camera:Camera,settings:Settings,focus:Focus,mouse:Mouse,x:X,view:Scan}
function icon(el,key,label){
 const svg=createElement(icons[key])
 svg.setAttribute('aria-hidden','true')
 el.replaceChildren(svg)
 if(label)el.title=label
 if(el.title)el.setAttribute('aria-label',el.title)
}
all('[data-icon]').forEach(el=>icon(el,el.dataset.icon))
const defaults={quality:'auto',aa:true,ratio:1,shadows:true,speed:1,sensitivity:1,spin:false,volume:.65}
const prefs={...defaults}
const storeKey='cloud-jsnu.preferences.v2'
try{
 const stored=JSON.parse(localStorage.getItem(storeKey))
 for(const k in defaults)if(typeof stored?.[k]===typeof defaults[k])prefs[k]=stored[k]
 if(!['auto','low','medium','high'].includes(prefs.quality))prefs.quality='auto'
}catch{}
function save(){
 try{localStorage.setItem(storeKey,JSON.stringify(prefs))}catch{toast('浏览器未允许保存偏好')}
}
const drawer=$('#drawer'),settings=$('#settings')
const movie=$('#movie'),video=$('video'),compass=$('#compass span'),region=$('#location span:last-child')
let app,guide,zoneData,panel='',toastTimer,selectedPlace
function toast(text){
 clearTimeout(toastTimer)
 $('#toast').textContent=text;$('#toast').hidden=false
 toastTimer=setTimeout(()=>$('#toast').hidden=true,2100)
}
function error(e){
 const cause=String(e?.message||e)
 const status=cause.match(/\b(?:HTTP )?([45]\d\d)\b/)?.[1]
 const unsupported=/webgl|context creation/i.test(cause)
 const offline=navigator.onLine===false
 $('#error strong').textContent=unsupported?'无法开启三维画面':offline?'网络连接已断开':'校园资源加载失败'
 $('#error p').textContent=unsupported?'请使用支持 WebGL 2 的浏览器，开启硬件加速后重试。':
  offline?'请恢复网络连接，再重新加载校园。':
  status==='404'?'未找到校园资源，请刷新页面。若问题持续，请联系网站维护人员。':
  /图形设备/.test(cause)?'图形设备未能恢复，请重新加载校园。':
  '请检查网络连接后重试。若问题持续，请联系网站维护人员。'+(status?'（HTTP '+status+'）':'')
 $('#error').hidden=false
 $('#error button').focus({preventScroll:true})
}
function viewInfo(){
 const {view,still}=app.state
 $('#viewName').textContent=homeViews[view].name
 $('#viewNum').textContent='0'+(view+1)
 $('#viewLine i').style.transform='translateX('+view*100+'%)'
 icon($('[data-action=motion]'),still?'play':'pause',still?'继续运镜':'暂停运镜')
}
const intro=$('#welcome'),introKey='cloud-jsnu.intro.v1'
let visited=false,returnFocus
try{visited=localStorage.getItem(introKey)==='seen'}catch{}
function introduction(){
 if(intro.open)return
 visited=true
 try{localStorage.setItem(introKey,'seen')}catch{}
 intro.showModal()
}
intro.addEventListener('close',()=>{
 const target=panel==='settings'?$('#revisit'):$('#browse')
 target.focus({preventScroll:true})
})
$('#revisit').onclick=introduction
$('#sourceNotice').onclick=()=>$('#sourceDetails').showModal()
window.addEventListener('keydown',e=>{
 if(intro.open)e.stopImmediatePropagation()
},true)
function page(mode){
 document.body.dataset.page=mode
 $('#home').inert=mode!=='home'
 $('#explore').inert=mode!=='explore'
}
const stages={buildings:'载入校园建筑',landmarks:'载入校园地标',landscape:'铺设景观',roads:'连接校园道路',water:'载入玉泉河',terrain:'载入泉山地形',vegetation:'载入校园绿植'}
const ui={
 context(lost){$('#contextNotice').hidden=!lost;if(!lost&&app.state.ready)$('#error').hidden=true},
 quality(level,ratio){$('#effectiveQuality').textContent=(prefs.quality==='auto'?'自动 · ':'当前 · ')+['低','中','高'][level]+'画质　渲染比例 '+ratio.toFixed(2)+'×'}, 
 error,toast,reveal:()=>show(true),
 progress(fraction,kind){
  const n=kind==='ready'?100:Math.floor(fraction*96)
  $('progress').value=n;$('#percent').textContent=n+'%'
  $('#stage').textContent=n===100?'校园已就绪':n>=96?'准备三维场景':stages[kind]||'载入校园资源'
 },
 ready(zones,places){
  zoneData=zones
  guide=directory(app,places,zones,()=>openPanel(),toast)
  const nav=navigation(app,places,()=>{guide.close();show(true)},toast)
  ui.navigation=nav.tick
  ui.environment=environment(app,places,openPanel)
  if(window.qa)window.qa.nav=nav
  mobile()
  viewInfo();page('home')
 },
 beforeFocus:()=>guide.remember(),
 inspect:id=>guide.inspect(id),
 hover:(b,x,y)=>guide?.hover(b,x,y),
 frame(angle,name){
  compass.style.transform='rotate('+angle+'rad)'
  if(region.textContent!==name)region.textContent=name
 },
 select(b){
  if(b){app.frameDetail(false);guide.inspect(b.id)}
  else guide?.close()
 }
}
function sync(){
 all('[data-quality]').forEach(el=>el.setAttribute('aria-pressed',el.dataset.quality===prefs.quality))
 all('#settings input').forEach(el=>{
  const val=prefs[el.name]
  if(el.type==='checkbox')el.checked=val
  else{
   el.value=val
   el.nextElementSibling.textContent=el.name==='volume'?Math.round(val*100)+'%':val.toFixed(1)+'×'
  }
 })
}
function settingsChanged(rebuild=true){
 sync();save()
 video.volume=prefs.volume
 app.settings(rebuild)
}
settings.addEventListener('input',e=>{
 const el=e.target
 prefs[el.name]=el.type==='checkbox'?el.checked:el.valueAsNumber
 settingsChanged(['ratio','shadows','aa'].includes(el.name))
})
function openPanel(type=''){
 if(type)guide?.close()
 panel=type===panel?'':type
 drawer.hidden=!['spots','zones'].includes(panel)
 settings.hidden=panel!=='settings'
 for(const id of ['environment','tourMenu']){
  const el=document.getElementById(id)
  if(el)el.hidden=panel!==id
 }
 document.body.dataset.panel=panel
 if(panel){
  const current=document.activeElement
  if(!returnFocus||current?.closest('.tools,.rail,#scenic'))returnFocus=current
  const shown=drawer.hidden?document.getElementById(panel):drawer
  shown?.querySelector('.panel-head button:last-child')?.focus({preventScroll:true})
 }else if(returnFocus){
  if(returnFocus.isConnected)returnFocus.focus({preventScroll:true})
  returnFocus=null
 }
 all('button[aria-controls]').forEach(btn=>btn.setAttribute('aria-expanded',panel===(btn.dataset.action||btn.getAttribute('aria-controls'))))
 if(drawer.hidden)return
 const spots=panel==='spots'
 $('#drawer h2').textContent=spots?'校园景点':'功能分区'
 const items=$('.items')
 items.className='items '+panel
 items.replaceChildren()
 const list=spots?scenes:zoneData.map(z=>({...z,pose:areas[z.id]}))
 list.forEach((place,i)=>{
  const btn=document.createElement('button')
  btn.dataset.place=place.id
  btn.setAttribute('aria-pressed',selectedPlace===panel+place.id)
  if(spots){
   const img=new Image()
   img.src=import.meta.env.BASE_URL+'views/'+place.id+'.jpg'
   img.alt='';img.loading='lazy'
   btn.append(img)
  }else{
   const code=document.createElement('span')
   code.textContent=String(i+1).padStart(2,'0');btn.append(code)
  }
  const name=document.createElement('span')
  name.textContent=place.name
  if(spots){
   const line=document.createElement('small')
   line.textContent=place.note;name.append(line)
  }
  btn.append(name,createElement(ChevronRight))
  btn.onclick=()=>{
   selectedPlace=panel+place.id
   const next=place.pose.map(a=>a.slice())
   if(innerWidth<720){
    // Keep the same angle while framing wide façades in portrait view.
    const s=Math.min(2.2,1.14*innerHeight/innerWidth)
    next[0]=next[0].map((v,j)=>next[1][j]+(v-next[1][j])*s)
   }
   openPanel()
   app.select(null)
   guide.reset();app.fly(next)
   toast(place.name+(place.id==='F26'||place.id==='T23'?' · '+place.note:''))
  }
  if(spots){
   const group=document.createElement('div'),walk=document.createElement('button')
   group.className='spot'
   walk.dataset.spawn=place.id
   walk.append(createElement(Footprints),'从这里步行')
   walk.setAttribute('aria-label',place.name+'，从这里步行')
   walk.onclick=()=>{openPanel();app.walk.start(place.id)}
   group.append(btn,walk);items.append(group)
  }else items.append(btn)
 })
 items.scrollTop=0
}
function show(visible){
 openPanel()
 if(!visible)guide?.close()
 $('#explore').hidden=!visible;$('#restore').hidden=visible
}
async function fullscreen(){
 try{
  if(document.fullscreenElement)await document.exitFullscreen()
  else await document.documentElement.requestFullscreen()
 }catch{toast('当前浏览器不支持全屏')}
}
if(!document.fullscreenEnabled)all('[data-action=fullscreen]').forEach(b=>b.hidden=true)
document.addEventListener('fullscreenchange',()=>{
 const on=!!document.fullscreenElement
 all('[data-action=fullscreen]').forEach(b=>icon(b,on?'min':'max',on?'退出全屏':'全屏'))
})
// No film URL or HLS library is fetched until the user requests the film.
let player,session=0
function stopMovie(){
 session++
 player?.destroy();player=null
 video.pause();video.removeAttribute('src');video.load()
}
function exitMovie(){
 stopMovie()
 movie.close();app.pause(false)
}
function movieError(){if(movie.open)$('#movie p').hidden=false}
async function watch(){
 if(!movie.open)movie.showModal()
 app.pause(true)
 $('#movie p').hidden=true
 video.volume=prefs.volume
 const url=import.meta.env.BASE_URL+'film/final.m3u8'
 const token=++session
 try{
  if(video.canPlayType('application/vnd.apple.mpegurl')&&!window.MediaSource)video.src=url
  else{
   const {default:Hls}=await import('hls.js/light')
   if(token!==session)return
   if(Hls.isSupported()){
    player=new Hls({maxBufferLength:12,maxMaxBufferLength:18,backBufferLength:10})
    player.on(Hls.Events.ERROR,(_,event)=>{if(event.fatal)movieError()})
    player.loadSource(url);player.attachMedia(video)
   }else if(video.canPlayType('application/vnd.apple.mpegurl'))video.src=url
   else return movieError()
  }
  await video.play()
 }catch(e){if(session===token&&e.name!=='NotAllowedError')movieError()}
}
video.addEventListener('volumechange',()=>{
 if(movie.open){prefs.volume=video.volume;sync();save()}
})
video.addEventListener('error',movieError)
movie.addEventListener('cancel',e=>{e.preventDefault();exitMovie()})
function toggleWalk(){
 show(true)
 if(app.walk.active)app.walk.exit()
 else app.walk.start()
}
const actions={
 walk(){if(!app.walk.active){guide.close();toggleWalk()}},
 pan(){guide.close();if(app.walk.active)toggleWalk();else actions.reset()},
 enter(){page('explore');app.enter();if(!visited)introduction();else $('#browse').focus({preventScroll:true})},
 home(){guide.reset();openPanel();selectedPlace=null;app.home();viewInfo();page('home');$('#enter').focus({preventScroll:true})},
 prev(){app.home(app.state.view-1);viewInfo()},
 next(){app.home(app.state.view+1);viewInfo()},
 motion(){app.state.still=!app.state.still;viewInfo()},
 spots:()=>openPanel('spots'),zones:()=>openPanel('zones'),settings:()=>{if(app.walk.active&&!panel)app.walk.pause(true);openPanel('settings')},close:()=>openPanel(),
 plus:()=>app.zoom(.74),minus:()=>app.zoom(1.35),north:()=>app.walk.active?app.walk.north():app.north(),fullscreen,
 hide:()=>show(false),show:()=>show(true),shot:()=>app.screenshot(),
 focus:()=>app.focus(app.state.selected),deselect:()=>app.select(null),
 reset(){selectedPlace=null;guide.reset();openPanel();app.select(null);app.fly(panorama)},
 defaults(){Object.assign(prefs,defaults);settingsChanged();toast('已恢复默认设置')},
 retry:()=>location.reload(),watch,exitMovie,replay(){stopMovie();watch()}
}
document.addEventListener('click',e=>{
 const btn=e.target.closest('button')
 if(btn?.dataset.action)actions[btn.dataset.action]()
 if(btn?.dataset.quality){prefs.quality=btn.dataset.quality;settingsChanged()}
})
document.addEventListener('keydown',e=>{
 if(movie.open||!app?.state.ready||app.state.mode!=='explore')return
 if(e.key==='Escape'&&panel&&!e.isComposing){openPanel();return}
 if(e.ctrlKey||e.altKey||e.metaKey||e.repeat||e.isComposing||e.target.closest?.('input,textarea,select,[contenteditable]'))return
 if(e.key==='Escape'&&document.body.dataset.info){guide.close();return}
 if(e.code==='KeyF'){guide.close();toggleWalk()}
 if(e.key==='Escape'){
  if(panel)openPanel()
  else if($('#explore').hidden)show(true)
  else app.select(null)
 }
 if(e.key.toLowerCase()==='h'&&!e.ctrlKey&&!e.metaKey)show($('#explore').hidden)
})
$('#campus').addEventListener('pointerdown',()=>{if(panel)openPanel();guide?.outside()})
sync()
try{
 app=campus($('#campus'),prefs,ui)
 app.init().catch(error)
}catch(e){error(e)}


