#!/usr/bin/env python3
"""Rebuild the 16:9 slide edit from native 1080p planning renders and original camera frames."""
import hashlib,json,subprocess,sys,shutil
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,'/home/uksang/Projects/blender-robot-render')
from render.render_mppi_run import Composer
root=Path('/home/uksang/Projects/hose-routing')
bundle=Path('/mnt/storage/uksang/Projects/hose-routing/outputs/mppi_real/run_20260911_223820/blender_nogoal')
render=Path('/mnt/storage/uksang/Projects/hose-routing/outputs/thin_slides_hd/planning-eevee')
tl=json.loads((bundle/'timeline.json').read_text());arrays=dict(np.load(bundle/'timeline.npz'));composer=Composer(tl,arrays,(1920,1080))
planning=[(0,78),(152,223),(296,367),(442,511),(585,656)]
frames=[]
for i in range(718):
 f=432+4*i;is_plan=any(s<=i<e for s,e in planning)
 source=render/f'f{f:05d}.png' if is_plan else Path(tl['rgb'][f])
 assert source.is_file(),source
 frames.append(dict(output_frame=i,timeline_frame=f,view='planning' if is_plan else 'camera',source=str(source)))
out=root/'outputs/slides/thin-highlights-slides.mp4';temp=out.with_name('thin-highlights-slides-hd.tmp.mp4')
cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080','-framerate','24','-i','-','-an','-c:v','libx264','-preset','slow','-crf','17','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
for row in frames:
 im=Image.open(row['source']).convert('RGB')
 if im.size!=(1920,1080):im=im.resize((1920,1080),Image.Resampling.LANCZOS)
 if row['view']=='planning':
  caption=tl['captions'][int(arrays['caption'][row['timeline_frame']])]
  if caption.get('legend')=='mppi':composer._cost_bar(ImageDraw.Draw(im,'RGBA'),33)
 p.stdin.write(np.asarray(im,np.uint8).tobytes())
p.stdin.close();assert p.wait()==0
# Decode the complete file before replacing either requested copy.
subprocess.run(['ffmpeg','-v','error','-i',str(temp),'-f','null','-'],check=True)
temp.replace(out)
dst=root/'website/assets/videos/thin-highlights-slides.mp4';shutil.copy2(out,dst)
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
report=dict(asset='assets/videos/thin-highlights-slides.mp4',sha256=sha(dst),dimensions=[1920,1080],fps=24,frames=718,duration_seconds=718/24,source_run=str(bundle.parent),source_timeline_sha256=sha(bundle/'timeline.json'),source_frame_mapping='432 + 4 * output_frame (18 s start, 4x source timeline)',planning_frame_intervals_end_exclusive=planning,planning='Fresh native 1920x1080 Blender Eevee renders of recorded MPPI candidates and forecasts, 64 samples',camera='Original 960x540 camera JPGs scaled once with Lanczos to 1920x1080; the capture has no additional native image detail',editing='Single-view hard cuts; original highlight timing preserved. No new robot trial, no generated camera frames.',frame_sources=frames)
out.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
(root/'website/assets/data/thin-highlights-slides.json').write_text(json.dumps({k:v for k,v in report.items() if k!='frame_sources'},indent=2)+'\n')
print(dst,round(dst.stat().st_size/1e6,1),'MB',flush=True)
