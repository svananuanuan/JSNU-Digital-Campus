"""Run against a local Vite server with Python Playwright and Chrome."""
import sys
from playwright.sync_api import sync_playwright

url = (sys.argv[1] if len(sys.argv)>1 else 'http://localhost:5291') + '/?qa'
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome', args=['--enable-gpu','--use-angle=d3d11'])
    page = browser.new_page(viewport={'width':800,'height':600}, reduced_motion='reduce')
    page.add_init_script("""localStorage.setItem('cloud-jsnu.intro.v1','seen');localStorage.setItem('cloud-jsnu.preferences.v2',JSON.stringify({quality:'high'}))""")
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    failures = []
    def reject(route):
        failures.append(route.request.url)
        route.fulfill(status=503,body='temporary failure')
    terrain = '**/terrain/campus_L0.glb'
    manifest = '**/data/campus_manifest.json'
    page.route(terrain, reject)
    page.goto(url)
    page.wait_for_function('window.qa?.state.ready')
    page.click('#enter')
    page.wait_for_function('!qa.moving && !qa.state.busy')
    page.evaluate("""async () => {
        window.previousTerrain = qa.display.get('terrain')
        qa.setPose([[-74,100,60],[-74,0,0]])
        await qa.update()
    }""")
    page.wait_for_function('!qa.state.busy')
    assert failures and page.is_hidden('#error'), failures
    assert len(failures)==3, failures
    assert page.evaluate("qa.display.get('terrain')===previousTerrain && previousTerrain.parent===qa.scene")
    page.click('[data-action=minus]',timeout=3000)
    page.unroute(terrain)
    failures.clear()
    page.route(manifest,reject)
    page.reload()
    page.wait_for_selector('#error')
    assert len(failures)==3 and '503' in page.inner_text('#error')
    page.unroute(manifest)
    failures.clear()
    page.route(manifest,reject,times=1)
    textures = []
    def texture(route):
        textures.append(route.request.url)
        if len(textures)==1:
            route.abort()
        else:
            route.continue_()
    page.route('**/terrain_ORM.ktx2',texture)
    page.click('[data-action=retry]')
    page.wait_for_function('window.qa?.state.ready')
    assert len(failures)==1 and page.is_hidden('#error') and not errors, errors
    assert len(textures)==2, textures
    browser.close()
    print('Resource recovery passed')
