"""Exercise the packaged app assets in mobile Chromium, without external requests."""
from shutil import which
from zipfile import ZipFile
from playwright.sync_api import sync_playwright

with ZipFile('build/Purrvana.apk') as apk, sync_playwright() as p:
    browser = p.chromium.launch(executable_path=which('chromium'),args=['--enable-unsafe-swiftshader'])
    page = browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
    page.set_default_timeout(60000)
    errors, loads = [], []
    page.on('pageerror',lambda e:errors.append(str(e)))
    def serve(route):
        name = route.request.url.split('/')[-1]
        if name not in ('Purrvana.html','loop.ogg'):
            return route.abort()
        loads.append(name)
        route.fulfill(body=apk.read('assets/'+name),content_type='text/html; charset=utf-8' if name.endswith('html') else 'audio/ogg')
    page.route('**/*',serve)
    page.goto('https://appassets.androidplatform.net/Purrvana.html')
    page.wait_for_selector('#dawn',state='hidden')
    assert loads == ['Purrvana.html']
    print('Scene',page.evaluate('R.info.render'))
    assert page.evaluate('R.info.render.calls < 210 && R.info.render.triangles < 330000')
    page.evaluate('window.firstTail=tail.geometry;play.click()')
    page.wait_for_function('performance.now()>settleUntil+300 && !dirty')
    before = page.evaluate('R.info.render.frame')
    page.wait_for_timeout(500)
    assert page.evaluate('R.info.render.frame') == before
    page.evaluate('near.click()')
    page.wait_for_function('Math.abs(dist-2.42)<0.02')
    page.evaluate('home.click();play.click()')
    page.wait_for_function('Math.abs(dist-5.88)<0.02')
    assert page.evaluate('firstTail===tail.geometry')
    page.evaluate('sound.click()')
    page.wait_for_function('localSong.duration>0')
    page.evaluate('toggleMusic.click()')
    page.wait_for_function('streaming')
    page.evaluate('localSong.currentTime=30')
    page.wait_for_function('localSong.currentTime>=30')
    page.evaluate('toggleMusic.click();player.close();sound.click()')
    assert loads.count('loop.ogg') == 1
    assert not errors,errors
    print('Pause, resume, camera, tail reuse and deferred offline playback passed')
