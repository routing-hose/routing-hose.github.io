#!/usr/bin/env python3
"""Blender render of captured native physics. No temporal interpolation of hose motion."""
import argparse,json,math,subprocess,time,hashlib
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--preview',action='store_true');p.add_argument('--renderer',choices=['cycles','eevee'],default='cycles');p.add_argument('--samples',type=int,default=24);p.add_argument('--width',type=int,default=1280);a=p.parse_args()
d=np.load(a.input);cables=d['cable'];radius=float(d['radius']);fps=int(d['fps']);pegs=d['pegs'];active=d['active'];a.out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=a.samples;s.cycles.use_denoising=True;s.cycles.max_bounces=5;s.render.threads_mode='FIXED';s.render.threads=8
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
s.cycles.device='GPU';s.render.use_persistent_data=True
if a.renderer=='eevee':
 s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=64;s.eevee.use_raytracing=True
s.render.resolution_x=a.width;s.render.resolution_y=a.width*3//4;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.film_transparent=False
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.8
world=bpy.data.worlds.new('Soft studio');s.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.86,.89,.94,1);world.node_tree.nodes['Background'].inputs[1].default_value=.22

def material(name,color,roughness=.5,metallic=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes.get('Principled BSDF');n.inputs['Base Color'].default_value=(*color,1);n.inputs['Roughness'].default_value=roughness;n.inputs['Metallic'].default_value=metallic
 return m
rubber=material('Blue elastomer',(.035,.17,.29),.48);inner=material('Hose bore',(.012,.025,.035),.76)
# Subtle surface texture at millimetre scale; geometry remains the captured centerline.
n=rubber.node_tree.nodes;noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=440;noise.inputs['Detail'].default_value=2;bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.13;bump.inputs['Distance'].default_value=.00016;rubber.node_tree.links.new(noise.outputs['Fac'],bump.inputs['Height']);rubber.node_tree.links.new(bump.outputs['Normal'],n.get('Principled BSDF').inputs['Normal'])
table=material('Warm white work surface',(.80,.81,.80),.72);ground=material('Studio background',(.90,.91,.92),.82);pegmat=material('Brushed steel pegs',(.22,.26,.30),.30,.65);jawmat=material('Gripper body',(.065,.08,.10),.40,.25);padmat=material('Gripper pads',(.018,.023,.03),.7)

def cube(name,location,scale,mat,bevel=.006):
 bpy.ops.mesh.primitive_cube_add(size=1,location=location);o=bpy.context.object;o.name=name;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
 if bevel:mod=o.modifiers.new('Machined edges','BEVEL');mod.width=bevel;mod.segments=3;o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
 return o
cube('Work surface',(.50,0,.721),(.85,1.12,.058),table,.018)
cube('Background',(.5,0,.66),(200,200,.03),ground,0)
for x,y,r,h in pegs:
 bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=float(r),depth=float(h),location=(x,y,.75+h/2));o=bpy.context.object;o.name='Routing peg';o.data.materials.append(pegmat);mod=o.modifiers.new('Rounded peg edges','BEVEL');mod.width=.002;mod.segments=3;o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
for name,pos,power,size in [('Key',(.4,-.5,2.4),85,1.25),('Fill',(1.8,.5,1.9),45,1.3),('Rim',(-.6,.9,1.8),60,1.0)]:
 l=bpy.data.lights.new(name,'AREA');l.energy=power;l.shape='DISK';l.size=size;o=bpy.data.objects.new(name,l);s.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector((.5,0,.78))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(1.18,-1.25,1.88));camera=bpy.context.object;camera.rotation_euler=(Vector((.50,0,.79))-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=1.04;camera.data.lens=50;s.camera=camera

# Catmull-Rom only subdivides each recorded spatial centerline; every recorded node is retained.
def smooth_points(P):
 P=np.asarray(P,float);ext=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]])
 t=np.arange(6)/6;t=t[None,:,None]
 p0,p1,p2,p3=[ext[j:j+len(P)-1,None,:] for j in range(4)]
 return np.vstack([(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)).reshape(-1,3),P[-1]])

def tube_vertices(P):
 P=smooth_points(P);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];N=np.cross(T,[0,0,1]);N/=np.linalg.norm(N,axis=1)[:,None];B=np.cross(T,N)
 theta=np.arange(24)*2*np.pi/24;ring=N[:,None]*np.cos(theta)[None,:,None]+B[:,None]*np.sin(theta)[None,:,None]
 return np.concatenate([(P[:,None]+radius*ring).reshape(-1,3),(P[:,None]+radius*.68*ring).reshape(-1,3)])
P=smooth_points(cables[0]);count=len(P);L=count*24;faces=[];inside=[]
for layer in range(2):
 for i in range(count-1):
  for j in range(24):
   k=layer*L+i*24+j;n=layer*L+i*24+(j+1)%24
   faces.append((k,n,n+24,k+24) if layer==0 else (k,k+24,n+24,n));inside.append(layer)
for i in [0,count-1]:
 for j in range(24):
  k=i*24+j;n=i*24+(j+1)%24;faces.append((k,k+L,n+L,n));inside.append(0)
mesh=bpy.data.meshes.new('Continuous hollow hose');mesh.from_pydata(tube_vertices(cables[0]),[],faces);mesh.materials.append(rubber);mesh.materials.append(inner)
for poly,m in zip(mesh.polygons,inside):poly.use_smooth=True;poly.material_index=m
hose=bpy.data.objects.new('Captured hose',mesh);s.collection.objects.link(hose)

# Abstract gripper geometry marks the simulator's virtual constraints (not arm kinematics).
grippers=[]
for hand in range(2):
 root=bpy.data.objects.new('Virtual grasp '+str(hand+1),None);s.collection.objects.link(root)
 body=cube('Parallel jaw carriage',(0,0,.066),(.068,.035,.038),jawmat,.005);body.parent=root
 fingers=[]
 for sign in [-1,1]:
  f=cube('Finger',(sign*(radius+.006),0,.024),(.010,.026,.050),pegmat,.002);f.parent=root
  pad=cube('Elastomer contact pad',(sign*(radius+.0015),0,.005),(.003,.027,.017),padmat,.001);pad.parent=root
  fingers.extend([(f,sign,radius+.006),(pad,sign,radius+.0015)])
 grippers.append((root,fingers))

start=time.monotonic();indices=[0,180,300,420,538] if a.preview else list(range(0,len(cables),2))
for output_idx,idx in enumerate(indices):
 mesh.vertices.foreach_set('co',tube_vertices(cables[idx]).ravel());mesh.update()
 t=idx/fps
 # Approach during the initial hold, withdraw after release. Hose positions never change.
 closure=min(max((t-.25)/.6,0),1) if t<1 else (max(0,1-(t-7)/.6) if t>=7 else 1)
 for hand,(root,fingers) in enumerate(grippers):
  node=[10,30][hand];pos=np.array(d['grips'][idx,hand]);pos[2]+=.12*(1-closure);root.location=pos
  tangent=cables[idx,min(node+1,cables.shape[1]-1)]-cables[idx,max(0,node-1)];root.rotation_euler[2]=math.atan2(tangent[1],tangent[0])-math.pi/2
  for f,sign,gap in fingers:f.location.x=sign*(gap+.016*(1-closure))
 s.render.filepath=str(a.out/(f'preview-{idx:04d}.png' if a.preview else f'f{output_idx:05d}.png'))
 bpy.ops.render.render(write_still=True)
 if output_idx%30==0:print('PROGRESS',output_idx,len(indices),round(time.monotonic()-start,1),flush=True)
if not a.preview:
 movie=a.out.parent/(a.input.stem+'.mp4')
 subprocess.run(['ffmpeg','-v','error','-y','-framerate','30','-i',str(a.out/'f%05d.png'),'-c:v','libx264','-preset','slow','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],check=True)
 manifest=dict(input=str(a.input),source_sha256=hashlib.sha256(a.input.read_bytes()).hexdigest(),output=str(movie),frames=len(indices),fps=30,source_fps=fps,source_frame_stride=2,playback_speed=1,temporal_interpolation=False,spatial_surface='Catmull-Rom centerline subdivision, hollow constant-radius tube',grippers='Visual markers for virtual bimanual constraints; approach/withdrawal are illustrative',renderer=a.renderer,samples=64 if a.renderer=='eevee' else a.samples,resolution=[s.render.resolution_x,s.render.resolution_y],seconds=time.monotonic()-start)
 (movie.with_suffix('.render.json')).write_text(json.dumps(manifest,indent=2)+'\n')
