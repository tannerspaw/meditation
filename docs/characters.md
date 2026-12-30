# Characters in Purrvana

Open the gear on the home screen and choose **Settings → Character → Import character**. The new character replaces Tanner in the scene. Pick the same gear to switch back or remove a saved character. Removing the selected import restores Tanner. Files and the selection live in a separate IndexedDB database on this device. Keep your original files.

- **GLB** — Use a seated model with Y up and the face toward +Z. Optional nodes named `Breath`, `Head` and `Tail` control torso, nod and sway. The app uses the default scene and adds breathing motion. Without a Breath node the model moves as a unit.
- **VRM** — The importer uses the humanoid skeleton to pose limbs and the blink expression to close eyes when available. Results depend on body proportions, clothes, rig and spring bones. Automatic posing is experimental.

Use one self-contained file up to 25 MB with embedded PNG or JPEG textures. The importer rejects external assets and unsupported compression. See the [latest character authoring skill](https://github.com/tannerspaw/purrvana/blob/main/.agents/skills/purrvana-character/SKILL.md) for the modeling guide.

## Development

The checked-in loader shares Three.js r160 with the scene. It includes GLTFLoader from Three.js and @pixiv/three-vrm 2.1.0. Their license notices are in the bundle. No CDN is used. To regenerate it, run `npm ci` and `node bundle.cjs` in `tools/avatars`.

Build the APK with `bash android/build.sh` and run `python tests/characters.py` with Chromium and Python Playwright installed. For a manual check, import the same [Rhapsody model](../.agents/skills/purrvana-character/Rhapsody.glb) used by the test on your device. Verify the About link opens the system browser and that returning to the app preserves the selected character.
