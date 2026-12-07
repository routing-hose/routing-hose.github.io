#!/usr/bin/env python3
"""Check native motion integrity before rendering/publishing method clips."""
import argparse,json
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('bundle',type=Path);a=p.parse_args();records=[]
for engine in ['avbd','xpbd','physx','fem']:
 path=a.bundle/(engine+'.npz')
 if not path.exists():continue
 d=np.load(path);c=d['cable'];r=float(d['radius']);segments=np.diff(c,axis=1);lengths=np.linalg.norm(segments,axis=2);total=lengths.sum(1)
 tangent=segments/lengths[:,:,None];angles=np.arccos(np.clip((tangent[:,:-1]*tangent[:,1:]).sum(2),-1,1))
 dense=np.concatenate([c[:,:-1]+segments*t for t in np.linspace(0,1,8)],axis=1)
 clear=[]
 for x,y,pr,h in d['pegs']:
  eligible=dense[:,:,2] < .75+h+r
  distance=np.linalg.norm(dense[:,:,:2]-[x,y],axis=2)-pr-r
  clear.append(float(distance[eligible].min()) if eligible.any() else None)
 row=dict(engine=engine,frames=len(c),fps=int(d['fps']),finite=bool(np.isfinite(c).all()),maximum_length_change_percent=float(np.abs(total/total[0]-1).max()*100),maximum_adjacent_bend_degrees=float(np.degrees(angles).max()),minimum_table_surface_clearance_mm=float((c[:,:,2].min()-.75-r)*1000),minimum_peg_surface_clearance_mm=min(x for x in clear if x is not None)*1000,maximum_frame_motion_mm=float(np.linalg.norm(np.diff(c,axis=0),axis=2).max()*1000))
 assert row['finite'] and len(c)==540
 assert row['maximum_length_change_percent']<10,row
 assert row['minimum_table_surface_clearance_mm']>-2,row
 assert row['minimum_peg_surface_clearance_mm']>-2,row
 assert row['maximum_frame_motion_mm']<15,row
 records.append(row);print(json.dumps(row),flush=True)
(a.bundle/'capture-audit.json').write_text(json.dumps(dict(clips=records,complete=len(records)==4),indent=2)+'\n')
