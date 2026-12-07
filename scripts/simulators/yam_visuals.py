"""YAM mesh transforms and bounded IK, evaluated with NumPy/SciPy only.

Reads the official arm/gripper XML using the repository's mounting transform.
This is visual kinematics; it does not simulate arm or hose dynamics.
"""
import importlib.util,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares

HOME=np.array([0,1.4,1.2,0,1.1,0.])
CLOSE=np.array([-.048,.090,0]);CLOSE/=np.linalg.norm(CLOSE)
TCP=np.array([0,0,-.1347])

def vec(el,key,default):return np.fromstring(el.get(key,default),sep=' ')
def transform(el):
 t=np.eye(4);q=vec(el,'quat','1 0 0 0');t[:3,:3]=Rotation.from_quat(q[[1,2,3,0]]).as_matrix();t[:3,3]=vec(el,'pos','0 0 0');return t

class Yam:
 def __init__(self,repo):
  spec=importlib.util.spec_from_file_location('yam_asset_visual',repo/'mind-cable/sim/yam_asset.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  models=repo/'yam-setup/dependencies/i2rt/i2rt/robot_models'
  m.ARM_XML=models/'arm/yam/v1/yam.xml';m.GRIPPER_XML=models/'gripper/linear_4310/linear_4310.xml'
  root=ET.fromstring(m.build_yam_mjcf());assets={e.get('name'):e.get('file') for e in root.findall('asset/mesh')}
  self.nodes=[];self.geoms=[];self.limits=np.zeros((6,2))
  def walk(el,parent):
   idx=len(self.nodes);j=el.find('joint');joint=None
   if j is not None:
    num=int(j.get('name').replace('joint',''))-1;axis=vec(j,'axis','0 0 1');axis/=np.linalg.norm(axis)
    joint=(num,j.get('type','hinge'),axis,vec(j,'pos','0 0 0'))
    if num<6:self.limits[num]=vec(j,'range','-3.14 3.14')
   self.nodes.append((parent,transform(el),joint,el.get('name')))
   if el.find('site[@name="grasp_site"]') is not None:self.tool=idx
   for g in el.findall('geom'):
    if g.get('mesh'):
     self.geoms.append(dict(body=idx,path=assets[g.get('mesh')],transform=transform(g),dark=vec(g,'rgba','1 1 1 1')[0]<.5,name=g.get('mesh')))
   for ch in el.findall('body'):walk(ch,idx)
  for el in root.findall('worldbody/body'):walk(el,-1)
 def fk(self,q,finger=0):
  transforms=[]
  for parent,local,joint,name in self.nodes:
   t=local.copy()
   if joint is not None:
    num,kind,axis,pos=joint;v=q[num] if num<6 else finger
    motion=np.eye(4)
    if kind=='slide':motion[:3,3]=axis*v
    else:
     motion[:3,:3]=Rotation.from_rotvec(axis*v).as_matrix();motion[:3,3]=pos-motion[:3,:3]@pos
    t=t@motion
   transforms.append(t if parent<0 else transforms[parent]@t)
  return np.asarray(transforms)
 def solve(self,target,yaw,seed=HOME):
  # local gripper Z points upward, fingers extend down; closing direction is perpendicular to hose.
  theta=yaw-np.arctan2(CLOSE[1],CLOSE[0]);R=Rotation.from_euler('z',theta).as_matrix()
  def residual(q):
   t=self.fk(q)[self.tool];tip=t[:3,3]+t[:3,:3]@TCP
   return np.r_[tip-target,.16*Rotation.from_matrix(R@t[:3,:3].T).as_rotvec()]
  sol=least_squares(residual,np.clip(seed,self.limits[:,0]+1e-7,self.limits[:,1]-1e-7),bounds=(self.limits[:,0],self.limits[:,1]),xtol=1e-9,ftol=1e-9,gtol=1e-9,max_nfev=90)
  return sol.x,float(np.linalg.norm(residual(sol.x)[:3])),float(np.linalg.norm(residual(sol.x)[3:])/.16)
 def finger_for_gap(self,gap):
  import trimesh
  tips=[(g,np.asarray(trimesh.load(g['path'],process=False).vertices)) for g in self.geoms if g['name'] in ('tip_left','tip_right')]
  def measure(f):
   ts=self.fk(HOME,f);grip=ts[self.tool];vals=[]
   for g,v in tips:
    t=np.linalg.inv(grip)@ts[g['body']]@g['transform'];v=v@t[:3,:3].T+t[:3,3]
    # The flat contact pad lies in the final 20 mm of the fingers.
    v=v[(v[:,2]<-.125)&(v[:,2]>-.145)];vals.append(v@CLOSE)
   aa,bb=sorted(vals,key=lambda x:x.mean());return float(bb.min()-aa.max())
  lo,hi=0.,.0475
  for _ in range(28):
   mid=(lo+hi)/2
   if measure(mid)<gap:lo=mid
   else:hi=mid
  return (lo+hi)/2

def prepare(repo,source,out):
 import json,hashlib
 d=np.load(source);y=Yam(repo);bases=np.array([[.2525,-.31,.75],[.2525,.31,.75]])
 q=[HOME.copy(),HOME.copy()];frames=[];errors=[];angles=[];fingers=[]
 # Fixed wrist yaw keeps arm orientation stable while virtual grasped material bends.
 yaws=[]
 for node in [10,30]:
  v=d['cable'][0,node+1]-d['cable'][0,node-1];yaws.append(np.arctan2(v[1],v[0])+np.pi/2)
 closed=y.finger_for_gap(2*float(d['radius']));opened=y.finger_for_gap(2*float(d['radius'])+.032)
 for idx in range(0,len(d['cable']),2):
  t=idx/float(d['fps']);closure=np.clip((t-.25)/.6,0,1) if t<1 else (np.clip(1-(t-7)/.6,0,1) if t>=7 else 1)
  finger=closed*closure+opened*(1-closure);hands=[];pe=[];ae=[]
  for hand in range(2):
   target=d['grips'][idx,hand].copy();target[2]+=.12*(1-closure)
   q[hand],ep,ea=y.solve(target-bases[hand],yaws[hand],q[hand]);ts=y.fk(q[hand],finger);ts[:,:3,3]+=bases[hand];hands.append(ts);pe.append(ep);ae.append(ea)
  frames.append(hands);errors.append(pe);angles.append(ae);fingers.append(finger)
  if idx%120==0:print(source.stem,idx,'IK mm',np.round(np.array(pe)*1000,3),flush=True)
 errors=np.asarray(errors);assert errors.max()<.002,errors.max()
 np.savez_compressed(out,transforms=np.asarray(frames),position_errors=errors,rotation_errors=np.asarray(angles),finger=np.asarray(fingers),bases=bases)
 out.with_suffix('.json').write_text(json.dumps(dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),kinematics='Official i2rt YAM + linear_4310 meshes and mount transforms, NumPy/SciPy bounded pose IK. No arm dynamics.',max_tcp_error_mm=float(errors.max()*1000),max_orientation_error_radians=float(np.max(angles)),closed_finger=closed,open_finger=opened,frames=len(frames)),indent=2)+'\n')

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();prepare(a.repo,a.input,a.out)
