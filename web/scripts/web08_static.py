"""Verify files, both mount paths, batch entry points, recovery and loading failures."""
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from urllib.parse import urlsplit
import json,re,subprocess,os,time,hashlib
from collections import Counter
from playwright.sync_api import sync_playwright
out=Path('reports/web08')
out.mkdir(parents=True,exist_ok=True)
Path('.cache').mkdir(exist_ok=True)
d=Path(Path('.cache/extracted08.txt').read_text('utf8'))
site='http://127.0.0.1:4188/'
server=subprocess.Popen(['node','scripts/preview.mjs',str(d),'4188'],env=dict(os.environ,BROWSER='none'),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
time.sleep(1)
r={'paths':{},'pages':{},'negative':{}}
def save(): (out/'static.json').write_text(json.dumps(r,indent=2,ensure_ascii=False),'utf8')
def check_files():
 files=[p for p in d.rglob('*') if p.is_file()]
 r['archive_files']=len(files)
 mime={'woff2':'font/woff2','jpg':'image/jpeg','webp':'image/webp','glb':'model/gltf-binary','ktx2':'image/ktx2','json':'application/json','wasm':'application/wasm','js':'text/javascript','html':'text/html','css':'text/css','m3u8':'application/vnd.apple.mpegurl','mp4':'video/mp4','m4s':'video/iso.segment','svg':'image/svg+xml','txt':'text/plain'}
 r['extensions']=Counter(p.suffix for p in files)
 for p in files:
  ext=p.suffix[1:]
  assert ext in mime and '.env' not in p.name
  if ext in ('html','js','json','css','m3u8'):
   code=p.read_text('utf-8-sig')
   assert not re.search(r'[A-Za-z]:[\\/](?:Documents|Users|Projects)|file:///|@vite/client|localhost:(?:5173|5187)|127\.0\.0\.1:\d+',code,re.I),p.name
 for mount in ('','campus/'):
  c=Counter()
  for p in files:
   name=p.relative_to(d).as_posix()
   with urlopen(site+mount+name,timeout=30) as resp:
    assert resp.status==200 and resp.headers.get_content_type()==mime[p.suffix[1:]],name
    assert hashlib.file_digest(resp,'sha256').digest()==hashlib.sha256(p.read_bytes()).digest(),name
    c['HTTP 200 / hash / MIME']+=1
    if 'immutable' in resp.headers['Cache-Control']:
     assert name.startswith('assets/')
     c['immutable']+=1
    else:c['revalidate']+=1
  with urlopen(Request(site+mount+'data/places.json',headers={'Accept-Encoding':'gzip'})) as res:
   assert res.headers.get('Content-Encoding')=='gzip'
   etag=res.headers['ETag']
  try:
   urlopen(Request(site+mount+'data/places.json',headers={'If-None-Match':etag}))
   raise AssertionError('expected 304')
  except HTTPError as ex:assert ex.code==304
  with urlopen(Request(site+mount+'film/shot00.m4s',headers={'Range':'bytes=0-99'})) as res:
   assert res.status==206 and len(res.read())==100
  try:
   urlopen(site+mount+'absent-item.glb')
   raise AssertionError('expected 404')
  except HTTPError as ex:assert ex.code==404
  r['paths']['/'+mount]=dict(c,gzip=True,etag304=True,range206=True,missing404=True)
  print(mount,c,flush=True)
  save()
def run(name,url,full=False):
 p=b.new_page(viewport={'width':1440,'height':900},reduced_motion='reduce')
 p.set_default_timeout(35000)
 item=r['pages'][name]={'url':url,'errors':[],'warnings':[],'passed':False}
 p.on('pageerror',lambda ex:item['errors'].append(str(ex)[:250]))
 p.on('console',lambda m:item[m.type+'s'].append(m.text[:180]) if m.type in ('warning','error') else None)
 p.on('response',lambda a:item['errors'].append([a.status,a.url]) if a.status>=400 else None)
 requests=set()
 p.on('request',lambda req:requests.add(req.url))
 p.goto(url,wait_until='domcontentloaded')
 p.wait_for_function("document.body.dataset.page==='home'")
 assert p.evaluate("!window.qa && !!document.querySelector('#campus').getContext('webgl2')")
 if full:
  p.click('#watch');p.wait_for_function('document.querySelector("video").currentTime>.3')
  item['film']=p.evaluate('document.querySelector("video").currentTime')
  p.keyboard.press('Escape')
 p.click('#enter');p.click('#welcome [value=go]');p.wait_for_timeout(500)
 if full:
  p.fill('#query','敬文图书馆');p.press('#query','Enter');p.click('#navigateHere')
  p.wait_for_function('!document.querySelector("#startNav").disabled');p.click('#startNav')
  p.wait_for_function('document.body.dataset.walk==="walk"');p.wait_for_selector('#navHud:visible')
  item['navigation']=True
  assert all(x.startswith(url) for x in requests if x.startswith('http'))
 item['paths']=len(requests)
 item['passed']=not item['errors'] and not item['warnings']
 print(name,item['passed'],str(item['errors'])[:120],str(item['warnings'])[:120],flush=True)
 save();p.close()
def negative(name,pat=None):
 p=b.new_page(viewport={'width':375,'height':667},is_mobile=True,has_touch=True)
 if name=='WebGL':
  p.add_init_script("const get=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(k,...a){return k.includes('webgl')?null:get.call(this,k,...a)}")
 elif name=='offline':
  p.add_init_script("Object.defineProperty(navigator,'onLine',{value:false})")
  p.route(pat,lambda route:route.abort('internetdisconnected'))
 else:p.route(pat,lambda route:route.fulfill(status=404,body='unavailable'))
 p.goto(site+'campus/',wait_until='domcontentloaded')
 p.wait_for_selector('#error:visible',timeout=12000)
 msg=p.inner_text('#error')
 assert p.is_visible('[data-action=retry]') and '127.0.0.1' not in msg
 r['negative'][name]=msg
 p.screenshot(path=out/('error-'+name+'.png'))
 save();p.close()
try:
 check_files()
 with sync_playwright() as pw:
  b=pw.chromium.launch(channel='chrome',args=['--use-angle=d3d11','--enable-gpu'])
  run('start.bat','http://127.0.0.1:5173/')
  run('preview.bat','http://127.0.0.1:4173/')
  run('extracted root',site,True)
  run('extracted subpath',site+'campus/',True)
  negative('WebGL')
  negative('offline','**/data/campus_manifest.json')
  negative('bootstrap','**/assets/index-*.js')
  negative('resource','**/models/terrain/*.glb')
  b.close()
 assert all(v['passed'] for v in r['pages'].values())
finally:
 save();server.terminate();server.wait()
