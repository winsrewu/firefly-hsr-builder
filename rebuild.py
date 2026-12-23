#!/usr/bin/env python3
"""Firefly HSR  - one-command rebuild orchestrator.

Run with ordinary Python (not blender's --python):
    python rebuild.py            # full rebuild in this folder
    python rebuild.py --dry-run  # print the stage order only
    python rebuild.py --verify-only
"""
from __future__ import annotations
import argparse, hashlib, os, shutil, subprocess, time, zipfile
from pathlib import Path
from scripts.ff_model_sources import select_models

ROOT = Path(__file__).resolve().parent
BLENDER = Path(os.environ.get('BLENDER_EXE', r'C:\Program Files\Blender Foundation\Blender 5.1\blender.exe'))
LOG_DIR = ROOT / 'logs'

# Required input: user-supplied original PMX import snapshot. It is never written.
SOURCE_INPUT = ROOT / 'source_import.blend'

LIGHTING_STAGES = ['apply_lighting.py', 'apply_hair_lightmap_skin.py', 'apply_warm_fill_eye_through.py']
FACE_STAGES = ['apply_real_facemap_sdf.py', 'apply_face_sdf_crisp.py',
             'apply_face_contrast_skin_soft.py', 'apply_face_contrast.py',
             'apply_direct_face_sdf_ramp.py', 'apply_single_shadow_stronger.py',
             'apply_face_emission_hard.py', 'apply_face_contrast_ao.py',
             'apply_face_tone.py', 'apply_face_channel_flip.py']
FACE_RESPONSE_STAGES = ['apply_live_light_attr_fix.py', 'apply_physics_face_direction.py',
             'apply_dynamic_face_threshold.py', 'apply_face_sdf_rounding.py',
             'apply_revert_facemap_blur.py', 'apply_control_layer.py',
             'apply_less_pale_lit_colour.py', 'apply_calibrated_face_colours.py',
             'apply_mainlight_driver_and_tolight.py', 'apply_final_face_colours.py',
             'apply_restore_face_side_convention.py']


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def run_blender(script: str, *args: str) -> None:
    """Run one proven stage in a fresh factory-startup Blender.  Stop on any traceback."""
    sp = ROOT / script
    if not sp.exists(): raise FileNotFoundError(sp)
    cmd = [str(BLENDER), '-b', '--factory-startup', '--python', str(sp)]
    if args: cmd += ['--', *args]
    LOG_DIR.mkdir(exist_ok=True)
    log = LOG_DIR / (sp.stem + ('_' + Path(args[0]).stem if args else '') + '.log')
    print('RUN', script, flush=True)
    t = time.time()
    p = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    log.write_text(p.stdout, encoding='utf-8')
    if 'Traceback (most recent call last)' in p.stdout or p.returncode != 0:
        print(p.stdout[-4000:].encode('ascii','backslashreplace').decode('ascii')); raise RuntimeError(f'stage failed: {script} (log {log})')
    print('  ok %.1fs' % (time.time() - t), flush=True)


ADDON_ZIP = ROOT / 'refs_v7' / 'mikumikutoon-v4.3.4.zip'
ADDON_SHA = '1517b18ca684115004952d1e02cbfaf1219137595d9a566ae6da8bab0d5d5d53'


def ensure_addon() -> None:
    """The kit ships the MMT zip; unpack it on first run."""
    pkg = ROOT / 'refs_v7' / 'miku_miku_toon'
    if (pkg / '__init__.py').exists(): return
    if sha(ADDON_ZIP) != ADDON_SHA: raise RuntimeError('MikuMikuToon zip sha mismatch')
    with zipfile.ZipFile(ADDON_ZIP) as z: z.extractall(pkg)


def build(model_args=None) -> None:
    if not SOURCE_INPUT.exists(): raise SystemExit('Place source_import.blend in this folder first (read-only input).')
    if not BLENDER.exists(): raise SystemExit('Blender not found: ' + str(BLENDER))
    models = select_models(model_args or None)
    if models:
        print('MODEL_SOURCES_ACCEPTED count=%d' % len(models), flush=True)
    else:
        print('MODEL_SOURCES none supplied; FBX inputs optional; source_import.blend + baked hair source remain sufficient', flush=True)
    src_hash = sha(SOURCE_INPUT); print('SHA source_import.blend', src_hash)
    # Tune is generated at the end; a stale Tune from a previous build would be edited by mid-chain stages and fail the hub stage.
    stale_tune=ROOT/'Firefly_HSR_Tune.blend'
    if stale_tune.exists(): stale_tune.unlink(); print('REMOVED_STALE_TUNE', flush=True)
    ensure_addon()
    # --- V7: original import -> MMT one-click -> cleanup -> stage/lookdev/toon
    run_blender('scripts/rebuild_oneclick_from_source.py')
    run_blender('scripts/test_mmt_fix1.py')
    run_blender('scripts/build_stage_from_mmt.py')
    shutil.copyfile(ROOT/'stage_scene_v7.blend', ROOT/'stage_scene.blend')
    run_blender('scripts/build_lookdev_from_mmt_fix.py')
    run_blender('scripts/finalize_blend.py')
    # V8 takes ONE path via argv: run it for both files (default would only do Toon).
    run_blender('scripts/apply_fixes.py', str(ROOT/'Firefly_HSR_Lookdev.blend'))
    run_blender('scripts/apply_fixes.py', str(ROOT/'Firefly_HSR_Toon.blend'))
    for s in ['apply_early_hair_look.py', 'apply_early_hair_look_correction.py', 'apply_facemap_sdf.py']:
        run_blender('scripts/' + s)
    # V15 needs NONZERO FaceMap RG.  apply_v11 wrote all zeros; regenerate before V15.
    run_blender('scripts/test_rebuild_facemap_rg.py')
    shutil.copyfile(ROOT/'textures/FF_HSR_FaceMap_W168_SDF_RG_v2.png', ROOT/'textures/FF_HSR_FaceMap_W168_SDF_RG.png')
    for s in LIGHTING_STAGES: run_blender('scripts/' + s)
    for s in FACE_STAGES: run_blender('scripts/' + s)
    run_blender('scripts/build_physics_blend.py')
    for s in FACE_RESPONSE_STAGES: run_blender('scripts/' + s)
    # 2026-12-22: allow negative cos in V28 -> acos covers back hemisphere (no shadow stall at >270deg).
    run_blender('scripts/apply_backlight_acos_fix.py')
    run_blender('scripts/apply_flip_key_sun_light_sign.py')
    # V34: use all remaining official Body/Face/Hair maps (Color alpha glow, Body LightMap, Warm/Cool Ramp).
    run_blender('scripts/apply_official_textures.py')
    # Tune is the Lookdev tuning copy: create it here so all later stages that include Tune in FILES have it.
    run_blender('scripts/finalize_tune.py')
    run_blender('scripts/build_comp_asset.py')
    run_blender('scripts/apply_eyewhite_seethrough.py')
    run_blender('scripts/apply_eyethrough_hardgate.py')
    run_blender('scripts/apply_eyethrough_occlusion.py')
    run_blender('scripts/apply_eyethrough_angle_fade.py')
    run_blender('scripts/apply_face_threshold_cap.py')
    run_blender('scripts/apply_face_sdf_angle_curve.py')
    run_blender('scripts/centralize_eyethrough_alpha.py')
    run_blender('scripts/apply_clear_eye_mmt_outline.py')
    run_blender('scripts/apply_central_parameter_hub.py')
    run_blender('scripts/apply_reflection_light_gate.py')
    run_blender('scripts/apply_body_official_specular.py')
    run_blender('scripts/apply_face_shadowtint.py')
    run_blender('scripts/apply_face_skin_tint.py')
    run_blender('scripts/apply_face_tone_targets.py')
    run_blender('scripts/apply_final_targets_light_eye.py')
    run_blender('scripts/apply_neck_target_and_driver.py')
    run_blender('scripts/apply_gao_body_mainlight_shadow.py')
    run_blender('scripts/apply_skin_gao_shadow_state.py')
    run_blender('scripts/apply_body_light_energy_response.py')
    run_blender('scripts/apply_eye_object_shadow_off.py')
    run_blender('scripts/apply_class2_receiver_materials.py')
    run_blender('scripts/verify_comp_import.py')
    run_blender('scripts/apply_hair_fbx_swap.py')
    run_blender('scripts/apply_two_state_outline.py')
    run_blender('scripts/apply_node_autolayout.py')
    run_blender('scripts/cleanup_orphan_nodegroups.py')
    _pmx_eye=str(ROOT/'tmp'/'eyeshadow_from_pmx.obj')
    run_blender('scripts/bootstrap_eyeshadow_from_pmx.py','--source',str(SOURCE_INPUT),'--out',_pmx_eye)
    run_blender('scripts/apply_eyeshadow.py','--eye-obj',_pmx_eye,'--eye-scale','1.0')
    run_blender('scripts/finalize_tune.py')
    run_blender('scripts/apply_body_main_shadow_width.py')
    run_blender('scripts/apply_head_forward_bone_driver.py')
    run_blender('scripts/apply_mouth_outline_angle.py')
    run_blender('scripts/apply_key_light_tint.py')
    for _gf in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']:
        run_blender('scripts/protect_from_addon.py', _gf)
    run_blender('scripts/verify_built.py')
    run_blender('scripts/test_head_pose45.py')
    run_blender('scripts/test_eyethrough_sync.py')
    run_blender('scripts/test_eyeshadow_shapekeys.py')
    run_blender('scripts/test_mainlight_tint.py')
    run_blender('scripts/test_postfx_occluder.py')
    if sha(SOURCE_INPUT) != src_hash:
        raise RuntimeError('source_import.blend was modified by a stage!')
    for f in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']:
        if not (ROOT/f).exists(): raise FileNotFoundError(f)
    # Stable working copy for the user's manual mask editing (outside the publishable repo).
    fixed=Path(os.environ.get('FF_FIXED_TUNE', str(ROOT.parent/'Firefly_HSR_DEV'/'Firefly_HSR_Tune_latest.blend')))
    fixed.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(ROOT/'Firefly_HSR_Tune.blend', fixed)
    print('FIXED_TUNE_COPY', fixed, flush=True)
    print('REBUILD_COMPLETE')


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--verify-only', action='store_true')
    ap.add_argument('--model-fbx', '--source', dest='model_fbx', action='append', metavar='SOURCE_PATH',
                    help='optional official source input: FBX path or asset-tree folder; repeatable. No fingerprints are stored.')
    ap.add_argument('--out-dir', metavar='DIR', help='also export the finished  Tune into this directory.')
    ap.add_argument('--asset-mode', choices=['embedded','external'], default='embedded', help='export mode with --out-dir: packed blend, or blend + relative textures/ folder.')
    ap.add_argument('--archive', metavar='ZIP', help='optional zip archive of the exported output directory.')
    ap.add_argument('--extra-texture', action='append', metavar='PATH', help='optional file/dir with raw official textures outside the asset-tree (e.g. W_168_Miss_FaceMap_00.png).')
    ap.add_argument('--pmx', metavar='PMX_PATH',
                    help='required for a reproducible build: user-supplied 流萤3.0.pmx. Imported into the read-only source_import.blend before the stage chain.')
    a = ap.parse_args()
    try:
        models = select_models(a.model_fbx or None)
    except Exception as e:
        ap.error(str(e))
    if models: print('MODEL_SOURCES_ACCEPTED', len(models), flush=True)
    elif a.model_fbx: ap.error('no accepted source model selected')
    if a.dry_run:
        print('plus: oneclick, mmt_fix, stage/lookdev/finalize, fixes x2, early hair look, facemap, physics, comp, hair swap, two_state_outline, node_autolayout, cleanup, eyeshadow, tune finalize, verify')
        print('model sources accepted: ' + (', '.join(m['id'] for m in models) if models else 'none (build still valid from source_import.blend)'))
        return
    if a.verify_only:
        run_blender('scripts/verify_built.py')
        if a.out_dir: export_tune(a)
        return
    if a.pmx:
        pmx=Path(a.pmx).expanduser().resolve()
        if not pmx.is_file(): ap.error('PMX not found: '+str(pmx))
        if pmx.suffix.lower()!='.pmx': ap.error('--pmx must be a .pmx file')
        print('IMPORT_PMX', ascii(pmx.name), flush=True)
        os.environ['FF_PMX_PATH']=str(pmx)
        from scripts.bootstrap_textures import bootstrap
        bootstrap(pmx,[m['path'] for m in models if m.get('kind')=='asset-tree'],a.extra_texture or [])
        _tree=next((m['path'] for m in models if m.get('kind')=='asset-tree'), None)
        _fbx=next((m['path'] for m in models if m.get('kind')=='fbx'), None)
        if _tree:
            run_blender('scripts/bootstrap_hair_source.py','--asset-tree',_tree,'--out',str(ROOT/'hair_fbx_rigged_source.blend'))
        elif _fbx:
            run_blender('scripts/bootstrap_hair_source.py','--hair-fbx',_fbx,'--out',str(ROOT/'hair_fbx_rigged_source.blend'))
        else:
            print('HAIR_BOOTSTRAP_SKIPPED: no asset-tree or FBX source input', flush=True)
        run_blender('scripts/import_firefly_pmx.py','--pmx',str(pmx),'--out',str(SOURCE_INPUT))
    build(a.model_fbx)
    if a.out_dir: export_tune(a)


def export_tune(a) -> None:
    args=['--source',str(ROOT/'Firefly_HSR_Tune.blend'),'--out-dir',str(Path(a.out_dir).expanduser().resolve()),'--asset-mode',a.asset_mode]
    if a.archive: args += ['--archive',str(Path(a.archive).expanduser().resolve())]
    run_blender('scripts/export_tune.py', *args)


if __name__ == '__main__': main()
