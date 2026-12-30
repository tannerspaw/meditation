from urllib.request import urlopen
import json, time, websocket
targets=json.load(urlopen('http://127.0.0.1:9621/json/list'))
print([t['url'] for t in targets])
page=next(t for t in targets if t['url']=='https://purrvana.example/Purrvana.html')
ws=websocket.create_connection(page['webSocketDebuggerUrl'],suppress_origin=True,timeout=20)
def js(expression):
    ws.send(json.dumps({'id':1,'method':'Runtime.evaluate','params':{'expression':expression,'returnByValue':True}}))
    while True:
        msg=json.loads(ws.recv())
        if msg.get('id')==1:
            assert 'exceptionDetails' not in msg['result'], msg
            return msg['result']['result'].get('value')
for i in range(40):
    if js("!document.getElementById('dawn') && tex.image?.width===2172"): break
    time.sleep(1)
else: raise Exception('Scene not ready')
assert js("openGuide.click();settings.open")
assert js("dismiss.click();sound.click();playerBox.open")
for i in range(20):
    if js('localSong.duration>0'): break
    time.sleep(1)
else: raise Exception('Audio metadata not loaded')
assert js("findTrack.click();document.getElementById('trackResults').children.length>=2")
print('WebView2 loaded scene, breathing panel, audio and library.')
