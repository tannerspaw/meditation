"""Check the real audio element, session clock and animation on toolbar pause."""
from shutil import which
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which('chromium'),
                                 args=['--enable-unsafe-swiftshader', '--mute-audio'])
    page = browser.new_page(viewport={'width':390,'height':844}, reduced_motion='reduce')
    page.set_default_timeout(90000)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.route('http://localhost/', lambda r: r.fulfill(path='Purrvana.html', content_type='text/html'))
    page.goto('http://localhost/')
    page.wait_for_selector('#dawn', state='hidden')
    page.evaluate('R.render=()=>{}')
    page.click('#sound')
    page.click('#toggleMusic')
    page.wait_for_function('streaming && localSong.currentTime>0')
    page.click('#collapseMusic')
    page.click('#openGuide')
    page.click('#startGuide')
    page.wait_for_function("elapsedTime.textContent!=='00:00'")
    page.click('#play')
    page.wait_for_function('!playing && localSong.paused && !streaming')
    snapshot = '[time, localSong.currentTime, elapsedTime.textContent, seconds.textContent]'
    paused = page.evaluate(snapshot)
    page.wait_for_timeout(1200)
    assert page.evaluate(snapshot) == paused
    page.click('#play')
    page.wait_for_function('([t,s,label])=>playing && streaming && time>t && localSong.currentTime>s && elapsedTime.textContent!==label', arg=paused)
    page.evaluate('transport.click()')
    page.wait_for_function('localSong.paused && !streaming')
    page.click('#play')
    page.click('#play')
    assert page.evaluate('playing && localSong.paused')
    page.evaluate('transport.click()')
    page.wait_for_function('streaming')
    page.click('#orb')
    assert page.evaluate('!playing && localSong.paused')
    page.evaluate('selectTrack(0,false)')
    page.click('#play')
    assert page.evaluate('playing && localSong.paused')
    assert not errors, errors
    print('Toolbar, audio, elapsed time, animation, manual pause and track reset passed')
    browser.close()
