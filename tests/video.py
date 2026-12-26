"""Check embed continuity without contacting YouTube or loading third-party media."""
from shutil import which
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=which("chromium"), args=["--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True, reduced_motion="reduce")
    errors = []
    loads = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    def embed(route):
        loads.append(route.request.url)
        route.fulfill(content_type="text/html", body="<body style='background:#233c31;color:white'>Test video frame</body>")
    page.route("https://www.youtube.com/iframe_api", lambda route:route.fulfill(
        content_type="application/javascript", body="""
        window.YT={Player:class {
          constructor(frame,options){
            this.frame=frame
            this.volume=100
            this.muted=false
            window.testPlayer=this
            setTimeout(()=>options.events.onReady({target:this}),10)
          }
          mute(){this.muted=true}
          unMute(){this.muted=false}
          isMuted(){return this.muted}
          getVolume(){return this.volume}
          setVolume(n){if(!this.ignore)this.volume=n}
          destroy(){this.frame.remove()}
        }}
        window.onYouTubeIframeAPIReady()
        """))
    page.route("https://www.youtube.com/embed/**", embed)
    page.route("http://localhost/Purrvana.html", lambda r:r.fulfill(path="Purrvana.html"))
    page.set_default_timeout(40000)
    page.goto("http://localhost/Purrvana.html")
    page.wait_for_selector("#dawn", state="hidden")
    page.evaluate("R.render=()=>{}")
    page.tap("#sound")
    page.select_option("#trackChoice","1")
    page.wait_for_selector("#dock iframe")
    page.evaluate("window.firstFrame=dock.querySelector('iframe').contentWindow")
    def check():
        page.wait_for_timeout(150)
        assert not errors, errors
        assert len(loads)==1, loads
        assert page.evaluate("firstFrame===dock.querySelector('iframe').contentWindow")
        conflicts=page.evaluate("""() => {
          const box=dock.getBoundingClientRect()
          const video=dock.querySelector('iframe').getBoundingClientRect()
          const controls=player.open?[player]:settings.open?[settings]:session.hidden?[openGuide]:[orb,soundPanel]
          if(video.width<200||video.height<200||box.left<0||box.right>viewWidth||box.top<0)return ['bounds',box]
          return [...controls,nav].filter(el=>{
            const r=el.getBoundingClientRect()
            return r.left<box.right && r.right>box.left && r.top<box.bottom && r.bottom>box.top
          }).map(el=>[el.id,el.getBoundingClientRect(),box])
        }""")
        assert not conflicts, conflicts
    check()
    page.wait_for_function("window.testPlayer?.volume===25")
    page.locator("#ytVolume").fill("42")
    assert page.evaluate("testPlayer.volume===42 && bellLevel.value==='50' && localSong.volume===0.25")
    page.tap("#playerBox .cross")
    page.tap("#ytMute")
    assert page.evaluate("testPlayer.muted && ytVolume.value==='0'")
    page.tap("#ytMute")
    assert page.evaluate("!testPlayer.muted && testPlayer.volume===42")
    page.locator("#ytVolume").fill("0")
    assert page.evaluate("testPlayer.muted")
    page.locator("#ytVolume").fill("37")
    assert page.evaluate("!testPlayer.muted && testPlayer.volume===37")
    check()
    old=page.locator("#dock").bounding_box()
    page.mouse.move(old['x']+30,old['y']+20)
    page.mouse.down()
    page.mouse.move(65,220,steps=5)
    page.mouse.up()
    assert page.locator("#dock").bounding_box()['y']>100
    page.tap("#expandVideo")
    check()
    page.tap("#home")
    page.tap("#openGuide")
    check()
    page.tap("#startGuide")
    check()
    for w,h in [(320,568),(360,732),(844,390),(640,320),(412,915)]:
        print(w,h)
        page.set_viewport_size({"width":w,"height":h})
        check()
        page.tap("#sound")
        check()
        page.tap("#sound")
        check()
    page.evaluate("testPlayer.ignore=true")
    page.locator("#ytVolume").fill("57")
    page.wait_for_selector("#ytWarning",timeout=2500)
    page.tap("#sound")
    page.select_option("#trackChoice","2")
    page.wait_for_function("testPlayer.volume===57")
    page.tap("#ytMute")
    page.tap("#stopVideo")
    assert page.locator("#dock iframe").count()==0
    assert page.evaluate("localSong.paused && !session.hidden")
    assert not errors, errors
    page.reload()
    page.wait_for_selector("#dawn",state="hidden")
    page.evaluate("R.render=()=>{}")
    page.tap("#sound")
    page.select_option("#trackChoice","1")
    page.wait_for_function("window.testPlayer?.muted===true")
    page.tap("#ytMute")
    assert page.evaluate("testPlayer.volume===57 && !testPlayer.muted")
    assert not errors,errors
    print("Video checks passed")
