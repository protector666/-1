"""Blender background entry point. The shared timeline supplies all sampled poses."""
import bpy
import math
import json
import sys
from mathutils import Vector
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[sys.argv.index("--") + 1:]
timeline = json.loads(Path(args[0]).read_text(encoding="utf-8"))
output = Path(args[1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 16
scene.render.resolution_x, scene.render.resolution_y = timeline.get("resolution", [1920,1080])
scene.render.resolution_percentage = 100
scene.render.fps = timeline["fps"]
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.compression = 12
scene.render.filepath = str(output/"frame-")
scene.view_settings.view_transform = "AgX"
scene.world = bpy.data.worlds.new("Lilac sky")
scene.world.color = (.38,.34,.56)
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
bg.inputs[0].default_value=(.45,.49,.76,1)
bg.inputs[1].default_value=.85

def material(name, color):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Roughness"].default_value=.44
    return m

def obj(name, mesh):
    o=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(o)
    return o

def coord(x,y,z):
    return (x,-z,y)

def mesh(name,verts,faces):
    m=bpy.data.meshes.new(name)
    m.from_pydata(verts,[],faces)
    m.update()
    return m

def hex_mesh():
    verts=[]
    for radius,z in ((.88,-.30),(.957,-.235),(.957,-.07),(.895,0)):
        for i in range(6):
            angle=math.pi*(i/3+.5)
            verts.append((radius*math.cos(angle),radius*math.sin(angle),z))
    faces=[tuple(reversed(range(6))),tuple(range(18,24))]
    for j in range(3):
        for i in range(6):
            a=6*j+i;b=6*j+(i+1)%6
            faces.append((a,b,b+6,a+6))
    return mesh("beveled hex",verts,faces)

colors=[(.94,.17,.39),(.99,.53,.06),(.025,.68,.60)]
mats={}
for z,col in enumerate(colors):
    for ttl in (1,2,3):
        c=tuple(min(1,v+(3-ttl)*.08) for v in col)
        mats[z,ttl]=material("tile %s-%s"%(z,ttl),c)
ice={n:material("glacier "+str(n),(.23+n*.05,.63+n*.05,.98)) for n in (1,2,3)}
ghosts={}
for original in [*mats.values(),*ice.values()]:
    ghost=original.copy()
    ghost.surface_render_method="BLENDED"
    ghost.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value=.19
    ghosts[original.name]=ghost
line=material("fissure",(.17,.09,.20))
crackmesh=mesh("fissure",[(-.73,.18,.013),(-.11,.01,.013),(-.22,-.18,.013),(.61,-.31,.013),(.06,-.12,.013),(.18,.09,.013)],[(0,1,5),(1,2,4,5),(2,3,4)])
crackmesh.materials.append(line)
h=hex_mesh();h.materials.append(mats[0,3])
tiles={}
for t in {item["id"] for f in timeline["frames"] for item in f["tiles"]}:
    o=obj("hex"+str(t),h)
    o.material_slots[0].link="OBJECT"
    crack=obj("crack"+str(t),crackmesh);crack.parent=o
    tiles[t]=(o,crack)

def light(name,where,energy,size):
    data=bpy.data.lights.new(name,"AREA")
    data.energy=energy;data.shape="DISK";data.size=size
    o=obj(name,data);o.location=where
    o.rotation_euler=(Vector((0,0,2))-o.location).to_track_quat("-Z","Y").to_euler()
light("Key softbox",(4,-7,19),2600,9)
light("Fill",(-11,2,10),1300,10)
light("Rim",(4,10,14),1700,8)
cam=obj("Broadcast",bpy.data.cameras.new("Telephoto"));scene.camera=cam;cam.data.type="ORTHO"

# Low-poly cloud banks sit below the lowest playable surface.
cloudmat=material("cloud",(.76,.77,.95))
for x,y,z,r in [(-18,9,-5,5),(14,14,-6,6),(-20,-8,-6,4),(5,23,-7,8),(-7,16,-6,5),(21,-6,-9,6)]:
    for dx,dy,scale in [(0,0,1),(.7,.1,.66),(-.68,.06,.76)]:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(x+dx*r,y+dy*r,z))
        o=bpy.context.object;o.scale=(r*scale,r*scale*.68,r*scale*.38);o.data.materials.append(cloudmat)
models=timeline["models"]
cast={}
for a in (actor for frame in timeline["frames"] for actor in frame["actors"]):
    key=(a["seat"],a["bot"])
    if key in cast:continue
    model_file=models[a["bot"]]
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=model_file)
    parts=set(bpy.data.objects)-before
    body=obj("Seat "+str(a["seat"]+1),None)
    for o in parts:
        if o.parent not in parts: o.parent=body
    nodes={o.name.split(".")[0]:o for o in parts}
    for part in ("footA","footB","armA","armB"):
        if part in nodes:nodes[part].rotation_mode="XYZ"
    for n in ("face_happy","face_tight"):
        if n in nodes: nodes[n].hide_render=True
    for o in parts:
        if o.type=="MESH":
            for m in o.data.materials:
                if m and m.use_nodes:
                    bs=m.node_tree.nodes.get("Principled BSDF")
                    if bs:bs.inputs["Roughness"].default_value=.77
    marker=obj("landing",None)
    bpy.ops.mesh.primitive_torus_add(major_segments=24,minor_segments=5,major_radius=.52,minor_radius=.035)
    ring=bpy.context.object;ring.parent=marker;ring.data.materials.append(material("landing light",(.98,.92,.33)))
    text=bpy.data.curves.new("seat label","FONT");text.body=f"{a['seat']+1:02}";text.align_x="CENTER";text.size=.37;text.extrude=.008
    label=obj("Seat label",text);label.data.materials.append(material("number",(.12,.065,.20)))
    cast[key]=(body,nodes,label,marker)

def apply(frame):
    shown=set()
    for t in frame["tiles"]:
        o,c=tiles[t["id"]];shown.add(t["id"])
        # Cut an open sightline through obstructing layers for the fall shot.
        ghost=t["opacity"]<.72
        o.hide_render=False;c.hide_render=ghost or t["state"]==3
        o.location=coord(t["x"],t["y"],t["z"]);o.rotation_euler.x=t["tilt"]
        o.scale=(t["scale"],)*3
        surface=ice[t["state"]] if t["ice"] else mats[t["layer"],t["state"]]
        o.material_slots[0].material=ghosts[surface.name] if ghost else surface
    for key,(o,c) in tiles.items():
        if key not in shown:o.hide_render=c.hide_render=True
    camera=frame["camera"]
    target=Vector(coord(*camera["target"]))
    cam.location=target+Vector((0,-15,2) if camera.get("sideView") else (4.6,-15,12.5));cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale=camera["width"]
    for body,nodes,label,marker in cast.values():
        body.scale=marker.scale=(.00001,)*3
        label.hide_render=True
    for a in frame["actors"]:
        body,nodes,label,marker=cast[a["seat"],a["bot"]]
        size=1.57 if a["visible"] else .00001
        body.location=coord(a["x"],a["y"],a["z"]);body.rotation_euler=(a["tilt"]+a["pitch"],-a.get("roll",0),a["yaw"])
        if a.get("hip"):
            # Blender intrinsic Z then Y then X matches Three's world tilt followed by local yaw.
            body.rotation_mode="ZYX"
            body.rotation_euler=(a["tilt"],-a["roll"],a["yaw"])
            hip=Vector((0,0,a["hip"]))
            body.location += hip-body.rotation_euler.to_matrix() @ hip
        narrow=1.05/1.57 if "feet" in a else 1
        body.scale=(size*narrow,size*narrow,size*a["squash"])
        for part,rot in (("footA",a["leg"]),("footB",-a["leg"]),("armA",-a["leg"]*.74+a["arm"]),("armB",a["leg"]*.74+a["arm"])):
            if part in nodes:nodes[part].rotation_euler.x=rot
        if "feet" in a and a["visible"]:
            sides=("footB","footA") if math.cos(a["yaw"])>=0 else ("footA","footB")
            for part,foot in zip(sides,a["feet"]):
                node=nodes.get(part)
                if node is None:continue
                parent=node.parent
                matrix=node.matrix_parent_inverse.copy()
                while parent is not None:
                    matrix=parent.matrix_basis @ matrix
                    parent=parent.parent
                x,y,z=foot
                node.location=matrix.inverted_safe() @ Vector(coord(x,y+.19,z))
        label.hide_render=not a["visible"]
        label.location=body.location+Vector((0,0,1.9));label.rotation_euler=cam.rotation_euler
        marker.scale=(1,1,1) if a["landing"] else (.00001,)*3
        if a["landing"]:marker.location=Vector(coord(*a["landing"]))+Vector((0,0,.035))

@bpy.app.handlers.persistent
def set_frame(scene, *unused):
    apply(timeline["frames"][scene.frame_current-1])

scene.frame_start=1;scene.frame_end=len(timeline["frames"])
bpy.app.handlers.frame_change_pre.append(set_frame)
scene.render.use_overwrite=False
scene.frame_set(1)
bpy.ops.render.render(animation=True)
