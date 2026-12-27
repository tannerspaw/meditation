"""Test persistent imports using a silent fixture and a stubbed YouTube embed."""
import io
import wave
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

buf = io.BytesIO()
with wave.open(buf, "wb") as audio:
    audio.setparams((1, 2, 8000, 0, 'NONE', ''))
    audio.writeframes(bytes(16000))

# Exercise the real music UI without loading the 3D scene.
def read(name):
    return Path("src", name).read_text()

html = "<!doctype html><meta charset=utf-8>" + read("ui.html") + read("guide.html")
html += "<script>let dirty=false;const viewHeight=800,viewWidth=390,nav=document.querySelector('nav');"
html += "\n;\n".join(read(name + ".js") for name in ["tracks", "audio", "youtube", "library"])
html += "</script>"
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=which("chromium"))
    context = browser.new_context()
    errors = []
    def launch():
        page = context.new_page()
        page.set_default_timeout(5000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("https://**/*", lambda r:r.fulfill(body=""))
        page.route("http://localhost/", lambda r:r.fulfill(content_type="text/html",body=html))
        page.goto("http://localhost/")
        page.evaluate("libraryReady")
        page.click("#sound")
        return page
    page = launch()
    fixture = {"name":"Silence.wav","mimeType":"audio/wav","buffer":buf.getvalue()}
    page.set_input_files("#files",fixture)
    page.wait_for_function("saveState.textContent==='Saved on device' && streaming")
    page.click(".imports button:last-child")
    page.route("https://www.youtube.com/oembed?**",lambda r:r.fulfill(
        headers={"Access-Control-Allow-Origin":"*"},
        json={"title":"Dawn & Mist","author_name":"Example channel"}))
    page.fill("#videoUrl","https://youtu.be/abcdefghijk")
    page.click("#linkForm button")
    page.wait_for_function("current===6 && saveState.textContent==='Saved on device'")
    page.wait_for_function("nowTitle.textContent==='Dawn & Mist' && byline.textContent==='Example channel'")
    page.evaluate("transaction('readonly',s=>s.getAll())")
    page.close()
    page = launch()
    assert page.locator("#trackChoice option").count()==7
    page.select_option("#trackChoice",label="Silence.wav · On device")
    page.wait_for_function("streaming && localSong.duration===1")
    page.click("#removeTrack")
    page.click("#removeTrack")
    page.wait_for_function("tracks.length===6")
    page.select_option("#trackChoice",label="Dawn & Mist · Example channel")
    assert page.locator("#dock iframe").get_attribute("src").startswith("https://www.youtube.com/embed/abcdefghijk?playsinline=1&enablejsapi=1")
    page.click("#removeTrack")
    page.click("#removeTrack")
    page.wait_for_function("tracks.length===5")
    page.close()
    page = launch()
    assert page.locator("#trackChoice option").count()==5
    # Simulate upgrading a saved v1.1.0 link during an outage.
    page.evaluate("""transaction('readwrite',store=>store.put({
        key:'video:abcdefghijk', video:'abcdefghijk', name:'YouTube · abcdefghijk', added:1
    }))""")
    page.close()
    page = launch()
    page.wait_for_function("tracks.length===6 && !tracks[5][3].loading")
    assert 'abcdefghijk' not in page.locator('#trackChoice option').last.inner_text()
    page.click('#sound')
    page.route("https://www.youtube.com/oembed?**", lambda r:r.fulfill(
        headers={"Access-Control-Allow-Origin":"*"},
        json={"title":"Restored title","author_name":"Restored channel"}))
    page.click('#sound')
    page.wait_for_function("tracks[5][1]==='Restored title' && tracks[5][2]==='Restored channel'")
    page.evaluate("libraryDB.close()")
    page.set_input_files("#files",fixture)
    page.wait_for_function("saveState.textContent==='Session only'")
    assert not errors, errors
    print("Library checks passed")
