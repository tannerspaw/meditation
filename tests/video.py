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
            this.state=-1
            this.duration=0
            this.time=0
            this.events=options.events
            this.volume=100
            this.muted=false
            window.testPlayer=this
            setTimeout(()=>options.events.onReady({target:this}),10)
          }
          getDuration(){return this.duration}
          getCurrentTime(){return this.time}
          seekTo(seconds,allowSeekAhead){this.time=seconds;this.allowSeekAhead=allowSeekAhead}
          getPlayerState(){return this.state}
          emit(state){this.state=state;this.events.onStateChange({target:this,data:state})}
          playVideo(){this.emit(1)}
          pauseVideo(){this.emit(2)}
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
    touch = page.context.new_cdp_session(page)
    def pull(sheet, distance, cancel=False):
        box = page.locator(sheet + " .sheetHandle").bounding_box()
        x, y = box['x'] + box['width']/2, box['y'] + 14
        def send(kind, dy=0):
            points = [{"x": x, "y": y+dy}] if kind in ("touchStart","touchMove") else []
            touch.send("Input.dispatchTouchEvent", {"type":kind, "touchPoints":points})
        send("touchStart")
        send("touchMove",distance)
        # Hold briefly so Chromium treats this as a drag, not a kinetic fling
        # that consumes the next tap to stop scrolling.
        page.wait_for_timeout(120)
        page.wait_for_function("([s,y]) => document.querySelector(s).getBoundingClientRect().top >= y", arg=[sheet, box["y"] + distance - 2], timeout=2500)
        assert page.locator(sheet).bounding_box()['y'] >= box['y'] + distance - 2
        send("touchCancel" if cancel else "touchEnd")
        page.wait_for_timeout(250)

    page.emulate_media(reduced_motion="no-preference")
    page.tap("#openGuide")
    page.wait_for_timeout(300)
    pull("#settings",20)
    pull("#settings",120,cancel=True)
    pull("#settings",120)
    assert page.is_hidden("#settings") and page.is_visible("#openGuide")
    page.emulate_media(reduced_motion="reduce")
    page.tap("#sound")
    def check_music_layout(seek, toggle, volume):
        controls = ['.track i', seek, toggle, volume, '#trackChoice', '.imports']
        positions = [page.locator(selector).bounding_box()['y'] for selector in controls]
        assert positions == sorted(positions), positions
    check_music_layout('#seekTrack', '#toggleMusic', '#musicLevel')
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
    assert page.evaluate("""() => {
        const frame = dock.querySelector('iframe')
        return frame.allow.split(';').includes('autoplay') &&
            !new URL(frame.src).searchParams.has('autoplay') && testPlayer.state === -1
    }""")
    page.evaluate("testPlayer.events.onAutoplayBlocked()")
    assert 'Tap Play in the video once' in page.inner_text('#ytWarning')
    assert page.is_visible("#ytLevelRow #ytVolume")
    assert not page.is_visible("#musicLevel")
    assert page.locator("#ytVolume").bounding_box()["y"]>page.locator("#ytSeek").bounding_box()["y"]
    page.locator("#ytVolume").fill("42")
    assert page.inner_text("#ytPercent")=="42%"
    assert page.evaluate("testPlayer.volume===42 && bellLevel.value==='50' && localSong.volume===0.25")
    assert page.is_disabled("#ytSeek")
    page.evaluate("testPlayer.duration=738;testPlayer.time=65")
    page.wait_for_function("ytElapsed.textContent==='1:05' && ytDuration.textContent==='12:18'")
    check_music_layout('#ytSeek', '#ytTransport', '#ytVolume')
    page.locator("#ytSeek").fill("120")
    assert page.evaluate("testPlayer.time===120 && testPlayer.allowSeekAhead && ytElapsed.textContent==='2:00'")
    page.tap("#ytTransport")
    page.evaluate("ytSeek.value=245;ytSeek.dispatchEvent(new Event('input'))")
    page.wait_for_timeout(1000)
    assert page.evaluate("testPlayer.time===120 && ytElapsed.textContent==='4:05'")
    page.evaluate("ytSeek.dispatchEvent(new Event('change'))")
    assert page.evaluate("testPlayer.time===245 && testPlayer.state===1")
    assert page.evaluate("testPlayer.state===1 && localSong.paused && playing")
    assert page.get_attribute("#ytTransport","aria-label")=="Pause YouTube"
    def check_compact():
        check()
        assert page.evaluate("""() => {
          const video=dock.querySelector('iframe').getBoundingClientRect()
          return !player.open && video.width===200 && video.height===200 &&
                 dock.offsetWidth===200 && dock.scrollWidth===200 &&
                 dock.offsetHeight===248 && !ytVolume.offsetWidth
        }""")
    page.tap("#minimizeVideo")
    check_compact()
    assert page.get_attribute("#ytToggle","aria-label")=="Pause YouTube"
    page.tap("#ytToggle")
    assert page.evaluate("testPlayer.state===2 && playing")
    page.evaluate("testPlayer.emit(1)")
    assert page.get_attribute("#ytToggle","aria-label")=="Pause YouTube"
    page.evaluate("testPlayer.emit(0)")
    assert page.get_attribute("#ytToggle","aria-label")=="Play YouTube"
    page.tap("#ytToggle")
    page.tap("#minimizeVideo")
    assert page.evaluate("dock.offsetWidth===300 && ytVolume.value==='42'")
    page.tap("#sound")
    page.wait_for_timeout(300)  # Let the dock resize before dispatching a touch drag.
    pull("#playerBox",120)
    check_compact()
    assert page.evaluate("testPlayer.state===1 && testPlayer.time===245")
    page.tap("#minimizeVideo")
    page.tap("#ytMute")
    assert page.evaluate("testPlayer.muted && ytVolume.value==='0'")
    page.tap("#ytMute")
    assert page.evaluate("!testPlayer.muted && testPlayer.volume===42")
    page.locator("#ytVolume").fill("0")
    assert page.evaluate("testPlayer.muted")
    page.locator("#ytVolume").fill("37")
    assert page.evaluate("!testPlayer.muted && testPlayer.volume===37")
    check()
    page.tap("#minimizeVideo")
    check_compact()
    old=page.locator("#dock").bounding_box()
    page.mouse.move(old['x']+30,old['y']+20)
    page.mouse.down()
    page.mouse.move(65,220,steps=5)
    page.mouse.up()
    assert page.locator("#dock").bounding_box()['y']>100
    check_compact()
    page.tap("#minimizeVideo")
    page.tap("#expandVideo")
    check()
    page.tap("#home")
    check_compact()
    page.tap("#openGuide")
    check_compact()
    page.tap("#startGuide")
    check()
    page.tap("#play")
    assert page.evaluate("!playing && testPlayer.state===2")
    page.tap("#play")
    assert page.evaluate("playing && testPlayer.state===1 && testPlayer.time===245")
    page.tap("#ytToggle")
    page.tap("#play")
    page.tap("#play")
    assert page.evaluate("playing && testPlayer.state===2")
    page.tap("#ytToggle")
    for w,h in [(320,568),(360,732),(844,390),(640,320),(412,915)]:
        print(w,h)
        page.set_viewport_size({"width":w,"height":h})
        check_compact()
        page.tap("#ytToggle")
        assert page.evaluate("testPlayer.state===2 && playing && !session.hidden")
        page.tap("#ytToggle")
        assert page.evaluate("testPlayer.state===1")
        page.tap("#ytMute")
        assert page.evaluate("testPlayer.muted")
        page.tap("#ytMute")
        page.tap("#sound")
        check()
        assert page.evaluate("ytVolume.offsetWidth>0 && ytVolume.value==='37'")
        assert page.evaluate("!dock.classList.contains('compact')")
        page.tap("#sound")
        check_compact()
    page.tap("#minimizeVideo")
    page.evaluate("testPlayer.ignore=true")
    page.locator("#ytVolume").fill("57")
    page.wait_for_selector("#ytWarning",timeout=2500)
    page.tap("#sound")
    page.select_option("#trackChoice","2")
    page.wait_for_function("testPlayer.volume===57")
    page.tap("#ytMute")
    page.tap("#stopVideo")
    assert page.locator("#dock iframe").count()==0
    assert page.is_hidden("#ytTimeline") and page.is_visible("#seekTrack")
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
    page.evaluate("""window.previousPlayer=testPlayer;
        window.dispatchEvent(new CustomEvent('youtube-http-error',
          {detail:{video:dock.dataset.track,status:503}}))""")
    assert "HTTP 503" in page.inner_text("#videoReason")
    page.tap("#retryVideo")
    page.wait_for_function("testPlayer!==previousPlayer && testPlayer.volume===57")
    assert page.is_hidden("#videoIssue") and page.locator("#dock iframe").count()==1
    page.evaluate("testPlayer.events.onError({data:153})")
    assert "error 153" in page.inner_text("#videoReason")
    page.tap("#stopVideo")
    assert page.is_hidden("#videoIssue")
    print("Video checks passed")
