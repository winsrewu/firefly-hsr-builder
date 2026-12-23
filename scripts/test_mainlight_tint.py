"""Regression: FF_KeySun color tints the character; separate lit/shadow strength coefficients control brightness."""
import bpy, sys, json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
target=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else ROOT/'Firefly_HSR_Tune.blend'
FAIL=[]; REP={}
def ck(c,m):
    if not c: FAIL.append(m)
    return bool(c)
bpy.ops.wm.open_mainfile(filepath=str(target)); sc=bpy.context.scene; sun=bpy.data.objects.get('FF_KeySun'); hub=bpy.data.objects.get('FF_PARAM_HUB')
ck(sun is not None and hub is not None,'key-light tint test objects missing')
if FAIL: raise RuntimeError('; '.join(FAIL))
LK='FF_CTRL Key Light Lit Strength'; SK='FF_CTRL Key Light Shadow Strength'
FLK='FF_CTRL Face Key Light Lit Strength'; FSK='FF_CTRL Face Key Light Shadow Strength'
ck(all(k in hub.keys() for k in (LK,SK,FLK,FSK)),'key-light strength controls missing')
ck(all(abs(float(hub[k])-1.0)<1e-6 for k in (LK,SK,FLK,FSK)),'key-light strength defaults not 1.0')
ck('FF_CTRL Eye Key Light Lit Strength' not in hub.keys() and 'FF_CTRL Eye Key Light Shadow Strength' not in hub.keys(),'removed eye key-light controls are still present')
ck(all(abs(bpy.data.materials[n].node_tree.nodes['mmt_shading'].inputs['Use Key Light Strength'].default_value)<1e-6 for n in ('眼睛','眼白','眉毛','表情')),'eye area still uses key-light lit/shadow strength')
ck(abs(bpy.data.materials['头发'].node_tree.nodes['mmt_shading'].inputs['Use Key Light Strength'].default_value-1.0)<1e-6,'hair lost key-light strength')
ck(all(abs(sun.data.color[i]-1.0)<1e-5 for i in range(3)),'key light default color not white')
outdir=ROOT/'tmp'; outdir.mkdir(parents=True,exist_ok=True)
oldpct=sc.render.resolution_percentage; oldpath=sc.render.filepath; sc.render.resolution_percentage=50
def render(name):
    p=outdir/('keylight_'+name+'.png'); sc.render.filepath=str(p); bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(str(p),check_existing=False); a=np.empty(im.size[0]*im.size[1]*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(im.size[1],im.size[0],4)[:,:,:3].copy(); bpy.data.images.remove(im); return a
def upd():
    sun.update_tag(); hub.update_tag(); sc.update_tag(); bpy.context.view_layer.update()
base=render('white_default')
oldc=list(sun.data.color); sun.data.color=(1.0,0.2,0.2); upd(); red=render('red')
d=np.abs(red-base).max(axis=2); changed=int((d>0.01).sum()); mc=float(d[d>0.01].mean()) if changed else 0.0
ck(changed>10000 and d.max()>0.1 and mc>0.03,'red sun color did not tint character: changed=%d mean=%.3f max=%.3f'%(changed,mc,d.max())); REP['red_tint']={'changed':changed,'mean':round(mc,3),'max':round(float(d.max()),3)}
sun.data.color=oldc; upd()
hub[LK]=0.5; upd(); lit=render('lit_half')
dl=np.abs(lit-base).max(axis=2); cl=int((dl>0.01).sum()); ml=float(dl[dl>0.01].mean()) if cl else 0.0
ck(cl>10000 and ml>0.03,'lit strength 0.5 did not change character: changed=%d mean=%.3f'%(cl,ml)); REP['lit_half']={'changed':cl,'mean':round(ml,3),'max':round(float(dl.max()),3)}
hub[LK]=1.0; hub[SK]=0.5; upd(); sh=render('shadow_half')
ds=np.abs(sh-base).max(axis=2); cs=int((ds>0.01).sum()); ms=float(ds[ds>0.01].mean()) if cs else 0.0
ck(cs>10000 and ms>0.03,'shadow strength 0.5 did not change character: changed=%d mean=%.3f'%(cs,ms)); REP['shadow_half']={'changed':cs,'mean':round(ms,3),'max':round(float(ds.max()),3)}
ck(int((np.abs(lit-sh).max(axis=2)>0.01).sum())>1000,'lit and shadow coefficients are not distinct effects')
hub[SK]=1.0; upd()
hub[FLK]=0.5; upd(); face_lit=render('face_lit_half'); dfl=np.abs(face_lit-base).max(axis=2); cfl=int((dfl>0.01).sum())
ck(cfl>1000,'face lit strength 0.5 did not change the face: changed=%d'%cfl); REP['face_lit_half']={'changed':cfl}
hub[FLK]=1.0; hub[FSK]=0.5; upd(); face_sh=render('face_shadow_half'); dfs=np.abs(face_sh-base).max(axis=2); cfs=int((dfs>0.01).sum())
ck(cfs>1000,'face shadow strength 0.5 did not change the face: changed=%d'%cfs); REP['face_shadow_half']={'changed':cfs}
hub[FSK]=1.0; upd()
face_mask=(dfl>0.01)|(dfs>0.01)
red_diff=np.abs(red-base).max(axis=2)
ck(int((red_diff[face_mask]>0.01).sum())>1000,'red sun color did not tint the face')
# No permanent state means the render should return to baseline; allow tiny TAA noise.
dre=np.abs(render('restored')-base).max(axis=2); ck(float(dre.max())<0.05,'key light controls did not restore to baseline: max=%.4f'%float(dre.max()))
sc.render.resolution_percentage=oldpct; sc.render.filepath=oldpath
print('MAINLIGHT_TINT_TEST',json.dumps(REP,ensure_ascii=False))
if FAIL: raise RuntimeError('MAINLIGHT_TINT_FAIL: '+ '; '.join(FAIL))
print('MAINLIGHT_TINT_TEST_OK')
