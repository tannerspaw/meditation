"""Exercise the actual APK page with a simulated Android viewport and no network."""
from pathlib import Path
from shutil import which
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import os, subprocess, sys
from playwright.sync_api import sync_playwright

kit=Path('.agents/skills/purrvana-character/scripts')
with TemporaryDirectory() as tmp, ZipFile('build/Purrvana.apk') as apk, sync_playwright() as pw:
    model=Path(tmp)/'Maple.glb'
    subprocess.run([sys.executable,'-B',kit/'maple.py',model],check=True)
    subprocess.run([sys.executable,kit/'check.py',model],check=True)
    browser=pw.chromium.launch(executable_path=which('chromium'),args=['--enable-unsafe-swiftshader','--mute-audio'])
    page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    url='https://appassets.androidplatform.net/Purrvana.html'
    page.route('**/*',lambda r:r.fulfill(body=apk.read('assets/Purrvana.html'),content_type='text/html; charset=utf-8') if r.request.url==url else r.abort())
    page.set_default_timeout(90000)
    page.goto(url)
    page.wait_for_selector('#dawn',state='hidden')
    def capture(name):
        if 'AVATAR_PREVIEW' in os.environ:
            page.wait_for_timeout(700)
            page.screenshot(path=Path(os.environ['AVATAR_PREVIEW'])/(name+'.png'))
    def settings():
        page.tap('#preferencesButton')
        page.wait_for_selector('#importAvatar:enabled')
    settings()
    link=page.locator('#authorProfile')
    assert link.get_attribute('href')=='https://github.com/tannerspaw'
    assert link.get_attribute('target')=='_self'  # native navigation delegate opens the browser
    page.set_input_files('#avatarFile',model)
    page.wait_for_function('!!avatars.root() && !preferences.open')
    assert page.evaluate('!boy.visible&&!tail.visible&&!tip.visible')
    capture('Maple-Home')
    settings()
    capture('Maple-Settings')
    page.tap('#preferences .cross')
    page.tap('#openGuide')
    assert page.inner_text('#breathTitle')=='Breathe with Maple'
    page.tap('#startGuide')
    capture('Maple-Breathe')
    page.tap('#orb')
    page.wait_for_function('!playing')
    page.tap('#orb')
    page.tap('#endGuide')
    page.reload()
    page.wait_for_function("!!avatars.root() && !document.querySelector('#dawn')")
    settings()
    page.set_input_files('#avatarFile',{'name':'invalid.glb','mimeType':'model/gltf-binary','buffer':b'bad'})
    page.wait_for_function("!importAvatar.disabled && avatarStatus.textContent.includes('binary')")
    assert page.evaluate('!!avatars.root()')
    page.locator('.avatarRow button').first.tap()
    page.wait_for_function('boy.visible && !avatars.root()')
    settings()
    page.tap('.avatarRemove')
    page.tap('.avatarRemove')
    page.wait_for_function("!document.querySelector('.avatarRemove')")
    assert not errors,errors
    print('Import, timer, pause/resume, restore, invalid file, switch and removal passed.')
    browser.close()
