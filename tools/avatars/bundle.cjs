// Run in tools/avatars after npm ci. Share the app's existing Three.js instance.
const fs = require('fs')
const licenses = ['three','@pixiv/three-vrm'].map(pkg =>
  fs.readFileSync('node_modules/'+pkg+'/LICENSE','utf8')).join('\n')
require('esbuild').build({
  stdin:{contents:`
    export {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'
    export {VRMLoaderPlugin,VRMUtils} from '@pixiv/three-vrm'
  `,resolveDir:process.cwd()},
  banner:{js:'/*\n'+licenses+'\n*/'},
  plugins:[{name:'reuse-three',setup(build){
    build.onResolve({filter:/^three$/},()=>({path:'three',namespace:'global'}))
    build.onLoad({filter:/.*/,namespace:'global'},()=>({contents:'module.exports=window.THREE'}))
  }}],
  bundle:true, minify:true, format:'iife',globalName:'AvatarLoader',
  outfile:'../../src/avatarLoader.js'
}).catch(()=>process.exit(1))
