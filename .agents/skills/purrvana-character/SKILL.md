---
name: purrvana-character
description: Create, customize and check original seated 3D meditation characters for Purrvana. Use for Purrvana avatars, companions, GLB exports, or characters that breathe in sync with the guide.
---

# Purrvana character creator

Deliver a usable, self-contained binary glTF 2.0 file named after the character, plus editable source. The app displays the filename stem. Keep it under 36 characters. The skill works with Python 3.9+ and the standard library. Import requires a Purrvana build with Settings → Character.

## Create a character

1. Use the requested species, colors, clothing and distinctive features. If unspecified, choose an original design. Preserve the user's supplied references and ownership constraints. Aim for a readable silhouette, peaceful closed eyes, relaxed hands, and a stable seated pose.
2. Resolve paths relative to this skill. Copy `scripts/character.py` and `scripts/rhapsody.py` into a working folder. Include `scripts/occlusion.js` for optional ambient shading. Rename the recipe and change its geometry, colors, scene name and default output filename. Leave the bundled sample intact. Design original features unless the user requests a Rhapsody variant.
3. Run the recipe with the destination GLB path as its argument. Build actual 3D shapes, verify multiple camera angles and revise anything floating or intersecting. Do not substitute a flat image. If Blender is available, custom meshes exported to the same contract also work.
4. Run scripts/check.py on the file. This checks container structure, geometry budgets and motion names. Also run Khronos glTF Validator if available. Never claim a visual or app test that was not performed.
5. Return the GLB, editable recipe with its helper, any preview, and the import path. Keep the source files out of the GLB. The app only needs the model.

## Example

The bundled `Rhapsody.glb` shows a cross-legged character with relaxed hands, layered wings and separate `Seat`, `Breath` and `Head` nodes. From the skill folder, check the example and rebuild it under a separate filename.

```sh
python3 scripts/check.py Rhapsody.glb
python3 scripts/rhapsody.py Rhapsody-rebuilt.glb
python3 scripts/check.py Rhapsody-rebuilt.glb
```

On Windows, use `py` or `python` in place of `python3`. When Node.js is available, the recipe runs `scripts/occlusion.js` to reproduce the bundled shading. Python alone generates the same geometry without ambient shading.

## Geometry and motion

Use right-handed glTF coordinates. Y points up, the character faces +Z, and X spans the screen. Place the seat near Y=0, hips near 0.45, shoulders near 1.4, and face near 2.0. Aim for 2.6 units high and under 2.8 wide, including ears and tail. The app centers and uniformly fits the bounds. Exclude backdrops, ground, cameras, lights and distant props.

The helper accepts world-space coordinates. Each part supports oval('RRGGBB', (x,y,z), (rx,ry,rz), tilt_in_radians) and curve('RRGGBB', [point, ...], radius). Use positive radii and smooth nondegenerate paths. Build bilateral details with a loop over -1 and +1. Place facial marks just ahead of the curved face. Keep the worst-case breath and tail motion clear of other surfaces.

| Python part | glTF node | Purpose |
| --- | --- | --- |
| base | Seat | Required by helper. Keep folded legs and feet fixed. |
| body | Breath | Required by helper. Chest, sleeves and arms move with the inhale. Pivot at hips. |
| head | Head | Optional child of Breath. Put ears, hair and face here. Pivot at neck. |
| tail | Tail | Optional separate root. Pivot at the tail base. |

Names are case-sensitive. Use one node per role with identity rest rotation. For a GLB without Breath the whole model gently scales. Bake the seated pose into the default scene. The app ignores authored animation clips. A standing GLB stays standing. For an existing humanoid VRM, preserve its real rig and metadata and use the VRM importer. Renaming a GLB does not create a VRM.

## Mobile checks

Prefer under 50,000 triangles, 12 primitives, 5 MB and 1024 px textures. Hard limits include 25,000,000 bytes, 300,000 vertices, 300 mesh primitives, 1,500 nodes and 32 embedded PNG/JPEG images up to 4096 px per side and 24 megapixels combined. Avoid external URIs, compression extensions and GPU instancing. Use sRGB hex colors with the helper, which writes linear vertex colors.

When the app is available, open Settings → Character → Import character. Check Home, Close up, orbit, inhale, hold, exhale, pause, resume and reload. Confirm legs stay grounded, the face remains readable and the timer stays clear. Return to Tanner to check cleanup. Report any unsupported features or untested behavior.
