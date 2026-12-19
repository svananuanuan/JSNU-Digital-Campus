import {createElement,CloudSun,Sun,Sunrise,Sunset,MoonStar,Cloudy,CloudRain,CloudFog,Play,Pause,SkipBack,SkipForward,X,Compass,ChevronRight,RotateCcw,Clock3} from 'lucide'
import {routes} from './tour.js'
import './environment.css'

const $=id=>document.getElementById(id)
const preset=[['清晨',6.6,Sunrise],['白天',12,Sun],['黄昏',18.4,Sunset],['夜晚',21,MoonStar]]
const weather=[['晴天','clear',Sun],['多云','cloud',Cloudy],['小雨','rain',CloudRain],['雾天','fog',CloudFog]]
const speeds=[.5,1,2,4]
const options=speeds.map(n=>'<option value="'+n+'" '+(n===1?'selected':'')+'>'+n+'×</option>').join('')
const icon=(id,shape)=>$(id).replaceChildren(createElement(shape))
const label=(b,text)=>{b.title=text;b.setAttribute('aria-label',text)}
function choices(id,items){
 for(const [name,value,shape] of items){
  const b=document.createElement('button')
  b.dataset.value=value;b.append(createElement(shape),name)
  $(id).append(b)
 }
}
function format(h){
 const m=Math.round(h*60)%1440
 return [Math.floor(m/60),m%60].map(n=>String(n).padStart(2,'0')).join(':')
}
export function environment(app,places,openPanel){
 const {climate,tour,walk}=app,{state}=climate,s=tour.status
 $('explore').insertAdjacentHTML('beforeend',`
  <nav id="scenic" class="glass" aria-label="环境与巡游">
   <button id="environmentBtn" aria-controls="environment" title="环境"><i id="weatherIcon"></i><span>环境</span></button>
   <button id="tourBtn" aria-controls="tourMenu" title="自动巡游"><i id="tourIcon"></i><span>自动巡游</span></button>
  </nav>
  <aside class="glass scenicPanel" id="environment" hidden>
   <div class="panel-head"><h2>校园环境</h2><button title="关闭环境面板" data-action="close" id="closeEnvironment"></button></div>
   <div class="climateRow"><b><i id="clockIcon"></i>校园时间</b><output id="campusTime" for="hour"></output></div>
   <input id="hour" type="range" aria-label="校园时间" min="0" max="1439" step="1">
   <div class="choice" id="dayparts"></div>
   <div class="climateRow cycleRow"><button id="cycle"></button><select id="dayRate" aria-label="昼夜循环速度">${options}</select></div>
   <h3>天气</h3><div class="choice" id="weather"></div>
   <label class="climateRow effects">环境动态效果<input id="effects" type="checkbox" role="switch" checked></label>
  </aside>
  <aside class="glass scenicPanel" id="tourMenu" hidden>
   <div class="panel-head"><h2>自动巡游</h2><button title="关闭巡游面板" data-action="close" id="closeTours"></button></div>
   <div id="routes"></div>
  </aside>
  <aside id="tourBar" class="glass" hidden>
   <div class="tourHeading"><span id="tourName"></span><span id="stationNum"></span></div>
   <strong id="station"></strong><p id="stationInfo"></p>
   <div id="tourTrack"><div></div></div>
   <div class="transport">
    <button id="tourPrev" title="上一站"></button><button id="tourPlay"></button><button id="tourNext" title="下一站"></button>
    <select id="tourRate" aria-label="巡游速度">${options}</select>
    <button id="tourExit" title="退出巡游"><i id="exitIcon"></i>退出</button>
   </div>
  </aside>`)
 for(const [id,shape] of Object.entries({weatherIcon:CloudSun,tourIcon:Compass,clockIcon:Clock3,closeEnvironment:X,closeTours:X,tourPrev:SkipBack,tourNext:SkipForward,exitIcon:X}))icon(id,shape)
 choices('dayparts',preset);choices('weather',weather)
 function sync(){
  const time=format(state.cycle?state.hour:state.time)
  $('campusTime').textContent=time
  if(document.activeElement!==$('hour')||state.cycle)$('hour').value=Math.round(state.time*60)%1440
  for(const b of $('dayparts').children)b.setAttribute('aria-pressed',String(!state.cycle&&+b.dataset.value===state.time))
  for(const b of $('weather').children)b.setAttribute('aria-pressed',String(b.dataset.value===state.weather))
  $('cycle').replaceChildren(createElement(state.cycle?Pause:Play),state.cycle?'暂停循环':'自动昼夜循环')
  $('cycle').setAttribute('aria-pressed',String(state.cycle))
  $('effects').checked=state.effects;$('dayRate').value=state.rate
 }
 function toggle(panel){
  if(walk.phase==='walk'&&!walk.paused)walk.pause(true)
  openPanel(panel);sync()
 }
 $('environmentBtn').onclick=()=>toggle('environment')
 $('tourBtn').onclick=()=>{if(!walk.active)toggle('tourMenu')}
 $('hour').oninput=e=>{climate.setHour(+e.target.value/60);sync()}
 $('cycle').onclick=()=>{
  if(state.cycle)climate.setHour(state.hour)
  else state.cycle=true
  sync()
 }
 $('dayRate').onchange=e=>state.rate=+e.target.value
 $('effects').onchange=e=>state.effects=e.target.checked
 $('dayparts').onclick=e=>{
  const b=e.target.closest('button')
  if(b){climate.setHour(+b.dataset.value);sync()}
 }
 $('weather').onclick=e=>{
  const b=e.target.closest('button')
  if(b){state.weather=b.dataset.value;sync()}
 }
 function bar(){
  const route=routes[s.route]
  $('station').textContent=s.stop.name
  $('stationInfo').textContent=s.stop.note
  $('tourName').textContent=route.name
  $('stationNum').textContent=s.finished?'巡游结束':(s.index+1)+' / '+route.stops.length
  $('tourPrev').disabled=s.index===0;$('tourNext').disabled=s.index===route.stops.length-1
  icon('tourPlay',s.finished?RotateCcw:s.paused?Play:Pause)
  label($('tourPlay'),s.finished?'重新播放':s.paused?'继续巡游':'暂停巡游')
  $('tourRate').value=s.rate
 }
 routes.forEach((route,i)=>{
  const b=document.createElement('button'),description=document.createElement('span')
  b.dataset.tour=i
  const preview=new Image()
  preview.src=import.meta.env.BASE_URL+'views/'+['F06','T02','F17','L01'][i]+'.jpg'
  preview.alt='';preview.loading='lazy'
  const sub=document.createElement('small')
  sub.textContent=route.stops.length+' 站 · '+['全景俯瞰与西教','钟楼与敬文图书馆','艺术院落与玉泉河','自动切换至夜晚'][i]
  description.append(route.name,sub)
  b.append(preview,description,createElement(ChevronRight))
  b.onclick=()=>{
   if(walk.active||s.active)return
   openPanel();tour.start(i,places)
   if(!s.active)return
   document.body.classList.add('touring')
   $('tourBar').hidden=false;bar();$('tourPlay').focus()
  }
  $('routes').append(b)
 })
 function exit(){
  tour.exit();document.body.classList.remove('touring')
  $('tourBar').hidden=true;sync()
 }
 $('tourPlay').onclick=()=>{tour.toggle();bar()}
 $('tourNext').onclick=()=>{tour.skip(1);bar()}
 $('tourPrev').onclick=()=>{tour.skip(-1);bar()}
 $('tourExit').onclick=exit
 $('tourRate').onchange=e=>s.rate=+e.target.value
 window.addEventListener('keydown',e=>{
  if(!s.active)return
  e.stopPropagation()
  if(e.key==='Escape'){exit();return}
  if(e.target instanceof HTMLSelectElement)return
  if(e.code==='Space'){e.preventDefault();if(!e.repeat)tour.toggle()}
  if(e.code==='ArrowLeft')tour.skip(-1)
  if(e.code==='ArrowRight')tour.skip(1)
  bar()
 },true)
 let prev='',last=0
 return now=>{
  if(s.active){
   const key=[s.index,s.paused,s.finished].join()
   if(key!==prev){bar();prev=key}
   $('tourTrack').firstElementChild.style.transform='scaleX('+s.progress+')'
  }
  if(!$('environment').hidden&&state.cycle&&now-last>100){
   last=now
   $('campusTime').textContent=format(state.hour)
   $('hour').value=Math.round(state.time*60)%1440
  }
 }
}
