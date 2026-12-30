"""Run after python build.py. Step the guide's audio clock through two patterns."""
from shutil import which
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which('chromium'),
                                 args=['--enable-unsafe-swiftshader', '--mute-audio'])
    page = browser.new_page(viewport={'width':390,'height':844}, is_mobile=True,
                            has_touch=True, reduced_motion='reduce')
    page.route('https://**/*', lambda r:r.abort())
    url = 'http://localhost/Purrvana.html'
    page.route(url, lambda r:r.fulfill(path='Purrvana.html'))
    page.add_init_script("""window.testTime=0;
        Object.defineProperty(AudioContext.prototype,'currentTime',{get:()=>window.testTime})""")

    def check(pattern, phases, up):
        page.evaluate('window.testTime=0')
        page.locator('#patterns button').nth(pattern).tap()
        page.tap('#startGuide')
        expected = [(label,str(i if up else length-i+1))
                    for label,length in phases for i in range(1,length+1)]
        actual = page.evaluate("""n=>Array.from({length:n},(_,i)=>{
            window.testTime=i+0.25
            guide(0,0)
            return [direction.textContent,seconds.textContent]
        })""", len(expected)+1)
        assert list(map(tuple,actual)) == expected + expected[:1], actual
        page.tap('#tuneGuide')

    for up in (True,False):
        page.goto(url)
        page.wait_for_selector('#dawn',state='hidden',timeout=90000)
        page.evaluate('R.render=()=>{}')
        page.tap('#openGuide')
        assert page.is_checked('#countUp') == up
        if up:
            page.screenshot(path='build/breathe-count.png')
        check(0,[('Inhale',4),('Hold',7),('Exhale',8)],up)
        check(2,[('Inhale',7),('Exhale',7)],up)
        page.tap('#countUp')
    browser.close()
    print('Count direction, phase resets, cycle wrap and saved preference passed.')
