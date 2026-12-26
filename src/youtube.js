// Both layouts share one toolbar and one YouTube player. No device volume changes.
const youtubeAudio=(()=>{
 const slider=$id('ytVolume'), mute=$id('ytMute'), warning=$id('ytWarning')
 const key='purrvana.youtube.volume'
 let level=25, muted=false, frame, controller, ready=false, script
 let verifyTimer, loadTimer, noticeTimer
 try{
  const saved=JSON.parse(localStorage.getItem(key))
  if(Number.isInteger(saved?.level)&&saved.level>=1&&saved.level<=100){
   level=saved.level
   muted=saved.muted===true
  }
 }catch{}
 function render(){
  slider.value=muted?0:level
  $id('ytPercent').value=slider.value+'%'
  slider.setAttribute('aria-valuetext',muted?'Muted':level+'%')
  mute.innerHTML=icon(muted?'silent':'speaker')
  mute.setAttribute('aria-pressed',String(muted))
  mute.setAttribute('aria-label',muted?'Unmute YouTube':'Mute YouTube')
 }
 function fallback(){
  if(!frame)return
  warning.textContent='YouTube didn’t confirm the change. Try your phone’s media volume buttons.'
  warning.hidden=false
  clearTimeout(noticeTimer)
  noticeTimer=setTimeout(()=>warning.hidden=true,4500)
 }
 function apply(){
  if(!ready)return
  clearTimeout(verifyTimer)
  warning.hidden=true
  try{
   if(muted)controller.mute()
   else{
    controller.setVolume(level)
    controller.unMute()
   }
   verifyTimer=setTimeout(()=>{
    try{
     if(controller.isMuted()!==muted||(!muted&&controller.getVolume()!==level))fallback()
    }catch{fallback()}
   },900)
  }catch{fallback()}
 }
 function change(){
  render()
  try{localStorage.setItem(key,JSON.stringify({level,muted}))}catch{}
  if(ready)apply()
  else if(!loadTimer)fallback()
 }
 slider.oninput=()=>{
  muted=+slider.value===0
  if(!muted)level=+slider.value
  change()
 }
 mute.onclick=()=>{muted=!muted;change()}
 function readLabel(){
  const data=controller?.getVideoData?.()
  if(data?.video_id===tracks[current][0])labelVideo(tracks[current],data.title,data.author)
 }
 function connect(){
  if(!frame||controller||!window.YT?.Player)return
  const target=frame
  try{
   controller=new YT.Player(target,{events:{
    onReady:e=>{
     if(target!==frame)return
     controller=e.target
     ready=true
     clearTimeout(loadTimer)
     apply()
     readLabel()
    },
    onStateChange:e=>{
     if(target===frame&&e.data===1){apply();readLabel()}
    }
   }})
  }catch{fallback()}
 }
 function attach(target){
  frame=target
  loadTimer=setTimeout(()=>{loadTimer=null;fallback()},10000)
  if(window.YT?.Player)return connect()
  if(script)return
  window.onYouTubeIframeAPIReady=connect
  script=document.createElement('script')
  script.src='https://www.youtube.com/iframe_api'
  script.onerror=()=>{
   script.remove()
   script=null
   clearTimeout(loadTimer)
   loadTimer=null
   fallback()
  }
  document.head.append(script)
 }
 function detach(){
  clearTimeout(verifyTimer)
  clearTimeout(loadTimer)
  clearTimeout(noticeTimer)
  warning.hidden=true
  const old=frame
  frame=null
  ready=false
  try{controller?.destroy()}catch{}
  controller=null
  old?.remove()
 }
 render()
 return {attach,detach}
})()
