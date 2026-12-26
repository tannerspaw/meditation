from playwright.sync_api import sync_playwright
from pathlib import Path
from shutil import which
Path("build").mkdir(exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=which("chromium"),args=['--no-sandbox','--enable-unsafe-swiftshader'])
 page=b.new_page(viewport={'width':468,'height':952},is_mobile=True,has_touch=True,reduced_motion='reduce')
 page.on('pageerror',lambda e:print('ERROR',e))
 page.route('https://**/*',lambda r:r.abort())
 page.route('http://localhost/Purrvana.html',lambda r:r.fulfill(path='Purrvana.html'))
 page.goto('http://localhost/Purrvana.html')
 page.set_default_timeout(50000)
 page.wait_for_selector('#dawn',state='hidden')
 page.context.new_cdp_session(page).send('Emulation.setPageScaleFactor',{'pageScaleFactor':1.29})
 page.wait_for_timeout(700)
 print(page.evaluate('[visualViewport.width,visualViewport.height,nav.getBoundingClientRect().bottom,document.querySelector("header").getBoundingClientRect().width]'))
 page.screenshot(path='build/viewport.png')
 page.evaluate("R.render=()=>{}")
 def check():
  page.wait_for_function("""() => Math.abs(canvas.clientWidth-visualViewport.width)<1 &&
    Math.abs(canvas.clientHeight-visualViewport.height)<1""")
  assert page.evaluate("""() => {
    const {width,height,offsetLeft:x,offsetTop:y}=visualViewport
    const visible = el => {
      const r=el.getBoundingClientRect()
      return r.left>=x-1 && r.top>=y-1 && r.right<=x+width+1 && r.bottom<=y+height+1
    }
    return [home,near,play,sound,canvas].every(visible) &&
      (openGuide.hidden || visible(openGuide)) &&
      (session.hidden || (visible(orb)&&visible(soundPanel)&&orb.getBoundingClientRect().bottom<=soundPanel.getBoundingClientRect().top)) &&
      [...document.querySelectorAll('dialog[open]')].every(d=>visible(d)&&d.getBoundingClientRect().bottom<=nav.getBoundingClientRect().top+1)
  }""")
 check()
 page.tap('#openGuide')
 check()
 page.tap('#startGuide')
 check()
 page.tap('#sound')
 check()
 page.tap('#sound')
 page.context.new_cdp_session(page).send('Emulation.setPageScaleFactor',{'pageScaleFactor':1})
 for w,h in [(320,568),(360,732),(393,852),(844,390),(640,320),(412,915)]:
  print(w,h)
  page.set_viewport_size({'width':w,'height':h})
  check()
 page.tap('#endGuide')
 check()
 print('passed')
