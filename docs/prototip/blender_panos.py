# Prototip: model de prova + panorames 360 + enllaços per visibilitat + mapa isomètric.
# Executar:  blender -b --factory-startup --python blender_panos.py -- <carpeta de sortida>
import bpy, bmesh, sys, json, math, time
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, rgb, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    return m

def box(name, lo, hi, m):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector([lo[i] if v.co[i] < 0 else hi[i] for i in range(3)])
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.data.materials.append(m); return o

wall, floor1, floor2 = mat("mur", (.85, .83, .78)), mat("terra1", (.55, .38, .22), .4), mat("terra2", (.35, .45, .5), .4)
red, blue = mat("vermell", (.7, .1, .08)), mat("blau", (.1, .25, .7))
# Dues sales de 5x4 m, parets de 0,2 m, amb porta a la paret comuna (x=5) i finestra a la sala 2.
H = 2.8; t = 0.1
box("terra1", (0, 0, -.1), (5, 4, 0), floor1); box("terra2", (5, 0, -.1), (10, 4, 0), floor2)
box("mur_S", (-t, -t, 0), (10 + t, t, H), wall)
box("mur_W", (-t, t, 0), (t, 4 - t, H), wall)
box("mur_E", (10 - t, t, 0), (10 + t, 4 - t, H), wall)
box("mur_N_a", (-t, 4 - t, 0), (3.5, 4 + t, H), wall)
box("mur_N_b", (3.5, 4 - t, 0), (10 + t, 4 + t, H), wall)       # (obertura a N de la sala 1 tapada: només a 3.5..? no)
box("mur_mig_a", (5 - t, t, 0), (5 + t, 1.2, H), wall)            # porta de 1,2 m a y 1.2..2.4
box("mur_mig_b", (5 - t, 2.4, 0), (5 + t, 4 - t, H), wall)
box("mur_mig_c", (5 - t, 1.2, 2.1), (5 + t, 2.4, H), wall)
box("sostre", (-t, -t, H), (10 + t, 4 + t, H + .1), wall)
box("taula", (1.5, 2.8, 0), (2.5, 3.6, .75), red); box("calaix", (7.0, 0.4, 0), (8.0, 1.2, .5), blue)
box("pilar", (8.8, 2.8, 0), (9.1, 3.1, H), blue)

# Llum: sol + cel (el sostre tapa el sol; llum de l'interior = una lluminària per sala).
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (.6, .75, 1, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25
for i, x in enumerate((2.5, 7.5)):
    l = bpy.data.lights.new(f"l{i}", "POINT"); l.energy = 90; l.shadow_soft_size = .3
    o = bpy.data.objects.new(f"l{i}", l); o.location = (x, 2, 2.5); sc.collection.objects.link(o)
bpy.ops.object.select_all(action="DESELECT")

sc.render.engine = "CYCLES"; sc.cycles.samples = 32; sc.cycles.use_denoising = True
sc.cycles.device = "CPU"
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 82

points = [
    {"id": "sala1", "name": "Sala 1", "pos": (2.5, 2.0, 1.6), "text": "Sala amb terra de fusta i una taula."},
    {"id": "sala2", "name": "Sala 2", "pos": (7.5, 2.0, 1.6), "text": "Sala amb terra de pedra blava i un pilar."},
]
for p in points: p["pos"] = Vector(p["pos"])

# ---- enllaços automàtics: visibilitat (raig a alçada d'ull i a 3 alçades) + distància
deps = bpy.context.evaluated_depsgraph_get()
def visible(a, b):
    ok = 0
    for dz in (-.5, 0, .5):
        o = a + Vector((0, 0, dz)); d = (b + Vector((0, 0, dz))) - o; L = d.length
        hit = sc.ray_cast(deps, o, d.normalized(), distance=L - .05)[0]
        ok += 0 if hit else 1
    return ok >= 2          # el pas lliure a 2 de 3 alçades (així una porta baixa o un pilar no enganyen)
links = {p["id"]: [] for p in points}
for a in points:
    for b in points:
        if a is b: continue
        d = b["pos"] - a["pos"]
        if d.length <= 12.0 and visible(a["pos"], b["pos"]):
            yaw = math.degrees(math.atan2(d.x, d.y))             # 0 = +Y (centre de la imatge), horari
            pitch = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
            links[a["id"]].append({"to": b["id"], "yaw": round(yaw, 2), "pitch": round(pitch, 2), "dist": round(d.length, 2)})

# ---- panorames
cam_d = bpy.data.cameras.new("pano"); cam_d.type = "PANO"; cam_d.panorama_type = "EQUIRECTANGULAR"
cam_d.latitude_min, cam_d.latitude_max = -math.pi / 2, math.pi / 2
cam_d.longitude_min, cam_d.longitude_max = -math.pi, math.pi
cam = bpy.data.objects.new("pano", cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.rotation_euler = (math.pi / 2, 0, 0)                          # mira cap a +Y: centre de la imatge = nord
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 2048, 1024, 100
timings = {}
for p in points:
    cam.location = p["pos"]; sc.render.filepath = f"{out}/{p['id']}.jpg"
    t0 = time.time(); bpy.ops.render.render(write_still=True); timings[p["id"]] = round(time.time() - t0, 1)

# ---- mapa: isomètrica ortogonal sense sostre (la «secció»)
bpy.data.objects["sostre"].hide_render = True
for o in bpy.data.objects:                       # la «secció» del mapa: talla de les parets a 1,0 m
    if o.name.startswith("mur") or o.name == "pilar":
        o.scale.z = 1.0 / H
mc = bpy.data.cameras.new("map"); mc.type = "ORTHO"; mc.ortho_scale = 15
mo = bpy.data.objects.new("map", mc); sc.collection.objects.link(mo); sc.camera = mo
mo.location = (5 + 12, 2 - 12, 11); mo.rotation_euler = (math.radians(55), 0, math.radians(45 + 90 - 0))
# apunta al centre
d = Vector((5, 2, 1)) - mo.location; mo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
sc.render.resolution_x, sc.render.resolution_y = 1200, 800
sc.render.filepath = f"{out}/mapa.jpg"; sc.cycles.samples = 24
bpy.ops.render.render(write_still=True)
dpg = bpy.context.evaluated_depsgraph_get()
for p in points:
    v = world_to_camera_view(sc, mo, p["pos"])
    p["map"] = [round(v.x, 4), round(1 - v.y, 4)]

tour = {"title": "Casa de prova", "subtitle": "Visita virtual (prototip)", "north": 0,
        "points": [{"id": p["id"], "name": p["name"], "text": p["text"], "map": p["map"],
                    "image": f"{p['id']}.jpg", "links": links[p["id"]]} for p in points],
        "render_seconds": timings}
json.dump(tour, open(f"{out}/tour.json", "w"), ensure_ascii=False, indent=1)
print("TOUR", json.dumps(tour, ensure_ascii=False))
