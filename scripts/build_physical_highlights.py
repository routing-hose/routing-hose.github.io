#!/usr/bin/env python3
"""Create silent web highlights from the supplied Keynote's recorded footage.
Black letterboxing is removed from slide-14 clips. Hero excerpts retain only the
physical camera half of the synchronized source videos; cuts and hashes are logged.
"""
from pathlib import Path
import argparse,subprocess,json,hashlib
p=argparse.ArgumentParser();p.add_argument('--source-dir',type=Path,required=True);p.add_argument('--work',type=Path,required=True);a=p.parse_args();a.work.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[1];out=root/'assets/videos/supplemental';out.mkdir(exist_ok=True);records=[]
def run(args):subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)
def save_record(source,target,**edit):records.append({'source_presentation':'R-HDLO_supplemental.key','source_entry':'Data/'+source.name,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'asset':str(target.relative_to(root)),'edit':edit})
for name,slug,crop in [('run1-5657.mp4','corrugated-highlights','1280:364:0:198'),('task2-5712.mp4','thin-highlights','1280:360:0:0')]:
 source=a.source_dir/name;target=out/(slug+'.mp4')
 run(['-i',source,'-vf','crop='+crop,'-an','-c:v','libx264','-preset','slow','-crf','21','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart',target])
 run(['-ss','8','-i',target,'-frames:v','1','-q:v','2',out/(slug+'.jpg')]);save_record(source,target,crop=crop,timing='Supplied edited playback preserved',audio='Silent web version')
# Real camera views only, no generated physical outcomes.
hero=root/'assets/videos/hero/physical-hoses.mp4';parts=[]
for i,(name,start) in enumerate([('mppi_run_visualization-4665.mp4',74),('mppi_run_visualization (1)-4904.mp4',198.5)]):
 source=a.source_dir/name;part=a.work/f'hero-{i}.mp4';parts.append(part)
 run(['-ss',start,'-i',source,'-t','9','-vf','crop=1280:720:1280:0,scale=1280:720,setsar=1','-an','-c:v','libx264','-preset','slow','-crf','22','-r','24','-threads','4','-pix_fmt','yuv420p',part])
 save_record(source,hero,source_start_seconds=start,duration_seconds=9,crop='Right camera panel: 1280:720:1280:0',timing='Source playback timing preserved; edited excerpts',order=i)
concat=a.work/'hero-concat.txt';concat.write_text(''.join("file '"+str(x.resolve()).replace("'","'\\''")+"'\n" for x in parts))
run(['-f','concat','-safe','0','-i',concat,'-c','copy','-movflags','+faststart',hero])
run(['-ss','3','-i',hero,'-frames:v','1','-q:v','2',root/'assets/img/posters/physical-hoses.jpg'])
(root/'assets/data/physical-highlights-provenance.json').write_text(json.dumps(records,indent=2));print(hero)
