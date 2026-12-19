"""Turn C05 around the footprint centre and maintain existing building and library links."""
import sys,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import core62 as c
from core62 import *
lib=A/'QS62_Architecture.blend'
prev=O/'Preview'/'C05_prior'
prev.mkdir(exist_ok=True)
if not (prev/NEW.name).exists():
    assert sha(NEW)=='f572be4b223565c2ec5bac3f4bce8f996ca5753e2f150be3482f483415df0c1f'
    for path in [NEW,lib,A/'shots.json',A/'edits.json',A/'validation.json',O/'Final/C05.png']:
        shutil.copy2(path,prev/path.name)
s=load(prev/NEW.name);c.s=s;c.obj=roots(s);r=c.obj['C05']
assert len(r.children)==1
child=r.children[0]
print('C05 sets',[a.name for a in child.users_collection])
c.rootcol={'C05':next(x for x in child.users_collection if x.name.startswith('C05'))}
c.grouped=next(q for q in bpy.data.collections if q.name.startswith('02 | 宿舍合建长翼'))
c.ground=BVHTree.FromObject(next(o for o in s.objects if 'sample_count' in o),bpy.context.evaluated_depsgraph_get())
for k,n in zip('al ss dk ash gr sg clay gold'.split(),'浅色铝板 拉丝钢 深色窗框 暖色花岗岩 青灰花岗岩 灰白抹灰 暗红陶板 金属题字'.split()):setattr(c,k,mat(n))
c.glass=[mat('反射玻璃 '+str(i)) for i in range(6)]
c.blue=mat('宿舍青绿窗玻璃');c.font=bpy.data.fonts.load('C:/Windows/Fonts/msyh.ttc')
import dining62
def cloud(m):
    return np.array([(m.matrix_world@v.co)[:] for v in m.data.vertices])
body=cloud(r)[:16];origins={k:list(o.location) for k,o in c.obj.items()}
spec=dining62.c05_front()
o=next(m for m in r.children if m!=child)
child.data=o.data
bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update()
assert max(min(np.linalg.norm(cloud(r)[:16]-pt,axis=1)) for pt in body)<.001
assert all(origins[k]==list(o.location) for k,o in c.obj.items())
assert len(data(A/'C05_road.json')['trees'])==3
shots=data(prev/'shots.json');ed=data(prev/'edits.json')
ed['C05'].update(spec);r['QS62_change']=spec['change'];r['QS62_limit']=r['QS62_review']=spec['limit']
sh=next(sh for sh in shots if sh['key']=='C05');sh.update(spec)
camera=bpy.data.objects[sh['camera']];camera.location=sh['eye'];camera.rotation_euler=(V(sh['target'])-camera.location).to_track_quat('-Z','Y').to_euler()
bpy.context.view_layer.update()
pack=bpy.data.collections.get('QS62 | 逐栋重建')
if pack is None:
    pack=bpy.data.collections.new('QS62 | 逐栋重建')
    for k in sorted(ed):
        a=group(k+' · '+c.obj[k].get('name',k),pack)
        for m in [c.obj[k]]+list(c.obj[k].children_recursive):
            if not m.hide_render:a.objects.link(m)
    pack.children.link(next(q for q in bpy.data.collections if q.name.startswith('02 | 宿舍合建长翼')))
assert len(pack.children)==59 and child.name in pack.all_objects
bpy.data.libraries.write(str(lib),{pack},fake_user=True,compress=True)
s.frame_set(370)
bpy.ops.wm.save_as_mainfile(filepath=str(NEW),compress=True,copy=True,relative_remap=False)
save(A/'edits.json',ed);save(A/'shots.json',shots)
print('Saved',sha(NEW),sh)
