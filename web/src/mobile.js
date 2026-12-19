import {createElement,Ellipsis,ChevronDown,ChevronUp} from 'lucide'

// Mount once alongside the directory and navigation. Drawers share one open
// state and never create a second copy of an existing tool or form control.
export function mobile(){
 const $=id=>document.getElementById(id)
 const tools=document.querySelector('.tools')
 const more=document.createElement('button')
 more.id='moreTools';more.title='更多工具';more.setAttribute('aria-label',more.title)
 more.append(createElement(Ellipsis));tools.append(more)
 function expand(value){
  tools.classList.toggle('expanded',value)
  more.setAttribute('aria-expanded',String(value))
 }
 expand(false)
 more.onclick=()=>expand(!tools.classList.contains('expanded'))
 document.addEventListener('pointerdown',e=>{
  if(!more.contains(e.target)&&!tools.contains(e.target))expand(false)
 },true)
 tools.addEventListener('click',e=>{if(!more.contains(e.target))expand(false)})
 const small=matchMedia('(max-width:720px), (pointer:coarse) and (max-width:1024px)')
 for(const id of ['drawer','directory','settings','environment','tourMenu']){
  const panel=$(id),head=panel.querySelector('.panel-head')
  const fold=document.createElement('button')
  fold.className='sheetToggle'
  head.insertBefore(fold,head.lastElementChild)
  function collapse(value){
   panel.classList.toggle('collapsed',value)
   fold.replaceChildren(createElement(value?ChevronUp:ChevronDown))
   fold.title=value?'展开面板':'收起面板'
   fold.setAttribute('aria-label',fold.title)
   fold.setAttribute('aria-expanded',String(!value))
   if(value)panel.scrollTop=0
  }
  collapse(false)
  fold.onclick=()=>collapse(!panel.classList.contains('collapsed'))
  let pointer=-1,start=0
  head.addEventListener('pointerdown',e=>{
   if(!small.matches||e.target.closest('button')||pointer!==-1)return
   pointer=e.pointerId;start=e.clientY;head.setPointerCapture(pointer)
  })
  head.addEventListener('pointerup',e=>{
   if(e.pointerId!==pointer)return
   pointer=-1
   if(Math.abs(e.clientY-start)>32)collapse(e.clientY>start)
  })
  head.addEventListener('lostpointercapture',()=>pointer=-1)
  new MutationObserver(()=>{if(panel.hidden)collapse(false)}).observe(panel,{attributes:true,attributeFilter:['hidden']})
 }
 const vv=window.visualViewport
 function viewport(){
  const keyboard=vv&&document.activeElement?.matches('input[type="search"],input:not([type]),textarea')
  const inset=keyboard?Math.max(0,innerHeight-vv.height-vv.offsetTop):0
  document.documentElement.style.setProperty('--keyboard',inset+'px')
  document.body.classList.toggle('typing',!!keyboard)
 }
 vv?.addEventListener('resize',viewport)
 vv?.addEventListener('scroll',viewport)
 document.addEventListener('focusin',viewport)
 document.addEventListener('focusout',()=>requestAnimationFrame(viewport))
 window.addEventListener('resize',()=>{expand(false);viewport()})
 document.addEventListener('keydown',e=>{
  if(e.key==='Escape')expand(false)
 })
 // Prevent native page gestures only on the canvases and virtual controls.
 for(const el of [$('campus'),$('mapCanvas'),$('stick'),$('sprint')]){
  el.addEventListener('contextmenu',e=>{if(small.matches)e.preventDefault()})
  el.addEventListener('gesturestart',e=>e.preventDefault(),{passive:false})
 }
 viewport()
}
