# Rendering reference

This is a short reference for how the Tune file renders and what the `FF_PARAM_HUB` controls do. Build stages live in [`rebuild.py`](rebuild.py); this page intentionally does not duplicate them.

## How the render is assembled

- **Main pass (`ViewLayer`)** renders the whole character. `FF_KeySun.rotation_euler` drives `world.mmt_live_light`, so it controls the toon light direction. `FF_KeySun.data.color` is the main-light tint (white is neutral); `FF_KeySun.data.energy` drives the existing brightness responses. The face uses the FaceMap alpha SDF for its light/shadow threshold; body/hair use the toon shading groups with their own body-shadow setup.
- **Eye-through (`FF_EyeThrough`)** is a separate view layer containing `FF_ET_EYE` (only `眼睛`, `眼白`, `眉毛`, `表情`) and `FF_ET_BLOCK` (non-eye, non-hair holdout geometry). Hair is excluded, so it cannot block the eye colour. Its `MMT_EyeColour` and `MMT_EyeMask` AOVs are combined by the `FF EyeThrough Alpha` compositor group: `EyeColour.a * EyeMask * FF_CTRL EyeThrough Max Opacity`. `EyeMask` includes the front gate and the yaw fade `0.8 * max(0, cos yaw)`.
- **EyeShadow (`FF_EyeShadowMask`)** is a one-material mask view layer for the separate `FF_EyeShadow` mesh (the PMX `眼睛1` upper-eye islands). The mesh follows the face shape keys. The compositor uses the mask AOV to multiply the image by `FF_CTRL EyeShadow Colour`.

Compositing order: main image → eye-through colour over main → restore background → EyeShadow multiply → final output. The main layer and eye layer exclude the helper collections and the EyeShadow layer; `film_transparent` stays enabled for the eye layer alpha. `FF_TUNE_CAM_FACE` is the default 840×640 face camera; `FF_TUNE_CAM_FULL` is the 660×800 full-body camera (switch camera and resolution manually).

Eye-area materials do not use Face SDF, object-cast shadows, or the key-light lit/shadow strength pairs. They use the straight material texture with `FF_CTRL Eye Region Brightness` and the main-light tint. Face materials have their own Face Key Light lit/shadow pair; all other `FF_Toon_Shading` materials use the global Key Light pair.

All controls below are object custom properties on `FF_PARAM_HUB` (Outliner → Object Properties → Custom Properties); edits update immediately through drivers. The `FF_TUNING_GUIDE` text block is embedded in the Tune file and `FF_TUNE_RESET.py` resets all 17 values.

## `FF_CTRL` controls

### Face SDF and AO

| Control | Default | What it means |
| --- | ---: | --- |
| `FF_CTRL Face SDF Angle Offset` | 0.0 | Shifts the face SDF threshold; higher gives more shadow. |
| `FF_CTRL Face SDF Curve Mix` | 0.7 | Blends the plain `acos(...) / π` angle (0) with the 49-knot coverage-calibrated curve (1). |
| `FF_CTRL Face SDF Threshold Max` | 0.90 | Upper clamp for the face SDF threshold; protects the nose highlight in backlight. |
| `FF_CTRL SDF Edge Half Width` | 0.006 | Half width of the smoothstep around the threshold; larger is softer. |
| `FF_CTRL AO Amount` | 0.65 | Face AO mix: 0 = none, 1 = full AO. |
| `FF_CTRL AO Distance` | 0.08 | Face AO search distance in scene metres. |
| `FF_CTRL Light Side Threshold` | 0.0 | X threshold for choosing the normal or mirrored FaceMap side; 0 is the usual light-side flip. |
| `FF_CTRL Head Forward` | (0, -1, 0) | World-space face-forward vector, driven by the `頭` bone; read-only. |

### Eye area, eye-through and outline

| Control | Default | What it means |
| --- | ---: | --- |
| `FF_CTRL EyeThrough Max Opacity` | 0.40 | Maximum eye-through overlay alpha at yaw 0 (0–1); actual alpha also includes colour alpha, the front gate and yaw fade. |
| `FF_CTRL Eye Region Brightness` | 0.8 | Overall brightness multiplier for `眼睛` / `眼白` / `眉毛` / `表情`; stacks with the main-light energy response. |
| `FF_CTRL EyeShadow Colour` | (0.375, 0.389, 0.443, 1.0) | Linear RGB multiply colour for the EyeShadow mask; alpha is ignored. |
| `FF_CTRL Outline Width` | 0.00085 | Normal outline width in metres; applies where the outline mask is nonzero. |

### Main-light strengths and body shadow

| Control | Default | What it means |
| --- | ---: | --- |
| `FF_CTRL Key Light Lit Strength` | 1.0 | Lit-side brightness factor for non-eye `FF_Toon_Shading` materials (hair, body, clothing, accessories). |
| `FF_CTRL Key Light Shadow Strength` | 1.0 | Shadow-side brightness factor for those same materials. |
| `FF_CTRL Face Key Light Lit Strength` | 1.0 | Lit-side brightness factor for the face only. |
| `FF_CTRL Face Key Light Shadow Strength` | 1.0 | Shadow-side brightness factor for the face only. |
| `FF_CTRL Body Main Shadow Half Width` | 0.1 | Half width of the body main-light shadow edge; lower is harder, 0 is binary. Does not affect face SDF. |

All four strength entries use `factor = ShadowStrength + (LitStrength - ShadowStrength) * lit_mask`; 1.0 is neutral. The eye area is excluded from these pairs and uses `FF_CTRL Eye Region Brightness`.