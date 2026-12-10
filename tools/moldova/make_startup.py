"""Build the editable Moldova diorama and save it as Blender's template."""
from math import cos, pi, sin
from pathlib import Path
from random import Random
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "scripts/startup/bl_app_templates_system/Moldova"
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Moldova | A country in bloom"
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)

rng = Random(415)
def material(name, color, metallic=0):
    def linear(channel):
        value = int(channel, 16) / 255
        return value / 12.92 if value < .04045 else ((value + .055) / 1.055) ** 2.4
    rgba = tuple(linear(color[i:i + 2]) for i in (0, 2, 4)) + (1,)
    item = bpy.data.materials.new(name)
    item.diffuse_color = rgba
    item.use_nodes = True
    bsdf = item.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = .63
    bsdf.inputs["Metallic"].default_value = metallic
    return item

blue = material("Flag blue", "0046AE")
light_blue = material("Ceramic blue", "2C72C7")
navy = material("Deep cobalt", "122958")
gold = material("Flag yellow", "FFD200")
lemon = material("Sunflower yellow", "FFEA73")
red = material("Flag red", "CC092F")
pink = material("Terracotta", "F16361")
wine = material("Wine red", "8D254E")
cream = material("Limestone", "FFF2CE")
sand = material("Honey limestone", "F4C976")
soil = material("Clay", "B96A45")
wood = material("Oak", "773B36")
leaf = material("Olive leaf", "75993F")
leaf_light = material("New leaf", "ACBC4E")
dark_leaf = material("Vine leaf", "437443")
plum = material("Fetească Neagră", "482E76")
grass = material("Field", "D6BE60")
river = material("Răut River", "41A2D1", .15)

def collection(name):
    result = bpy.data.collections.new(name)
    scene.collection.children.link(result)
    return result

base = collection("01 · The Moldovan tricolor")
old = collection("02 · Orheiul Vechi and the Răut")
harvest = collection("03 · Sunflower harvest")
vines = collection("04 · Vineyard and Cricova")
arch = collection("05 · Chișinău’s Triumphal Arch")
studio = collection("06 · Cameras and studio lighting")
lettering = collection("07 · Exhibition lettering")

class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.indices = []
        self.materials = []

    def part(self, vertices, faces, mat):
        if mat not in self.materials:
            self.materials.append(mat)
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(offset + index for index in face) for face in faces)
        self.indices.extend([self.materials.index(mat)] * len(faces))

    def box(self, x, y, z, sx, sy, sz, mat):
        vertices = [(x + dx * sx / 2, y + dy * sy / 2, z + dz * sz / 2)
                    for dz in (-1, 1) for dx, dy in ((-1,-1),(1,-1),(1,1),(-1,1))]
        self.part(vertices, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                             (2,3,7,6),(3,0,4,7)], mat)

    def cone(self, x, y, z, r1, r2, height, mat, sides=8):
        verts = [(x + radius*cos(i*2*pi/sides), y + radius*sin(i*2*pi/sides), level)
                 for radius, level in ((r1,z), (r2,z+height)) for i in range(sides)]
        faces = [tuple(reversed(range(sides))), tuple(range(sides, 2*sides))]
        faces += [(i, (i+1)%sides, (i+1)%sides+sides, i+sides) for i in range(sides)]
        self.part(verts, faces, mat)

    def sphere(self, x, y, z, sx, sy, sz, mat):
        verts = [(x+sx,y,z),(x,y+sy,z),(x-sx,y,z),(x,y-sy,z),
                 (x,y,z+sz),(x,y,z-sz)]
        self.part(verts, [(i,(i+1)%4,4) for i in range(4)] +
                         [((i+1)%4,i,5) for i in range(4)], mat)

    def finish(self, name, coll, bevel=0):
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.vertices, [], self.faces)
        data.update()
        for mat in self.materials:
            data.materials.append(mat)
        for poly, index in zip(data.polygons, self.indices):
            poly.material_index = index
        obj = bpy.data.objects.new(name, data)
        coll.objects.link(obj)
        if bevel:
            mod = obj.modifiers.new("Soft edges", "BEVEL")
            mod.width = bevel
            mod.segments = 2
            normals = obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
            normals.keep_sharp = True
        return obj

def box(name, c, xyz, size, mat, bevel=0.05):
    m = Mesh()
    m.box(*xyz, *size, mat)
    return m.finish(name, c, bevel)

def text(name, words, coll, pos, size, mat, rotation=(0,0,0), align="CENTER", font=None):
    data = bpy.data.curves.new(name, "FONT")
    data.body, data.align_x, data.size = words, align, size
    if font:
        data.font = font
    data.space_character = 1.12
    data.materials.append(mat)
    obj = bpy.data.objects.new(name, data)
    obj.location = pos
    obj.rotation_euler = rotation
    coll.objects.link(obj)
    return obj

font_path = Path("/usr/share/fonts/truetype/open-sans/OpenSans-Bold.ttf")
font = bpy.data.fonts.load(str(font_path)) if font_path.exists() else None
if font:
    font.pack()

for x, width, mat in ((-7.3,7.15,blue),(0,7.15,gold),(7.3,7.15,red)):
    box("Tricolor plinth", base, (x,0,0), (width,11.8,1.05), mat, .16)
    box("Limestone border", base, (x,0,.49), (width-.15,11.48,.24), cream, .13)
    box("Raised terrain", base, (x,0,.61), (width-.40,11.16,.19),
        grass if x <= 0 else sand, .11)

for x, title in ((-7.3,"ORHEIUL VECHI"),(0,"SUNFLOWER HARVEST"),(7.3,"CRICOVA  /  CHIȘINĂU")):
    text(title, title, lettering, (x,-5.948,-.19), .33, cream, (pi/2,0,0), font=font)

# The winding Răut and its pale river cliffs.
for name, spread, z, mat in (("Răut riverbank", 1.04,.716,cream),("Răut River", .80,.729,river)):
    line = [(-7.5 + 1.7*sin(y*.62-.8),y) for y in [-5.47+i*.195 for i in range(57)]]
    mesh = Mesh()
    mesh.part([(x+side*spread,y,z) for x,y in line for side in (-1,1)],
              [(i,i+1,i+3,i+2) for i in range(0,2*len(line)-2,2)],mat)
    mesh.finish(name, old)
cliff = Mesh()
for i in range(31):
    y = -1.65 + i*.195
    x = -9.1+ .43*sin(i*.32)
    height = .72 + .61 * sin(pi*i/31)
    cliff.cone(x,y,.71,.55,.42,height,cream if i%3 else sand,5)
    cliff.cone(x-.48,y,.71,.45,.39,height+.21,cream,6)
cliff.finish("Orhei limestone escarpment", old)
chapel = Mesh()
chapel.box(-9.35,.25,2.15,1.15,1.6,1.03,cream)
chapel.box(-9.35,-.56,2.10,.31,.04,.62,wood)
chapel.cone(-9.35,.25,2.66,1.02,.05,.53,blue,4)
chapel.cone(-9.35,.25,3.1,.26,.26,.48,cream)
chapel.cone(-9.35,.25,3.58,.35,0,.40,blue)
chapel.box(-9.35,.25,4.12,.06,.06,.37,gold)
chapel.box(-9.35,.25,4.19,.24,.06,.05,gold)
chapel.finish("Orheiul Vechi hilltop church",old,.018)

trees = Mesh()
for field in (-7.3,0,7.3):
    for i in range(15):
        x = field+rng.uniform(-2.75,2.75)
        y = rng.uniform(3.8,5.25)
        height = rng.uniform(.45,1.02)
        trees.cone(x,y,.70,.06,.045,height*.8,wood,5)
        trees.sphere(x,y,.70+height,.27,.34,height*.67,
                     (dark_leaf,leaf,leaf_light)[i%3])
trees.finish("Poplars and orchard trees", base)

soil_mesh = Mesh()
flowers = Mesh()
for row in range(8):
    y = -4.65 + row*.93
    soil_mesh.box(0,y,.73,5.62,.57,.12,soil if row%2 else sand)
    for col in range(11):
        x = -2.60+col*.52+rng.uniform(-.07,.07)
        yy = y+rng.uniform(-.13,.13)
        z = rng.uniform(1.25,1.62)
        flowers.cone(x,yy,.80,.032,.025,z-.80,dark_leaf,5)
        flowers.sphere(x+.08,yy,.80+.52*(z-.80),.17,.08,.052,leaf)
        flowers.sphere(x-.08,yy,.80+.32*(z-.80),.16,.08,.045,leaf_light)
        flowers.sphere(x,yy-.052,z,.095,.027,.10,wood)
        for i in range(8):
            theta = i*pi/4
            flowers.sphere(x+.126*cos(theta),yy,z+.126*sin(theta),
                           .073,.043,.073,lemon if i%2 else gold)
soil_mesh.finish("Plowed sunflower beds", harvest,.04)
flowers.finish("88 sunflowers", harvest)

# The visible stone cellar and its oak barrels are inspired by Cricova.
vine_ground = Mesh()
trellis = Mesh()
for col in range(5):
    x = 4.75+col*1.05
    vine_ground.box(x,-2.6,.75,.76,4.8,.13,soil)
    for row in range(7):
        y = -4.65+row*.68
        trellis.cone(x,y,.81,.043,.036,.74,wood,5)
        for angle in (0,1,2):
            xx = x+.21*cos(angle*2)
            yy = y+.17*sin(angle*2)
            trellis.sphere(xx,yy,1.48,.26,.29,.22,leaf if angle%2 else dark_leaf)
            trellis.sphere(xx,yy-.20,1.30,.105,.12,.14,plum)
vine_ground.finish("Vineyard rows", vines,.045)
trellis.finish("Grapevines and bunches of grapes",vines)

def masonry(mesh, x, y, z, radius, thickness, depth, mat1, mat2):
    for i in range(13):
        start, end = i*pi/13+.012,(i+1)*pi/13-.012
        verts = [(x+r*cos(a),y+side*depth/2,z+r*sin(a))
                 for side in (-1,1) for r,a in ((radius,start),(radius,end),
                 (radius+thickness,end),(radius+thickness,start))]
        mesh.part(verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                          (2,3,7,6),(3,0,4,7)],mat1 if i%3 else mat2)

cellar = Mesh()
masonry(cellar,7.18,.55,1.39,.67,.22,.75,sand,cream)
for x in (6.40,7.96):
    cellar.box(x,.55,1.06,.23,.75,.68,cream)
cellar.box(7.18,.86,1.31,1.35,.11,1.17,wine)
cellar.finish("Cricova stone cellar gate",vines,.025)
text("Cricova inscription","CRICOVA",vines,(7.18,.154,1.98),.13,navy,(pi/2,0,0),font=font)
barrels = Mesh()
for x,y in ((8.45,.30),(8.98,.64),(9.48,.28)):
    barrels.cone(x,y,.72,.25,.30,.32,wood,12)
    barrels.cone(x,y,1.04,.30,.25,.29,soil,12)
    for z,r in ((.82,.27),(1.02,.306),(1.20,.28)):
        barrels.cone(x,y,z,r,r,.045,navy,12)
barrels.finish("Cricova oak wine barrels",vines)

gate = Mesh()
gate.box(7.25,3,.78,3.5,2.5,.22,sand)
for x in (6.16,8.34):
    gate.box(x,3,1.59,.55,1.88,1.69,cream)
    for y in (2.00,4.00):
        gate.box(x,y,.95,.42,.42,.20,sand)
        gate.cone(x,y,1.02,.20,.17,1.23,cream,12)
        gate.box(x,y,2.32,.43,.40,.17,sand)
for y in (2.17,3.83):
    masonry(gate,7.25,y,1.87,.83,.25,.35,cream,sand)
for z,sx,sy,sz,mat in ((2.97,3.15,2.13,.26,cream),(3.24,2.92,1.96,.24,cream),
                       (3.40,3.30,2.20,.14,sand)):
    gate.box(7.25,3,z,sx,sy,sz,mat)
gate.sphere(7.25,1.92,3.22,.19,.026,.17,navy)
gate.box(7.25,1.89,3.24,.025,.03,.13,gold)
gate.box(7.29,1.89,3.23,.09,.03,.022,gold)
gate.finish("Chișinău Triumphal Arch",arch,.025)

# Motifs inspired by the geometry of woven carpets and embroidered blouses.
motifs = Mesh()
for group in (-1,0,1):
    for i in range(9):
        x = group*7.3-2.63+i*.66
        for y in (-5.17,5.12):
            if group == -1 and abs(x - (-7.5 + 1.7*sin(y*.62-.8))) < 1.3:
                continue
            for d, mat in ((.23,red if group != 1 else blue),(.105,gold)):
                z = .725 if d > .2 else .729
                motifs.part([(x-d,y,z),(x,y-d,z),(x+d,y,z),(x,y+d,z)],[(0,1,2,3)],mat)
motifs.finish("Woven carpet border motifs",base)

def camera(name, target, offset, scale):
    name = "View · " + name
    data = bpy.data.cameras.new(name)
    data.type, data.ortho_scale, data.passepartout_alpha = 'ORTHO', scale, 0
    obj = bpy.data.objects.new(name, data)
    obj.location = Vector(target)+Vector(offset)
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    studio.objects.link(obj)
    return obj

hero = camera("All Moldova",(0,0,1.30),(6,-24,21),27.7)
scene.camera = hero
old_cam = camera("Orheiul Vechi",(-7.80,.05,1.43),(4,-12,10),12.6)
farm_cam = camera("Sunflower fields",(0,-1.1,1.0),(3,-10,11),11.5)
wine_cam = camera("Cricova vineyard",(7.1,-1.7,1.10),(3,-9,9),10.9)
arch_cam = camera("Chișinău Triumphal Arch",(7.25,2.9,2.0),(5,-10,7),8.4)

def sign(name, words, xy, size, mat):
    obj = text(name,words,lettering,(0,0,0),size,mat,font=font)
    obj.parent = hero
    obj.location = (*xy,-24)

def plaque(name, xyz, width, height, mat):
    panel = box(name, lettering, (0,0,0), (width,height,.035), mat, .015)
    panel.parent = hero
    panel.location = xyz

plaque("Cobalt title plate", (0,7.24,-24.06), 14.2, 2.08, navy)
for index, mat in enumerate((blue,gold,red)):
    plaque("Tricolor title trim", (-4.74+4.74*index,8.29,-24.025), 4.72, .105, mat)
sign("Title","M O L D O V A",(0,7.10),1.46,cream)
sign("Subtitle","V I N E Y A R D S   /   H A R V E S T   /   H E R I T A G E",(0,6.52),.34,gold)
plaque("Cobalt footer plate", (0,-7.28,-24.06), 10.6, .69, navy)
sign("Footer","O R H E I   •   C R I C O V A   •   C H I Ș I N Ă U",(0,-7.39),.35,cream)
for obj in lettering.objects:
    if obj.type == 'FONT' and obj.parent == hero:
        color = obj.data.materials[0].diffuse_color
        mat = obj.data.materials[0].copy()
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Emission Color"].default_value = color
        shader.inputs["Emission Strength"].default_value = .64
        obj.data.materials[0] = mat

def light(name, pos, power, size, color):
    data = bpy.data.lights.new(name,"AREA")
    data.energy,data.shape,data.size,data.color = power,'DISK',size,color
    obj = bpy.data.objects.new(name,data)
    obj.location = pos
    obj.rotation_euler = (-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    studio.objects.link(obj)

light("Golden morning",(-8,-8,17),3200,11,(1,.84,.63))
light("Blue sky fill",(8,-4,13),2050,12,(.62,.79,1))
light("Sunlit back edges",(0,9,12),2550,8,(1,.88,.70))
scene.world = bpy.data.worlds.new("Moldovan summer sky")
scene.world.use_nodes = True
scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (.45,.52,.74,1)
scene.world.node_tree.nodes.get("Background").inputs[1].default_value = .42
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.cycles.use_denoising = False
scene.render.resolution_x,scene.render.resolution_y = 1600,1000
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.view_settings.view_transform = 'AgX'
scene.frame_end = 240
for obj in lettering.objects:
    if obj.parent == hero:
        for setting in ("hide_viewport", "hide_render"):
            setattr(obj, setting, True)
            obj.keyframe_insert(setting, frame=49)
            setattr(obj, setting, False)
            obj.keyframe_insert(setting, frame=1)
scene.frame_set(1)

for frame,camera_obj,label in ((1,hero,"Moldova"),(49,old_cam,"Orheiul Vechi"),
                                (97,farm_cam,"Sunflower harvest"),
                                (145,wine_cam,"Cricova vineyard"),
                                (193,arch_cam,"Chișinău")):
    marker = scene.timeline_markers.new(label,frame=frame)
    marker.camera = camera_obj

screen = bpy.context.screen
bpy.context.workspace.name = "Moldova"
bpy.data.workspaces["Shading"].name = "Materials"

for item in bpy.data.screens:
    for area in item.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.shading.color_type = 'MATERIAL'
            space.shading.light = 'STUDIO'
            if space.shading.type == 'SOLID':
                space.shading.studio_light = "paint.sl"
            space.shading.studiolight_rotate_z = .35
            space.shading.show_cavity = True
            space.shading.cavity_type = 'WORLD'
            space.shading.cavity_ridge_factor = 1.0
            space.shading.cavity_valley_factor = .64
            space.shading.background_type = 'WORLD'
            space.region_3d.view_location = (0,0,1.3)
            space.region_3d.view_distance = 30
            space.region_3d.view_rotation = hero.rotation_euler.to_quaternion()
            if item == screen:
                space.show_region_ui = True
                space.show_region_toolbar = False
                space.overlay.show_overlays = False
                space.region_3d.view_perspective = 'CAMERA'
                space.region_3d.view_camera_zoom = 22
                space.region_3d.view_camera_offset = (.055, 0)
            else:
                space.region_3d.view_perspective = 'ORTHO'

bpy.data.texts.new("Start here · Moldova").write(
    "MOLDOVA | A COUNTRY IN BLOOM\n\n"
    "Use the Moldova tab in the 3D View sidebar to explore five views.\n"
    "Press N to show or hide the sidebar. Orbit the scene to see the models.\n"
    "Use Animated, Still, or Off to control the flag behind the models.\n"
    "Every landmark and farm is a stylized, editable model.\n"
    "Flag artwork: https://commons.wikimedia.org/wiki/File:Flag_of_Moldova.svg\n"
)
bpy.ops.wm.save_as_mainfile(filepath=str(TEMPLATE/"startup.blend"), compress=True)
