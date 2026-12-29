"""Check the display requests from the built Android page with a stand-in WebMessagePort."""
from shutil import which
from zipfile import ZipFile
from playwright.sync_api import sync_playwright

with ZipFile("build/Purrvana.apk") as apk:
    html = apk.read("assets/Purrvana.html")
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=which("chromium"), args=["--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width":390,"height":844}, is_mobile=True,
                            has_touch=True, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    url = "https://appassets.androidplatform.net/Purrvana.html"
    def serve(route):
        if route.request.url == url:
            route.fulfill(content_type="text/html; charset=utf-8", body=html)
        elif "/embed/" in route.request.url:
            route.fulfill(content_type="text/html", body="<body></body>")
        else:
            route.abort()
    page.route("**/*", serve)
    page.goto(url, timeout=90000)
    page.wait_for_selector("#dawn", state="hidden", timeout=90000)
    page.evaluate("""()=>{
        R.render=()=>{}
        const pair=new MessageChannel()
        window.requests=[]
        pair.port1.onmessage=e=>requests.push(e.data)
        dispatchEvent(new MessageEvent('message',{data:'purrvana-screen',ports:[pair.port2]}))
        window.YT={Player:class {
            constructor(frame,opts){window.events=opts.events}
            destroy(){}
        }}
    }""")
    def expect(state, action=None):
        if action:
            page.evaluate("requests.length=0")
            page.evaluate(action)
        page.wait_for_function("s=>requests.at(-1)===s", arg=state, timeout=4000)
        assert not errors, errors

    expect("idle")
    page.tap("#openGuide")
    expect("idle")
    page.tap("#startGuide")
    expect("active")
    expect("idle", "orb.click()")
    expect("active", "orb.click()")
    expect("active", """()=>{
        const ctx = new AudioContext()
        window.testAudio = ctx.createMediaStreamDestination()
        localSong.srcObject = testAudio.stream
        localSong.play()
    }""")
    expect("active", "orb.click()")
    expect("idle", "localSong.pause()")
    expect("active", "orb.click()")
    expect("idle", "endGuide.click()")
    page.tap("#sound")
    page.select_option("#trackChoice", "1")
    page.wait_for_function("!!window.events",timeout=5000)
    for code, state in [(1,"active"),(2,"idle"),(1,"active"),(0,"idle"),(1,"active")]:
        expect(state, f"events.onStateChange({{data:{code}}})")
    expect("idle", "stopVideo.click()")
    browser.close()
    print("Idle, breathing, local playback, overlap and YouTube checks passed.")
