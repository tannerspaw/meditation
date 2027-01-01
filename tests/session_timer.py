"""Exercise the session clock across cycles, pauses and restarts."""
from shutil import which
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=which('chromium'), args=['--enable-unsafe-swiftshader'])
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    page.route('http://localhost/', lambda r: r.fulfill(path='Purrvana.html', content_type='text/html'))
    page.on('pageerror', lambda e: print(str(e)))
    page.goto('http://localhost/', timeout=90000)
    page.wait_for_function("typeof guide === 'function'", timeout=60000)
    # Drive the fallback clock synchronously so the test doesn't take an hour.
    totals = page.evaluate("""() => {
        window.AudioContext = window.webkitAudioContext = undefined
        let now = 0
        performance.now = () => now
        function advance(ms) {
            now += ms
            guide(0, 0)
            return elapsedTime.textContent
        }
        openGuide.click()
        startGuide.click()
        const results = [advance(0), advance(20200), advance(40000)]
        orb.click()
        results.push(advance(5000))
        orb.click()
        results.push(advance(1000), advance(3539000))
        endGuide.click()
        openGuide.click()
        startGuide.click()
        results.push(elapsedTime.textContent)
        return results
    }""")
    assert totals == ['00:00', '00:20', '01:00', '01:00', '01:01', '1:00:00', '00:00'], totals
    print('Session timer passed', totals)
    browser.close()
