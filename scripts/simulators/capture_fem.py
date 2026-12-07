#!/usr/bin/env python3
"""Capture a native Genesis FEM/SAP method demonstration with virtual grasps."""
import argparse, json, sys
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
sys.path.insert(0,str(a.repo/'mind-cable/sim_genesis'))
from fem_cable_env import FEMCableEnvConfig,GenesisFEMCableEnv
u=np.linspace(-1,1,41);radius=.009
initial=np.c_[.50+.055*np.sin(np.pi*u),.38*u,np.full(len(u),radius+.001)]
pegs=np.array([[.39,-.14,.018,.065],[.61,.14,.018,.065]])
material=dict(cable_radius=radius,cable_length=float(np.linalg.norm(np.diff(initial,axis=0),axis=1).sum()),cable_segments=41,cable_density=800,bend_stiffness=.018,bend_damping=.025,cable_mu=55,cable_x=.5)
env=GenesisFEMCableEnv(FEMCableEnvConfig(worlds=1,material=material,initial_centerline=initial,pegs=[dict(zip(['x','y','radius','height'],map(float,p))) for p in pegs],virtual_grasp=True,n_nodes=41,coupler='sap',render=False,substeps=8,n_pcg=60))
env.settle(120)
frames=[];vertices=[];grips=[];active=[];phases=[];indices=[10,30]
def step(n,phase,held):
 for i in range(n):
  env._step();c=env.cable_xyz()[0].copy();frames.append(c);vertices.append(env._rod_verts()[0].copy());grips.append(c[indices]);active.append(held);phases.append(phase)
step(60,'initial',False)
for phase,delta in [('lift',[[0,0,.09],[0,0,.09]]),('sweep',[[.065,.015,0],[-.045,-.015,0]]),('lower',[[0,0,-.09],[0,0,-.09]])]:
 start=env.cable_xyz()[0][indices].copy()
 for i in range(120):
  targets=start+np.asarray(delta)*(i+1)/120
  env._constrain_k([list(zip(indices,targets))]);step(1,phase,True)
  if i%30==0:print('fem',phase,i,flush=True)
env.rod.remove_vertex_constraints();step(120,'settle',False)
c=np.asarray(frames);lengths=np.linalg.norm(np.diff(c,axis=1),axis=2).sum(1)
report=dict(engine='Genesis FEM / SAP',frames=len(c),fps=60,material=material,native_params=env.native_params(),finite=bool(np.isfinite(c).all()),length_ratio_range=[float(lengths.min()/lengths[0]),float(lengths.max()/lengths[0])],minimum_centerline_z=float(c[:,:,2].min()),motion='Native FEM solver output at 60 Hz; no temporal smoothing or settled-state morphing',purpose='New qualitative method example, not a paper evaluation trial')
if not report['finite'] or report['length_ratio_range'][1]>1.15:raise RuntimeError(report)
np.savez_compressed(a.out/'fem.npz',cable=c,vertices=np.asarray(vertices),surface_triangles=np.asarray(env.rod.surface_triangles),tetrahedra=np.asarray(env.rod.elems),grips=np.asarray(grips),active=np.asarray(active),phase=np.asarray(phases),pegs=pegs,radius=radius,fps=60)
(a.out/'fem.json').write_text(json.dumps(report,indent=2)+'\n');print(report,flush=True)
