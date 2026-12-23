# Firefly HSR builder

![Firefly HSR banner](firefly_banner.png)

## What this project does

This is a reproducible Blender build pipeline for the Firefly HSR model package. Taking the user's own `流萤3.0.pmx` plus official Firefly source geometry/textures (asset-tree or FBX) as inputs, it bootstraps working data, rebuilds the Lookdev / Toon / Physics / Comp Asset files and produces the Tune plus its companion export. It is a source-only builder, not a redistributable model pack: user source files stay outside the repository.

Code-only build pipeline. The repository contains **no game assets**: no `.blend` outputs, textures, PMX/FBX/OBJ files, logs, renders, or backups.

The generated blends are self-contained at runtime: the MMT node groups are embedded, no library links are used, and no add-on installation is needed to open or render them. The final guard disables the MMT toon toggles and renames the embedded main group/label so an unmodified, normally-installed MikuMikuToon cannot treat the saved nodes as its own; the vendored add-on additionally honours `ff_runtime_guard`.

## Build

```bash
python rebuild.py --pmx <流萤3.0.pmx> --source <official asset-tree> --extra-texture <W_168_Miss_FaceMap_00.png> --out-dir <out> --asset-mode embedded
```

- `--source` is repeatable and accepts an asset-tree folder or an FBX.
- `--asset-mode embedded|external`; `--archive out.zip`; `--verify-only` reruns [verify_built.py](scripts/verify_built.py) only (the seven regression tests run during a full rebuild).
- For FBX-only use, pass official textures separately: `--extra-texture <asset-tree>/Texture2D --extra-texture <...>/W_168_Miss_FaceMap_00.png`. Pass only the W168 file from that folder; the folder also contains older duplicate official textures.

## Main light and eye shading

`FF_KeySun.data.color` is the main-light tint. White is neutral; other colors multiply the face and the `FF_Toon_Shading` materials.

Strength is stored on the `FF_PARAM_HUB` object:

- `FF_CTRL Key Light Lit Strength` / `FF_CTRL Key Light Shadow Strength` control the lit and shadow brightness of non-eye `FF_Toon_Shading` materials (hair, body, clothing, accessories).
- `FF_CTRL Face Key Light Lit Strength` / `FF_CTRL Face Key Light Shadow Strength` control the lit and shadow brightness of the face separately.

The eye-area materials (`眼睛`, `眼白`, `眉毛`, `表情`) do not receive object-cast shadows or Face SDF toon shading. Their overall brightness is controlled by `FF_CTRL Eye Region Brightness`, while their base color still receives the main-light tint. The strength controls default to 1.0. The embedded `FF_TUNING_GUIDE` text block in the Tune file lists the controls, and `FF_TUNE_RESET.py` resets the hub values.

## Adding your own scene objects

The collection `FF | Firefly` is reserved for the character and its managed render setup. Do not link unrelated meshes, planes, props, lights, or helper objects into it. The EyeThrough and EyeShadow passes exclude that collection deliberately, so an object placed there will not occlude those passes correctly.

Put extra objects in a separate collection or directly in the scene root (Scene Collection). Leave the managed `FF | ...` collections and their membership intact.

## License

Original project code: **GPL-3.0-or-later** — see [LICENSE](LICENSE). The vendored MikuMikuToon addon is GPL-3.0-or-later, Copyright 2025-2026 BVan; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Its render credit is **Render: BVan**.

## Acknowledgements

- [stalomeow / StarRailNPRShader](https://github.com/stalomeow/StarRailNPRShader) and [Gaolingx / HonkaiStarRailToonShader](https://github.com/Gaolingx/HonkaiStarRailToonShader) for publicly sharing their Star Rail shader references.
- **MikuMikuToon 4.3.4** by **BVan** for the toon shading foundation.
- **miHoYo (米哈游)** for creating *Honkai: Star Rail*, the Firefly character and the original reference assets.

These references were used for research and interoperability. This project is not affiliated with or endorsed by any of them; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for license details.

## Version

Current version is recorded only in [`VERSION`](VERSION). Script filenames carry no version suffix. See [AGENTS.md](AGENTS.md) for the development/commit rules.
