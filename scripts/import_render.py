#!/usr/bin/env python3
"""Import a reviewed web render or compact 4K download, preserving provenance.
Usage: python scripts/import_render.py /absolute/path/to/reviewed/job
This does not commit or publish. Review frames/movie before running it.
"""
import hashlib,json,shutil,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];job=Path(sys.argv[1]).resolve()
assert (job/'complete.json').is_file(),'Render is not complete'
p=json.loads((job/'provenance.json').read_text());name=job.name
is_4k=name.endswith('_4k_compact')
assert '_web' in name or is_4k,'Keep long masters outside the web repository'
episode=name.removesuffix('_4k_compact') if is_4k else name.split('_web')[0].replace('_planning','')
assert episode in ['xpbd_g1','fem_g4','avbd_g7'],episode
source=root/'assets/data'/f'mppi_{episode}.json'
assert hashlib.sha256(source.read_bytes()).hexdigest()==p['source_sha256'],'Source changed'
movie=job/'movie.mp4';assert movie.stat().st_size<90_000_000,'Web video is too large'
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_name,width,height','-of','json',str(movie)],text=True))
assert probe['streams'][0]['codec_name']=='h264'
assert probe['streams'][0]['width']==p['render']['width']
assert probe['streams'][0]['height']==p['render']['height']
assert abs(float(probe['format']['duration'])-p['render']['seconds'])<.1
subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],check=True)
folder=root/'assets/videos/planner';folder.mkdir(exist_ok=True)
manifest=root/'assets/data/supplemental.json';data=json.loads(manifest.read_text())
if is_4k:
    assert p['render']['mode']=='routing' and (p['render']['width'],p['render']['height'])==(3840,2160)
    base_src=f'assets/videos/planner/{episode}-routing.mp4'
    base=next((clip for clip in data['clips'] if clip['src']==base_src),None)
    assert base is not None,'Import and review the normal web clip first'
    assert base['source']['sha256']==p['source_sha256'],'4K and web sources differ'
    assert base['source']['render']['seconds']==p['render']['seconds'],'4K timing differs from the web clip'
    dest=folder/f'{episode}-routing-4k.mp4';shutil.copy2(movie,dest)
    base['high_resolution']={'src':str(dest.relative_to(root)),'bytes':dest.stat().st_size,
        'width':3840,'height':2160,'duration_seconds':float(probe['format']['duration']),
        'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'source_sha256':p['source_sha256'],
        'render':p['render']}
    manifest.write_text(json.dumps(data,indent=2))
    print(json.dumps({'imported_4k':base['high_resolution']['src'],'bytes':dest.stat().st_size}))
    sys.exit(0)

filename=f'{episode}-{p["render"]["mode"]}';dest=folder/(filename+'.mp4');shutil.copy2(movie,dest)
poster=folder/(filename+'.jpg')
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(float(probe['format']['duration'])*.52),'-i',str(dest),'-frames:v','1','-q:v','2',str(poster)],check=True)
names={'xpbd_g1':'G1 · XPBD','fem_g4':'G4 · FEM','avbd_g7':'G7 · AVBD'}
mode='planning' if p['render']['mode']=='planning' else 'route'
caption=f'{names[episode]}: {"the first planner decision" if mode=="planning" else "a recorded routing episode"}, rendered in Blender. White: recorded hose states. Colored curves: saved forecasts; rose: selected forecast; cyan: gripper waypoints. Motion between settled states is illustrative interpolation, not a new simulation. '
caption+='This earlier qualitative example is separate from the paper’s evaluation.'
source_metadata=json.loads(source.read_text()).get('provenance',{})
if source_metadata.get('replan_matches_record') is False:
    steps=', '.join(str(i+1) for i in source_metadata.get('accepted_deviation_phases',[]))
    if mode=='planning':
        caption+=' This clip shows only the first decision, whose offline selection matches the recording. Later selection differences are recorded in the source provenance.'
    else:
        caption+=f' Offline planner selections differ from the recorded actions at steps {steps}; the forecasts at those steps are not paired outcomes.'
if episode=='avbd_g7':caption+=' G7 is outside the paper’s G1–G4 simulation goal set.'
clip={'title':names[episode]+' · '+mode,'src':str(dest.relative_to(root)),'poster':str(poster.relative_to(root)),'caption':caption,'source':{'viewer_data':str(source.relative_to(root)),'sha256':p['source_sha256'],'episode':p['episode'],'renderer_revision':p['render'].get('renderer_revision'),'render':p['render'],'interpolation':p['interpolation'],'replay_provenance':source_metadata}}
previous=next((item for item in data['clips'] if item['src']==clip['src']),None)
if previous and previous.get('high_resolution') and previous['source']['sha256']==clip['source']['sha256']:
    clip['high_resolution']=previous['high_resolution']
data['clips']=[x for x in data['clips'] if x['src']!=clip['src']]+[clip];manifest.write_text(json.dumps(data,indent=2))
print(json.dumps({'imported':clip['src'],'duration_s':probe['format']['duration'],'bytes':dest.stat().st_size}))
