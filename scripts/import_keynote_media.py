#!/usr/bin/env python3
"""Encode selected checksum-verified Keynote media for the static research page.
Extract the source archive first. This script preserves source timing, retains
optional audio, and records source hashes. It does not publish the website.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse,hashlib,json,subprocess
p=argparse.ArgumentParser();p.add_argument('--source-dir',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];out=root/'assets/videos/supplemental';out.mkdir(exist_ok=True)
selection={'sim-avbd':'newton-4892.mp4','sim-physx':'isaac-4875.mp4','sim-xpbd':'xpbd-4885.mp4','sim-fem':'fem-4869.mp4','centerline-tracking':'hybrid_demo6_slice.result-5434.mp4'}
def one(item):
 slug,name=item;source=a.source_dir/name;target=out/(slug+'.mp4')
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','json',str(source)],text=True));duration=float(probe['format']['duration'])
 subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(source),'-map','0:v:0','-map','0:a?','-vf','scale=1280:-2','-c:v','libx264','-crf','22','-preset','slow','-threads','4','-c:a','aac','-b:a','128k','-pix_fmt','yuv420p','-movflags','+faststart',str(target)],check=True)
 subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(duration*.45),'-i',str(target),'-frames:v','1','-q:v','2',str(out/(slug+'.jpg'))],check=True)
 subprocess.run(['ffmpeg','-v','error','-i',str(target),'-f','null','-'],check=True)
 return {'asset':str(target.relative_to(root)),'source_presentation':'R-HDLO_supplemental.key','source_entry':'Data/'+name,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'source_duration_seconds':duration,'timing':'Source playback timing preserved; no new trial or result generated.'}
with ThreadPoolExecutor(max_workers=2) as ex:records=list(ex.map(one,selection.items()))
(root/'assets/data/supplemental-sources.json').write_text(json.dumps(records,indent=2));print(json.dumps(records,indent=2))
