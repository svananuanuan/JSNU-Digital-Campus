const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),{pathToFileURL}=require('url')
const tmp=path.join(process.env.TEMP,'QS061'),items=JSON.parse(fs.readFileSync(path.join(tmp,'pairs.json'),'utf8'))
const base=path.resolve('08_Renders/TASK06_1'),d=path.join(base,'VR_Comparison'),tmpfile=path.join(tmp,'board.html')
;(async()=>{const b=await chromium.launch({channel:'chrome',headless:true})
try{
const p=await b.newPage({viewport:{width:2784,height:1080}})
for(let item of items){
const {n,title,key,file,ids,note,scene,heading,pitch,fov,lens,frame}=item
const l=pathToFileURL(path.resolve('00_Reference/TASK06_1_VR/Quanshan/'+key+'.jpg')),r=pathToFileURL(path.join(base,'Final',file))
let html=`<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box}body{margin:0;padding:0 40px;background:#101f25;color:#f3f1e9;font:26px "Microsoft YaHei",sans-serif}
header,section,footer{display:flex;align-items:center;justify-content:space-between}header{height:115px}b{font-size:44px;letter-spacing:2px}span{color:#6ad4b8;font:600 25px Arial;letter-spacing:2px}em{font:27px Arial;color:#aec2c6;margin-left:25px}
aside{width:1344px}section{height:69px;border-top:1px solid #4c6268}
img{display:block;width:1344px;height:756px}footer{height:135px;line-height:1.5;font-size:27px}small{color:#aec2c6;font-size:22px}u{display:inline-block;width:4px;height:29px;background:#6ad4b8;vertical-align:middle;margin-right:18px}i{font:600 38px Arial;color:#6ad4b8;margin-right:30px}
</style><header><div><i>${n}</i><b>${title}</b><em>${ids}</em></div><span>JSNU　 /　 QUANSHAN　　 06.1</span></header>
<main style="display:flex;gap:16px"><aside><section><div><u></u>VR 实景　${key}</div><small>场景 ${scene}　·　水平 ${heading}°　俯角 ${pitch}°　视场 ${fov}°</small></section><img src="${l}"></aside><aside><section><div><u></u>Blender　／　Cycles</div><small>DAY　·　第 ${frame} 帧　·　水平视场 ${lens}°　·　估算机位</small></section><img src="${r}"></aside></main>
<footer><div>${note}</div><small>左图　李忠（江苏师大未来技术学院）　／　720云　·　建模参考</small></footer>`
fs.writeFileSync(tmpfile,html)
await p.goto(pathToFileURL(tmpfile).href);await p.evaluate(()=>Promise.all([...document.images].map(im=>im.decode())))
await p.screenshot({path:path.join(d,file.replace('.png','.jpg')),quality:94})
}
let links=items.map(t=>`<article id="p${t.n}"><a href="${t.file.replace('.png','.jpg')}"><img loading=lazy width="100%" src="${t.file.replace('.png','.jpg')}"></a><p>${t.n}　${t.title}　　 <a href="../../../../00_Reference/TASK06_1_VR/Quanshan/${t.key}.jpg">原截图</a>　 <a href="../Final/${t.file}">原渲染</a>　 <a href="${t.source}">720 云</a></p></article>`.replace('../../../../','../../../')).join('')
fs.writeFileSync(path.join(d,'index.html'),`<!doctype html><meta charset=utf-8><title>泉山校区 · 16 组对照</title><style>body{background:#0b161a;color:white;font:17px system-ui;margin:3vw}a{color:#74d6bc}article{margin:0 auto 4vw;max-width:1750px}img{aspect-ratio:2784/1080}</style><h1>泉山校区　实景与模型对照</h1><p>点击图像查看全尺寸。视角采用目视配准，角度以各全景的局部方向为准。</p>${links}`)
await p.goto(pathToFileURL(path.join(d,'index.html')).href);console.log(await p.locator("article").count())
}finally{await b.close()}})()
