#!/usr/bin/env python3
"""Run a finite, resumable Blender asset queue within a wall-clock render window.

Usage:
  python3 scripts/render_queue.py --output ../outputs/website_refresh/render_queue \
    --blender-python /path/to/bpy/venv/bin/python --hours 10

The start time/deadline persist in status.json; restarting does not reset the
window. To intentionally resume unfinished work with a new window, use a new
output directory or explicitly edit deadline_unix after reviewing status.json.
No completed media is overwritten. Raw frames stay outside the website checkout.
"""
from __future__ import annotations
import argparse, datetime as dt, json, os, shutil, subprocess, time
from pathlib import Path


def atomic_json(path, value):
    tmp=path.with_suffix('.writing.json');tmp.write_text(json.dumps(value,indent=2));tmp.replace(path)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--blender-python',type=Path,required=True)
    p.add_argument('--hours',type=float,default=10);a=p.parse_args()
    root=Path(__file__).resolve().parents[1];out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    subprocess.run([str(a.blender_python.absolute()),'-c','import numpy, bpy; print("Render runtime:", bpy.app.version_string)'],check=True)
    status_path=out/'status.json';start=time.time()
    episodes=['xpbd_g1','fem_g4','avbd_g7'];jobs=[]
    # Short previews first; long masters retain more time at each planning step.
    for ep in episodes:
        jobs.append(dict(id=ep+'_web_orbit',episode=ep,width=1920,height=1080,samples=32,fps=24,seconds=24,view='orbit',mode='routing'))
    for ep in episodes:
        jobs.append(dict(id=ep+'_planning_web',episode=ep,width=1920,height=1080,samples=48,fps=24,seconds=14,view='oblique',mode='planning'))
    # Complete compact 4K assets before spending the remaining window on long masters.
    for ep in episodes:
        jobs.append(dict(id=ep+'_4k_compact',episode=ep,width=3840,height=2160,samples=64,fps=24,seconds=24,view='orbit',mode='routing',engine='BLENDER_EEVEE_NEXT'))
    # Prioritize distinct close-up planning views before alternate route cameras.
    for ep in episodes:
        jobs.append(dict(id=ep+'_planning_4k',episode=ep,width=3840,height=2160,samples=192,fps=30,seconds=24,view='oblique',mode='planning',engine='BLENDER_EEVEE_NEXT'))
    for view in ['orbit','overhead']:
        # The shorter FEM episode is more likely to finish in a limited remainder.
        view_episodes = ['fem_g4','xpbd_g1','avbd_g7'] if view == 'overhead' else episodes
        for ep in view_episodes:
            count=len(json.loads((root/'assets/data'/f'mppi_{ep}.json').read_text())['steps'])
            jobs.append(dict(id=ep+'_4k_'+view,episode=ep,width=3840,height=2160,samples=128,fps=30,seconds=count*3,view=view,mode='routing',engine='BLENDER_EEVEE_NEXT'))
    state=json.loads(status_path.read_text()) if status_path.exists() else {
        'started_unix':start,'deadline_unix':start+a.hours*3600,'requested_hours':a.hours,
        'started_utc':dt.datetime.fromtimestamp(start,dt.timezone.utc).isoformat(),
        'deadline_utc':dt.datetime.fromtimestamp(start+a.hours*3600,dt.timezone.utc).isoformat(),
        'completed':[],'failures':[],'jobs':jobs}
    jobs=state['jobs'];state.update(pid=os.getpid(),state='running');atomic_json(status_path,state)
    renderer=root/'scripts/render_recorded_planner.py'
    consecutive_failures=0
    for job in jobs:
        target=out/job['id']
        if (target/'complete.json').exists():
            if job['id'] not in state['completed']:state['completed'].append(job['id'])
            continue
        if time.time()>=state['deadline_unix']:
            state['state']='window_finished';break
        if shutil.disk_usage(out).free<15*1024**3:
            state['state']='blocked_disk_space';state['message']='Less than 15 GiB free; existing frames preserved';break
        # Preserve the venv executable path: resolving its symlink bypasses pyvenv.cfg.
        cmd=[str(a.blender_python.absolute()),str(renderer),'--source',str(root/'assets/data'/f'mppi_{job["episode"]}.json'),
             '--output',str(target),'--deadline',str(state['deadline_unix'])]
        for key in ['width','height','samples','fps','seconds','view','mode']+(['engine'] if 'engine' in job else []):cmd+=['--'+key,str(job[key])]
        for key in ['initial_samples','sample_switch_frame']:
            if key in job:cmd+=['--'+key.replace('_','-'),str(job[key])]
        state.update(active=job['id'],active_started_unix=time.time(),updated_unix=time.time());atomic_json(status_path,state)
        print('START '+job['id'],flush=True)
        with (out/(job['id']+'.log')).open('a') as log:
            child=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT)
            state['child_pid']=child.pid;atomic_json(status_path,state)
            while child.poll() is None:
                time.sleep(5)
                state['updated_unix']=time.time();progress=target/'progress.json'
                if progress.exists():
                    try:state['progress']=json.loads(progress.read_text())
                    except json.JSONDecodeError:pass
                atomic_json(status_path,state)
            code=child.returncode
        if code==0 and (target/'complete.json').exists():
            consecutive_failures=0
            state['completed'].append(job['id']);print('DONE '+job['id'],flush=True)
        elif code==75:
            state['state']='window_finished';state['checkpointed_job']=job['id'];break
        else:
            consecutive_failures+=1
            state['failures'].append({'job':job['id'],'exit_code':code,'log':str(out/(job['id']+'.log'))})
            print('FAILED '+job['id']+' exit '+str(code),flush=True)
            if consecutive_failures>=2:
                state['state']='blocked_repeated_failure';break
        atomic_json(status_path,state)
    else:state['state']='all_assets_complete'
    state['finished_unix']=time.time();state.pop('child_pid',None);atomic_json(status_path,state)
    print(json.dumps(state,indent=2),flush=True)


if __name__=='__main__':main()
