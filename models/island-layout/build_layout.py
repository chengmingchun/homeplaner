"""Furniture and door proposal on the November plan. All coordinates are in meters."""
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = Path(__file__).resolve().parent
SOURCE = OUT.parent / '20261121'
CABINET_SOURCE = OUT.parent / 'wall-cabinet'
PLAN = json.loads((SOURCE / 'plan-trace.json').read_text(encoding='utf-8'))


def point(x, y, z):
    return Vector((x - 6.425, 7.05 - y, z))


def material(name, color, roughness=.52, emission=0):
    channels = [int(color[i:i+2], 16) / 255 for i in (0, 2, 4)]
    rgb = tuple(c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in channels)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*rgb, 1)
    shader = m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*rgb, 1)
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Emission Color'].default_value = (*rgb, 1)
    shader.inputs['Emission Strength'].default_value = emission
    return m


def attach(obj, name, mat):
    obj.name = name
    obj.parent = joinery
    obj.data.materials.append(mat)
    return obj


def box(name, bounds, mat, radius=.004):
    x1, x2, y1, y2, z1, z2 = bounds
    bpy.ops.mesh.primitive_cube_add(size=1, location=point((x1+x2)/2, (y1+y2)/2, (z1+z2)/2))
    obj = bpy.context.object
    obj.dimensions = (x2-x1, y2-y1, z2-z1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    attach(obj, name, mat)
    if radius:
        bevel = obj.modifiers.new('Edge radius', 'BEVEL')
        bevel.width = min(radius, min(obj.dimensions)*.42)
        bevel.segments = 3
        obj.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
    return obj


def slab(name, points, z, depth, mat):
    count = len(points)
    vertices = [point(x,y,level) for level in (z,z+depth) for x,y in points]
    faces = [tuple(reversed(range(count))), tuple(range(count,2*count))]
    faces += [(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    return attach(obj,name,mat)


def cut_box(obj, bounds):
    tool = box('Temporary joinery cutter', bounds, plaster, 0)
    modifier = obj.modifiers.new('Fitted opening', 'BOOLEAN')
    modifier.operation = 'DIFFERENCE'
    modifier.solver = 'EXACT'
    modifier.object = tool
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(tool, do_unlink=True)


def cylinder(name, x, y, z, radius, depth, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=depth, location=point(x,y,z))
    obj = attach(bpy.context.object,name,mat)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices)==4
    return obj


bpy.ops.wm.open_mainfile(filepath=str(CABINET_SOURCE/'home-21101-wall-cabinet.blend'))
scene=bpy.context.scene
wall=bpy.data.objects['Wall_BearingKitchenStudy']
bearing_snapshot=(tuple(wall.location),tuple(tuple(v.co) for v in wall.data.vertices))


def group(name,parent=None):
    obj=bpy.data.objects.new(name,None)
    bpy.context.collection.objects.link(obj)
    obj.parent=parent
    return obj


joinery=group('New furnishings')
structure=group('Proposed structural layout')
glazing_group=group('Proposed fixed glass')
open_group=group('KitchenDoorParked')
closed_group=group('KitchenDoorClosed')
study_open=group('StudyDoorParked')
study_closed=group('StudyDoorClosed')


def reparent(obj,parent):
    obj.parent=parent
    return obj


def wall_box(name,bounds):
    obj=box(name,bounds,plaster,0)
    x1,x2,y1,y2,z1,z2=bounds
    for v in obj.data.vertices:
        v.co.z+=obj.location.z
    obj.location.z=0
    obj['wall']=True
    obj['designHeight']=2.8
    return reparent(obj,structure)


def assign(obj,mat):
    if obj.data.materials:
        obj.data.materials[0]=mat
    else:
        obj.data.materials.append(mat)


ivory=material('Warm putty lacquer','C2B5A4',.39)
bone=material('Warm limestone','DAD0C1',.32)
blue=material('Muted clay upholstery','A08069',.44)
slate=material('Soft olive linen','959185',.84)
silver=material('Burnished bronze','6B5140',.31)
dark=material('Dark bronze profiles','48362C',.38)
walnut=material('Natural walnut','816349',.44)
fabric=material('Warm linen upholstery','E0D3C1',.83)
fog_blue=material('Dusty blue linen','788D9E',.76)
fog_light=material('Pale dusty blue wool','9AA8B4',.85)
dining_oak=material('Matte finished dining oak','BF9F77',.51)
soft_white=material('Natural flax curtain','E2D8CB',.87)
rug_weave=material('Oatmeal wool woven rug','C9B9A5',.91)
paper=material('Warm art paper','E6DCD0',.86)
ceramic_blue=material('Glazed grey-blue stoneware','7C90A1',.32)
tile=material('Polished warm greige porcelain','D7CEC2',.17)
grout=material('Warm grey joints','AAA08E',.57)
plaster=bpy.data.materials['Plaster']
light=material('Cream LED diffuser','F8EEE1',.40,2)
def partition_glass(name, color, roughness, alpha):
    mat = material(name, color, roughness)
    mat.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value = alpha
    mat.surface_render_method = 'DITHERED'
    return mat


glass = partition_glass('Clear kitchen safety glazing','E6DDD0',.12,.11)
study_glass = partition_glass('Warm clear study glazing','E4D9C8',.17,.15)

prefixes=('Boardgame','MapLand','CardDeck','GameChair','DeskNorth','DeskDrawers',
          'Desk return','Study desk return','Study ventilated','NAS front','Keyboard',
          'Monitor','WorkChair','Potato','DiningIsland','DiningChair','LivingRug',
          'MasterBed','GuestNWBed','GuestSEBed','MasterWardrobe','GuestNWWardrobe','GuestSEWardrobe',
          'KitchenBase','KitchenCounter','SinkBasin','Tap','InductionCooktop','HobRing',
          'Fridge','WasherCounter','StorageCabinet','Kitchen pantry','Kitchen prep',
          'Kitchen stone splashback','Kitchen drawer','Kitchen upper','Kitchen overhead',
          'Kitchen undercabinet','Kitchen cutting','Kitchen dry-goods','Kitchen jar',
          'Coffee end display','Coffee end shelf','TVConsole','TVBlackFrame','TVDisplay',
          'Door_GuestSE_West','WasherBody','WasherGlass','WasherBlackHatch',
          'Study oak','Kitchen oak','Dining oak','Top edge study','Top edge kitchen','Top edge wall end',
          'Study low cabinet','Study lower front','Study lower pull','Study upper cabinet','Study overhead',
          'Study open shelf','Study shelf light','Study game box','Study boardgame box',
          'Cabinet coffee top','Coffee cabinet','MasterBathtub','MasterVanity','MasterBasin',
          'MasterToilet','CommonVanity','CommonBasin','CloudSeat','CloudBack','CloudArmNorth','CloudChaise','LoosePillow')
for obj in list(bpy.data.objects):
    if obj.name.startswith(prefixes) and not obj.get('wall'):
        bpy.data.objects.remove(obj,do_unlink=True)

# This replacement is a design option that requires confirmation of the existing partition.
old_partition=bpy.data.objects['Wall_NorthBedroomPartition']
assert old_partition.get('structureUnconfirmed')
bpy.data.objects.remove(old_partition,do_unlink=True)
partition_x=4.33
wall_box('Proposed north room partition',(4.28,4.38,1.414,4.71,0,2.8))['structureUnconfirmed']=True
wall_box('Proposed end next to original guest door',(3.91,4.39,4.606,4.803,0,2.8))
wall_box('Study entrance left jamb',(4.38,4.52,4.63,4.81,0,2.8))
wall_box('Study entrance head',(4.52,6.751,4.63,4.81,2.35,2.8))
wall_box('Study entrance right jamb',(6.44,6.751,4.63,4.81,0,2.35))
wall_box('Kitchen painted header',(6.97,8.58,4.61,4.81,2.35,2.8))

for name in ('GuestBedroomNW','StudyGames'):
    obj=bpy.data.objects['Floor_'+name]
    for v in obj.data.vertices:
        if abs(v.co.x-(3.91-6.425))<.00001:
            v.co.x=partition_x-6.425
    PLAN['rooms'][name]=[[partition_x if x==3.91 else x,y] for x,y in PLAN['rooms'][name]]

# The original wall-end joinery keeps its pale oak and bronze faces.
for obj in bpy.data.objects:
    if obj.type!='MESH':
        continue
    if obj.name.startswith(('EntryConsole','TVConsole','CoffeeTable')):
        assign(obj,walnut)

# User-confirmed north window. Clear opening and sill are provisional.
bpy.data.objects.remove(bpy.data.objects['Wall_KitchenNorth'], do_unlink=True)
window_x1, window_x2 = 7.16, 8.98
window_sill, window_head = .965, 2.23
wall_box('Kitchen north west jamb',(6.86,window_x1,0,.23,0,2.8))
wall_box('Kitchen north east jamb',(window_x2,9.25,0,.23,0,2.8))
wall_box('Kitchen north window sill',(window_x1,window_x2,0,.23,0,window_sill))
wall_box('Kitchen north window head',(window_x1,window_x2,0,.23,window_head,2.8))
box('Kitchen north porcelain sill',(window_x1,window_x2,.074,.246,.949,.967),bone,.004)
for z in [window_sill,window_head-.039]:
    reparent(box('Kitchen north window horizontal frame',(window_x1,window_x2,.09,.151,z,z+.039),dark),glazing_group)
for x in [window_x1,(window_x1+window_x2)/2,window_x2-.037]:
    reparent(box('Kitchen north window stile',(x,x+.037,.09,.151,window_sill,window_head),dark),glazing_group)
reparent(box('Kitchen north glazing',(window_x1+.037,window_x2-.037,.116,.129,
                                     window_sill+.039,window_head-.039),glass,0),glazing_group)

# A continuous L under the window and along the east wall.
east_face, east_wall, north_face = 8.514, 9.14, .855
counter = slab('Kitchen L worktop',[(6.996,.23),(east_wall,.23),(east_wall,3.67),
                                  (east_face,3.67),(east_face,north_face),(6.996,north_face)],
               .879,.033,bone)
cut_box(counter,(7.694,8.248,.336,.718,.857,.944))
north_base=box('L north cabinet carcass',(7.007,8.52,.238,.812,.087,.879),walnut,0)
cut_box(north_base,(7.687,8.255,.325,.725,.679,.914))
box('North base recessed plinth',(7.02,8.50,.241,.774,.02,.086),dark)
box('East base recessed plinth',(8.574,east_wall,.24,3.648,.02,.086),dark)
box('L east cabinet carcass',(8.545,east_wall,.24,3.655,.087,.879),walnut)
for x0,x1 in [(7.010,7.628),(7.634,8.275),(8.281,8.513)]:
    box('Window run slab front',(x0,x1,.814,.835,.088,.855),walnut,.005)
    box('North handleless reveal',(x0+.004,x1-.004,.835,.841,.846,.876),dark,.002)
for y0,y1 in [(.847,1.418),(1.425,2.090),(2.097,2.78),(2.787,3.64)]:
    for z0,z1 in [(.089,.426),(.434,.853)]:
        box('East drawer walnut front',(8.522,8.545,y0,y1,z0,z1),walnut,.004)
    box('East dark pull recess',(8.516,8.521,y0+.006,y1-.006,.846,.876),dark,.001)
box('North low upstand',(6.996,9.14,.230,.246,.91,.95),bone,.003)
box('East limestone splashback',(9.114,9.14,.246,3.64,.911,1.65),bone,.005)
box('Kitchen flush refrigerator tower',(8.555,9.14,3.68,4.285,.021,2.28),ivory,.012)
for z0,z1 in [(.088,.641),(.65,2.245)]:
    box('Integrated refrigerator door',(8.53,8.558,3.688,4.276,z0,z1),walnut,.007)
    box('Fridge recessed pull',(8.526,8.534,4.243,4.264,z1-.16,z1-.05),dark,.002)
for y0,y1 in [(1.05,1.59),(1.60,2.18),(2.19,2.77),(2.78,3.35)]:
    box('East upper cabinet',(8.79,9.14,y0,y1,1.68,2.32),ivory,.006)
    box('East upper handleless front',(8.77,8.794,y0+.004,y1-.004,1.695,2.319),ivory,.004)
box('Integrated hood fascia',(8.765,9.115,2.15,2.82,1.642,1.681),dark,.004)
box('Under-cabinet task light',(8.858,8.875,1.073,3.33,1.670,1.679),light,.002)
box('Induction black glass',(8.606,9.066,2.182,2.762,.913,.924),dark,.008)
for x in [8.74,8.93]:
    for y in [2.34,2.61]:
        bpy.ops.mesh.primitive_torus_add(major_segments=32,minor_segments=6,
                                        location=point(x,y,.925),major_radius=.069,minor_radius=.0025)
        attach(bpy.context.object,'Induction zone',silver)
box('Sink bottom',(7.706,8.236,.348,.706,.697,.713),silver,.006)
for x0,x1 in [(7.684,7.71),(8.232,8.257)]:
    box('Sink side',(x0,x1,.331,.725,.704,.911),silver,.007)
for y0,y1 in [(.325,.349),(.704,.731)]:
    box('Sink back and front rim',(7.688,8.255,y0,y1,.704,.911),silver,.004)
cylinder('Axial sink mixer stem',7.965,.292,1.024,.016,.228,silver)
box('Sink mixer spout',(7.948,7.982,.277,.423,1.124,1.153),silver,.010)
cylinder('Sink outlet',7.965,.421,1.115,.012,.025,silver)
box('North integrated dishwasher control',(7.045,7.605,.836,.841,.793,.827),ivory,.002)
box('Walnut cutting block',(8.61,8.943,1.21,1.625,.913,.929),ivory,.012)
box('Dark serving bowl base',(7.02,7.265,.365,.600,.915,.960),walnut,.022)

# The bearing wall reads as one piece of pale oak joinery on all three faces.
pale_oak=bpy.data.materials['Wrap | pale oak']
wrap_top, wrap_head = .912, 2.35
box('Wrap study full-height veneer',(6.722,6.749,1.545,4.629,.024,wrap_head),pale_oak,.002)
box('Wrap kitchen full-height veneer',(6.971,6.999,1.145,4.746,.024,wrap_head),pale_oak,.002)
box('Wrap study doorway return',(6.442,6.749,4.616,4.643,.024,wrap_head),pale_oak,.002)
box('Wrap dining continuous end veneer',(6.442,7.448,4.809,4.838,.021,wrap_head),pale_oak,.003)

# One continuous slab from the kitchen run to the rounded dining face.
coffee_outline=[(6.443,4.825),(6.995,4.825),(6.995,1.145),(7.329,1.145),
                (7.329,4.818),(7.447,4.818),(7.447,5.052)]
for cx,cy,start,stop in [(7.373,5.052,0,90),(6.517,5.052,90,180)]:
    coffee_outline.extend((cx+.074*math.cos(math.radians(start+(stop-start)*i/8)),
                           cy+.074*math.sin(math.radians(start+(stop-start)*i/8))) for i in range(9))
slab('Wrap kitchen and coffee continuous stone',coffee_outline,.875,.037,bone)['wrapsWallEnd']=True
box('Wrap kitchen base',(6.997,7.298,1.16,4.792,.086,.875),pale_oak)
box('Wrap kitchen recessed plinth',(7.001,7.258,1.172,4.795,.022,.086),dark)
for i in range(5):
    y=1.166+i*.724
    box('Wrap kitchen flush oak front',(7.298,7.318,y,y+.718,.09,.84),pale_oak,.004)
box('Wrap kitchen recessed finger rail',(7.303,7.323,1.166,4.782,.84,.862),dark,.002)

box('Wrap dining base',(6.461,7.430,4.835,5.084,.086,.875),pale_oak)
box('Wrap dining recessed plinth',(6.484,7.410,4.838,5.047,.022,.086),dark)
for x1,x2 in [(6.463,6.944),(6.949,7.429)]:
    box('Wrap dining flush oak front',(x1,x2,5.080,5.103,.09,.84),pale_oak,.004)
box('Wrap dining recessed finger rail',(6.465,7.430,5.082,5.102,.84,.862),dark,.002)
box('Wrap cooking-side plinth corner',(7.256,7.412,4.79,4.87,.022,.086),dark)

# Align the study counter and storage breaks to the kitchen and coffee faces.
box('Wrap study drawer carcass',(6.457,6.725,2.485,4.604,.086,.875),pale_oak)
# The shallow jog at the back of the glass pocket preserves the leaf's travel.
slab('Wrap study matching counter',[(6.408,2.469),(6.729,2.469),(6.729,4.623),
                                   (6.452,4.623),(6.452,4.553),(6.408,4.553)],
     .875,wrap_top-.875,bone)
box('Wrap study recessed plinth',(6.493,6.724,2.494,4.597,.022,.086),dark)
for i in range(4):
    y=2.494+i*.526
    box('Wrap study flush oak front',(6.431,6.455,y,y+.519,.09,.84),pale_oak,.004)
box('Wrap study recessed finger rail',(6.426,6.449,2.498,4.59,.84,.862),dark,.002)
box('Wrap study wall cabinets',(6.489,6.724,2.578,4.60,1.736,wrap_head),pale_oak)
for i in range(4):
    y=2.583+i*.503
    box('Wrap study upper flush fronts',(6.466,6.488,y,y+.498,1.752,wrap_head-.007),pale_oak,.004)
for z in [1.195,1.507]:
    box('Wrap study open shelf',(6.485,6.723,2.587,4.59,z,z+.023),pale_oak,.004)
box('Wrap study ambient strip',(6.485,6.499,2.605,4.573,1.728,1.736),light,.002)
for i in range(7):
    y=3.67+i*.069
    box('Wrap study book',(6.52,6.694,y,y+.050,1.22,1.385+(i%3)*.024),[ivory,slate,walnut][i%3])

# Recess the bathroom east-side partition only inside the existing bath.
bath_old_x,bath_new_x=3.91,3.245
bath_east=bpy.data.objects['Wall_MasterBathEast']
assert not bath_east.get('bearing')
bpy.data.objects.remove(bath_east,do_unlink=True)
wall_box('Master bath original corridor return',(3.80,4.02,5.77,6.42,0,2.8))
wall_box('Master bath proposed recess partition',(3.18,3.31,6.42,8.16,0,2.8))['structureUnconfirmed']=True
bath_floor=bpy.data.objects['Floor_MasterBath']
for vertex in bath_floor.data.vertices:
    if abs(vertex.co.x-(bath_old_x-6.425))<.00001:
        vertex.co.x=bath_new_x-6.425
slab('Dining joinery niche finished floor',[(3.245,6.42),(3.91,6.42),(3.91,8.16),(3.245,8.16)],
     -.018,.036,tile)

# Compact bath and shower share one glass-enclosed wet zone.
ceramic=material('Warm white sanitary ceramic','EDE8E1',.22)
bath_tile=material('Warm honed bath porcelain','CCC2B4',.63)
bath_wall=material('Warm limestone-look wall tile','E0D8CC',.56)
wet_tile=material('Slip-resistant wet-zone finish','BBB0A0',.72)
bath_metal=material('Brushed bath nickel','898781',.28)
bath_metal.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=.60
clear_bath=partition_glass('Clear wet-room partition','E8F0EC',.10,.10)
mirror=material('Silvered vanity mirror','DCDDD9',.11)
mirror.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=.95


def rounded_loop(x1,x2,y1,y2,radius,z):
    corners=[(x2-radius,y1+radius,-90),(x2-radius,y2-radius,0),
             (x1+radius,y2-radius,90),(x1+radius,y1+radius,180)]
    return [point(x+radius*math.cos(math.radians(theta+i*90/8)),
                  y+radius*math.sin(math.radians(theta+i*90/8)),z)
            for x,y,theta in corners for i in range(9)]


def ceramic_shell(name,rings):
    loops=[rounded_loop(*values) for values in rings]
    n=len(loops[0])
    faces=[tuple(reversed(range(n)))]
    for ring in range(len(loops)-1):
        for i in range(n):
            faces.append((ring*n+i,ring*n+(i+1)%n,(ring+1)*n+(i+1)%n,(ring+1)*n+i))
    faces.append(tuple(range((len(loops)-1)*n,len(loops)*n)))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([vertex for loop in loops for vertex in loop],[],faces)
    mesh.update()
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    for face in mesh.polygons:
        face.use_smooth=len(face.vertices)==4
    return attach(obj,name,ceramic)


def basin(name,x1,x2,y1,y2,z):
    ceramic_shell(name,[(x1+.016,x2-.016,y1+.012,y2-.012,.048,z-.080),
                         (x1,x2,y1,y2,.058,z),(x1+.024,x2-.024,y1+.025,y2-.025,.044,z),
                         (x1+.08,x2-.08,y1+.065,y2-.065,.029,z-.065)])
    cylinder(name+' waste',(x1+x2)/2,(y1+y2)/2,z-.063,.019,.004,bath_metal)


def tap(name,x,y,z,reach=.106):
    cylinder(name+' stem',x,y,z+.057,.016,.114,bath_metal)
    box(name+' spout',(x-.015,x+.015,y-.012,y+reach,z+.098,z+.115),bath_metal,.006)
    cylinder(name+' aerator',x,y+reach-.008,z+.090,.011,.017,bath_metal)


assign(bath_floor,bath_tile)
box('Master bath north wall tile',(.241,3.179,6.530,6.541,.019,2.401),bath_wall,0)
# Open the existing high north recess window through the thin finish layer.
cut_box(bpy.data.objects['Master bath north wall tile'],(.258,.864,6.524,6.548,1.398,2.171))
box('Master bath west finish',(.240,.250,6.532,8.063,.020,2.400),bath_wall,0)
box('Master bath east finish',(3.167,3.180,6.532,8.073,.020,2.400),bath_wall,0)
box('Wet-zone matte finish',(.25,1.918,6.543,8.064,.018,.023),wet_tile,0)
box('Wet-zone low water stop',(1.918,1.952,6.543,8.065,.019,.040),bone,.003)
box('Shower linear drain',(1.174,1.765,6.668,6.716,.023,.026),bath_metal,.003)
for x in [1.20+i*.058 for i in range(10)]:
    box('Linear drain slot',(x,x+.034,6.689,6.695,.026,.027),dark,0)

ceramic_shell('Master recessed-bowl bathtub',
              [(.304,.932,6.617,8.006,.145,.028),(.269,.972,6.578,8.042,.172,.54),
               (.303,.938,6.613,8.007,.145,.54),(.375,.867,6.706,7.906,.117,.125)])
cylinder('Bathtub drain',.62,6.91,.129,.024,.007,bath_metal)
tap('Tub filler',.62,6.598,.548,.118)
box('Bathtub overflow',(.599,.641,6.650,6.660,.451,.472),bath_metal,.005)

cylinder('Shower riser',1.478,6.575,1.637,.012,.995,bath_metal)
box('Rain head arm',(1.466,1.49,6.553,6.796,2.113,2.137),bath_metal,.005)
box('Rain head',(1.341,1.615,6.680,6.934,2.090,2.114),bath_metal,.008)
for x in [1.37,1.424,1.478,1.532,1.586]:
    for y in [6.711,6.760,6.809,6.858,6.907]:
        cylinder('Rain head nozzle',x,y,2.088,.003,.005,dark)
box('Shower control plate',(1.382,1.576,6.548,6.568,1.086,1.209),bath_metal,.009)
knob=cylinder('Shower mixer',1.478,6.584,1.154,.029,.035,bath_metal)
knob.rotation_euler.x=math.pi/2

# The glass leaf parks north of the access opening.
for name,y1,y2,x in [('Master shower fixed glass',6.546,7.377,1.941),
                     ('Master shower glass door parked open',6.722,7.392,1.925)]:
    reparent(box(name,(x-.004,x+.004,y1,y2,.053,2.088),clear_bath,0),glazing_group)
    for y in [y1,y2-.012]:
        reparent(box('Master shower glass stile',(x-.008,x+.008,y,y+.012,.047,2.104),bath_metal,.002),glazing_group)
    reparent(box('Master shower lower glass trim',(x-.008,x+.008,y1,y2,.046,.055),bath_metal,.001),glazing_group)
reparent(box('Master shower upper sliding rail',(1.905,1.952,6.544,8.052,2.086,2.118),bath_metal,.003),glazing_group)
reparent(box('Master shower door grip',(1.903,1.943,7.327,7.354,.932,1.111),bath_metal,.004),glazing_group)

# Washbasin at the north end of the dry strip; compact toilet at the southeast.
master_vanity=box('Master floating vanity',(1.987,3.123,6.549,6.935,.352,.815),pale_oak,0)
cut_box(master_vanity,(2.136,2.863,6.592,6.958,.745,.838))
box('Master vanity continuous counter',(1.979,3.136,6.545,6.984,.812,.850),bone,.008)
cut_box(bpy.data.objects['Master vanity continuous counter'],(2.150,2.850,6.612,6.940,.795,.862))
basin('Master vanity inset bowl',2.144,2.856,6.603,6.948,.849)
tap('Master vanity mixer',2.50,6.580,.850)
box('Master mirror',(2.059,3.072,6.548,6.567,1.039,2.002),mirror,.010)
box('Master mirror wash bar',(2.054,3.076,6.565,6.581,2.01,2.024),light,.002)
box('Master wall-hung toilet foot',(2.803,3.133,7.541,7.886,.179,.369),ceramic,.062)
ceramic_shell('Master compact toilet',
              [(2.729,3.156,7.539,7.891,.125,.275),(2.644,3.164,7.508,7.922,.164,.433),
               (2.679,3.089,7.545,7.885,.134,.433),(2.768,3.065,7.595,7.835,.093,.313)])
box('Master toilet flush plate',(3.152,3.169,7.604,7.810,.939,1.06),bath_metal,.008)

# Move the existing common-bath basin into the adjacent dry alcove.
box('Guest vanity wall splashback',(2.838,3.784,6.295,6.313,.856,1.272),bath_wall,.003)
guest_vanity=box('Guest vanity floating cabinet',(2.847,3.752,5.904,6.291,.574,.824),pale_oak,0)
cut_box(guest_vanity,(2.910,3.359,5.899,6.269,.763,.842))
box('Guest vanity stone counter',(2.841,3.764,5.864,6.306,.818,.858),bone,.009)
cut_box(bpy.data.objects['Guest vanity stone counter'],(2.923,3.348,5.923,6.252,.800,.875))
basin('Guest offset basin',2.918,3.353,5.915,6.260,.857)
# Use a rear-facing spout because the user stands on the north side.
cylinder('Guest tap stem',3.131,6.274,.915,.016,.116,bath_metal)
box('Guest tap spout',(3.115,3.146,6.164,6.283,.957,.975),bath_metal,.008)
box('Guest vanity mirror',(2.934,3.669,6.279,6.298,1.017,1.966),mirror,.017)
box('Guest mirror light',(2.947,3.654,6.268,6.288,1.971,1.985),light,.003)
box('Guest vanity plumbing side bay',(2.858,3.192,6.134,6.282,.259,.574),pale_oak,.008)
box('Robot charging dock body',(3.302,3.693,6.111,6.279,.023,.326),fabric,.022)
box('Robot dock open return ramp',(3.297,3.700,5.894,6.131,.019,.052),dark,.009)
box('Robot dock sensor strip',(3.364,3.628,6.106,6.113,.211,.231),dark,.003)
cylinder('Robot vacuum body',3.496,5.970,.09,.171,.081,fabric)
cylinder('Robot vacuum lidar cap',3.496,6.018,.135,.039,.019,dark)

# Both machines open toward dining; the upper wine cabinet has its own shallow carcass.
box('Dining laundry left gable',(3.31,4.057,6.52,6.554,.02,2.40),ivory)
box('Dining laundry right gable',(3.31,4.057,8.031,8.070,.02,2.40),ivory)
box('Dining laundry limestone counter',(3.31,4.073,6.52,8.07,.903,.94),bone,.008)
box('Wine cabinet painted back',(3.316,3.345,6.556,8.03,1.36,2.40),walnut)
for z in [1.366,1.685,2.009,2.371]:
    box('Wine cabinet warm wood shelf',(3.339,3.707,6.555,8.032,z,z+.026),pale_oak)
box('Wine cabinet center partition',(3.344,3.705,7.28,7.304,1.39,2.372),pale_oak)
for y in [6.63,6.73,6.83,7.40,7.50,7.61]:
    cylinder('Wine display bottle',3.565,y,1.506,.035,.19,slate)
    cylinder('Wine display neck',3.565,y,1.627,.013,.06,dark)
for y in [6.62,6.74,7.5,7.61,7.72]:
    cylinder('Glass stem',3.56,y,1.757,.009,.09,silver)
    cylinder('Glass bowl',3.56,y,1.828,.030,.07,study_glass)
box('Wine cabinet LED',(3.683,3.697,6.564,8.02,2.356,2.366),light)
for y in [6.934,7.665]:
    box('Laundry appliance body',(3.376,3.981,y-.296,y+.296,.03,.874),fabric,.022)
    drum=cylinder('Laundry appliance door',3.986,y,.443,.225,.043,dark)
    drum.rotation_euler.y=math.pi/2
    lens=cylinder('Laundry appliance porthole',4.010,y,.443,.174,.010,bpy.data.materials['Screen'])
    lens.rotation_euler.y=math.pi/2
    box('Laundry appliance controls',(3.982,3.996,y-.235,y+.235,.753,.832),silver,.006)
    knob=cylinder('Laundry control knob',4.004,y,.791,.028,.017,ivory)
    knob.rotation_euler.y=math.pi/2

laundry_door_pairs=[]
for y1,y2 in [(6.557,7.29),(7.294,8.028)]:
    middle=(y1+y2)/2
    pair=[]
    for south,north in [(y1,middle-.002),(middle+.002,y2)]:
        leaf=box('Dining laundry folding front',(4.055,4.079,south,north,.025,.901),ivory,0)
        leaf['concept']='Folding front. Operating conditions depend on selected appliance instructions.'
        pair.append(leaf)
        for i in range(4):
            y=south+.052+i*.073
            cut_box(leaf,(4.049,4.088,y,y+.042,.09,.108))
        edge=leaf.modifiers.new('Soft panel edges','BEVEL')
        edge.width=.002
        edge.segments=2
    laundry_door_pairs.append((pair,y1,y2))

# Open-floor utility store with adjustable shelving and a tall bay for luggage.
for z in [.31,.77,1.22,1.66,2.05]:
    box('Utility adjustable rear shelf',(10.285,10.629,6.674,7.451,z,z+.024),pale_oak)
for y in [6.692,7.43,8.13]:
    box('Utility slotted upright',(10.607,10.632,y,y+.018,.098,2.28),silver)
for y in [7.60,7.83]:
    box('Utility upright suitcase',(10.29,10.62,y,y+.164,.024,.665),slate,.023)
box('Utility cleaning tool rack',(9.565,10.074,8.192,8.208,1.38,1.433),pale_oak)
for x in [9.63,9.87]:
    cylinder('Utility cleaning handle',x,8.12,.817,.015,1.20,silver)

# The TV niche and flush leaf stay on the living side of the original wall.
tv_face=9.322
box('TV wall backing',(9.478,9.681,9.379,12.412,.02,2.418),pale_oak)
box('TV media plinth',(9.365,9.66,9.40,12.385,.022,.087),dark)
for i in range(4):
    y=9.395+i*.748
    box('TV low push-to-open front',(tv_face,9.499,y,y+.742,.088,.513),ivory,.004)
box('TV floating limestone ledge',(tv_face,9.687,9.389,12.401,.513,.548),bone,.006)
box('TV top aligned cabinets',(tv_face,9.684,9.385,12.405,1.97,2.425),ivory,.005)
for y1,y2 in [(9.385,9.496),(12.277,12.405)]:
    box('TV niche side panel',(tv_face,9.498,y1,y2,.548,1.97),ivory,.004)
box('TV recessed display',(9.412,9.475,9.971,11.829,.795,1.865),dark,.021)
box('TV glass',(9.404,9.413,9.994,11.806,.814,1.847),bpy.data.materials['Screen'],.016)
box('TV niche light',(9.453,9.471,9.576,12.19,1.961,1.970),light)

# Extend the original doorway reveal to the cabinet face without changing the original opening.
for y1,y2 in [(8.325,8.500),(9.342,9.38)]:
    box('Hidden bedroom jamb lining',(tv_face,9.805,y1,y2,.02,2.22),ivory)
box('Hidden bedroom upper panel',(tv_face,9.823,8.323,9.382,2.222,2.425),ivory,.004)
hidden_leaf=box('Hidden bedroom flush leaf',(tv_face,9.368,8.502,9.339,.024,2.215),ivory,.003)
reparent(hidden_leaf,glazing_group)
box('Housekeeping wall matching facing',(tv_face,9.349,8.206,8.325,.02,2.425),ivory,.003)

# All three displays share the straight west-wall desktop.
screen_mat=bpy.data.materials['Screen']
desk_y1,desk_y2=1.545,4.262
box('Office wall-to-wall west desk',(4.381,5.057,desk_y1,desk_y2,.721,.750),pale_oak,.009)
box('Office south drawers',(4.394,5.020,3.843,4.234,.034,.721),ivory,.008)
for z in [.254,.470,.701]:
    box('Office drawer reveal',(5.020,5.024,3.86,4.217,z-.002,z+.002),silver,.001)
box('Office north inset leg',(4.394,5.017,1.677,1.722,.034,.721),ivory,.007)
box('Office attached cable tray',(4.397,4.530,1.76,3.79,.635,.718),dark,.006)
for y in [2.610,3.276]:
    cylinder('Dual monitor arm post',4.489,y,.865,.018,.227,dark)
    box('Dual monitor arm lower link',(4.482,4.619,y-.018,y+.018,.966,1.001),dark,.007)
    box('Dual monitor arm upper link',(4.593,4.684,y-.020,y+.020,1.031,1.066),dark,.007)
    cylinder('Dual monitor arm hinged elbow',4.605,y,1.013,.020,.071,dark)
    box('Office display casing',(4.670,4.714,y-.310,y+.310,.921,1.279),dark,.011)
    box('Office display panel',(4.714,4.719,y-.296,y+.296,.940,1.258),screen_mat,.003)
box('Office desk mat',(4.741,5.015,2.631,3.235,.750,.753),slate,.004)
box('Office keyboard',(4.805,4.939,2.668,3.036,.753,.768),dark,.007)
box('Office mouse',(4.827,4.908,3.107,3.171,.753,.777),silver,.008)
box('Office PC tower',(4.407,4.657,3.344,3.787,.065,.556),dark,.016)
box('Office PC mesh face',(4.657,4.664,3.365,3.768,.084,.522),silver,.005)

# Leave the north window wall free and keep the console display on a swing arm.
console_center=point(4.689,1.978,0)
console_rotation=Matrix.Rotation(math.radians(-14),4,'Z')
console_transform=Matrix.Translation(console_center) @ console_rotation @ Matrix.Translation(-console_center)
cylinder('Console display arm post',4.492,1.969,.862,.019,.224,dark)
box('Console display articulated arm',(4.486,4.695,1.947,1.983,.967,1.004),dark,.007)
for name,bounds,mat in [
    ('Console third screen casing',(4.668,4.709,1.703,2.253,.880,1.200),dark),
    ('Console third screen display',(4.709,4.714,1.717,2.239,.895,1.185),screen_mat),
]:
    screen=box(name,bounds,mat,.007)
    screen.matrix_world=console_transform @ screen.matrix_world

# Console equipment sits on the open top of the bearing-wall storage run.
box('PS5 main body',(6.451,6.687,2.571,3.063,.926,.994),dark,.009)
for z in [.913,.994]:
    box('PS5 light shell',(6.441,6.698,2.555,3.080,z,z+.016),fabric,.009)
box('Switch dock',(6.534,6.608,3.16,3.327,.913,.995),dark,.010)
box('Docked Switch',(6.547,6.581,3.117,3.365,.969,1.064),screen_mat,.007)
for y,mat in [(3.117,slate),(3.341,blue)]:
    box('Switch controller',(6.544,6.585,y,y+.026,.968,1.064),mat,.005)

# A low soft lounge in the freed-up north bay faces the console display.
def upholstery(name,x,y,z,axes,tilt=0,turn=0,mat=fabric):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36,ring_count=20,location=point(x,y,z))
    obj=attach(bpy.context.object,name,mat)
    obj.scale=axes
    obj.rotation_euler.y=tilt
    obj.rotation_euler.z=turn
    for face in obj.data.polygons:
        face.use_smooth=True
    return obj


upholstery('Potato lounge soft bottom',5.779,2.071,.210,(.431,.417,.190),.03,.13)
upholstery('Potato lounge deep seat',5.711,2.065,.341,(.345,.337,.168),.06,.15,fog_light)
upholstery('Potato lounge reclined back',6.050,2.044,.557,(.158,.405,.292),-.29,.13)
for y in [1.775,2.365]:
    upholstery('Potato lounge floppy bolster',5.729,y,.420,(.320,.120,.128),.04,.13)

box('Office chair seat',(5.137,5.597,2.688,3.168,.405,.49),fabric,.034)
box('Office chair back',(5.526,5.616,2.698,3.163,.49,.925),slate,.034)
cylinder('Office chair pedestal',5.377,2.928,.257,.045,.33,silver)
for i in range(5):
    angle=i*math.tau/5
    plate=box('Office chair base arm',(5.377,5.652,2.906,2.950,.064,.102),silver,.009)
    plate.location=point(5.377+.1375*math.cos(angle),2.928+.1375*math.sin(angle),.083)
    plate.rotation_euler.z=-angle
    cylinder('Office caster',5.377+.258*math.cos(angle),2.928+.258*math.sin(angle),.047,.028,.047,dark)
box('Ventilated NAS enclosure',(6.488,6.696,3.115,3.420,1.225,1.472),silver,.008)
for z in [1.269,1.318,1.367,1.416]:
    box('NAS front cooling slots',(6.484,6.489,3.152,3.388,z,z+.009),dark,.002)
box('Mac mini server',(6.508,6.651,3.446,3.589,1.224,1.269),silver,.008)

# Matching door heads, recessed guides and jambs. All sliding motion stays on the room side.
def sliding_leaf(parent,name,x1,x2,y,mat,pull=False):
    frame=.024
    z1,z2=.030,2.314
    reparent(box(name+' glazing',(x1+frame,x2-frame,y-.006,y+.006,z1+.031,z2-.025),mat,0),parent)
    for x in [x1,x2-frame]:
        reparent(box(name+' stile',(x,x+frame,y-.019,y+.019,z1,z2),dark,.003),parent)
    for lo,hi in [(z1,z1+.031),(z2-.025,z2)]:
        reparent(box(name+' rail',(x1,x2,y-.019,y+.019,lo,hi),dark,.003),parent)
    if pull:
        reparent(box(name+' narrow pull',(x1+.018,x1+.038,y+.017,y+.036,.950,1.234),silver,.004),parent)


def track(name,x1,x2,y1,y2):
    reparent(box(name+' bronze head cover',(x1,x2,y1,y2,2.314,2.35),dark,.003),glazing_group)


# One active leaf parks on the inside of the fixed glass.
track('Study',4.519,6.442,4.566,4.684)
sliding_leaf(glazing_group,'Study fixed panel',5.455,6.44,4.646,study_glass)
sliding_leaf(study_closed,'Study closed moving panel',4.527,5.497,4.596,study_glass,True)
sliding_leaf(study_open,'Study parked moving panel',5.459,6.429,4.596,study_glass,True)
for x in [4.52,6.419]:
    reparent(box('Study perimeter jamb',(x,x+.022,4.569,4.674,.019,2.315),dark,.002),glazing_group)
reparent(box('Study guide behind fixed pane',(5.452,6.439,4.577,4.653,.018,.025),dark,.002),glazing_group)

# The service box blocks the inside parking run. Both leaves stack in front of
# the right return, stopping before the actual entrance jamb.
track('Kitchen',7.467,9.203,4.809,4.931)
for i,(y,closed_x) in enumerate([(4.839,7.472),(4.889,8.046)],1):
    sliding_leaf(open_group,f'Kitchen parked leaf {i}',8.593,9.188,y,glass,i==1)
    sliding_leaf(closed_group,f'Kitchen closed leaf {i}',closed_x,closed_x+.595,y,glass,i==1)
reparent(box('Kitchen coffee side jamb',(7.449,7.474,4.813,4.925,.02,2.35),pale_oak,.003),glazing_group)
reparent(box('Kitchen return stop and seal',(8.601,8.644,4.808,4.817,.019,2.35),dark,.002),glazing_group)
wall_box('Kitchen matching upper filler',(7.445,9.21,4.809,4.934,2.35,2.8))
reparent(box('Kitchen concealed guide behind return',(8.610,8.695,4.820,4.907,.018,.026),dark,.002),glazing_group)
for group_closed in [closed_group,study_closed]:
    group_closed['defaultHidden']=True
    for obj in group_closed.children:
        obj.hide_set(True)
        obj.hide_render=True

# Keep the console return shallow so it clears the entry lanes.
for obj in bpy.data.objects:
    if obj.name.startswith('Coffee machine'):
        obj.location.x-=.173
        obj.location.y-=.043
        obj.location.z+=.012
    if obj.name.startswith(('Coffee ceramic cup','Coffee in cup')):
        obj.location.x+=.004
        obj.location.y-=.011
        obj.location.z+=.012

# Finish the upper frames of existing hinged doors without changing the openings.
door_finish=bpy.data.materials['Oak']
for name,(x1,y1,x2,y2) in PLAN['doors'].items():
    if name=='GuestSE_West':
        continue
    if abs(y2-y1)<.001:
        bounds=(min(x1,x2),max(x1,x2),y1-.032,y1+.032,2.137,2.201)
    else:
        bounds=(x1-.032,x1+.032,min(y1,y2),max(y1,y2),2.137,2.201)
    reparent(box('Finished door head '+name,bounds,door_finish,.003),bpy.data.objects['Doors'])


def upholstered_cushion(name,x,y,z,axes,mat,tilt=0,turn=0):
    obj=upholstery(name,x,y,z,axes,tilt,turn,mat)
    for vertex in obj.data.vertices:
        ux,uy,uz=vertex.co
        exponent=.71
        edge=.006*math.cos(8*ux)*math.sin(6*uy)*(1-abs(uz))
        vertex.co=(math.copysign(abs(ux)**exponent,ux),math.copysign(abs(uy)**exponent,uy),
                   math.copysign(abs(uz)**exponent,uz)+edge)
    return obj


def bedcover(name,x1,x2,y1,y2,z,mat,lift=0):
    cols,rows=23,25
    vertices=[]
    for row in range(rows):
        v=row/(rows-1)
        y=y1+(y2-y1)*v
        for col in range(cols):
            u=col/(cols-1)
            x=x1+(x2-x1)*u
            q=(x-.7)*17
            scallop=.008*math.sin(q+.5*v)+.004*math.cos(x*28+y*12)
            drape=.059*(abs(v-.5)*2)**16+.035*u**17
            vertices.append(point(x,y,z+lift+scallop-drape))
    faces=[]
    for row in range(rows-1):
        for col in range(cols-1):
            k=row*cols+col
            faces.append((k,k+cols,k+cols+1,k+1))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    attach(obj,name,mat)
    for face in mesh.polygons:
        face.use_smooth=True
    finish=obj.modifiers.new('Layered cloth hem','SOLIDIFY')
    finish.thickness=.013


# Three bedrooms share a west-oriented bed and flat-front storage.
def bedroom_bed(name,head_x,center_y,width,length,head_height,throw_mat):
    bounds=(center_y-width/2,center_y+width/2)
    y1,y2=bounds
    box(name+' platform',(head_x+.01,head_x+length+.09,y1-.04,y2+.04,.06,.32),ivory,.032)
    box(name+' mattress',(head_x+.042,head_x+length+.052,y1,y2,.32,.513),fabric,.054)
    box(name+' low headboard',(head_x-.018,head_x+.055,y1-.075,y2+.075,.215,head_height),fabric,.029)
    box(name+' duvet fill',(head_x+.52,head_x+length+.034,y1+.012,y2-.012,.49,.556),fabric,.031)
    bedcover(name+' duvet',head_x+.511,head_x+length+.075,y1-.036,y2+.036,.582,fabric)
    for shift in [-width*.226,width*.226]:
        y=center_y+shift
        upholstered_cushion(name+' pillow',head_x+.306,y,.561,(.190,.207,.073),fabric,-.11,.03)
    bedcover(name+' woven throw',head_x+length-.454,head_x+length+.058,y1-.033,y2+.033,.598,throw_mat)


def east_wardrobe(name,x1,x2,y_start,y_end,count):
    box(name+' recessed toe-kick',(x1+.061,x2,y_start+.013,y_end-.013,.02,.085),dark,.003)
    box(name+' body',(x1+.02,x2,y_start,y_end,.085,2.43),ivory,.006)
    bay=(y_end-y_start)/count
    for i in range(count):
        y=y_start+i*bay
        box(name+f' panel {i+1}',(x1,x1+.020,y+.003,y+bay-.003,.09,2.421),ivory,.003)
        box(name+' recessed pull',(x1-.002,x1+.004,y+bay-.040,y+bay-.025,.924,1.125),silver,.002)


bedroom_bed('Master west-head bed',.28,10.73,1.8,2.0,1.04,fog_blue)
box('Master north nightstand',(.25,.69,9.39,9.76,.05,.49),ivory,.032)
box('Master south nightstand',(.25,.69,11.69,12.09,.05,.49),ivory,.032)
east_wardrobe('Master east wardrobes',3.207,3.793,9.49,12.30,5)
bedroom_bed('NW west-head bed',1.002,3.36,1.5,2.0,.78,fog_light)
box('NW bedside cabinet',(1.01,1.38,2.16,2.51,.05,.48),ivory,.022)
east_wardrobe('NW east wardrobes',3.683,4.27,1.62,3.94,4)
bedroom_bed('SE west-head bed',9.955,10.57,1.5,2.0,.93,fog_light)
box('SE bedside cabinet',(9.939,10.27,11.39,11.64,.05,.47),ivory,.023)
# The narrow southeast bedroom uses the north wall for its matching cabinet.
box('SE north wardrobe body',(10.48,12.54,8.455,9.054,.065,2.41),ivory,.008)
for i in range(4):
    x=10.49+i*.507
    box(f'SE north wardrobe front {i+1}',(x,x+.499,9.054,9.077,.087,2.402),ivory,.004)

# A cabinet island with an attached lower dining wing.
island_n,island_s=7.16,8.24
box('Island full cabinet body',(5.29,6.372,7.21,8.194,.086,.873),walnut,.032)
box('Island recessed toe-kick',(5.33,6.34,7.246,8.159,.02,.086),dark,.009)
box('Island stone prep worktop',(5.244,6.424,island_n,island_s,.873,.925),bone,.022)
for y1,y2 in [(7.226,7.69),(7.696,8.178)]:
    box('Island concealed storage doors',(5.269,5.295,y1,y2,.087,.853),walnut,.008)
    box('Island cabinet finger pull',(5.264,5.271,y1+.025,y2-.025,.828,.847),dark,.003)
box('Attached lower dining worktop',(6.344,8.233,7.218,8.186,.715,.758),dining_oak,.018)
box('Dining outer inset panel support',(8.082,8.135,7.515,7.885,.029,.715),walnut,.012)
for x in [6.724,7.313,7.907]:
    for y in [6.971,8.480]:
        chair_cover=fog_blue if abs(x-7.313)<.002 else fabric
        box('Island chair seat',(x-.212,x+.212,y-.202,y+.202,.418,.469),chair_cover,.023)
        back=y-.21 if y<island_n else y+.21
        box('Island chair back',(x-.214,x+.214,back-.025,back+.025,.456,.818),chair_cover,.022)
        for dx in [-.153,.153]:
            for dy in [-.149,.149]:
                cylinder('Island chair leg',x+dx,y+dy,.216,.015,.406,silver)
box('Island table tray',(6.925,7.265,7.51,7.81,.759,.771),slate,.006)
for y in [7.587,7.727]:
    cylinder('Island ceramic tumbler',7.074,y,.817,.036,.09,ivory)

# Styling follows the same furniture geometry as the interactive model.
def curtain(name,x1,x2,y,bottom,top):
    cols=36
    vertices=[]
    for row in range(8):
        v=row/7
        for i in range(cols):
            u=i/(cols-1)
            pleat=.033*math.sin(u*math.tau*4)+.010*math.sin(u*math.tau*9+v)
            vertices.append(point(x1+(x2-x1)*u,
                                  y+pleat*(.86+.14*v)+.016*math.sin(math.pi*v),
                                  bottom+(top-bottom)*v+.009*math.cos(u*math.tau*4)*(1-v)))
    faces=[]
    for row in range(7):
        for i in range(cols-1):
            k=row*cols+i
            faces.append((k,k+1,k+cols+1,k+cols))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    attach(obj,name,soft_white)
    for face in mesh.polygons:
        face.use_smooth=True
    lining=obj.modifiers.new('Cloth thickness','SOLIDIFY')
    lining.thickness=.002


for name,x1,x2,y,bottom,top in [
    ('Living left stacked linen',4.61,5.09,12.305,.042,2.709),
    ('Living right stacked linen',8.929,9.406,12.305,.042,2.709),
    ('Master left stacked linen',.641,1.083,12.301,.044,2.698),
    ('Master right stacked linen',2.762,3.145,12.301,.044,2.698),
    ('Guest north left linen',1.660,1.994,1.603,.844,2.614),
    ('Guest north right linen',3.132,3.500,1.603,.844,2.614),
    ('Guest southeast left linen',10.280,10.624,11.582,.043,2.630),
    ('Guest southeast right linen',11.982,12.324,11.582,.043,2.630),
]:
    curtain(name,x1,x2,y,bottom,top)

# Living room textiles, a soft base under the existing L sofa and muted art.
box('Living wool rug',(4.542,8.291,9.154,12.213,.020,.033),rug_weave,.011)
box('Cloud main upholstered base',(4.588,5.541,9.338,11.863,.051,.295),fabric,.090)
box('Cloud chaise upholstered base',(4.813,6.318,11.237,12.087,.051,.283),fabric,.088)
for y in [9.852,10.573]:
    upholstered_cushion('Soft sofa seat',5.126,y,.345,(.431,.382,.108),fabric)
for y in [9.796,10.558,11.577]:
    upholstered_cushion('Soft sofa back',4.735,y,.559,(.214,.408,.291),fabric,-.16)
upholstered_cushion('Soft sofa chaise mattress',5.487,11.658,.355,(.843,.424,.113),fabric)
upholstered_cushion('Soft sofa north arm',5.003,9.445,.435,(.445,.157,.243),fabric)
upholstered_cushion('Living fog-blue scatter cushion',5.034,10.478,.585,(.118,.231,.222),fog_blue,-.27,.19)
upholstered_cushion('Living light blue scatter cushion',5.060,11.717,.529,(.128,.222,.177),fog_light,-.21,-.21)
upholstered_cushion('Living warm linen cushion',5.013,9.873,.569,(.117,.207,.200),soft_white,-.19,.09)
box('Living art oak frame',(4.028,4.053,9.887,11.161,1.30,2.027),pale_oak,.009)
box('Living art warm paper',(4.052,4.056,9.905,11.142,1.319,2.010),paper,.003)
for y,z,r,color in [(10.23,1.711,.197,fog_blue),(10.579,1.633,.176,fog_light),
                     (10.833,1.519,.121,rug_weave)]:
    shape=cylinder('Living art muted relief',4.058,y,z,r,.005,color)
    shape.rotation_euler.y=math.pi/2
cylinder('Lounge floor lamp base',4.34,9.652,.047,.138,.037,silver)
cylinder('Lounge floor lamp stem',4.34,9.652,.774,.011,1.44,silver)
cylinder('Lounge linen lamp shade',4.34,9.652,1.439,.129,.268,soft_white)
cylinder('Lounge lamp diffuser',4.34,9.652,1.306,.116,.009,light)
box('Living coffee-table cloth book',(6.426,6.665,10.397,10.728,.342,.365),fog_blue,.006)
box('Living coffee-table paper book',(6.462,6.656,10.431,10.695,.366,.384),paper,.004)
cylinder('Living low ceramic vessel',6.824,10.765,.399,.062,.114,ceramic_blue)
box('Media niche timber display books',(9.352,9.451,11.991,12.145,.550,.615),paper,.003)
cylinder('Media niche short vessel',9.404,9.644,.615,.057,.134,ceramic_blue)

# Entry, kitchen and the bedrooms get the kind of small objects left out on furniture.
box('Entry oak mirror backing',(9.984,10.566,6.448,6.473,.985,2.126),pale_oak,.018)
box('Entry mirror face',(10.002,10.55,6.442,6.448,1.005,2.106),mirror,.009)
box('Entry key tray',(10.027,10.286,6.169,6.346,.792,.811),fog_light,.013)
cylinder('Entry glazed vase',10.438,6.234,.888,.077,.192,ceramic_blue)
for x,y in [(10.411,6.210),(10.444,6.245),(10.475,6.232)]:
    cylinder('Entry foliage stem',x,y,1.058,.004,.241,slate)
    upholstery('Entry simple foliage',x+.026,y,1.163,(.038,.016,.028),.22,.3,slate)

for y,h in [(1.238,.17),(1.421,.205),(1.594,.132)]:
    cylinder('Kitchen stoneware jar',8.999,y,.914+h/2,.054,h,ceramic_blue if y==1.421 else ceramic)
    cylinder('Kitchen oak jar lid',8.999,y,.918+h,.055,.012,dining_oak)
cylinder('Kitchen quiet soap pump',8.38,.332,.980,.031,.133,ceramic_blue)
box('Kitchen folded linen',(7.08,7.26,2.905,3.181,.913,.943),soft_white,.010)
box('Dining shallow place mat',(7.622,7.998,7.795,8.081,.758,.764),soft_white,.012)
cylinder('Dining matte dish',7.81,7.929,.775,.095,.022,paper)

for label,x,y,z in [('Master',.467,9.541,.49),('North guest',1.220,2.326,.48),
                    ('Southeast guest',10.095,11.510,.47)]:
    cylinder(label+' ceramic lamp base',x,y,z+.046,.059,.092,ceramic_blue)
    cylinder(label+' linen bedside shade',x,y,z+.158,.090,.166,soft_white)
    cylinder(label+' bedside diffuser',x,y,z+.078,.078,.008,light)
box('Master dressing softly woven rug',(.594,3.153,9.624,11.952,.019,.032),rug_weave,.014)
box('Master bath folded blue towel',(2.940,3.09,6.698,6.886,.851,.889),fog_light,.013)
cylinder('Guest vanity soap ceramic',3.535,6.226,.920,.045,.124,ceramic_blue)
box('Guest vanity hand towel',(3.416,3.655,5.938,6.128,.861,.897),fog_light,.013)
for x in [6.84,8.01]:
    upholstered_cushion('Outdoor dusty blue cushion',x,14.075,.477,(.253,.244,.057),fog_light,.02,0)
foliage_random=random.Random(21101)
for obj in list(bpy.data.objects):
    if obj.name.startswith(('Leaves','CornerPlant')) and obj.type=='MESH':
        obj.scale.z*=foliage_random.uniform(.29,.56)
        obj.scale.x*=foliage_random.uniform(.76,1.19)
        obj.rotation_euler.z=foliage_random.uniform(-math.pi,math.pi)
        obj.rotation_euler.y=foliage_random.uniform(-.98,.98)

# Dry-area tile is continuous on a single 800-mm grid through the house.
dry_rooms=('Living','Kitchen','StudyGames','MasterBedroom','GuestBedroomNW','GuestBedroomSE')
for room in dry_rooms:
    assign(bpy.data.objects['Floor_'+room],tile)


def grid_spans(polygon, axis, at):
    cross=[]
    other=1-axis
    for a,b in zip(polygon,polygon[1:]+polygon[:1]):
        if min(a[axis],b[axis])<=at<max(a[axis],b[axis]):
            t=(at-a[axis])/(b[axis]-a[axis])
            cross.append(a[other]+t*(b[other]-a[other]))
    cross.sort()
    return zip(cross[::2],cross[1::2])


vertices=[]
faces=[]
for room in dry_rooms:
    poly=PLAN['rooms'][room]
    for axis in [0,1]:
        for step in range(1,17):
            at=step*.80
            for a,b in grid_spans(poly,axis,at):
                i=len(vertices)
                sides=((at-.0016,a),(at+.0016,a),(at+.0016,b),(at-.0016,b))
                vertices.extend(point(x,y,.0187) if axis==0 else point(y,x,.0188) for x,y in sides)
                faces.append((i,i+3,i+2,i+1) if axis==0 else (i,i+1,i+2,i+3))
mesh=bpy.data.meshes.new('800 mm continuous grout lines')
mesh.from_pydata(vertices,[],faces)
mesh.update()
obj=bpy.data.objects.new('Pearl porcelain joint grid',mesh)
bpy.context.collection.objects.link(obj)
attach(obj,'Pearl porcelain joint grid',grout)

assert bearing_snapshot==(tuple(wall.location),tuple(tuple(v.co) for v in wall.data.vertices))
scene['scheme']='Warm Italian palette with dusty blue accents and finished-room views'
scene['kitchenNorthWindow']='Confirmed by owner; opening width and sill height are provisional'
scene['laundryLocation']='Conditional recess at east of master bath; confirm partition and plumbing'
scene['doorFrameHeightM']=2.35
scene['partitionChange']='+420 mm east, conceptual and subject to wall verification'
scene['surveyed']=False
scene['westDeskLengthM']=desk_y2-desk_y1
scene['wrapFinish']='Continuous pale oak facing and aligned stone counters, intact bearing wall'
scene['islandHeightM']=.925
scene['diningWingHeightM']=.758
scene['bathRecessM']=bath_old_x-bath_new_x
scene['studyDoorClearM']=round(5.459-4.542,2)
scene['kitchenDoorClearM']=round(8.593-7.474,2)
scene['kitchenParking']='Stack at the dining side of the existing right return, before the entry jamb'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
draft='--draft' in args
render_only=next((arg.split('=',1)[1].split(',') for arg in args if arg.startswith('--view=')),None)
render_selected=next((arg.split('=',1)[1].split(',') for arg in args if arg.startswith('--render=')),None)
bpy.context.preferences.filepaths.save_version=0
if not draft and not render_only:
    bpy.ops.export_scene.gltf(filepath=str(OUT/'island-layout-raw.glb'),export_format='GLB',
                             export_extras=True,export_cameras=False,export_lights=False,
                             use_visible=False,export_apply=True)

# Blender resolves the grain procedurally; the browser model uses the same base colors.
def add_wood_grain(mat,direction=(68,68,2.2)):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get('Principled BSDF')
    base = tuple(shader.inputs['Base Color'].default_value)
    coord = nodes.new('ShaderNodeTexCoord')
    scale = nodes.new('ShaderNodeVectorMath')
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = direction
    grain = nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 1
    grain.inputs['Detail'].default_value = 2.5
    ramp = nodes.new('ShaderNodeValToRGB')
    for stop,pos,gain in zip(ramp.color_ramp.elements,[.20,.77],[.79,1.17]):
        stop.position = pos
        stop.color = (*(min(channel*gain,1) for channel in base[:3]),1)
    links.new(coord.outputs['Object'],scale.inputs[0])
    links.new(scale.outputs[0],grain.inputs['Vector'])
    links.new(grain.outputs['Fac'],ramp.inputs[0])
    links.new(ramp.outputs['Color'],shader.inputs['Base Color'])


for wood in [walnut,bpy.data.materials['Wrap | white oak'],bpy.data.materials['Wrap | pale oak']]:
    add_wood_grain(wood)
add_wood_grain(dining_oak,(2.2,96,37))


def microtexture(mat, frequency, distance):
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    shader=nodes.get('Principled BSDF')
    coordinates=nodes.new('ShaderNodeTexCoord')
    noise=nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=frequency
    noise.inputs['Detail'].default_value=2
    bump=nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.24
    bump.inputs['Distance'].default_value=distance
    links.new(coordinates.outputs['Object'],noise.inputs['Vector'])
    links.new(noise.outputs['Fac'],bump.inputs['Height'])
    links.new(bump.outputs['Normal'],shader.inputs['Normal'])


for cloth in [fabric,fog_blue,fog_light,soft_white,rug_weave]:
    microtexture(cloth,225,.0015)
for finish in [bone,bath_tile,wet_tile,plaster]:
    microtexture(finish,72,.0008)
if not draft and not render_only:
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'home-21101-island-layout.blend'))

if '--model-only' in args:
    sys.exit(0)

# Add the ceiling and light sources only for the interior renders.
ceiling=material('Soft white painted ceiling','F2F0EA',.83)
slab('Render ceiling',PLAN['footprint'][:7]+[(9.8,11.79),(9.8,12.65)]+PLAN['footprint'][14:],2.8,.10,ceiling)
for obj in list(bpy.data.objects):
    if obj.type=='LIGHT':
        bpy.data.objects.remove(obj,do_unlink=True)


def area(name,loc,target,power,size,size_y,color=(1,1,1)):
    bpy.ops.object.light_add(type='AREA',location=point(*loc))
    obj=bpy.context.object
    obj.name=name
    obj.data.energy=power
    obj.data.shape='RECTANGLE'
    obj.data.size=size
    obj.data.size_y=size_y
    obj.data.color=color
    obj.rotation_euler=(point(*target)-obj.location).to_track_quat('-Z','Y').to_euler()


day=(.95,.98,1)
warm=(1,.97,.93)
area('North kitchen daylight',(8.03,-.18,1.611),(8.07,2.8,.82),220,1.78,1.22,day)
area('North office daylight',(5.39,1.12,1.68),(5.39,3,.75),270,1.8,.96,day)
area('South daylight',(6.9,12.86,1.78),(6.7,8.6,.9),570,4.1,1.85,day)
area('Master daylight',(2.01,12.79,1.59),(2.21,10.00,.8),230,2.15,1.6,day)
area('Office ceiling wash',(5.18,3.1,2.70),(5.18,3.3,.64),66,1.1,1.7,warm)
area('Kitchen ceiling wash',(7.9,2.68,2.73),(7.85,2.65,0),104,1.6,3.0,warm)
area('Dining fill',(6.99,6.62,2.73),(6.93,6.6,.6),140,2.75,2.5,warm)
area('Living fill',(6.55,10.05,2.73),(6.95,10.05,.6),71,2.8,2.15,warm)
area('Laundry cabinet wash',(4.95,7.05,2.68),(3.75,7.30,.90),75,1.18,1.45,warm)
area('Utility ceiling fill',(10.04,7.43,2.68),(10.40,7.18,.9),38,.86,1.2,warm)
area('Master bath ceiling fill',(1.68,7.30,2.69),(1.56,7.00,.65),104,1.4,.93,warm)
area('Master bath right-side fill',(2.71,7.31,2.69),(2.60,7.04,.65),70,.95,.75,warm)
area('Guest washbasin alcove',(3.37,5.41,2.67),(3.33,6.13,.63),57,.65,.70,warm)
area('Entry wall wash',(10.33,5.57,2.67),(10.23,6.36,1.17),64,.68,.68,warm)
area('North guest daylight',(2.55,1.153,1.56),(2.40,3.60,.80),140,1.52,1.10,day)
area('North guest ceiling bounce',(2.60,2.61,2.70),(2.19,3.40,.72),67,1.45,1.61,warm)
area('South guest daylight',(11.28,12.08,1.29),(11.08,10.12,.70),173,1.65,1.35,day)
area('South guest ceiling bounce',(11.23,9.94,2.68),(11.19,10.48,.70),62,1.34,1.40,warm)
area('Warm lounge lamp',(4.34,9.67,1.362),(4.53,10.20,.66),18,.14,.12,(1,.88,.76))
area('Media warm niche wash',(9.37,10.91,1.93),(9.15,10.91,.91),23,2.20,.16,warm)
area('Master fill',(2.65,9.7,2.73),(2.03,10.83,.75),86,1.95,1.55,warm)
area('Terrace soft sky',(7.56,17.96,5.72),(7.59,13.08,.35),740,7.6,5.2,day)
bpy.ops.object.light_add(type='SUN',rotation=(math.radians(32),math.radians(-26),math.radians(-30)))
terrace_sun=bpy.context.object
terrace_sun.name='Terrace sunlight'
terrace_sun.data.energy=0
terrace_sun.data.angle=math.radians(7)
terrace_sun.data.color=(1,.95,.88)
box('Island silver pendant blade',(6.15,7.84,7.732,7.775,2.123,2.171),silver,.009)
box('Island pendant light',(6.20,7.79,7.74,7.767,2.114,2.124),light,.004)
for x in [6.26,7.71]:
    cylinder('Pendant suspension',x,7.754,2.477,.004,.617,silver)
scene.world.use_nodes=True
world=scene.world.node_tree.nodes['Background']
world.inputs[0].default_value=(.79,.85,.94,1)
world.inputs[1].default_value=.48
scene.render.engine='CYCLES'
scene.cycles.samples=72 if not draft else 14
scene.cycles.use_denoising=True
scene.cycles.adaptive_threshold=.024
scene.cycles.transparent_max_bounces=14
try:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.get_devices()
    if any(d.type=='OPTIX' for d in prefs.devices):
        for d in prefs.devices:
            d.use=d.type=='OPTIX'
        scene.cycles.device='GPU'
except (AttributeError,TypeError,RuntimeError):
    pass
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=-.47
scene.render.image_settings.file_format='PNG'
scene.render.resolution_x=1800
scene.render.resolution_y=1125
scene.render.resolution_percentage=48 if draft else 100
views={
    '01-island-and-doors':((4.84,10.36,1.65),(6.94,6.34,1.08),22),
    '02-office':((6.20,4.405,1.65),(5.27,2.00,.94),18),
    '03-master-bedroom':((2.96,8.83,1.60),(1.99,10.92,1.15),20),
    '04-kitchen-door-closed':((6.05,8.20,1.60),(6.67,4.62,1.23),26),
    '05-kitchen-north-window':((7.67,4.38,1.62),(8.14,1.08,1.18),20),
    '06-laundry':((5.172,7.41,1.44),(3.93,7.30,1.22),16),
    '07-tv-hidden-door':((5.31,10.85,1.59),(9.34,9.96,1.18),23),
    '08-tv-hidden-door-open':((5.31,10.85,1.59),(9.34,9.96,1.18),23),
    '09-laundry-open':((5.172,7.41,1.44),(3.93,7.30,1.22),16),
    '10-utility-store':((9.59,7.72,1.51),(10.60,7.45,1.13),16),
    '11-master-bath':((2.82,8.018,1.47),(1.64,6.94,.80),14),
    '12-wall-wrap':((5.90,7.55,1.61),(6.91,4.63,1.26),22),
    '13-guest-vanity':((3.465,5.030,1.54),(3.29,6.12,.944),16),
    '15-living-room':((6.91,8.77,1.65),(6.92,10.91,1.20),15.5),
    '16-north-guest':((3.58,4.51,1.50),(2.03,3.17,1.01),17),
    '17-southeast-guest':((12.48,9.31,1.52),(10.68,10.88,1.02),18),
    '18-south-terrace':((11.61,14.59,1.63),(6.79,13.97,.88),21),
    '19-entrance':((9.71,4.98,1.54),(10.08,6.29,1.17),17),
    '20-whole-home':((13.6,22.5,25.0),(6.40,7.79,.50),20),
    '14-master-bath-plan':((1.71,7.28,7.0),(1.71,7.28,0),16),
}
def swing_about(obj, pivot, angle):
    obj.matrix_world = Matrix.Translation(pivot) @ Matrix.Rotation(angle,4,'Z') @ Matrix.Translation(-pivot) @ obj.matrix_world


laundry_closed_matrices=[(leaf,leaf.matrix_world.copy()) for pair,_,_ in laundry_door_pairs for leaf in pair]
for name,(location,target,lens) in views.items():
    if (render_only or render_selected) and name not in (render_only or render_selected):
        continue
    for leaf,matrix in laundry_closed_matrices:
        leaf.matrix_world=matrix
    if name=='08-tv-hidden-door-open':
        swing_about(hidden_leaf,point(9.346,9.312,0),-math.pi/2)
    if name=='09-laundry-open':
        north_pair,y1,y2=laundry_door_pairs[0]
        south_pair,y3,y4=laundry_door_pairs[1]
        swing_about(north_pair[0],point(4.067,y1,0),math.pi/2)
        swing_about(north_pair[1],point(4.067,(y1+y2)/2,0),math.pi/2)
        north_pair[1].location.y+=(y2-y1)/2-.033
        swing_about(south_pair[1],point(4.067,y4,0),-math.pi/2)
        swing_about(south_pair[0],point(4.067,(y3+y4)/2,0),-math.pi/2)
        south_pair[0].location.y-=(y4-y3)/2-.033
    outside_view=name in ('18-south-terrace','20-whole-home')
    bpy.data.objects['South daylight'].data.energy=0 if outside_view else 570
    bpy.data.objects['Master daylight'].data.energy=0 if outside_view else 230
    bpy.data.objects['South guest daylight'].data.energy=0 if outside_view else 173
    terrace_sun.data.energy=1.35 if outside_view else .18
    world.inputs[0].default_value=(.84,.92,1,1) if outside_view else (.79,.85,.94,1)
    world.inputs[1].default_value=.72 if outside_view else .48
    close=name=='04-kitchen-door-closed'
    for parked,closed in [(open_group,closed_group),(study_open,study_closed)]:
        for obj in parked.children:
            obj.hide_render=close
        for obj in closed.children:
            obj.hide_render=not close
    bpy.ops.object.camera_add(location=point(*location))
    cam=bpy.context.object
    cam.name=name
    if name=='14-master-bath-plan':
        bpy.data.objects['Render ceiling'].hide_render=True
        # Reveal the real south doorway and wet-room entrance in plan.
        for obj in bpy.data.objects:
            if obj.name.startswith(('Door_MasterBath_South','Finished door head MasterBath_South','Master shower upper sliding rail')):
                obj.hide_render=True
        cam.data.type='ORTHO'
        cam.data.ortho_scale=3.40
    elif name=='20-whole-home':
        bpy.data.objects['Render ceiling'].hide_render=True
        cam.data.type='ORTHO'
        cam.data.ortho_scale=21.3
    else:
        bpy.data.objects['Render ceiling'].hide_render=False
        cam.data.lens=lens
    cam.data.clip_start=.05
    cam.rotation_euler=(point(*target)-cam.location).to_track_quat('-Z','Y').to_euler()
    if name=='14-master-bath-plan':
        cam.rotation_euler=(0,0,0)
    scene.camera=cam
    scene.render.resolution_x=1125 if name in ('06-laundry','09-laundry-open','10-utility-store','11-master-bath','13-guest-vanity') else 1800
    scene.render.resolution_y=1540 if name=='20-whole-home' else 1125
    scene.render.filepath=str(OUT/(name+('-draft' if draft else '')+'.png'))
    bpy.ops.render.render(write_still=True)


