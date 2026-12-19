"""Exercise first paint and background recovery against the current production build."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


dist = Path(__file__).resolve().parents[1] / 'dist'
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(dist)))
Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/?qa'
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome', args=['--enable-gpu', '--use-angle=d3d11'])
    page = browser.new_page(is_mobile=True, has_touch=True, reduced_motion='reduce',
                            viewport={'width': 420, 'height': 933})
    page.set_default_timeout(18000)
    page.add_init_script("""
        localStorage.setItem('cloud-jsnu.intro.v1','seen')
        if(!localStorage.getItem('cloud-jsnu.preferences.v2')) localStorage.setItem('cloud-jsnu.preferences.v2','{"quality":"low"}')
        window.early=[]
        const fetchOriginal=window.fetch
        window.fetch=(input,...args)=>{
            const path=new URL(input.url||input,location.href).pathname
            if(!window.qa?.state.ready && path.endsWith('.glb')) early.push(path)
            return fetchOriginal(input,...args)
        }
    """)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    attempts = {}
    def fail(route):
        path = route.request.url.split('/')[-1]
        attempts[path] = attempts.get(path, 0)+1
        route.abort('connectionreset')

    def open_campus():
        page.goto(url)
        page.wait_for_function("window.qa?.state.ready || !document.querySelector('#error').hidden")
        assert page.is_hidden('#error'), (attempts, page.inner_text('#error'))
        page.tap('#enter')
        page.wait_for_function("!qa.moving")

    patterns = ['**/water/F01.glb', '**/buildings/F01_L2.glb', '**/data/vegetation_F02.json']
    for pattern in patterns:
        page.route(pattern, fail)
    open_campus()
    early = page.evaluate('early')
    assert '/models/terrain/campus_L2.glb' in early
    assert any('/buildings/' in path for path in early)
    assert all(path.endswith('_L2.glb') and path.split('/')[2] in ('buildings','landmarks','terrain') for path in early), early
    page.wait_for_function("qa.display.has('F01landmarks') && qa.display.has('F08roads') && !qa.state.busy")
    assert all(attempts.get(p.split('/')[-1],0)>=3 for p in patterns), attempts
    assert page.evaluate("!qa.display.has('F01buildings') && !qa.display.has('F01water')")
    page.evaluate("window.before=qa.pose(); window.baseTerrain=qa.display.get('terrain')")
    for pattern in patterns:
        page.unroute(pattern)
    page.evaluate("window.dispatchEvent(new Event('online'))")
    page.wait_for_function("qa.display.has('F01buildings') && qa.display.has('F01water') && qa.state.instances===10655",timeout=6500)
    assert page.evaluate("qa.display.get('terrain')===baseTerrain && qa.pose().flat().every((n,i)=>Math.abs(n-before.flat()[i])<0.01)")
    assert page.text_content('#percent')=='100%'
    assert page.evaluate("qa.display.size===31 && new Set(qa.display.values()).size===31")
    print('Mobile partial entry, staged requests and online recovery passed', flush=True)

    attempts.clear()
    page.route('**/water/F01.glb',fail,times=3)
    page.route('**/terrain/campus_L2.glb',fail,times=3)
    open_campus()
    page.wait_for_function("qa.display.has('F01water') && qa.state.terrain===2 && !qa.state.busy",timeout=25000)
    assert attempts=={'campus_L2.glb':3,'F01.glb':3}, attempts
    assert page.is_hidden('#error') and not errors, errors
    assert page.evaluate("performance.getEntriesByType('resource').filter(r=>r.name.endsWith('/roads/F02.glb')).length===1")
    print('Terrain fallback and automatic recovery without interaction passed', flush=True)
    page.evaluate("qa.walk.start()")
    page.wait_for_function("qa.walk.phase==='walk'")
    page.evaluate("qa.walk.exit()")
    page.wait_for_function("qa.walk.phase==='idle'")
    print('Walking after recovery passed', flush=True)

    # Keep a low-detail file pending until its high-detail replacement is visible.
    held = []
    page.evaluate("localStorage.setItem('cloud-jsnu.preferences.v2',JSON.stringify({quality:'high'}))")
    page.route('**/buildings/F01_L2.glb',lambda route: held.append(route))
    page.reload(wait_until='domcontentloaded')
    page.wait_for_function('window.qa?.state.ready && qa.state.levels.F01===0')
    assert len(held)==1
    page.evaluate("window.closeUp=qa.display.get('F01buildings')")
    held.pop().continue_()
    page.wait_for_function("performance.getEntriesByType('resource').some(e=>e.name.endsWith('/buildings/F01_L2.glb'))")
    page.wait_for_function("!qa.state.busy")
    assert page.evaluate("qa.display.get('F01buildings')===closeUp && closeUp.parent===qa.scene")
    print('Late base model preserved high-detail view', flush=True)
    page.unroute('**/buildings/F01_L2.glb')
    page.tap('#enter')
    page.wait_for_function('!qa.moving && !qa.state.busy')
    page.route('**/landmarks/F02_L0.glb',fail,times=3)
    page.evaluate("""async ()=>{
        window.originalBuilding=qa.display.get('F02buildings')
        window.farView=qa.pose()
        qa.setPose([[-83,90,-160],[-83,7,-210]])
        await qa.update()
    }""")
    page.wait_for_function("!qa.state.busy")
    assert page.evaluate("qa.display.get('F02buildings')!==originalBuilding")
    page.evaluate("async ()=>{qa.setPose(farView);await qa.update()}")
    page.wait_for_function("!qa.state.busy")
    assert page.evaluate("qa.display.get('F02buildings')===originalBuilding")
    print('Partial detail upgrade reverted on zoom out')
    page.route('**/terrain/*.glb', fail)
    page.reload()
    page.wait_for_selector('#error')
    assert page.is_visible('[data-action=retry]') and not errors, errors
    print('Missing all terrain still offers manual retry')
    browser.close()
server.shutdown()
