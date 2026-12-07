#!/usr/bin/env python3
"""Native PhysX capsule-chain example, using the repository's USD scene builder."""
import argparse,json,sys
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
from isaacsim import SimulationApp
app=SimulationApp({'headless':True,'hide_ui':True,'renderer':'RayTracedLighting'})
import omni.usd
from pxr import UsdPhysics
from isaacsim.core.api import World
from isaacsim.core.prims import RigidPrim
sys.path.insert(0,str(a.repo/'mind-cable/isaac'))
import dyn_scene as DS
u=np.linspace(-1,1,41);radius=.009
initial=np.c_[.50+.055*np.sin(np.pi*u),.38*u,np.full(len(u),.75+radius+.001)]
ends=np.concatenate([initial[:1]-(initial[1:2]-initial[:1])/2,(initial[:-1]+initial[1:])/2,initial[-1:]+(initial[-1:]-initial[-2:-1])/2])
pegs=np.array([[.39,-.14,.018,.065],[.61,.14,.018,.065]])
material=dict(cable_radius=radius,cable_length=float(np.linalg.norm(np.diff(ends,axis=0),axis=1).sum()),cable_segments=41,cable_density=800,bend_stiffness=.018,bend_damping=.004,cable_mu=.55,cable_x=.5)
episode=dict(mat=material,contact=dict(table_mu=.55,peg_mu=.55,restitution=0),solver=dict(pos_iters=64,vel_iters=8),pegs=[dict(zip(['x','y','radius','height'],map(float,row))) for row in pegs],cable_nodes_local=ends,model='d6_elastic',fixed_end=0)
omni.usd.get_context().new_stage();stage=omni.usd.get_context().get_stage();infos,origins=DS.build_scene(stage,[episode])
world=World(physics_dt=1/240,rendering_dt=1/60,stage_units_in_meters=1.0,physics_prim_path='/physicsScene');world.reset()
paths=infos[0]['cable'];cable=RigidPrim(paths,name='hose');cable.initialize()
for i in range(480):world.step(render=False)
indices=np.array([10,30],dtype=np.int32);frames=[];body_poses=[];grips=[];active=[];phases=[]
def sample(phase,held):
 pos,quat=cable.get_world_poses();pos=np.asarray(pos).copy();frames.append(pos);body_poses.append(np.c_[pos,np.asarray(quat)]);grips.append(pos[indices]);active.append(held);phases.append(phase)
def wait(n,phase,held):
 for _ in range(n):
  for sub in range(4):world.step(render=False)
  sample(phase,held)
wait(60,'initial',False)
for i in indices:UsdPhysics.RigidBodyAPI(stage.GetPrimAtPath(paths[i])).GetKinematicEnabledAttr().Set(True)
for phase,delta in [('lift',[[0,0,.09],[0,0,.09]]),('sweep',[[.065,.015,0],[-.045,-.015,0]]),('lower',[[0,0,-.09],[0,0,-.09]])]:
 pos,quat=cable.get_world_poses();start=np.asarray(pos)[indices].copy();ori=np.asarray(quat)[indices].copy()
 for i in range(480):
  targets=start+np.asarray(delta)*(i+1)/480
  cable.set_world_poses(targets,ori,indices=indices)
  world.step(render=False)
  if (i+1)%4==0:sample(phase,True)
 print('physx',phase,'done',flush=True)
for i in indices:UsdPhysics.RigidBodyAPI(stage.GetPrimAtPath(paths[i])).GetKinematicEnabledAttr().Set(False)
wait(120,'settle',False)
c=np.asarray(frames);lengths=np.linalg.norm(np.diff(c,axis=1),axis=2).sum(1)
report=dict(engine='PhysX / Isaac Sim 5.1',model='d6_elastic',material=material,frames=len(c),fps=60,dt=1/240,position_iterations=64,velocity_iterations=8,finite=bool(np.isfinite(c).all()),length_ratio_range=[float(lengths.min()/lengths[0]),float(lengths.max()/lengths[0])],minimum_centerline_z=float(c[:,:,2].min()),maximum_frame_step_m=float(np.linalg.norm(np.diff(c,axis=0),axis=2).max()),motion='Native PhysX trajectory, no temporal smoothing or settled-state morphing',grasp='Two kinematic capsule constraints',purpose='New qualitative method example; not a paper evaluation trial')
if not report['finite'] or report['length_ratio_range'][1]>1.15:raise RuntimeError(report)
np.savez_compressed(a.out/'physx.npz',cable=c,native_poses=np.asarray(body_poses),grips=np.asarray(grips),active=np.asarray(active),phase=np.asarray(phases),pegs=pegs,radius=radius,fps=60)
(a.out/'physx.json').write_text(json.dumps(report,indent=2)+'\n');print(report,flush=True)
# Release physics tensor views before Kit tears down the USD stage.
world.stop()
del cable
World.clear_instance()
import gc
gc.collect()
app.close()
