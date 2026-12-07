#!/usr/bin/env python3
"""Capture native AVBD/XPBD dynamics at 60 Hz for the website's method examples."""
import argparse, json, sys
from pathlib import Path
import numpy as np

p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--engine',choices=['avbd','xpbd'],required=True);p.add_argument('--bend',type=float,default=.018);a=p.parse_args()
sys.path.insert(0,str(a.repo/'mind-cable-v5'))
from sim.table4_physics import PhysicsForward
import warp as wp

a.out.mkdir(parents=True,exist_ok=True)
radius=.009
u=np.linspace(-1,1,41)
initial=np.c_[.50+.055*np.sin(np.pi*u),.38*u,np.full(len(u),.75+radius+.001)]
pegs=np.array([[.39,-.14,.018,.065],[.61,.14,.018,.065]])
f=PhysicsForward(a.engine,initial,pegs,worlds=1,radius=radius,density=800,bend=a.bend,damping=.004,friction=.55,substeps=16,iterations=32 if a.engine=='avbd' else 30)
# The motion is executed by the native solver. Capture all frames, never interpolate settled states.
f._frames(120)
indices=np.array([[10,30]])
frames=[];body_poses=[];grips=[];active=[];phases=[]
def step(count,phase,held):
 for i in range(count):
  f._frames(1);c=f.centers()[0].copy();frames.append(c);body_poses.append(getattr(f.s0,f.qname).numpy()[f.groups[0][:,0]].copy());grips.append(c[indices[0]].copy());active.append(held);phases.append(phase)
step(60,'initial',False)
f._pin(indices)
for phase,delta in [('lift',[[0,0,.09],[0,0,.09]]),('sweep',[[.065,.015,0],[-.045,-.015,0]]),('lower',[[0,0,-.09],[0,0,-.09]])]:
 start=getattr(f.s0,f.qname).numpy()[...,:3].copy()
 # Reuse native kinematic constraints at a small constant increment per simulated frame.
 for i in range(120):
  target=start.copy()
  for hand,node in enumerate(indices[0]):target[f.groups[0][node]]+=np.asarray(delta[hand])*(i+1)/120
  f.origin.assign(target);f.delta.zero_();f.tick.zero_()
  step(1,phase,True)
  if i%60==0:print(a.engine,phase,i,flush=True)
f._pin(None);step(120,'settle',False)
c=np.asarray(frames); lengths=np.linalg.norm(np.diff(c,axis=1),axis=2)
report=dict(engine=a.engine,frames=len(c),fps=60,radius=radius,pegs=pegs.tolist(),initial=initial.tolist(),density=800,bend=a.bend,damping=.004,friction=.55,substeps=16,iterations=f.iterations,finite=bool(np.isfinite(c).all()),length_ratio_range=[float(lengths.sum(1).min()/lengths.sum(1)[0]),float(lengths.sum(1).max()/lengths.sum(1)[0])],minimum_centerline_z=float(c[:,:,2].min()),maximum_frame_step_m=float(np.linalg.norm(np.diff(c,axis=0),axis=2).max()),purpose='New qualitative method demonstration; not a paper evaluation trial',motion='Native simulator output at 60 Hz, no temporal smoothing or pose morphing',grasp='Kinematic constraints at two interior hose stations')
if not report['finite'] or report['length_ratio_range'][1]>1.15:raise RuntimeError(report)
np.savez_compressed(a.out/(a.engine+'.npz'),cable=c,native_poses=np.asarray(body_poses),grips=np.asarray(grips),active=np.asarray(active),phase=np.asarray(phases),pegs=pegs,radius=radius,fps=60)
(a.out/(a.engine+'.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report|{'initial':'omitted'}),flush=True)
