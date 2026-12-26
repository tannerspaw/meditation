// The APK serves this asset locally. Use a Blob URL for seekable playback
// even on WebViews that do not send range requests to the asset handler.
let pendingLoop
loadBundledTrack=()=>{
 if(!pendingLoop){
  pendingLoop=fetch('loop.ogg').then(response=>{
   if(!response.ok)throw new Error('Missing bundled track')
   return response.blob()
  }).then(blob=>{
   if(!blob.size)throw new Error('Empty bundled track')
   initialSrc=URL.createObjectURL(blob)
   if(current===0)localSong.src=initialSrc
  }).catch(error=>{
   pendingLoop=null
   throw error
  })
 }
 return pendingLoop
}
