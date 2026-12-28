// Both native apps serve this asset locally. Use a Blob URL for seekable playback
// even on WebViews that do not send range requests to the asset handler.
let pendingLoop
releaseBundledTrack=()=>{
 if(!initialSrc)return
 URL.revokeObjectURL(initialSrc)
 initialSrc=null
 pendingLoop=null
}
loadBundledTrack=()=>{
 if(!pendingLoop){
  pendingLoop=fetch('loop.ogg').then(response=>{
   if(!response.ok)throw new Error('Missing bundled track')
   return response.blob()
  }).then(blob=>{
   if(!blob.size)throw new Error('Empty bundled track')
   if(current!==0){pendingLoop=null;return}
   initialSrc=URL.createObjectURL(blob)
   localSong.src=initialSrc
  }).catch(error=>{
   pendingLoop=null
   throw error
  })
 }
 return pendingLoop
}
