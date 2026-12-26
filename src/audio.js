const icons={
 home:'M3 10 12 3l9 7v10H15v-7H9v7H3Z',
 zoom:'M16 16l5 5M10.5 7v7M7 10.5h7M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0Z',
 pause:'M7 5h3v14H7zM14 5h3v14h-3z',
 music:'M9 17V6l11-3v11M9 10l11-3M9 17a3 3 0 1 1-6 0 3 3 0 1 1 6 0ZM20 14a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z',
 play:'M7 4l13 8-13 8Z',prev:'M6 5v14M18 5 8 12l10 7Z',next:'M18 5v14M6 5l10 7-10 7Z',
 add:'M12 4v16M4 12h16',link:'M9 15l6-6M7 12l-2 2a4 4 0 0 0 6 6l3-3M10 7l3-3a4 4 0 0 1 6 6l-2 2'
}
function icon(key){
 return '<svg aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round" fill="'+(['play','pause','prev','next'].includes(key)?'currentColor':'none')+'"><path d="'+icons[key]+'"/></svg>'
}
document.querySelectorAll('[data-icon]').forEach(e=>e.innerHTML=icon(e.dataset.icon))
function setView(close){
 home.setAttribute('aria-pressed',!close)
 near.setAttribute('aria-pressed',close)
}
function updatePause(){
 play.querySelector('i').innerHTML=icon(playing?'pause':'play')
 play.querySelector('span').textContent=playing?'Pause':'Resume'
 orb.setAttribute('aria-label',playing?'Pause breathing':'Resume breathing')
}
function closeSheet(){
 if(settings.open)dismiss.click()
 if(player.open)player.close()
}
shade.onclick=closeSheet
for(const button of [home,near])button.addEventListener('click',closeSheet)
document.addEventListener('keydown',event=>{
 if(event.key==='Escape')closeSheet()
})
function syncSheets(){
 sound.setAttribute('aria-expanded',player.open)
 openGuide.inert=session.inert=player.open
}
player.addEventListener('close',syncSheets)
let current=0,streaming=false,ready=false,blocked=false
const localSong=new Audio()
localSong.loop=true
localSong.volume=.25
function addOption([id,title,artist],i){
 choice.add(new Option(title+' · '+artist,i))
}
tracks.forEach(addOption)
function refreshTrack(){
 const [,title,artist]=tracks[current]
 nowTitle.textContent=title
 byline.textContent=artist
 transport.innerHTML=icon(streaming?'pause':'play')
 transport.setAttribute('aria-label',streaming?'Pause music':'Play music')
}
function openMusic(){
 if(settings.open)dismiss.click()
 player.show()
 syncSheets()
 if(!dock.hidden)selectTrack(current)
}
sound.onclick=()=>player.open?player.close():openMusic()
function timerLabel(t){
 const seconds=Math.floor(t||0)
 return Math.floor(seconds/60)+':'+String(seconds%60).padStart(2,'0')
}
function progress(){
 seek.max=localSong.duration||1
 seek.value=localSong.currentTime
 elapsed.textContent=timerLabel(localSong.currentTime)
 total.textContent=timerLabel(localSong.duration)
}
localSong.ontimeupdate=localSong.onloadedmetadata=progress
localSong.onplaying=localSong.onpause=()=>{streaming=!localSong.paused;refreshTrack()}
seek.oninput=()=>{if(Number.isFinite(localSong.duration))localSong.currentTime=+seek.value}
musicSlider.oninput=()=>{
 musicSlider.nextElementSibling.value=musicSlider.value+'%'
 localSong.volume=+musicSlider.value/100
}
async function playSong(){
 msg.textContent=''
 try{await localSong.play()}catch(e){if(e.name!=='AbortError')msg.textContent='Could not play this file. Try another audio format.'}
}
transport.onclick=()=>localSong.paused?playSong():localSong.pause()
let initialSrc
function selectTrack(i){
 initialSrc??=localSong.src
 localSong.pause()
 current=i
 choice.value=i
 msg.textContent=''
 streaming=false
 refreshTrack()
 const id=tracks[i][0], online=!id.startsWith('blob:')&&id!=='local'
 dock.replaceChildren()
 dock.hidden=!online
 for(const el of [seek,transport,player.querySelector('.times'),player.querySelector('.volume')])el.hidden=online
 if(online){
  const frame=document.createElement('iframe')
  frame.title='YouTube player'
  frame.allow='fullscreen; encrypted-media'
  frame.src='https://www.youtube.com/embed/'+id+'?playsinline=1'
  dock.append(frame)
  msg.textContent='YouTube plays while Music is open. Internet access required.'
 }else{
  localSong.src=i===0?initialSrc:id
  playSong()
 }
}
player.onclose=()=>{if(!player.open)dock.replaceChildren()}
choice.onchange=()=>selectTrack(+choice.value)
prevSong.onclick=()=>selectTrack((current+tracks.length-1)%tracks.length)
nextSong.onclick=()=>selectTrack((current+1)%tracks.length)
function appendTrack(row){addOption(row,tracks.push(row)-1)}
files.onchange=()=>{
 const start=tracks.length
 for(const file of files.files)appendTrack([URL.createObjectURL(file),file.name,'On device'])
 if(start<tracks.length)selectTrack(start)
 files.value=''
}
linkForm.onsubmit=e=>{
 e.preventDefault()
 const u=new URL(videoUrl.value),host=u.hostname.replace(/^(www\.|m\.|music\.)/,'')
 const id=host==='youtu.be'?u.pathname.slice(1):host==='youtube.com'?(u.pathname==='/watch'?u.searchParams.get('v'):u.pathname.match(/^\/(?:shorts|embed|live)\/([^/]+)/)?.[1]):''
 if(!/^https?:$/.test(u.protocol)||!id||!/^[-\w]{11}$/.test(id)){msg.textContent='Enter a valid YouTube video link.';return}
 let i=tracks.findIndex(t=>t[0]===id)
 if(i===-1){i=tracks.length;appendTrack([id,'YouTube · '+id,'YouTube'])}
 linkForm.hidden=true
 linkForm.reset()
 selectTrack(i)
}
refreshTrack()
