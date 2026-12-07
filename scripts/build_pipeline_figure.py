#!/usr/bin/env python3
"""Build self-contained SVG method diagrams; photographed insets are source frames."""
from pathlib import Path
from html import escape
import base64

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/img/pipeline'
INK = '#263440'
BLUE = '#2269a8'
CYAN = '#159ab8'
TEAL = '#34847c'
ROSE = '#bd5489'
FONT = base64.b64encode((ROOT / 'assets/fonts/patrick-hand.ttf').read_bytes()).decode()
STYLE = f'''<style>
@font-face{{font-family:PipelineHand;src:url(data:font/ttf;base64,{FONT}) format('truetype')}}
text{{font-family:Arial,sans-serif;fill:{INK}}}
.title{{font-family:PipelineHand,Arial,sans-serif;font-size:27px}}
.stage{{font-family:PipelineHand,Arial,sans-serif;font-size:28px;fill:{BLUE}}}
.label{{font-size:17px;font-weight:500}}
.small{{font-size:15px;fill:#617183}}
.blue{{fill:{BLUE}}}.feedback{{fill:{CYAN}}}
.edge{{fill:none;stroke:#65717b;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round;marker-end:url(#arrow)}}
.return{{stroke:{CYAN};stroke-dasharray:7 6;marker-end:url(#feedback)}}
.transfer{{stroke:{BLUE};stroke-dasharray:3 6;marker-end:url(#weights)}}
</style>'''

def text(x, y, s, cls='label', anchor='middle'):
    return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{escape(s)}</text>'

def rect(x, y, w, h, fill='white', stroke='#435460', r=16, width=2.4, extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" {extra}/>'

def path(d, kind=''):
    return f'<path d="{d}" class="edge {kind}"/>'

def group(x, y, body, scale=1):
    return f'<g transform="translate({x} {y}) scale({scale})">{body}</g>'

def region(x, y, w, h, label, dashed=False, centered=False):
    return rect(x,y,w,h,'#fafbfc','#c9d1d9',22,1.2,'stroke-dasharray="4 4"' if dashed else '') + text(x+w/2 if centered else x+16,y-15,label,'stage','middle' if centered else 'start')

def photo(name, x, y, w, h):
    data = base64.b64encode((OUT / f'{name}.jpg').read_bytes()).decode()
    ident = f'{name}-{x}-{y}'
    return f'<defs><clipPath id="{ident}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/></clipPath></defs><image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/jpeg;base64,{data}" preserveAspectRatio="xMidYMid slice" clip-path="url(#{ident})"/>'

def badge(x,y,n):
    return f'<circle cx="{x}" cy="{y}" r="14" fill="{INK}" stroke="white" stroke-width="2"/>'+text(x,y+5,str(n),'label') .replace('class="label"','style="fill:white;font-size:15px"')

def curve(d, color=BLUE, width=3, extra=''):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" {extra}/>'

def graph():
    points=[(10,50),(45,22),(50,80),(90,50),(130,18),(135,82),(170,50)]
    edges=[(0,1),(0,2),(1,2),(1,3),(2,3),(3,4),(3,5),(4,5),(4,6),(5,6)]
    b=''.join(curve(f'M{points[a][0]} {points[a][1]} L{points[c][0]} {points[c][1]}','#a3bed4',2) for a,c in edges)
    return b+''.join(f'<circle cx="{x}" cy="{y}" r="6" fill="{BLUE if i%2 else "#e6eff7"}" stroke="{BLUE}" stroke-width="1.5"/>' for i,(x,y) in enumerate(points))

def latent():
    b=''
    for i,h in enumerate([21,40,29,48,18]):
        b+=rect(i*19,50-h,12,h,'#83b5ad','none',3,0)
    return b

def forecasts():
    b=''.join(f'<circle cx="{x}" cy="{y}" r="6" fill="#efe1bc" stroke="#b5a274"/>' for x,y in [(50,48),(100,25),(145,62)])
    for dy in [-15,-3,9,21]:
        b+=curve(f'M7 70 C38 79 25 {16+dy} 64 {25+dy} S112 {89+dy} 176 {25+dy}','#8caecc',2)
    b+=curve('M7 70 C38 79 25 15 64 24 S112 89 176 25',ROSE,3.5)
    return b

def observed(x,y,w=190,h=205):
    return rect(x,y,w,h)+text(x+w/2,y+36,'RGB-D observation','title')+photo('observation',x+12,y+52,w-24,h-92)+text(x+w/2,y+h-15,'Centerline + peg geometry','small')+badge(x+6,y+h-3,1)

def adapt(x,y,w=200,h=205):
    return rect(x,y,w,h,stroke=TEAL)+text(x+w/2,y+34,'Mechanics adaptation','title').replace('class="title"','class="title" style="font-size:25px"')+text(x+w/2,y+66,'Six probing interactions','small')+rect(x+14,y+83,w-28,37,'#e8f2ef','none',7,0)+text(x+w/2,y+108,'Interaction encoder','label')+group(x+w/2-44,y+132,latent())+text(x+w-29,y+172,'z','title')+badge(x+6,y+h-3,2)

def dynamics(x,y,w=210,h=205):
    return rect(x,y,w,h,stroke=BLUE)+text(x+w/2,y+35,'Graph dynamics','title')+group(x+(w-180)/2,y+48,graph())+text(x+w/2,y+h-41,'Mechanics-conditioned','small')+text(x+w/2,y+h-18,'Next settled hose state','small')+badge(x+6,y+h-3,3)

def planner(x,y,w=200,h=205):
    return rect(x,y,w,h,stroke=BLUE)+text(x+w/2,y+35,'MPPI planner','title')+group(x+(w-182)/2,y+53,forecasts())+text(x+w/2,y+h-41,'Score sampled actions','small')+text(x+w/2,y+h-18,'Compute weighted action','small')+badge(x+6,y+h-3,4)

def robot(x,y,w=190,h=205):
    return rect(x,y,w,h)+text(x+w/2,y+36,'Robot execution','title')+photo('robot',x+12,y+52,w-24,h-92)+text(x+w/2,y+h-15,'Two YAM arms','small')+badge(x+6,y+h-3,5)

def svg(w,h,body):
    markers=''
    for ident,color in [('arrow','#65717b'),('feedback',CYAN),('weights',BLUE)]:
        markers+=f'<marker id="{ident}" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0 L8 4 L0 8 Z" fill="{color}"/></marker>'
    responsive_style = '<style>.small{font-size:17px}.label{font-size:19px}</style>' if w < 700 else ''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title description"><title id="title">R-HDLO method pipeline</title><desc id="description">Offline, transitions from AVBD, XPBD, PhysX and FEM jointly train an interaction encoder and graph dynamics model. Online, six probes initialize a mechanics latent, refined using observed transitions. The frozen dynamics model predicts outcomes of MPPI action candidates. MPPI computes an action for the robot, and a settled RGB-D observation closes the loop. Only the mechanics latent is adapted online.</desc><defs>{markers}</defs>{STYLE}{responsive_style}<rect width="{w}" height="{h}" fill="white"/>{body}</svg>'''

# Desktop: compact scientific blocks, explicit data paths and feedback.
b = region(360,50,900,190,'Offline · multi-physics training',True)
b += photo('simulation',378,67,233,155)
b += path('M624 143 H819')+text(720,112,'Centerline–action','label')+text(720,134,'transitions','label')+text(720,174,'AVBD · XPBD','small')+text(720,195,'PhysX · FEM','small')
b += rect(834,83,402,121,'#edf3fa',BLUE,12,2)+text(1035,116,'Joint encoder + dynamics training','title')+text(1035,148,'Shared representation across simulators','small')+text(1035,181,'Network weights fixed at deployment','small')
b += region(26,364,558,268,'Online · mechanics adaptation',True)
b += region(656,364,620,268,'Model-predictive control',centered=True)
b += region(1365,364,220,268,'Physical system')
b += path('M1035 204 V272 H460 V391','transfer')+path('M785 272 V391','transfer')+text(649,260,'Learned weights','small blue')
b += path('M240 499 H356')+text(300,472,'Interaction','label')+text(300,493,'history','label')
b += path('M560 499 H676')+text(619,476,'Latent z','label')
b += path('M1047 430 C1010 380 946 380 895 430')+text(977,391,'Action candidates','label')
b += path('M893 560 C944 609 1008 609 1046 560')+text(977,625,'Predicted states','label')
b += path('M1250 499 H1378')+text(1314,471,'Selected','label')+text(1314,492,'action','label')
b += rect(1070,284,160,44,'#f2f6fb','#99aec4',22,1.5)+text(1150,313,'Routing goal','title')+path('M1150 328 V391')
b += observed(50,396)+adapt(360,396)+dynamics(680,396)+planner(1050,396)+robot(1385,396)
b += path('M145 601 V669 H785 V605')+text(467,657,'Current hose state + peg geometry','label')
b += path('M1480 601 V731 H145 V605','return')+text(830,721,'Execute → settle → observe → replan','label feedback')
b += rect(304,697,312,65,'white',CYAN,30,1.5)+text(460,725,'Refine mechanics latent z','title')+text(460,746,'Using observed transitions','small')+path('M460 697 V605','return')
b += text(32,802,'Solid: data / control flow','small','start')+text(410,802,'Dotted: offline weight transfer','small','start')+text(859,802,'Dashed: online feedback','small','start')+text(1303,802,'Images: source recordings','small','start')
(OUT / 'rhdlo-pipeline.svg').write_text(svg(1620,825,b))

# Mobile: same dependencies, arranged vertically with a paired predictor/planner.
b = region(20,48,480,249,'Offline · multi-physics training',True)
b += photo('simulation',34,66,188,125)+text(128,215,'AVBD · XPBD · PhysX · FEM','small')
b += path('M228 128 H260')+rect(269,75,214,128,'#edf3fa',BLUE,12,2)+text(376,105,'Joint training','title')+text(376,139,'Interaction encoder','label')+text(376,166,'+ graph dynamics','label')
b += text(260,252,'Centerline–action transitions','label')+text(260,277,'Network weights fixed at deployment','small')
b += path('M260 297 V341','transfer')+text(281,330,'Learned weights','small blue','start')
b += region(20,373,480,540,'Online · mechanics adaptation',True)
b += observed(46,393,428,208)
b += path('M260 605 V662')+text(276,640,'Interaction history','label','start')
b += adapt(90,669,340,221)+text(260,941,'Latent z + observed state + peg geometry','label')+path('M260 893 V916')+path('M260 952 V969')
b += region(20,997,480,356,'Model-predictive control')
b += dynamics(36,1057,210,205)+planner(282,1057,200,205)
b += path('M382 1053 V1040 H140 V1053')+text(260,1024,'Action candidates','small')
b += path('M140 1265 V1298 H382 V1265')+text(260,1323,'Predicted settled states','label')
b += path('M382 1353 V1450')+text(438,1386,'Selected','label')+text(438,1408,'action','label')
b += rect(38,1380,167,41,'#f2f6fb','#99aec4',20,1.5)+text(121,1408,'Routing goal','title')+path('M205 1401 H246 V1340 H470 V1265')
b += region(20,1469,480,265,'Physical system')+robot(46,1491,428,221)
b += path('M260 1734 V1779 H512 V496 H478','return')
b += path('M260 1779 V1842','return')
b += rect(38,1795,446,28,'white','none',0,0)+text(260,1815,'Settled RGB-D observation → replan','label feedback')
b += rect(46,1845,428,65,'white',CYAN,30,1.5)+text(260,1873,'Refine z from observed transitions','title')+text(260,1895,'Encoder and dynamics weights stay fixed','small')
b += path('M46 1877 H8 V778 H85','return')
b += text(260,1945,'Solid: data / control · Dashed: feedback','small')
(OUT / 'rhdlo-pipeline-mobile.svg').write_text(svg(520,1968,b))
print('Built illustrated desktop and mobile R-HDLO pipeline SVGs.')
