#!/usr/bin/env python3
"""Copy verified native captures and rendered movies into the static website."""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('bundle',type=Path);a=p.parse_args()
root=Path(__file__).resolve().parents[2]
# scripts/simulators -> scripts -> website
videos=root/'assets/videos/simulators';images=root/'assets/img/simulators';data=root/'assets/data/simulators'
for d in [videos,images,data]:d.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
clips=[]
for name in ['avbd','xpbd','physx','fem']:
 movie=a.bundle/(name+'.mp4');traj=a.bundle/(name+'.npz');report=json.loads((a.bundle/(name+'.json')).read_text());render=json.loads((a.bundle/(name+'.render.json')).read_text())
 assert report['finite'] and report['length_ratio_range'][1]<1.15
 assert render['source_sha256']==sha(traj) and render['temporal_interpolation'] is False
 shutil.copy2(movie,videos/movie.name);shutil.copy2(traj,data/traj.name)
 for suffix in ['.json','.render.json','-yam.npz','-yam.json']:shutil.copy2(a.bundle/(name+suffix),data/(name+suffix))
 poster=images/(name+'.jpg')
 subprocess.run(['ffmpeg','-v','error','-y','-ss','4.4','-i',str(videos/movie.name),'-frames:v','1','-q:v','2',str(poster)],check=True)
 clips.append(dict(id=name,asset=str((videos/movie.name).relative_to(root)),poster=str(poster.relative_to(root)),sha256=sha(movie),trajectory=str((data/traj.name).relative_to(root)),trajectory_sha256=sha(traj),capture=str((data/(name+'.json')).relative_to(root)),render=str((data/(name+'.render.json')).relative_to(root)),fps=30,duration_seconds=9,playback_speed=1,scope='New qualitative simulator demonstration, separate from manuscript evaluation',motion='Native physics sampled at 60 Hz and rendered every second frame; no temporal interpolation',grippers='Official YAM meshes posed by bounded inverse kinematics at the recorded virtual grasps',representation=render['spatial_surface'],resolution=render['resolution'],yam_tracks=str((data/(name+'-yam.npz')).relative_to(root)),yam_sha256=sha(a.bundle/(name+'-yam.npz'))))
(root/'assets/data/simulator-media.json').write_text(json.dumps(dict(clips=clips,scope='Four newly recorded native simulator examples for the Method section. The same nominal geometry and three-waypoint lift, sweep, and lower sequence are used across formulations; this is not a calibrated material-equivalence benchmark or an additional paper trial.'),indent=2)+'\n')
print('Published four native simulator clips, posters, trajectories, and provenance.')
