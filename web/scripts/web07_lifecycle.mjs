// Chrome's native page visibility, outside Playwright's forced foreground mode.
import {spawn} from 'node:child_process'
import {setTimeout as sleep} from 'node:timers/promises'
import {writeFileSync,mkdtempSync} from 'node:fs'
import assert from 'node:assert/strict'
import {resolve} from 'node:path'
import {qualityController} from '../src/quality.js'

const result={events:[],auto:[]}
globalThis.matchMedia=()=>({matches:false})
Object.defineProperty(globalThis,'navigator',{value:{hardwareConcurrency:8,deviceMemory:8}})
globalThis.innerWidth=1440
const prefs={quality:'auto'}
let now=0
const q=qualityController(prefs,()=>result.auto.push([+now.toFixed(2),q.get()]))
function run(fps,seconds){for(let i=0;i<fps*seconds;i++){now+=1/fps;q.observe(1/fps)}}
run(20,37);run(60,54)
assert.deepEqual(result.auto.map(a=>a[1]),[1,0,1,2])
prefs.quality='high';q.reset();run(15,60);assert.equal(q.get(),2)
const chrome=spawn(process.env.CHROME||'C:/Program Files/Google/Chrome/Application/chrome.exe',[
 '--user-data-dir='+mkdtempSync(resolve('.cache/hidden-')),'--headless=new','--remote-debugging-port=0',
 '--no-first-run','--enable-gpu','--use-angle=d3d11','about:blank'],{windowsHide:true})
const timeout=setTimeout(()=>{chrome.kill();process.exit(1)},60000)
try{
 const port=await new Promise(ok=>chrome.stderr.on('data',s=>{
  const match=/DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)/.exec(s)
  if(match)ok(match[1])
 }))
 const pages=await (await fetch('http://127.0.0.1:'+port+'/json/list')).json()
 const ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl)
 await new Promise(ok=>{ws.onopen=ok})
 let id=0
 const pending=new Map()
 ws.onmessage=({data})=>{const msg=JSON.parse(data);pending.get(msg.id)?.(msg);pending.delete(msg.id)}
 function send(method,params={}){
  return new Promise((ok,fail)=>{
   pending.set(++id,msg=>msg.error?fail(Error(msg.error.message)):ok(msg.result))
   ws.send(JSON.stringify({id,method,params}))
  })
 }
 async function ev(expression){
  const res=await send('Runtime.evaluate',{expression,returnByValue:true})
  if(res.exceptionDetails)throw Error(res.exceptionDetails.exception?.description)
  return res.result.value
 }
 async function until(expression){while(!await ev(expression))await sleep(120)}
 await send('Page.enable')
 await send('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:5})
 await send('Emulation.setDeviceMetricsOverride',{mobile:true,width:390,height:844,deviceScaleFactor:2})
 await send('Page.navigate',{url:'http://127.0.0.1:5187/campus/?qa'})
 await until('window.qa?.state.ready')
 await ev('enter.click()');await until('!qa.moving&&!qa.state.busy')
 await ev('walkMode.click()');await until('qa.walk.phase==="walk"&&!qa.state.busy')
 await ev('window.events=[]; document.addEventListener("visibilitychange",()=>events.push([document.visibilityState,qa.state.frames]))')
 await send('Page.setWebLifecycleState',{state:'frozen'})
 await sleep(850)
 await send('Page.setWebLifecycleState',{state:'active'})
 await sleep(500)
 if(await ev('document.hidden')){
  const other=await send('Target.createTarget',{url:'about:blank'})
  await send('Page.bringToFront')
  await send('Target.closeTarget',other)
 }
 await sleep(800)
 Object.assign(result,await ev('({events,frames:qa.state.frames,paused:qa.walk.paused,visible:!document.hidden})'))
 console.log(result)
 ws.close()
 assert(result.visible&&result.paused&&result.events[0][0]==='hidden'&&result.events[1][0]==='visible')
 assert(result.events[0][1]===result.events[1][1]&&result.frames>result.events[1][1])
 writeFileSync('reports/web07/lifecycle.json',JSON.stringify(result,null,2))
}finally{clearTimeout(timeout);chrome.kill()}
