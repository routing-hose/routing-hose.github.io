#!/usr/bin/env python3
"""Render selected original MPPI timeline frames at native 1920x1080."""
import argparse,sys,json,time
from pathlib import Path
import numpy as np
import bpy
p=argparse.ArgumentParser();p.add_argument('--preview',action='store_true');p.add_argument('--renderer',choices=['eevee','cycles'],default='eevee');p.add_argument('--samples',type=int,default=32);a=p.parse_args()
sys.path.insert(0,'/home/uksang/Projects/blender-robot-render')
from render.render_mppi_run import Scene,configure
bundle=Path('/mnt/storage/uksang/Projects/hose-routing/outputs/mppi_real/run_20260911_223820/blender_nogoal')
out=Path('/mnt/storage/uksang/Projects/hose-routing/outputs/thin_slides_hd')/('planning' if a.renderer=='cycles' else 'planning-eevee');out.mkdir(parents=True,exist_ok=True)
tl=json.loads((bundle/'timeline.json').read_text());arrays=dict(np.load(bundle/'timeline.npz'))
# The authored highlight is the source timeline starting at frame 432, at exactly 4x.
intervals=[(0,78),(152,223),(296,367),(442,511),(585,656)]
indices=[432+4*i for s,e in intervals for i in range(s,e)]
scene=Scene(bundle,tl,arrays,None);configure((1920,1080),a.samples)
s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=6
if a.renderer=='eevee':
 s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=64;s.eevee.use_raytracing=True
if a.preview:indices=[480,1104,1824]
start=time.monotonic()
for k,f in enumerate(indices):
 path=out/f'f{f:05d}.png'
 if path.exists():continue
 s.frame_set(f);scene.apply(f);s.render.filepath=str(path);bpy.ops.render.render(write_still=True)
 if k%15==0:print('PROGRESS',k,len(indices),round(time.monotonic()-start,1),flush=True)
print('DONE',len(indices),round(time.monotonic()-start,1),flush=True)
