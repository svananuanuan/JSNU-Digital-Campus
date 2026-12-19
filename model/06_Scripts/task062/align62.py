"""Update only four camera rotations after the common-eye fit. No mesh changes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from core62 import *
s=load(NEW);shots=data(A/'shots.json');ed=data(A/'edits.json')
poses=data(A/'poses.json')
assert set(poses)==set('S24_1 S24_2 S24_3 S24_4'.split())
for r in shots:
    if r['key'] not in poses:continue
    r.update(poses[r['key']])
    c=bpy.data.objects[r['camera']];c.rotation_euler=(V(r['target'])-c.location).to_track_quat('-Z','Y').to_euler()
    for k in r['ids']:ed[k].update(poses[r['key']])
bpy.context.view_layer.update()
assert s.camera.name.startswith('62 · A17')
bpy.ops.wm.save_as_mainfile(filepath=str(NEW),compress=True,copy=True)
save(A/'shots.json',shots);save(A/'edits.json',ed)
