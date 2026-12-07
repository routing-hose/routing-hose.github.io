"""Native particle, capsule/rod, and tetrahedral-surface geometry for Blender."""
import numpy as np
import bpy
import bmesh
from mathutils import Quaternion,Vector

def mesh_object(name,vertices,faces,material,smooth=True):
 m=bpy.data.meshes.new(name);m.from_pydata(vertices,[],faces);m.materials.append(material)
 for p in m.polygons:p.use_smooth=smooth
 o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);return o

def capsule(length,r,axis='Z'):
 n=20;k=6;v=[]
 for top in [False,True]:
  for phi in np.linspace(-np.pi/2,0,k+1) if not top else np.linspace(0,np.pi/2,k+1):
   for theta in np.arange(n)*2*np.pi/n:
    p=[r*np.cos(phi)*np.cos(theta),r*np.cos(phi)*np.sin(theta),(-length/2 if not top else length/2)+r*np.sin(phi)]
    v.append(p if axis=='Z' else [p[2],p[0],p[1]])
 faces=[]
 for i in range(2*(k+1)-1):
  for j in range(n):faces.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
 return v,faces

class NativeGeometry:
 def __init__(self,d,engine,blue,alt,dark):
  self.d=d;self.engine=engine;self.objects=[];r=float(d['radius']);c=d['cable'][0]
  if engine in ('avbd','physx'):
   assert 'native_poses' in d
   u=np.linspace(-1,1,len(c));initial=np.c_[.50+.055*np.sin(np.pi*u),.38*u,np.full(len(u),.75+r+.001)]
   ends=np.concatenate([initial[:1]-(initial[1:2]-initial[:1])/2,(initial[:-1]+initial[1:])/2,initial[-1:]+(initial[-1:]-initial[-2:-1])/2]);lengths=np.linalg.norm(np.diff(ends,axis=0),axis=1)
   for i,L in enumerate(lengths):
    height=L if engine=='avbd' else max(L-2*r,L*.5)
    v,f=capsule(height,r,'Z' if engine=='avbd' else 'X');o=mesh_object(f'{engine} element {i}',v,f,blue if i%2==0 else alt);o.rotation_mode='QUATERNION';self.objects.append(o)
  elif engine=='xpbd':
   self.particles=[];self.links=[]
   for i in range(len(c)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=r);o=bpy.context.object;o.name=f'Particle {i}';o.data.materials.append(blue)
    for p in o.data.polygons:p.use_smooth=True
    self.particles.append(o)
   for i in range(len(c)-1):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r*.30,depth=1);o=bpy.context.object;o.name=f'Stretch link {i}';o.data.materials.append(dark);self.links.append(o)
  else:
   assert 'vertices' in d and 'surface_triangles' in d
   o=mesh_object('Native FEM surface',d['vertices'][0],d['surface_triangles'],blue,False);self.surface=o
   bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
   wire=mesh_object('FEM element edges',d['vertices'][0],d['surface_triangles'],dark,False);mod=wire.modifiers.new('Tetrahedral boundary edges','WIREFRAME');mod.thickness=.00055;mod.use_even_offset=True;mod.offset=1;self.wire=wire
 def update(self,idx):
  c=self.d['cable'][idx]
  if self.engine in ('avbd','physx'):
   for o,p in zip(self.objects,self.d['native_poses'][idx]):
    o.location=p[:3];q=p[3:];o.rotation_quaternion=Quaternion(q[[3,0,1,2]] if self.engine=='avbd' else q)
  elif self.engine=='xpbd':
   for o,p in zip(self.particles,c):o.location=p
   for o,a,b in zip(self.links,c[:-1],c[1:]):
    v=Vector(b-a);o.location=(a+b)/2;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();o.scale.z=v.length
  else:
   for o in [self.surface,self.wire]:o.data.vertices.foreach_set('co',self.d['vertices'][idx].ravel());o.data.update()
