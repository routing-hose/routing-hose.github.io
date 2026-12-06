#!/usr/bin/env python3
"""Render existing MPPI viewer data in Blender; never run or invent an experiment.

Requires bpy 4.5, numpy, Pillow, ffmpeg. The JSON contains recorded settled states
and offline replans; source metadata flags selection differences. Between settled states
we use linear interpolation for presentation, NOT simulated dynamics. All movies
carry that distinction. Full provenance and input hashes accompany each output.
"""
from __future__ import annotations
import argparse, base64, hashlib, json, math, os, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
from PIL import Image

RENDERER_REVISION = 'recorded-planner-v3-static-frame-reuse'


def decode(v):
    return np.frombuffer(base64.b64decode(v['b64']), dtype='<i2').astype(float).reshape(v['shape']) * 1e-4


def material(name, color, metallic=0., roughness=.4, emission=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value = (*color, 1)
    n.inputs['Metallic'].default_value = metallic
    n.inputs['Roughness'].default_value = roughness
    n.inputs['Emission Color'].default_value = (*color, 1)
    n.inputs['Emission Strength'].default_value = emission
    return m


def curve(name, points, radius, mat):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'
    c.bevel_depth = radius; c.bevel_resolution = 3; c.resolution_u = 1
    s = c.splines.new('POLY'); s.points.add(len(points)-1)
    s.points.foreach_set('co', np.column_stack([points, np.ones(len(points))]).ravel())
    o = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(o)
    o.data.materials.append(mat); return o


def set_points(obj, pts):
    obj.data.splines[0].points.foreach_set('co', np.column_stack([pts, np.ones(len(pts))]).ravel())


def cylinder(name, loc, radius, height, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius, depth=height, location=loc)
    o = bpy.context.object; o.name = name; o.data.materials.append(mat)
    bevel = o.modifiers.new('Machined edge', 'BEVEL'); bevel.width = min(radius*.15, .002); bevel.segments = 3
    o.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
    for p in o.data.polygons: p.use_smooth = True
    return o


def point_at(o, target):
    o.rotation_euler = (Vector(target)-o.location).to_track_quat('-Z', 'Y').to_euler()


def frame_state(frame, total, mode, states, steps):
    u=frame/max(total-1,1)
    phase=min(len(steps)-.000001,u*len(steps)) if mode=='routing' else min(.999999,u)
    k=int(phase) if mode=='routing' else 0;t=phase-k if mode=='routing' else phase
    move=np.clip((t-.42)/.43,0,1);move=move*move*(3-2*move)
    return u,k,t,states[k]*(1-move)+states[k+1]*move


def camera_track(d,a,states,steps,total):
    """Fit each view from its data, then smooth the camera without altering data.

    The selected forecast remains in the framing even while hidden, avoiding
    reveal-induced zoom jumps. Forecast outliers in the candidate swarm do not
    force the whole observed hose into a corner. Bounds include every peg.
    """
    pts_by_frame=[];centers=[];rights=[];ups=[];yaws=[]
    pitch=math.radians(53 if a.view!='overhead' else 89.5)
    peg_points=np.array([[p[0],p[1],d['table_z']+dz] for p in d['pegs'] for dz in (0,p[3])])
    for f in range(total):
        u,k,t,pts=frame_state(f,total,a.mode,states,steps);s=steps[k]
        chosen=s['_pred'][s['final']['chosen']]
        points=np.concatenate([pts,chosen,peg_points])
        yaw=(-.25+u*.3) if a.view=='orbit' else (-.18 if a.view=='oblique' else 0)
        right=np.array([math.cos(yaw),math.sin(yaw),0.])
        up=np.array([-math.sin(yaw)*math.sin(pitch),math.cos(yaw)*math.sin(pitch),math.cos(pitch)])
        center=(points.min(0)+points.max(0))/2
        q=points-center;px=q@right;py=q@up
        center+=right*(px.max()+px.min())/2+up*(py.max()+py.min())/2
        pts_by_frame.append(points);centers.append(center);rights.append(right);ups.append(up);yaws.append(yaw)
    centers=np.array(centers)
    radius=max(1,round(a.fps*.6));kernel=np.exp(-.5*(np.arange(-radius,radius+1)/(a.fps*.22))**2);kernel/=kernel.sum()
    def smooth(x):return np.convolve(np.pad(x,(radius,radius),mode='edge'),kernel,mode='valid')
    for axis in range(3):centers[:,axis]=smooth(centers[:,axis])
    aspect=a.width/a.height;scales=[]
    for pts,c,right,up in zip(pts_by_frame,centers,rights,ups):
        q=pts-c;half_x=max(abs(q@right));half_y=max(abs(q@up))
        # Vertical margin includes the burned provenance band at the bottom.
        scales.append(max((half_x+.025)*2*1.15,(half_y+.025)*2*aspect*1.25,.32))
    scales=np.array(scales)
    # Anticipate size changes; a following smooth pass cannot clip the current
    # frame because the final scale is bounded below by its measured requirement.
    window=max(1,round(a.fps*.3));envelope=np.array([scales[max(0,i-window):min(total,i+window+1)].max() for i in range(total)])
    scales=np.maximum(scales,smooth(envelope))
    return centers,scales,yaws,pitch



def frame_signature(camera, objects):
    """Exact animated scene inputs; static scene and sampling stay fixed per job."""
    digest=hashlib.sha256()
    digest.update(np.array([*camera.location,*camera.rotation_euler,camera.data.ortho_scale],dtype='<f8').tobytes())
    for obj in objects:
        digest.update(bytes([obj.hide_render]))
        if not obj.hide_render:
            points=np.empty(len(obj.data.splines[0].points)*4,dtype=np.float32)
            obj.data.splines[0].points.foreach_get('co',points)
            digest.update(points.tobytes())
    return digest.hexdigest()


def setup(d, a, states):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene; scene.render.engine = a.engine
    if a.engine == 'CYCLES':
        scene.cycles.samples = a.samples; scene.cycles.use_denoising = True
        scene.cycles.denoiser = 'OPTIX'
        scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        scene.cycles.use_adaptive_sampling = True; scene.cycles.adaptive_threshold = .018
        prefs = bpy.context.preferences.addons['cycles'].preferences
        try:
            prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
            for dev in prefs.devices: dev.use = dev.type == 'OPTIX'
            if not any(dev.use for dev in prefs.devices): raise RuntimeError('No OptiX device')
            scene.cycles.device = 'GPU'
        except Exception as e:
            print('GPU unavailable; refusing long CPU rendering:', e, flush=True); raise
    else:
        scene.eevee.taa_render_samples = a.samples
        scene.eevee.use_raytracing = False
        scene.eevee.use_shadows = True
    scene.render.resolution_x = a.width; scene.render.resolution_y = a.height; scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGB'
    scene.render.film_transparent = False; scene.render.use_persistent_data = True
    scene.view_settings.view_transform = 'AgX'
    scene.world = bpy.data.worlds.new('Studio world'); scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.09, .12, .18, 1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = .35
    z = d['table_z']
    framing=np.concatenate([states.reshape(-1,3),np.array([[p[0],p[1],z] for p in d['pegs']])])
    lo = framing.min(0); hi = framing.max(0); center = (lo+hi)/2
    center[2] = z; span = max(hi[0]-lo[0], hi[1]-lo[1], .55)
    mats = {
        'board': material('Graphite anodized board', (.022, .035, .055), .3, .42),
        'hose': material('Observed hose ivory', (.8, .86, .9), .12, .27),
        'peg': material('Fixture warm metal', (.58, .31, .095), .72, .26),
        'grid': material('Grid', (.07, .1, .145), .05, .8),
        'chosen': material('Chosen forecast rose', (.95, .055, .27), .15, .28, .4),
        'path': material('Commanded gripper path cyan', (.025, .52, .72), .25, .28, .5),
        'ring': material('Target side coral', (.72, .13, .22), .25, .38, .4),
    }
    bpy.ops.mesh.primitive_cube_add(size=1, location=(center[0], center[1], z-.025))
    board=bpy.context.object;board.name='Presentation board';board.dimensions=(span*1.85,span*1.85,.05)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    board.data.materials.append(mats['board']); mod=board.modifiers.new('Soft edges','BEVEL');mod.width=.018;mod.segments=4
    for x in np.arange(math.floor((center[0]-span*.85)/.1)*.1,center[0]+span*.85,.1):
        curve('Grid x',np.array([[x,center[1]-span*.85,z+.0001],[x,center[1]+span*.85,z+.0001]]),.00035,mats['grid'])
    for y in np.arange(math.floor((center[1]-span*.85)/.1)*.1,center[1]+span*.85,.1):
        curve('Grid y',np.array([[center[0]-span*.85,y,z+.0001],[center[0]+span*.85,y,z+.0001]]),.00035,mats['grid'])
    for i,p in enumerate(d['pegs']):
        x,y,r,h=p; cylinder(f'Peg {i}',(x,y,z+h/2),r,h,mats['peg'])
        cylinder(f'Peg {i} mounting collar',(x,y,z+.002),r*1.25,.004,mats['board'])
    for landmark in d.get('landmarks',[]):
        p=np.array(landmark['point']);t=np.linspace(0,2*np.pi,48)
        ring=np.array([p[0]+.009*np.cos(t),p[1]+.009*np.sin(t),np.full_like(t,z+.0018)]).T
        curve('Required peg side',ring,.001,mats['ring'])
    # Three studio softboxes reveal contact geometry without obscuring the data.
    for name,offset,power,size,color in [('Key',(-.3,-.5,1.2),18,1.,(.76,.86,1.)),('Rim',(.5,.65,.7),15,.7,(.42,.65,1.)),('Fill',(-.5,.4,.6),9,.8,(1.,.67,.4))]:
        light=bpy.data.lights.new(name,'AREA');light.energy=power;light.shape='DISK';light.size=size;light.color=color
        ob=bpy.data.objects.new(name,light);bpy.context.collection.objects.link(ob);ob.location=Vector(center)+Vector(offset);point_at(ob,center)
    camera_data=bpy.data.cameras.new('Camera'); camera=bpy.data.objects.new('Camera',camera_data)
    bpy.context.collection.objects.link(camera);scene.camera=camera;camera_data.type='ORTHO';camera_data.ortho_scale=span*1.58
    hose=curve('Observed settled hose',states[0],d['radius'],mats['hose'])
    chosen=curve('Selected forecast',states[0],d['radius']*.42,mats['chosen'])
    paths=[curve('Gripper command '+str(i),np.zeros((4,3)),.0012,mats['path']) for i in range(2)]
    candidates=[]
    for i in range(12):
        t=i/11;color=(.06+t*.55,.65-t*.34,.4-t*.24)
        mat=material('Forecast cost rank '+str(i),color,.15,.4,.18)
        candidates.append(curve('Candidate forecast '+str(i),states[0],d['radius']*.17,mat))
    return scene,camera,center,span,hose,chosen,paths,candidates


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--engine',choices=['CYCLES','BLENDER_EEVEE_NEXT'],default='CYCLES')
    p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--width',type=int,default=1920);p.add_argument('--height',type=int,default=1080)
    p.add_argument('--samples',type=int,default=48);p.add_argument('--fps',type=int,default=24)
    p.add_argument('--initial-samples',type=int,help='Sampling count before --sample-switch-frame')
    p.add_argument('--sample-switch-frame',type=int,help='Zero-based first frame using --samples')
    p.add_argument('--seconds',type=float,default=18);p.add_argument('--view',choices=['orbit','overhead','oblique'],default='orbit')
    p.add_argument('--mode',choices=['routing','planning'],default='routing')
    p.add_argument('--no-frame-cache',action='store_true',help='Render every frame, including exact static repeats')
    p.add_argument('--still',type=int);p.add_argument('--deadline',type=float,default=float('inf'))
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);frames=a.output/'frames';frames.mkdir(exist_ok=True)
    nframes=round(a.seconds*a.fps)
    assert (a.initial_samples is None)==(a.sample_switch_frame is None), 'Specify both sampling-schedule arguments'
    if a.initial_samples is not None:
        assert a.initial_samples>=a.samples>0 and 0<a.sample_switch_frame<nframes, 'Invalid sample-reduction schedule'
    d=json.loads(a.source.read_text());states=decode(d['executed']);steps=d['steps']
    for s in steps:
        s['_state']=decode(s['state']);s['_pred']=decode(s['final']['pred']);s['_paths']=decode(s['final']['paths'])
        for it in s['iters']:it['_pred']=decode(it['pred'])
    assert len(states)==len(steps)+1, 'Expected one settled output state per action'
    assert all(np.max(np.abs(s['_state']-states[i]))<.0002 for i,s in enumerate(steps)), 'State indexing mismatch'
    provenance={'source':str(a.source.resolve()),'source_sha256':hashlib.sha256(a.source.read_bytes()).hexdigest(),'source_provenance':d.get('provenance'),
        'episode':d['episode'],'engine':d['engine'],'task':d['task'],'outcome':d['outcome'],
        'evidence':'Recorded settled simulator states with offline planner forecasts. Consult source_provenance for selection differences. Earlier illustrative episode, not a new evaluation.',
        'interpolation':'Linear interpolation between settled hose states. This is illustrative motion, not a dynamics rollout. Polyline hose geometry uses original nodes.',
        'display':'No robot arm motion is generated. Forecast curves are recorded model predictions. Board appearance, lighting, camera motion and target rings are presentation-only.',
        'render':{'width':a.width,'height':a.height,'fps':a.fps,'seconds':a.seconds,'samples':a.samples,'view':a.view,'mode':a.mode,'renderer_revision':RENDERER_REVISION},'blender':bpy.app.version_string,
        'frame_reuse':'Exact matches of visible animated curve coordinates and camera inputs reuse a rendered PNG. Static scene, lights and sampling remain fixed. Disabled with --no-frame-cache.',
        'camera':'Smoothed per-frame bounds of the interpolated observed state, selected forecast, and all pegs; camera tracking changes presentation only.'}
    if a.engine != 'CYCLES':
        provenance['render']['engine']=a.engine
        provenance['render']['renderer_revision']='recorded-planner-v4-eevee'
    inheritance=a.output/'checkpoint_inheritance.json'
    if inheritance.exists():
        inherited=json.loads(inheritance.read_text());original=inherited['original_provenance']
        original_path=Path(inherited['source_directory'])/'provenance.json'
        assert hashlib.sha256(original_path.read_bytes()).hexdigest()==inherited['source_provenance_sha256'], 'Inherited provenance changed'
        assert json.loads(original_path.read_text())==original, 'Inherited provenance mismatch'
        assert original['source_sha256']==provenance['source_sha256'] and original['blender']==provenance['blender'], 'Inherited source/runtime mismatch'
        old_settings=dict(original['render']);new_settings=dict(provenance['render'])
        assert old_settings.pop('samples')==a.initial_samples, 'Inherited sampling count mismatch'
        new_settings.pop('samples')
        assert old_settings==new_settings, 'Inherited geometry, camera or timing settings differ'
        expected_names=[f'{i:06d}.png' for i in range(a.sample_switch_frame)]
        assert [item['name'] for item in inherited['frames']]==expected_names, 'Inherited frames must form the declared contiguous prefix'
        for item in inherited['frames']:
            target=frames/item['name']
            assert hashlib.sha256(target.read_bytes()).hexdigest()==item['sha256'], 'Inherited frame checksum mismatch'
            with Image.open(target) as img:
                assert img.size==(a.width,a.height)
                img.verify()
        provenance['checkpoint_inheritance']=inherited
    elif a.initial_samples is not None and not (a.output/'provenance.json').exists():
        assert not any(frames.glob('*.png')), 'A new sampling schedule with existing frames requires checkpoint_inheritance.json'
    if a.initial_samples is not None:
        provenance['render']['sampling_revision']='per-frame-samples-v1'
        provenance['render']['sample_schedule']=[
            {'first_frame':0,'last_frame':a.sample_switch_frame-1,'samples':a.initial_samples},
            {'first_frame':a.sample_switch_frame,'last_frame':nframes-1,'samples':a.samples}]
        provenance['frame_reuse']='Reuse requires identical visible curve coordinates, camera inputs and sample count. Sampling follows the recorded per-frame ranges; scene geometry, lights and materials stay fixed.'
    existing=a.output/'provenance.json'
    if existing.exists():
        previous=json.loads(existing.read_text())
        if previous.get('source_sha256')!=provenance['source_sha256'] or previous.get('render')!=provenance['render']:
            raise ValueError('Resume settings or input changed; use a new output directory to preserve provenance')
    existing.write_text(json.dumps(provenance,indent=2))
    scene,camera,center,span,hose,chosen,paths,candidates=setup(d,a,states)
    start=time.time();indices=[a.still] if a.still is not None else range(nframes)
    camera_centers,camera_scales,camera_yaws,pitch=camera_track(d,a,states,steps,nframes)
    rendered_cache={};reused_frames=0
    for frame in indices:
        if time.time()>a.deadline:
            print('DEADLINE: frames saved; resume with the same arguments and a new deadline',flush=True);return 75
        path=frames/f'{frame:06d}.png'
        if path.exists():
            try:
                with Image.open(path) as img:
                    assert img.size==(a.width,a.height)
                    img.verify()
                continue
            except (OSError,ValueError,AssertionError):
                print('Re-rendering incomplete checkpoint frame '+str(path),flush=True)
        # Route mode uses every logged state, with brief holds around each action.
        # Planning mode spends the full film on the first recorded decision.
        u,k,t,pts=frame_state(frame,nframes,a.mode,states,steps);s=steps[k]
        set_points(hose,pts)
        set_points(chosen,s['_pred'][s['final']['chosen']]);chosen.hide_render=not(.25<t<.88)
        for i,obj in enumerate(paths):
            q=s['_paths'][s['final']['chosen'],i].copy();q[:,2]+=.002
            set_points(obj,q);obj.hide_render=not(.2<t<.88)
        it=s['iters'][min(len(s['iters'])-1,int(t/.28*len(s['iters'])))]
        pred=it['_pred'];rows=np.linspace(0,len(pred)-1,len(candidates)).astype(int)
        for obj,row in zip(candidates,rows):set_points(obj,pred[row]);obj.hide_render=not(.035<t<.3)
        yaw=camera_yaws[frame];target=camera_centers[frame];distance=span*2
        camera.data.ortho_scale=float(camera_scales[frame])
        camera.location=Vector(target)+Vector((math.sin(yaw)*math.cos(pitch)*distance,-math.cos(yaw)*math.cos(pitch)*distance,math.sin(pitch)*distance))
        point_at(camera,target);scene.render.filepath=str(path)
        frame_samples=a.initial_samples if a.initial_samples is not None and frame<a.sample_switch_frame else a.samples
        if a.engine=='CYCLES':scene.cycles.samples=frame_samples
        else:scene.eevee.taa_render_samples=frame_samples
        signature=frame_signature(camera,[hose,chosen,*paths,*candidates])
        if a.initial_samples is not None:signature=f'{frame_samples}:{signature}'
        if not a.no_frame_cache and signature in rendered_cache:
            shutil.copyfile(rendered_cache[signature],path);reused_frames+=1
        else:
            bpy.ops.render.render(write_still=True)
            rendered_cache[signature]=path
        status={'reused_static_frames':reused_frames,'frame':frame+1,'total_frames':nframes,'elapsed_s':round(time.time()-start,2),'updated_at':time.time(),'output':str(a.output)}
        (a.output/'progress.json').write_text(json.dumps(status))
        print('PROGRESS '+json.dumps(status),flush=True)
    if a.still is not None:return 0
    title={'xpbd':'XPBD','avbd':'AVBD','fem':'FEM'}.get(d['engine'],d['engine'])+' / '+d['task']+' / recorded episode'
    # Burn labels into each video so provenance survives downloads and re-use.
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';fs=max(18,round(a.width/80))
    label='Illustrative motion between recorded states | offline forecasts shown in color'
    if d.get('provenance',{}).get('replan_matches_record') is False:
        label+=' | replay selections can differ'
    filt=f"drawbox=x=0:y=ih-ih/11:w=iw:h=ih/11:color=0x0b1525@0.92:t=fill,drawtext=fontfile={font}:text='{title}':x=w*0.025:y=h-h/14:fontsize={fs}:fontcolor=white,drawtext=fontfile={font}:text='{label}':x=w*0.025:y=h-h/30:fontsize={round(fs*.75)}:fontcolor=0xb7c7db"
    movie=a.output/'movie.mp4';temp=a.output/'movie.encoding.mp4'
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate',str(a.fps),'-i',str(frames/'%06d.png'),'-vf',filt,'-c:v','libx264','-preset','slow','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)],check=True)
    temp.replace(movie)
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(movie),'-frames:v','1',str(a.output/'poster.jpg')],check=True)
    (a.output/'complete.json').write_text(json.dumps({'completed_at':time.time(),'movie':str(movie),'frames':nframes,'elapsed_s':time.time()-start},indent=2))
    print('COMPLETE '+str(movie),flush=True);return 0


if __name__=='__main__':sys.exit(main())
