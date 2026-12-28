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
html += "\n;\n".join(read(name + ".js") for name in ["tracks", "audio", "youtube", "audioTags", "library"])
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
    assert page.evaluate("!localSong.src && !tracks[5][3].pendingAudio && !importedURL")
    page.click("#findTrack")
    page.fill("#trackQuery","  mArTeN  999 ")
    assert page.locator("#trackResults button").count()==2
    page.fill("#trackQuery","dawn EXAMPLE")
    assert page.locator("#trackResults button").count()==1
    assert "Dawn & Mist" in page.inner_text("#trackResults")
    page.fill("#trackQuery","unknown-title")
    assert page.inner_text("#resultCount")=="No matching tracks"
    page.keyboard.press("Escape")
    assert page.is_visible("#trackChoice")
    page.click("#findTrack")
    page.fill("#trackQuery","SILENCE")
    page.keyboard.press("Enter")
    page.wait_for_function("streaming && localSong.duration===1")
    page.click("#findTrack")
    page.fill("#trackQuery","dawn")
    assert page.evaluate("streaming && tracks[current][1]==='Silence.wav'")
    page.click("#backToMusic")
    # Switching away must release the prior blob and invalidate pending reads.
    page.evaluate("window.oldImport=localSong.src; selectTrack(0,false)")
    assert page.evaluate("!importedURL && localSong.src!==oldImport")
    assert page.evaluate("fetch(oldImport).then(()=>false,()=>true)")
    page.evaluate("selectTrack(5); selectTrack(0,false)")
    page.evaluate("transaction('readonly',store=>store.count())")
    assert page.evaluate("!importedURL && localSong.paused")
    page.evaluate("selectTrack(5)")
    page.wait_for_function("streaming && localSong.duration===1 && localSong.src!==oldImport")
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
    # Add RIFF INFO tags to the silent WAV without external fixtures.
    def chunk(key, data):
        return key + len(data).to_bytes(4, 'little') + data + bytes(len(data)%2)
    tags = chunk(b'LIST', b'INFO'+chunk(b'INAM',b'Morning Light\0')+chunk(b'IART',b'Mira Vale\0'))
    tagged = chunk(b'RIFF', buf.getvalue()[8:]+tags)
    page.set_input_files('#files',dict(fixture,name='track01.wav',buffer=tagged))
    page.wait_for_function("byline.textContent==='Mira Vale'")
    assert page.inner_text('#nowTitle')=='Morning Light'
    assert page.inner_text('#trackChoice option:checked')=='Morning Light · Mira Vale'
    page.click('#findTrack')
    page.fill('#trackQuery','mira track01')
    assert 'Mira Vale' in page.inner_text('#trackResults')
    page.click('#backToMusic')
    page.evaluate("tagQueue")
    # Simulate a file saved by a version without tag support.
    page.evaluate("""transaction('readwrite',store=>store.getAll()).then(rows=>{
        const file=rows.find(r=>r.audio)
        delete file.artist
        delete file.title
        delete file.tagsRead
        return transaction('readwrite',store=>store.put(file))
    })""")
    page.close()
    page=launch()
    page.evaluate("tagQueue")
    assert page.inner_text('#trackChoice option:last-child')=='Morning Light · Mira Vale'
    assert page.evaluate("localLabels({name:'Kara - Stars.mp3'})")==['Stars','Kara']
    page.evaluate("libraryDB.close()")
    page.set_input_files("#files",fixture)
    page.wait_for_function("saveState.textContent==='Session only'")
    assert not errors, errors
    print("Library checks passed")
