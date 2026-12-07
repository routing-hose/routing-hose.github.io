#!/usr/bin/env python3
"""Prepare documented excerpts from the supplemental deck and existing recorded runs."""
import argparse, hashlib, json, subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--project',type=Path,required=True);p.add_argument('--resume',action='store_true');a=p.parse_args()
root=Path(__file__).resolve().parents[1];deck=a.project/'outputs/website_refresh/keynote/archive/Data'
out=root/'assets/videos/story';posters=root/'assets/img/story';out.mkdir(exist_ok=True);posters.mkdir(exist_ok=True)
records=[]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def ff(args):
 target=Path(args[-1])
 if a.resume and target.suffix=='.mp4' and target.exists():
  check=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(target)],capture_output=True,text=True)
  if check.returncode==0 and check.stdout.strip():return
 subprocess.run(['ffmpeg','-v','error','-y',*map(str,args)],check=True)
def encode(slug,source,filters,start=0,duration=None,speed=1,poster=1,role='',paired=False):
 target=out/(slug+'.mp4');args=['-ss',start,'-i',source]
 if duration is not None:args+=['-t',duration/speed]
 ff([*args,'-vf',filters+f',setpts=(PTS-STARTPTS)/{speed},fps=24,setsar=1','-an','-c:v','libx264','-preset','slow','-crf','21','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart',target])
 poster_path=posters/(slug+'.jpg');ff(['-ss',poster,'-i',target,'-frames:v','1','-q:v','2',poster_path])
 rec={'id':slug,'source':str(source.resolve()),'source_sha256':sha(source),'source_start_seconds':start,'source_duration_seconds':duration,'source_speed_multiplier':speed,'filter':filters,'asset':str(target.relative_to(root)),'sha256':sha(target),'poster':str(poster_path.relative_to(root)),'role':role}
 if source.parent==deck:rec['keynote_entry']='Data/'+source.name
 if paired:
  mobile=out/(slug+'-mobile.mp4');mobile_poster=posters/(slug+'-mobile.jpg')
  ff(['-i',target,'-filter_complex','[0:v]split=2[l][r];[l]crop=iw/2:ih:0:0[left];[r]crop=iw/2:ih:iw/2:0[right];[left][right]vstack,scale=720:810[out]','-map','[out]','-an','-c:v','libx264','-preset','slow','-crf','21','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart',mobile])
  ff(['-ss',poster,'-i',mobile,'-frames:v','1','-q:v','2',mobile_poster]);rec['mobile']={'asset':str(mobile.relative_to(root)),'sha256':sha(mobile),'poster':str(mobile_poster.relative_to(root))}
 records.append(rec);print(slug,flush=True)
# Short task edits already authored in slide 14. Preserve their timing and all source frames.
encode('thin-highlights',deck/'task2-5712.mp4','crop=1280:360:0:0',poster=9,role='Slide 14 thin-hose task highlights; planning and camera remain paired.',paired=True)
encode('corrugated-highlights',deck/'run1-5657.mp4','crop=1280:360:0:200',poster=4,role='Slide 14 corrugated-hose task highlights; only black margins removed.',paired=True)
# This storage original preserves each forecast AFTER execution for a useful outcome comparison.
source=a.project/'outputs/mppi_real_v5/run_20260917_150620/blender_mind/mind_prediction_visualization.mp4'
encode('corrugated-forecasts',source,'scale=1920:540',start=68.1,duration=135.9,speed=2,poster=14,role='All four routing decisions, physical execution, and forecast-versus-observed holds. Excludes probe-fit comparisons; qualitative run, not a new Table II evaluation.',paired=True)
encode('probing',deck/'mppi_run_visualization-4665.mp4','crop=1280:720:1280:0',start=3.5,duration=31.1,speed=2,poster=6,role='Physical camera excerpt of the six-probe sequence, including the retry of probe 6.')
# A single compact film shows the actual four simulator formulations used in the deck.
inputs=[];filters=[];sources=[]
for i,(name,label,start) in enumerate([('newton-4892.mp4','AVBD',12),('xpbd-4885.mp4','XPBD',2),('isaac-4875.mp4','PhysX',4),('fem-4869.mp4','FEM',1)]):
 source=deck/name;inputs+=['-ss',start,'-t',12,'-i',source]
 filters.append(f'[{i}:v]scale=640:426,setsar=1,fps=24,setpts=PTS-STARTPTS,drawbox=x=0:y=0:w=iw:h=43:color=0x172432@0.85:t=fill,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text={label}:fontsize=24:fontcolor=white:x=18:y=8[v{i}]')
 sources.append({'keynote_entry':'Data/'+name,'source_sha256':sha(source),'source_start_seconds':start,'source_duration_seconds':12})
filters.append('[v0][v1][v2][v3]xstack=inputs=4:layout=0_0|640_0|0_426|640_426[out]');target=out/'four-simulators.mp4'
ff([*inputs,'-filter_complex',';'.join(filters),'-map','[out]','-an','-c:v','libx264','-preset','slow','-crf','21','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart',target]);ff(['-ss',4,'-i',target,'-frames:v','1','-q:v','2',posters/'four-simulators.jpg'])
records.append({'id':'four-simulators','sources':sources,'source_speed_multiplier':1,'asset':str(target.relative_to(root)),'sha256':sha(target),'poster':'assets/img/story/four-simulators.jpg','role':'Four independent simulator examples, excerpted at source speed; not a matched-action comparison.'})
encode('planning-cost',deck/'cost_video-5639.mp4','scale=1280:720',poster=12,role='Slide 12 qualitative planner illustration. Source playback timing preserved; cost is the illustrated episode, not aggregate evaluation.')
(root/'assets/data/story-media.json').write_text(json.dumps({'clips':records,'scope':'Existing recorded and supplemental material. No new experimental trials or model outputs were generated.'},indent=2)+'\n')
print('Story media complete.',flush=True)
