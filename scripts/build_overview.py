#!/usr/bin/env python3
"""Make a captioned overview from the existing R-HDLO recordings and paper tables.
No generated trials. Sources, trims and playback transforms are recorded in JSON.
Requires Pillow and FFmpeg. Run with --work outside the Git checkout.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import argparse,json,subprocess,hashlib
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];a.work.mkdir(parents=True,exist_ok=True)
out=root/'assets/videos/overview';out.mkdir(exist_ok=True)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def F(s,b=False):return ImageFont.truetype(bold if b else font,s)
def run(args):subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)
def card(name,eyebrow,lines,sub):
 im=Image.new('RGB',(1920,1080),'#102b3a');d=ImageDraw.Draw(im)
 d.text((130,155),eyebrow,font=F(27,True),fill='#88e0d1')
 y=290
 for t in lines:d.text((125,y),t,font=F(70,True),fill='white');y+=105
 for j,t in enumerate(sub):d.text((130,800+j*45),t,font=F(25),fill='#c0d4de')
 f=a.work/(name+'.png');im.save(f);return f
def band(name,title,caption,labels=None):
 im=Image.new('RGBA',(1920,1080),(0,0,0,0));d=ImageDraw.Draw(im)
 d.rectangle((0,0,1920,145),fill='#102b3a');d.rectangle((0,935,1920,1080),fill='#102b3a')
 d.text((65,45),title,font=F(39,True),fill='white')
 for j,t in enumerate(caption):d.text((65,965+j*39),t,font=F(24),fill='#c0d4de')
 if labels:
  for text,x,y in labels:d.rounded_rectangle((x-12,y-5,x+450,y+42),radius=6,fill='#102b3a');d.text((x,y),text,font=F(25,True),fill='white')
 f=a.work/(name+'.png');im.save(f);return f
parts=[];manifest=[]
def encode(name,inputs,filters,duration,provenance):
 target=a.work/(name+'.mp4');run([*inputs,'-filter_complex',filters,'-map','[v]','-t',duration,'-an','-c:v','libx264','-preset','fast','-crf','21','-pix_fmt','yuv420p','-r','24','-threads','4',target]);parts.append(target);manifest.append(dict(name=name,duration_s=duration,**provenance))
def slate(name,image,dur):encode(name,['-loop','1','-i',image],'[0:v]format=yuv420p[v]',dur,{'type':'title or paper result card'})
def clip(name,src,start,duration,speed,title,caption):
 overlay=band(name+'-label',title,caption)
 encode(name,['-ss',start,'-i',root/src,'-i',overlay],f'[0:v]setpts=(PTS-STARTPTS)/{speed},scale=1920:790:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0x102b3a,setsar=1[base];[base][1:v]overlay=0:0[v]',duration,{'source':src,'source_start_s':start,'speed_relative_to_source':speed,'source_sha256':hashlib.sha256((root/src).read_bytes()).hexdigest()})
slate('01-title',card('title','R-HDLO',['Different hoses.','One adaptive routing model.'],['Learn across physics models. Adapt through interaction. Route with MPPI.','Uksang Yoo and collaborators · UC Berkeley · CMU · Samsung Research America']),5)
# Four supplied simulator clips, displayed at their existing source playback speed.
sources=['sim-avbd','sim-physx','sim-xpbd','sim-fem'];inputs=[]
for x in sources:inputs+=['-i',root/f'assets/videos/supplemental/{x}.mp4']
overlay=band('sim-label','Learn from four physics formulations',['Simulator examples from the R-HDLO supplemental presentation.','Matched total training-data budget across all learned models.'],[('Newton AVBD',30,150),('PhysX capsule chain',990,150),('Newton XPBD',30,545),('Genesis FEM',990,545)])
filters=';'.join(f'[{i}:v]scale=960:394:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=960:394:(ow-iw)/2:(oh-ih)/2:color=0x102b3a,setsar=1[s{i}]' for i in range(4))+';[s0][s1][s2][s3]xstack=inputs=4:layout=0_0|960_0|0_394|960_394,pad=1920:1080:0:145:color=0x102b3a[base];[base][4:v]overlay=0:0[v]'
encode('02-simulators',inputs+['-i',overlay],filters,10,{'sources':[f'assets/videos/supplemental/{x}.mp4' for x in sources],'source_sha256':{x:hashlib.sha256((root/f'assets/videos/supplemental/{x}.mp4').read_bytes()).hexdigest() for x in sources},'type':'simulator examples from the verified Keynote'})
clip('03-probing','assets/videos/real/g2_run.mp4',3.5,15,2,'Adapt to this physical hose',['Six probing interactions initialize and refine the mechanics latent.','Left: log reconstruction. Right: physical camera recording. 2× source-video speed.'])
clip('04-predictions','assets/videos/real/g2_mind.mp4',34.6,15,2,'Compare predicted and observed deformation',['Red: encoder latent. Green: refined latent. Grey: initial hose.','Illustrative reconstruction of this run’s probing predictions. 2× source-video speed.'])
clip('05-route','assets/videos/real/g2_run.mp4',37.1,36,3,'Plan, execute, observe, replan',['Hose 6 · Goal 5 · four routing moves in this recorded example.','Left: log reconstruction. Right: physical camera recording. 3× source-video speed.'])
slate('06-results',card('results','PAPER RESULTS · TABLE III',['81.3% simulation success.','62.5% physical success.'],['Physical G1: 25.0% · Physical G5: 100.0% · Two hoses, 12 trials/model/goal.','1.07 s per replanning step; direct AVBD simulation reference: 302.6 s.']),8)
clip('07-limits','assets/videos/real/g1_run.mp4',120.9,10,3,'Difficult routes remain challenging',['Hose 5 · Goal 1 · an operator-stopped attempt; not every peg was routed.','This clip is not a successful trial. 3× source-video speed.'])
slate('08-end',card('end','R-HDLO',['Learn. Adapt. Route.'],['Read the paper and explore recorded predictions at routing-hose.github.io','Qualitative clips are earlier recordings, separate from the paper’s evaluation tables.']),5)
concat=a.work/'concat.txt';concat.write_text(''.join("file '"+str(f.resolve()).replace("'","'\\''")+"'\n" for f in parts))
run(['-f','concat','-safe','0','-i',concat,'-c','copy','-movflags','+faststart',out/'r-hdlo-overview.mp4'])
run(['-ss','55','-i',out/'r-hdlo-overview.mp4','-frames:v','1','-q:v','2',out/'poster.jpg'])
(root/'assets/data/overview-provenance.json').write_text(json.dumps({'description':'Captioned edit of supplied supplemental simulator clips, existing physical recordings and manuscript results.','parts':manifest},indent=2))
print(out/'r-hdlo-overview.mp4')
