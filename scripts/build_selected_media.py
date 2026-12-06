#!/usr/bin/env python3
"""Build the six-demo page's camera-only edits and simulation background.
No generated motion: camera crops use explicitly documented playback speeds;
the montage pads the shorter simulation clips with their final frames.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--keynote-data',type=Path,required=True);a=p.parse_args()
video=ROOT/'assets/videos/selected';image=ROOT/'assets/img/selected';video.mkdir(exist_ok=True);image.mkdir(exist_ok=True)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(args):subprocess.run(['ffmpeg','-v','error','-y',*args],check=True)
records=[]
for name,source,crop,start,speed in [
    ('real-thin','mppi_run_visualization (1)-4904.mp4','1280:720:1280:0',15.5,8),
    ('real-corrugated','run1-5657.mp4','640:360:640:200',0,1)]:
 src=a.keynote_data/source;dst=video/(name+'.mp4')
 filters=f'crop={crop},scale=640:360,setpts=(PTS-STARTPTS)/{speed},fps=24'
 run(['-ss',str(start),'-i',str(src),'-vf',filters,'-an','-c:v','libx264','-preset','slow','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(dst)])
 run(['-sseof','-1','-i',str(dst),'-frames:v','1','-q:v','2',str(image/(name+'.jpg'))])
 records.append(dict(id=name,kind='physical camera recording',source_presentation='R-HDLO_supplemental.key',archive_entry='Data/'+source,source_sha256=sha(src),crop=crop,source_start_seconds=start,source_playback_multiplier=speed,timing='Thin hose: 8 times source-video speed; corrugated hose: supplied edited playback preserved.',output=str(dst.relative_to(ROOT)),sha256=sha(dst)))
sims=['avbd_G1_V2S4_401','avbd_G2_S1_403','avbd_G3_V2S4_402','avbd_G4_V2S3_401']
args=[];filters=[]
for i,name in enumerate(sims):
 src=ROOT/'assets/videos/gallery'/(name+'.mp4');args+=['-i',str(src)]
 run(['-sseof','-0.2','-i',str(src),'-frames:v','1','-q:v','2',str(image/f'sim-g{i+1}.jpg')])
 filters.append(f'[{i}:v]fps=24,scale=640:360,setsar=1,tpad=stop_mode=clone:stop_duration=14,trim=duration=14,setpts=PTS-STARTPTS[v{i}]')
 records.append(dict(id='sim-g'+str(i+1),kind='recorded simulation, rendered in Blender',goal='G'+str(i+1),engine='AVBD',source=str(src.relative_to(ROOT)),source_sha256=sha(src),scope='Selected earlier R-HDLO example; not an additional evaluation trial',timing='Existing source playback preserved',motion='Native replay where within 2 mm of recorded states; interpolation otherwise. Arms visualize kinematic gripper motion.'))
filters.append('[v0][v1][v2][v3]xstack=inputs=4:layout=0_0|640_0|0_360|640_360[out]')
hero=video/'hero.mp4';run([*args,'-filter_complex',';'.join(filters),'-map','[out]','-an','-c:v','libx264','-preset','slow','-crf','26','-pix_fmt','yuv420p','-movflags','+faststart',str(hero)])
run(['-sseof','-0.2','-i',str(hero),'-frames:v','1','-q:v','2',str(image/'hero.jpg')])
records.append(dict(id='hero',kind='decorative simulation montage',sources=sims,edit='2 by 2 layout. Source playback preserved. Shorter clips hold their final frame through 14 seconds.',output=str(hero.relative_to(ROOT)),sha256=sha(hero)))
(ROOT/'assets/data/selected-media.json').write_text(json.dumps(dict(clips=records),indent=2)+'\n')
print('Built camera edits, montage, posters, and source manifest.')
