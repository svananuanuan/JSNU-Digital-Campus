// Local static preview. Serve exactly the production files at both supported paths.
import http from 'node:http'
import {readFile,stat} from 'node:fs/promises'
import {resolve,extname,sep} from 'node:path'
import {gzipSync} from 'node:zlib'
import {spawn} from 'node:child_process'

const base=resolve(process.argv[2]||'dist')
const port=Number(process.argv[3]||4173)
const host='127.0.0.1',url='http://'+host+':'+port+'/'
const mime={html:'text/html; charset=utf-8',css:'text/css; charset=utf-8',js:'text/javascript; charset=utf-8',
 json:'application/json',svg:'image/svg+xml',jpg:'image/jpeg',webp:'image/webp',woff2:'font/woff2',
 glb:'model/gltf-binary',ktx2:'image/ktx2',m3u8:'application/vnd.apple.mpegurl',m4s:'video/iso.segment',
 mp4:'video/mp4',wasm:'application/wasm',txt:'text/plain; charset=utf-8'}
await stat(resolve(base,'index.html'))
const server=http.createServer(async(req,res)=>{
 try {
  if(!['GET','HEAD'].includes(req.method)){res.writeHead(405).end();return}
  let path=decodeURIComponent(new URL(req.url,url).pathname)
  if(path==='/campus'){res.writeHead(301,{Location:'/campus/'}).end();return}
  if(path.startsWith('/campus/'))path=path.slice(7)
  const file=resolve(base,'.'+(path==='/'?'/index.html':path)),ext=extname(file).slice(1)
  if(!file.startsWith(base+sep)||!Object.hasOwn(mime,ext))throw Error()
  const {size,mtimeMs}=await stat(file)
  const immutable=/^\/assets\/[^/]+-[\w-]{8}\./.test(path)
  const tag='W/"'+size+'-'+Math.floor(mtimeMs)+'"'
  res.setHeader('Content-Type',mime[ext])
  res.setHeader('Cache-Control',immutable?'public, max-age=31536000, immutable':'no-cache')
  res.setHeader('ETag',tag)
  res.setHeader('Vary','Accept-Encoding')
  if(req.headers['if-none-match']===tag){res.writeHead(304).end();return}
  let data=await readFile(file)
  const range=/^bytes=(\d+)-(\d*)$/.exec(req.headers.range)
  if(range){
   const start=Number(range[1]),end=Math.min(Number(range[2]||size-1),size-1)
   if(start>end){res.writeHead(416,{'Content-Range':'bytes */'+size}).end();return}
   res.statusCode=206
   res.setHeader('Content-Range','bytes '+start+'-'+end+'/'+size)
   data=data.subarray(start,end+1)
  }else if(['json','js','css','html','svg','wasm','m3u8'].includes(ext)&&/\bgzip\b/.test(req.headers['accept-encoding'])){
   res.setHeader('Content-Encoding','gzip')
   data=gzipSync(data,{level:4})
  }
  res.setHeader('Content-Length',data.length)
  res.setHeader('Accept-Ranges','bytes')
  res.end(req.method==='HEAD'?undefined:data)
 }catch{res.writeHead(404).end()}
})
function open(){
 console.log('CLOUD JSNU  '+url)
 if(process.platform==='win32'&&process.env.BROWSER!=='none')
  spawn('explorer.exe',[url],{windowsHide:true,stdio:'ignore'}).unref()
}
server.on('error',async err=>{
 if(err.code==='EADDRINUSE'){
  const page=await fetch(url,{signal:AbortSignal.timeout(2000)})
  if((await page.text()).includes('云上师大 · CLOUD JSNU'))return open()
 }
 throw err
})
server.listen(port,host,open)
