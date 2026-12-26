// Store real audio blobs, never transient blob URLs or provider file handles.
const savedRow=$id('savedRow'), removeTrack=$id('removeTrack')
const libraryNotice=$id('libraryNotice')
const builtInCount=tracks.length
let libraryDB=null
function transaction(mode,operation){
 return new Promise((resolve,reject)=>{
  const tx=libraryDB.transaction('tracks',mode)
  const request=operation(tx.objectStore('tracks'))
  tx.oncomplete=()=>resolve(request.result)
  tx.onabort=()=>reject(tx.error)
 })
}
function appendRecord(record,state){
 const source=record.video||URL.createObjectURL(record.audio)
 const artist=record.video?(record.author||'YouTube'):'On device'
 // Older libraries used the raw video ID as the label.
 if(record.video&&!record.author)record.name='Saved video '+(tracks.length-builtInCount+1)
 const row=[source,record.name,artist,{key:record.key,state}]
 tracks.push(row)
 if(record.video)row[3].videoRecord=record
 addOption(row,tracks.length-1)
 return row
}
const libraryReady=(async()=>{
 try{
  libraryDB=await new Promise((resolve,reject)=>{
   const request=indexedDB.open('purrvana-library',1)
   request.onupgradeneeded=()=>request.result.createObjectStore('tracks',{keyPath:'key'})
   request.onsuccess=()=>resolve(request.result)
   request.onerror=()=>reject(request.error)
  })
  const rows=await transaction('readonly',store=>store.getAll())
  rows.sort((a,b)=>a.added-b.added).forEach(row=>appendRecord(row,'Saved on device'))
 }catch{
  libraryDB=null
  libraryNotice.textContent='Storage unavailable. New imports will only last this session.'
 }
})()
function updateLibraryControls(){
 const info=tracks[current][3]
 savedRow.hidden=current<builtInCount
 removeTrack.textContent='Remove'
 removeTrack.disabled=info?.state==='Saving…'
 $id('saveState').textContent=info?.state||''
}
async function saveRecord(record,row){
 const info=row[3]
 try{
  await transaction('readwrite',store=>store.put(record))
  info.state='Saved on device'
 }catch{
  info.state='Session only'
  libraryNotice.textContent='Could not save '+record.name+'. Check available storage and import again.'
 }
 if(tracks[current]===row)updateLibraryControls()
}
function importRecord(record){
 const existing=tracks.find(row=>row[3]?.key===record.key)
 const row=existing||appendRecord(record,'Saving…')
 if(!existing||row[3].state==='Session only'){
  row[3].state='Saving…'
  record.added=Date.now()
  saveRecord(record,row)
 }
 return tracks.indexOf(row)
}
files.onchange=async()=>{
 const selected=Array.from(files.files)
 files.value=''
 if(!selected.length)return
 await libraryReady
 libraryNotice.textContent=''
 const indexes=selected.map(file=>importRecord({
  key:JSON.stringify([file.name,file.size,file.lastModified]),
  name:file.name,audio:file.slice(0,file.size,file.type)
 }))
 selectTrack(indexes[0])
}
linkForm.onsubmit=async e=>{
 e.preventDefault()
 const u=new URL(videoUrl.value),host=u.hostname.replace(/^(www\.|m\.|music\.)/,'')
 const id=host==='youtu.be'?u.pathname.slice(1):host==='youtube.com'?(u.pathname==='/watch'?u.searchParams.get('v'):u.pathname.match(/^\/(?:shorts|embed|live)\/([^/]+)/)?.[1]):''
 if(!/^https?:$/.test(u.protocol)||!id||!/^[-\w]{11}$/.test(id)){msg.textContent='Enter a valid YouTube video link.';return}
 await libraryReady
 libraryNotice.textContent=''
 const preset=tracks.slice(0,builtInCount).findIndex(t=>t[0]===id)
 const index=preset>=0?preset:importRecord({key:'video:'+id,video:id,name:'Saved video'})
 linkForm.hidden=true
 linkForm.reset()
 selectTrack(index)
}
removeTrack.onclick=async()=>{
 const row=tracks[current],info=row[3]
 if(!info)return
 if(removeTrack.textContent==='Remove'){
  removeTrack.textContent='Confirm removal'
  return
 }
 removeTrack.disabled=true
 info.deleting=true
 try{
  if(info.state!=='Session only')await transaction('readwrite',store=>store.delete(info.key))
  const index=tracks.indexOf(row)
  if(current===index)selectTrack(0,false)
  if(current>index)current--
  tracks.splice(index,1)
  choice.remove(index)
  for(let i=index;i<tracks.length;i++)choice.options[i].value=i
  choice.value=current
  if(row[0].startsWith('blob:'))URL.revokeObjectURL(row[0])
  libraryNotice.textContent=''
 }catch{
  info.deleting=false
  libraryNotice.textContent='Could not remove this track. Please try again.'
 }
 updateLibraryControls()
}
player.addEventListener('close',updateLibraryControls)

// Refresh missing entries when Music opens, keeping startup offline.
function labelVideo(row,title,author){
 const info=row?.[3], record=info?.videoRecord
 const index=tracks.indexOf(row)
 if(!record||index<0||info.deleting||record.author)return
 if(typeof title!=='string'||typeof author!=='string'||!title.trim()||!author.trim())return
 row[1]=record.name=title.trim()
 row[2]=record.author=author.trim()
 choice.options[index].textContent=row[1]+' · '+row[2]
 if(row===tracks[current])refreshTrack()
 if(libraryDB&&info.state!=='Session only'){
  transaction('readwrite',store=>store.put(record)).catch(()=>{
   libraryNotice.textContent='The video name could not be saved. Your link is still available.'
  })
 }
}
async function lookupVideo(row){
 const info=row[3], record=info?.videoRecord
 if(!record||record.author||info.loading||info.deleting)return
 info.loading=true
 const abort=new AbortController()
 const timeout=setTimeout(()=>abort.abort(),9000)
 try{
  const url=location.origin==='https://appassets.androidplatform.net'
   ? '/metadata/'+record.video
   : 'https://www.youtube.com/oembed?'+new URLSearchParams({
      url:'https://www.youtube.com/watch?v='+record.video,format:'json'})
  const response=await fetch(url,{signal:abort.signal,credentials:'omit'})
  if(response.ok){
   const data=await response.json()
   labelVideo(row,data.title,data.author_name)
  }
 }catch{
  // Offline or restricted videos retain a readable numbered label.
 }finally{
  clearTimeout(timeout)
  info.loading=false
 }
}
async function refreshVideoLabels(){
 await libraryReady
 for(const row of tracks.slice(builtInCount)){
  if(!player.open)break
  await lookupVideo(row)
 }
}
