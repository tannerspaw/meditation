"""Check drifting petals, the hold phase, and pause/resume on a phone viewport."""
from shutil import which
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=which('chromium'), args=['--enable-unsafe-swiftshader'])
    page = browser.new_page(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True)
    page.set_default_timeout(60000)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.route('http://localhost/', lambda r: r.fulfill(path='Purrvana.html', content_type='text/html'))
    page.goto('http://localhost/')
    page.wait_for_selector('#dawn',state='hidden')
    print(page.evaluate("""() => {
        // Sample a complete flight for every petal at 30 Hz, excluding wraparound.
        const lastPositions=petals.map(()=>new THREE.Vector3())
        let minX=Infinity,minDrop=Infinity,wraps=0
        for(let step=0;step<=810;step++){
            updatePetals(step/30)
            petals.forEach(([p],i)=>{
                const prev=lastPositions[i]
                if(step && prev.x-p.position.x>9)wraps++
                else if(step){
                    minX=Math.min(minX,p.position.x-prev.x)
                    minDrop=Math.min(minDrop,prev.y-p.position.y)
                }
                prev.copy(p.position)
            })
        }
        if(minX<=0 || minDrop<=0 || wraps<petals.length)throw Error('Petal stalled')
        updatePetals(time)
        return {count:petals.length,minX,minDrop,wraps}
    }"""))
    page.evaluate("openGuide.click();startGuide.click()")
    page.wait_for_function("direction.textContent==='Hold'")
    page.evaluate("window.held=bloom.getAttribute('transform')")
    page.wait_for_function("direction.textContent==='Hold' && bloom.getAttribute('transform')!==held")
    assert page.evaluate("held.split('scale')[1]===bloom.getAttribute('transform').split('scale')[1]")
    page.evaluate("orb.click()")
    def snapshot():
        return page.evaluate("[bloom.getAttribute('transform'),time,petals[0][0].position.toArray()]")
    paused = snapshot()
    page.wait_for_timeout(750)
    assert paused == snapshot()
    page.evaluate("orb.click()")
    page.wait_for_function("time>"+str(paused[1]+.25))
    assert snapshot()[0]!=paused[0] and snapshot()[2]!=paused[2]
    page.emulate_media(reduced_motion='reduce')
    page.wait_for_function("bloom.getAttribute('transform').startsWith('rotate(0)')")
    assert not errors, errors
    print("Hold, pause, resume and reduced motion passed")
