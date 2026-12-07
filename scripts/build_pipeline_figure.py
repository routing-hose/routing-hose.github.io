#!/usr/bin/env python3
"""Build responsive, editable SVG diagrams of the manuscript's R-HDLO pipeline."""
from pathlib import Path
from html import escape
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/img/pipeline'
OUT.mkdir(exist_ok=True)
INK='#172432';MUTED='#5b6c80';BLUE='#345fbd';TEAL='#287f83';ROSE='#c45c91';LINE='#dce4ee'
STYLE=f'''<style>text{{font-family:Inter,Arial,sans-serif;fill:{INK}}}.title{{font-size:22px;font-weight:600;letter-spacing:-.4px}}.body{{font-size:17px;fill:{MUTED}}}.small{{font-size:15px;fill:{MUTED}}}.tag{{font-size:14px;font-weight:600;letter-spacing:1.6px;fill:{BLUE}}}.number{{font-size:15px;font-weight:600;fill:{BLUE}}}.connector{{fill:none;stroke:#8294ac;stroke-width:2;marker-end:url(#arrow)}}.weights{{fill:none;stroke:{BLUE};stroke-width:2;stroke-dasharray:5 5;marker-end:url(#blue-arrow)}}.hose{{fill:none;stroke:{INK};stroke-width:4;stroke-linecap:round;stroke-linejoin:round}}</style>'''
def text(x,y,s,cls='body',extra=''):return f'<text x="{x}" y="{y}" class="{cls}" {extra}>{escape(s)}</text>'
def rect(x,y,w,h,fill='white',stroke=LINE,r=12):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>'
def path(d,cls='connector',extra=''):return f'<path d="{d}" class="{cls}" {extra}/>'
def group(x,y,content,scale=1):return f'<g transform="translate({x} {y}) scale({scale})">{content}</g>'
def svg(w,h,body):
 return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title description">
<title id="title">R-HDLO pipeline</title><desc id="description">Offline, AVBD, XPBD, PhysX, and FEM transitions jointly train an interaction encoder and graph dynamics model. Online, RGB-D observations provide hose state and peg geometry; six probing interactions initialize a mechanics latent that is refined from subsequent interactions. MPPI predicts candidate outcomes using the state, geometry, latent, and goal. The robot executes the selected action, and the next settled observation closes the loop. Network weights stay fixed during deployment.</desc>
<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M1 1 L7 4 L1 7" fill="none" stroke="#8294ac" stroke-width="1.5"/></marker><marker id="blue-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M1 1 L7 4 L1 7" fill="none" stroke="{BLUE}" stroke-width="1.5"/></marker></defs>{STYLE}<rect width="{w}" height="{h}" fill="white"/>{body}</svg>'''
def peg(x,y):return f'<circle cx="{x}" cy="{y}" r="8" fill="#f5e8cd" stroke="#c5a563" stroke-width="2"/>'
def hose(d,color=INK,width=4,extra=''):return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" {extra}/>'
def graph():
 points=[(8,45),(48,18),(52,77),(96,45),(138,15),(141,78),(185,46)]
 edges=[(0,1),(0,2),(1,2),(1,3),(2,3),(3,4),(3,5),(4,5),(4,6),(5,6)]
 return ''.join(f'<path d="M{points[a][0]} {points[a][1]} L{points[b][0]} {points[b][1]}" stroke="#b9cce6" stroke-width="2"/>' for a,b in edges)+''.join(f'<circle cx="{x}" cy="{y}" r="6" fill="{BLUE if i%2 else "#e1eaf7"}" stroke="{BLUE}" stroke-width="1.5"/>' for i,(x,y) in enumerate(points))
def state():
 d='M14 87 C48 84 34 18 83 27 S140 98 170 54 S208 22 236 32'
 pts=[(14,87),(35,71),(45,45),(61,28),(83,27),(108,39),(130,60),(151,70),(170,54),(190,31),(214,27),(236,32)]
 return rect(0,4,250,108,'#f7f9fc','none',8)+peg(68,55)+peg(153,40)+peg(213,61)+hose(d)+''.join(f'<circle cx="{x}" cy="{y}" r="3.4" fill="white" stroke="{BLUE}" stroke-width="1.8"/>' for x,y in pts)+text(7,0,'Observed centerline','small')
def adaptation():
 b=''
 for i in range(6):
  x=(i%3)*43;y=(i//3)*44
  b+=rect(x,y,35,35,'#f5f8fc',LINE,5)+hose(f'M{x+6} {y+26} Q{x+17} {y+5} {x+29} {y+17}',BLUE,2)+hose(f'M{x+6} {y+26} Q{x+17} {y+28} {x+29} {y+8}',TEAL,2)
 b+=path('M135 40 H164')
 for i,h in enumerate([34,56,24,44]):b+=rect(181+i*17,68-h,10,h,'#62a3a1','none',3)
 return b+text(188,100,'z','title')
def planning():
 b=rect(0,4,250,108,'#f7f9fc','none',8)+peg(72,60)+peg(142,37)+peg(203,70)
 for dy in [-28,-16,-4,10,22]:b+=hose(f'M15 85 C58 90 47 {20+dy} 92 {35+dy} S155 {95+dy} 235 {32+dy}','#7da5d3',2,'opacity=".55"')
 b+=hose('M15 85 C58 90 48 14 92 28 S157 99 235 25',ROSE,4)
 b+=hose('M15 85 C60 85 50 22 93 27 S159 82 235 20',TEAL,2,'stroke-dasharray="5 5"')
 return b

def execution():
 b=rect(0,4,250,108,'#f7f9fc','none',8)+peg(97,58)+peg(170,40)+hose('M33 77 C81 89 56 16 113 33 S167 91 219 60')
 for pts in [[(18,12),(49,25),(50,55),(33,77)],[(237,106),(204,91),(201,73),(219,60)]]:
  b+=f'<polyline points="{" ".join(f"{x},{y}" for x,y in pts)}" fill="none" stroke="#a1afbf" stroke-width="13" stroke-linejoin="round"/>'
  b+=''.join(f'<circle cx="{x}" cy="{y}" r="5.7" fill="white" stroke="#52657e" stroke-width="2"/>' for x,y in pts[:-1])
  x,y=pts[-1];b+=f'<path d="M{x-7} {y-6} v12 M{x+7} {y-6} v12" stroke="#52657e" stroke-width="3"/>'
 return b
nodes=[
 ('State estimation','RGB-D centerline and peg geometry',state(),'Hose state Cₜ and geometry P','Settled observations'),
 ('Mechanics adaptation','Six probes + interaction history',adaptation(),'Initialize and refine latent z','Network weights remain fixed'),
 ('Predictive planning','Learned dynamics + MPPI',planning(),'Inputs: Cₜ, P, z, and routing goal','Score candidate action sequences'),
 ('Robot execution','Bimanual manipulation',execution(),'Execute the selected action aₜ','Observe the settled outcome')]
# Desktop: offline training above a four-stage closed control loop.
b=text(32,30,'OFFLINE TRAINING','tag')
b+=rect(32,52,366,168,'#f7f9fc')+text(52,84,'Multi-physics data','title')
for i,name in enumerate(['AVBD','XPBD','PhysX','FEM']):
 x=52+(i%2)*166;y=103+(i//2)*43;b+=rect(x,y,146,33,'white',LINE,6)+text(x+73,y+23,name,'body','text-anchor="middle"')
b+=path('M411 137 H455')
b+=rect(470,52,330,168,'#f7f9fc')+text(490,84,'Common representation','title')+text(490,113,'Centerline–action transitions','body')
b+=hose('M494 167 C520 180 517 133 549 148 S589 182 605 149',BLUE,3)+path('M620 160 H648')+hose('M666 164 C686 142 705 183 725 156 S752 134 776 148',TEAL,3)+text(490,202,'(C, a, C′) + obstacle geometry','small')
b+=path('M813 137 H857')
b+=rect(872,52,496,168,'#eef3fb','#c8d8ed')+text(894,84,'Joint model training','title')+text(894,113,'Interaction encoder + graph dynamics','body')+group(1130,123,graph(),.8)+text(894,160,'Learned weights θ, φ','body')+text(894,189,'Fixed during deployment','small')
b+=text(32,289,'ONLINE ROUTING','tag')
b+=path('M1116 221 V251 H548 V334','weights')+path('M1116 251 H884 V334','weights')+text(920,287,'Frozen encoder and dynamics','small')
xs=[32,370,708,1046]
for i,((title,sub,art,footer,note),x) in enumerate(zip(nodes,xs)):
 b+=rect(x,344,322,306)+text(x+20,375,f'0{i+1}','number')+text(x+20,408,title,'title')+text(x+20,434,sub,'small')+group(x+35,462,art)+text(x+20,605,footer,'body')+text(x+20,630,note,'small')
 if i<3:b+=path(f'M{x+324} 520 H{x+334}')
b+=path('M1207 652 V707 H193 V654')+text(700,741,'New settled observation → update interaction context, refine z, and replan','body','text-anchor="middle"')
b+=text(32,787,'Blue: candidate predictions','small')+text(370,787,'Dashed teal: routing goal','small')+text(820,787,'Magenta: selected prediction','small')
(OUT/'rhdlo-pipeline.svg').write_text(svg(1400,815,b))
# Mobile: retain the same stages with legible text and a vertical feedback loop.
b=text(30,32,'OFFLINE TRAINING','tag')+rect(30,52,420,268,'#f7f9fc')
for i,name in enumerate(['AVBD','XPBD','PhysX','FEM']):
 x=48+(i%2)*195;y=70+(i//2)*41;b+=rect(x,y,177,32,'white',LINE,6)+text(x+88.5,y+23,name,'body','text-anchor="middle"')
b+=text(240,179,'Common centerline–action transitions','body','text-anchor="middle"')+path('M240 191 V218')+text(240,246,'Encoder + graph dynamics','title','text-anchor="middle"')+text(240,280,'Jointly trained; weights fixed at deployment','small','text-anchor="middle"')
b+=text(30,365,'ONLINE ROUTING','tag')
for i,(title,sub,art,footer,note) in enumerate(nodes):
 y=389+i*282
 b+=rect(30,y,402,256)+text(50,y+31,f'0{i+1}','number')+text(87,y+31,title,'title')+text(50,y+58,sub,'body')+group(106,y+77,art)+text(50,y+216,footer,'body')+text(50,y+239,note,'small')
 if i<3:b+=path(f'M231 {y+259} V{y+278}')
b+=path('M231 1494 V1527 H462 V500 H436')+text(30,1570,'Feedback: observe, refine z, and replan.','body')
b+=text(30,1600,'Magenta: selected predicted outcome.','small')
(OUT/'rhdlo-pipeline-mobile.svg').write_text(svg(480,1625,b))
print('Built desktop and mobile R-HDLO pipeline SVGs.')
