# Game Pipeline Tools · Blender Python (3D assets, procedural geometry, animation, audio)

Python scripts used in my own game prototypes to move assets from raw files to the engine. Written with AI-assisted tools, directed and tested by me. Tested with Blender 4.4.

![AI-generated game character prepared in Blender](media/character-prepared.jpg)

*Example of an AI-generated character prepared for a game engine.*

| Script | What it does |
|---|---|
| [`blender/prepare_model.py`](blender/prepare_model.py) | Imports FBX/GLB, joins meshes, fixes pivot and scale, decimates, resizes the color texture, exports FBX and renders previews |
| [`blender/geo.py`](blender/geo.py) | Mesh builder with explicit UVs on a trim-sheet atlas |
| [`blender/pecas_telhado.py`](blender/pecas_telhado.py) | Modular rooftop pieces: fire escape, water tank, air conditioner, antenna, billboard, skylight |
| [`blender/lib_anim.py`](blender/lib_anim.py) | Key-pose animation library for the Unreal mannequin skeleton |
| [`blender/anim_escada.py`](blender/anim_escada.py) | Ladder climbing cycle with hands and feet locked to the rungs |
| [`audio/generate_sfx.py`](audio/generate_sfx.py) | Synthesizes game sound effects with NumPy |

## Usage

Run in the background, from the `blender` folder:

```
blender -b --factory-startup --python prepare_model.py -- <input.fbx|glb> <output.fbx> <height_m> <target_tris> <texture_px> <preview_folder>
```

```
python audio/generate_sfx.py
```

## Notes
- `geo.py` and `pecas_telhado.py` are modules: they need an atlas definition and a calling script.
- The animation scripts need a mannequin FBX exported from your own Unreal project (not included).
- Comments are in Portuguese.

© 2026 Leandro Ramos. All rights reserved. Shared for portfolio review.
