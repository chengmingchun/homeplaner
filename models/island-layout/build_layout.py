"""Furniture and door proposal on the November plan. All coordinates are in meters."""
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

# Pass -- --west to build a second layout without replacing the original assets.
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
west='--west' in args
layout='west-layout' if west else 'island-layout'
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
    # Create joinery directly. Avoid re-evaluating the whole apartment for every panel.
    dx,dy,dz=(x2-x1)*.5,(y2-y1)*.5,(z2-z1)*.5
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(x,y,z) for x in (-dx,dx) for y in (-dy,dy) for z in (-dz,dz)],[],
                     [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.location=point((x1+x2)/2,(y1+y2)/2,(z1+z2)/2)
    attach(obj, name, mat)
    if radius:
        bevel = obj.modifiers.new('Edge radius', 'BEVEL')
        bevel.width = min(radius, min(dx,dy,dz)*.84)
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
    mesh=bpy.data.meshes.new(name)
    bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,segments=32,radius1=radius,radius2=radius,depth=depth)
    bm.to_mesh(mesh)
    bm.free()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.location=point(x,y,z)
    attach(obj,name,mat)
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
facade=group('ContinuousWallPanels')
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


ivory=material('Satin porcelain putty lacquer','D2C9BB',.47)
bone=material('Warm limestone','DDD5C9',.34)
blue=material('Muted clay upholstery','A08069',.44)
slate=material('Soft olive linen','959185',.84)
silver=material('Burnished bronze','6B5140',.31)
dark=material('Dark bronze profiles','48362C',.38)
walnut=material('Smoked walnut','714F39',.46)
fabric=material('Warm linen upholstery','E0D3C1',.83)
fog_blue=material('Dusty blue linen','788D9E',.76)
fog_light=material('Pale dusty blue wool','9AA8B4',.85)
fog_lacquer=material('Dusty blue matte cabinet lacquer','687F90',.47)
sea_salt_inset=material('Sea-salt mineral blue niche','9DAAB1',.57)
appliance_graphite=material('Appliance graphite steel','45484A',.38)
appliance_glass=material('Smoked appliance glass','33383D',.22)
appliance_white=material('Appliance satin mineral white','DBDCD8',.32)
appliance_trim=material('Appliance titanium trim','777D7D',.32)
shadow_joint=material('Charcoal wall panel shadow joints','27282A',.54)
welt=material('Warm upholstery welt','CDC0B2',.79)
outdoor_metal=material('Outdoor powder-coated aluminum','656762',.43)
outdoor_canvas=material('Outdoor blue-grey sling fabric','76818A',.76)
recliner_fabric=material('Lounge taupe woven fabric','98735C',.78)
dining_oak=material('Matte finished dining oak','B89672',.49)
soft_white=material('Natural flax curtain','E2D8CB',.87)
rug_weave=material('Oatmeal wool woven rug','C9B9A5',.91)
paper=material('Warm art paper','E6DCD0',.86)
ceramic_blue=material('Glazed grey-blue stoneware','7C90A1',.32)
tile=material('Polished warm greige porcelain','D4CEC3',.23)
grout=material('Warm grey joints','AAA08E',.57)
plaster=bpy.data.materials['Plaster']
pale_oak=bpy.data.materials['Wrap | pale oak']
oak=material('Toasted natural oak','AC8966',.49)
pale_oak.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=oak.diffuse_color
pale_oak.diffuse_color=oak.diffuse_color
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
          'MasterToilet','CommonVanity','CommonBasin','CommonToilet','CommonShowerTray','ShowerGlass',
          'OutdoorChair','TerraceSideTable','EntryConsole','CloudSeat','CloudBack','CloudArmNorth','CloudChaise','LoosePillow')
for obj in list(bpy.data.objects):
    if obj.name.startswith(prefixes) and not obj.get('wall'):
        bpy.data.objects.remove(obj,do_unlink=True)

# Keep the original south opening in plan and show a raised window in elevation.
master_window_segment, _, master_window_head = PLAN['glazing']['MasterSouth']
master_window_x1, master_window_y, master_window_x2, _ = master_window_segment
master_sill = .65  # Provisional. The source plan does not identify the sill height.
for obj in list(bpy.data.objects):
    if obj.name.startswith(('MasterSouth_', 'Wall_MasterSouth_sill', 'Wall_MasterSouth_reveal')):
        bpy.data.objects.remove(obj,do_unlink=True)
master_window_wall = wall_box('Wall_MasterSouth_sill',
                              (master_window_x1,master_window_x2,master_window_y-.12,master_window_y+.12,0,master_sill))
master_window_wall['sillHeightUnconfirmed']=True
reparent(box('Master south stone window sill',(master_window_x1,master_window_x2,
                                              master_window_y-.159,master_window_y+.101,master_sill,master_sill+.028),bone),glazing_group)
frame_bottom = master_sill+.028
frame_width = .036
for z in (frame_bottom,master_window_head-frame_width):
    reparent(box('Master south window horizontal frame',(master_window_x1,master_window_x2,
                                                        master_window_y-.040,master_window_y+.021,z,z+frame_width),dark),glazing_group)
for x in (master_window_x1,(master_window_x1+master_window_x2-frame_width)/2,master_window_x2-frame_width):
    reparent(box('Master south window stile',(x,x+frame_width,master_window_y-.040,master_window_y+.021,
                                            frame_bottom,master_window_head),dark),glazing_group)
master_glass=partition_glass('Master bedroom clear window glazing','C8D6D9',.15,.18)
master_pane=reparent(box('Master south window pane',(master_window_x1+frame_width,master_window_x2-frame_width,
                                                      master_window_y-.014,master_window_y-.004,
                                                      frame_bottom+frame_width,master_window_head-frame_width),master_glass,0),glazing_group)
master_pane['openingType']='window'
master_pane['sillHeightUnconfirmed']=True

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
    if obj.name.startswith(('TVConsole','CoffeeTable')):
        assign(obj,walnut)

# User-confirmed north window. Clear opening and sill are provisional.
bpy.data.objects.remove(bpy.data.objects['Wall_KitchenNorth'], do_unlink=True)
# The short return beyond the north facade was an unconfirmed trace.
bpy.data.objects.remove(bpy.data.objects['Wall_KitchenNorthReturn'], do_unlink=True)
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

# The east cooking run and north wash run join the shallow west preparation run.
east_face, east_wall, north_face = 8.514, 9.14, .855
counter_end=3.675
counter = slab('Kitchen L worktop',[(6.996,.23),(east_wall,.23),(east_wall,counter_end),
                                  (east_face,counter_end),(east_face,north_face),(6.996,north_face)],
               .875,.037,bone)
cut_box(counter,(7.694,8.248,.336,.718,.857,.944))
north_base=box('L north cabinet carcass',(7.007,8.52,.238,.812,.087,.879),walnut,0)
cut_box(north_base,(7.687,8.255,.325,.725,.679,.914))
box('North base recessed plinth',(7.02,8.50,.241,.774,.02,.086),dark)
box('East base recessed plinth',(8.574,east_wall,.24,counter_end-.020,.02,.086),dark)
box('L east cabinet carcass',(8.545,east_wall,.24,counter_end-.015,.087,.879),walnut)
for x0,x1 in [(7.010,7.628),(7.634,8.275),(8.281,8.513)]:
    box('Window run blue lacquer front',(x0,x1,.814,.835,.088,.855),fog_lacquer,.005)
    box('North handleless reveal',(x0+.004,x1-.004,.835,.841,.846,.876),dark,.002)
for y0,y1 in [(.847,1.418),(1.425,2.090),(2.097,2.78),(2.787,counter_end-.018)]:
    for z0,z1 in [(.089,.426),(.434,.853)]:
        box('East drawer walnut front',(8.522,8.545,y0,y1,z0,z1),walnut,.004)
    box('East dark pull recess',(8.516,8.521,y0+.006,y1-.006,.846,.876),dark,.001)
box('North low upstand',(6.996,9.14,.230,.246,.91,.95),bone,.003)
box('East limestone splashback',(9.114,9.14,.246,counter_end-.018,.911,1.65),bone,.005)

# COLMO's 521 L cross-door product is the size reference for the requested 520 L class.
fridge_front, fridge_back = 8.516, 9.111
fridge_y1, fridge_y2 = 3.724, 4.557
fridge_middle=(fridge_y1+fridge_y2)/2
fridge_z1, fridge_z2 = .019, 1.929
fridge=box('COLMO 521 L cross-door refrigerator case',
           (fridge_front+.055,fridge_back,fridge_y1,fridge_y2,fridge_z1,fridge_z2),
           appliance_graphite,.012)
fridge['referenceModel']='CRBUS521-C3'
for zone,z1,z2 in [('freezer',.042,.745),('refrigerator',.764,1.920)]:
    for side,y1,y2 in [('north',fridge_y1+.004,fridge_middle-.006),
                       ('south',fridge_middle+.006,fridge_y2-.004)]:
        box(f'COLMO {zone} {side} glass door',(fridge_front,fridge_front+.057,y1,y2,z1,z2),
            appliance_glass,.006)
box('COLMO refrigerator recessed cross pull',
    (fridge_front+.024,fridge_front+.055,fridge_y1+.010,fridge_y2-.010,.746,.764),
    appliance_graphite,.002)
box('COLMO refrigerator touch panel',
    (fridge_front-.001,fridge_front+.001,fridge_middle+.046,fridge_middle+.099,1.420,1.485),
    appliance_graphite,.002)
box('Kitchen refrigerator scribed jamb panel',(fridge_front+.006,east_wall,4.590,4.610,.020,2.35),
    ivory,.002)
box('Refrigerator north cabinet stile',(fridge_front+.012,east_wall,3.677,3.701,.022,2.35),
    ivory,.002)
box('Refrigerator bridge storage carcass',(8.562,east_wall,3.704,4.590,1.980,2.35),ivory,.004)
for y0,y1 in [(3.710,4.142),(4.147,4.585)]:
    box('Refrigerator bridge flush door',(8.513,8.563,y0,y1,1.990,2.340),ivory,.004)

# A single stone return screens the heater from dining while its kitchen side stays open.
heater=box('COLMO 16 L wall-mounted gas water heater',(8.970,9.136,.612,.981,1.545,2.186),
           appliance_graphite,.015)
heater['referenceModel']='JSQ30-CSE316-HS1'
heater['installation']='Concept only. Verify wall fixing, combustion ventilation, gas approval and independent outdoor flue.'
box('Kitchen open heater sightline screen',(8.497,9.136,1.418,1.444,1.535,2.35),bone,.006)
box('COLMO heater inset control glass',(8.967,8.970,.676,.919,1.618,1.709),appliance_glass,.004)
for y in [.722,.794,.866]:
    cylinder('Heater lower connection stub',9.063,y,1.509,.012,.072,appliance_trim)
cylinder('Heater flue outlet collar',9.050,.796,2.215,.043,.058,appliance_trim)
for y0,y1 in [(1.445,2.095),(2.10,2.778),(2.783,3.232),(3.237,3.676)]:
    box('East upper cabinet',(8.755,9.14,y0,y1,1.68,2.35),ivory,.005)
    box('East upper handleless front',(8.735,8.757,y0+.004,y1-.004,1.695,2.340),ivory,.004)
box('Integrated hood fascia',(8.765,9.115,2.15,2.82,1.642,1.681),dark,.004)
box('Under-cabinet task light',(8.838,8.855,1.460,3.65,1.670,1.679),light,.002)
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
wrap_top, wrap_head = .912, 2.35
box('Wrap study full-height veneer',(6.722,6.749,1.545,4.629,.024,wrap_head),pale_oak,.002)
box('Wrap kitchen full-height veneer',(6.971,6.999,.855,4.746,.024,wrap_head),pale_oak,.002)
box('Wrap study doorway return',(6.442,6.749,4.616,4.643,.024,wrap_head),pale_oak,.002)
box('Wrap dining continuous end veneer',(6.442,7.448,4.809,4.838,.021,wrap_head),pale_oak,.003)

# One continuous slab from the kitchen run to the rounded dining face.
coffee_outline=[(6.443,4.825),(6.995,4.825),(6.995,.855),(7.329,.855),
                (7.329,4.818),(7.447,4.818),(7.447,5.052)]
for cx,cy,start,stop in [(7.373,5.052,0,90),(6.517,5.052,90,180)]:
    coffee_outline.extend((cx+.074*math.cos(math.radians(start+(stop-start)*i/8)),
                           cy+.074*math.sin(math.radians(start+(stop-start)*i/8))) for i in range(9))
slab('Wrap kitchen and coffee continuous stone',coffee_outline,.875,.037,bone)['wrapsWallEnd']=True
box('Wrap kitchen base',(6.997,7.298,.859,4.792,.086,.875),pale_oak)
box('Wrap kitchen recessed plinth',(7.001,7.258,.870,4.795,.022,.086),dark)
for i in range(5):
    y=.865+i*.783
    box('Wrap kitchen flush oak front',(7.298,7.318,y,y+.777,.09,.84),pale_oak,.004)
box('Wrap kitchen recessed finger rail',(7.303,7.323,.865,4.782,.84,.862),dark,.002)

# Set the wall cabinets back from the west worktop and interrupt them with a lined prep niche.
box('Kitchen west upper continuous top',(6.997,7.266,1.514,4.663,2.310,wrap_head),ivory,.003)
for y0,y1 in [(1.514,2.082),(2.087,2.674),(3.503,4.077),(4.082,4.663)]:
    box('Kitchen west upper storage carcass',(6.997,7.245,y0,y1,1.730,2.31),pale_oak,.004)
    box('Kitchen west flush warm-gray door',(7.244,7.265,y0+.003,y1-.003,1.748,2.308),ivory,.004)
for z0,z1 in [(1.730,1.763),(2.273,2.311)]:
    box('Kitchen west oak niche frame',(6.998,7.266,2.674,3.503,z0,z1),pale_oak,.004)
box('Kitchen west prep niche back',(6.999,7.027,2.674,3.503,1.763,2.274),sea_salt_inset,.002)
box('Kitchen west oak niche shelf',(7.027,7.225,2.687,3.492,1.977,1.997),pale_oak,.003)
box('Kitchen west stone prep splashback',(6.999,7.017,.867,4.650,.913,1.495),bone,.003)
box('Kitchen west undercabinet task light',(7.208,7.226,1.53,4.64,1.723,1.731),light,.002)

box('Wrap dining base',(6.461,7.430,4.835,5.084,.086,.875),pale_oak)
box('Wrap dining recessed plinth',(6.484,7.410,4.838,5.047,.022,.086),dark)
for x1,x2 in [(6.463,6.944),(6.949,7.429)]:
    box('Wrap dining blue lacquer front',(x1,x2,5.080,5.103,.09,.84),fog_lacquer,.004)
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


def use_pivot(obj, pivot):
    obj.parent=pivot
    obj.location-=pivot.location
    return obj


def vanity_mirror_cabinet(name,x1,x2,y,bottom,top,front):
    """Right-hinged wood-faced cabinet with a mirror on the inside of the door."""
    y_back=y-.022*front
    y_door=y+.098*front
    y_inside=y_door-.018*front
    y_front=y_door+.015*front
    back1,back2=sorted((y_back,y_back+.024*front))
    box(name+' cabinet back',(x1,x2,back1,back2,bottom,top),pale_oak,.003)
    depth1,depth2=sorted((y_back,y_inside))
    for a,b in ((x1,x1+.021),(x2-.021,x2)):
        box(name+' cabinet stile',(a,b,depth1,depth2,bottom,top),pale_oak,.003)
    shelf1,shelf2=sorted((y_back+.022*front,y_door-.033*front))
    for z in (bottom+.004, (bottom+top)*.50, top-.020):
        box(name+' shelf',(x1+.020,x2-.020,shelf1,shelf2,z,z+.016),pale_oak,.003)
    pivot=group(name+' mirror hinge')
    pivot.location=point(x2-.006,y_door,0)
    face1,face2=sorted((y_inside,y_front))
    use_pivot(box(name+' wood cover',(x1+.004,x2-.004,face1,face2,bottom+.004,top-.004),pale_oak,.007),pivot)
    inside1,inside2=sorted((y_inside,y_inside-.008*front))
    use_pivot(box(name+' concealed mirror',(x1+.021,x2-.027,inside1,inside2,bottom+.034,top-.034),mirror,.004),pivot)
    pull1,pull2=sorted((y_front,y_front+.013*front))
    use_pivot(box(name+' edge pull',(x1+.022,x1+.094,pull1,pull2,bottom+.110,bottom+.120),silver,.003),pivot)
    return pivot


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

# Offset the shallow east-side basin from the north-facing service wall.
master_vanity=box('Master floating vanity',(2.843,3.15,7.488,8.035,.397,.835),pale_oak,0)
cut_box(master_vanity,(2.858,3.09,7.539,7.985,.754,.851))
box('Master blue drawer face',(2.820,2.846,7.505,8.021,.416,.800),fog_lacquer,.006)
master_counter=box('Master vanity compact counter',(2.812,3.166,7.473,8.052,.831,.869),bone,.008)
cut_box(master_counter,(2.860,3.094,7.547,7.977,.805,.882))
basin('Master vanity inset bowl',2.854,3.100,7.541,7.983,.865)
cylinder('Master vanity mixer stem',3.132,7.762,.919,.014,.104,bath_metal)
box('Master vanity mixer spout',(3.047,3.137,7.751,7.775,.958,.978),bath_metal,.006)
box('Master mirror',(3.144,3.165,7.511,8.015,1.025,1.97),mirror,.009)
box('Master mirror wash bar',(3.140,3.152,7.522,8.003,1.982,1.996),light,.002)

# Compact close-coupled toilet, with the actual outlet location to be surveyed.
ceramic_shell('Master south-facing compact toilet',
              [(2.357,2.625,6.697,7.137,.126,.118),(2.308,2.674,6.663,7.188,.166,.431),
               (2.341,2.641,6.697,7.153,.153,.431),(2.377,2.605,6.722,7.118,.117,.310)])
box('Master toilet floor pedestal',(2.373,2.609,6.663,7.064,.026,.334),ceramic,.058)
box('Master toilet close-coupled tank',(2.294,2.688,6.549,6.695,.403,.826),ceramic,.028)
box('Master toilet tank lid',(2.292,2.690,6.548,6.697,.818,.841),ceramic,.008)
cylinder('Master toilet top flush button',2.49,6.626,.842,.023,.009,bath_metal)

# Keep the opening on the bedroom-side south wall but shift it onto the dry aisle.
master_entry_x1,master_entry_x2=2.00,2.88
for obj in list(bpy.data.objects):
    if obj.name.startswith(('Wall_MasterBathSouthWest','Wall_MasterBathSouthEast','Door_MasterBath_South')):
        bpy.data.objects.remove(obj,do_unlink=True)
for name,x1,x2 in [('west',.12,master_entry_x1),('east',master_entry_x2,3.91)]:
    wall_box('Proposed master bath south '+name+' wall',(x1,x2,8.08,8.24,0,2.8))['structureUnconfirmed']=True
wall_box('Proposed master bath door head',(master_entry_x1,master_entry_x2,8.08,8.24,2.155,2.8))['structureUnconfirmed']=True
master_door_parts=[]
leaf=box('Master bath moved outward door',(2.030,2.847,8.160,8.202,.032,2.121),ivory,.005)
leaf['door']=True
leaf['structureUnconfirmed']=True
master_door_parts.append(leaf)
for y1,y2 in [(8.139,8.162),(8.201,8.227)]:
    master_door_parts.append(box('Master bath bronze privacy lever',(2.076,2.182,y1,y2,1.020,1.050),silver,.008))
for x1,x2 in [(2.000,2.028),(2.850,2.880)]:
    reparent(box('Master bath lined jamb',(x1,x2,8.092,8.232,.019,2.153),pale_oak,.003),bpy.data.objects['Doors'])
reparent(box('Master bath lined head',(2.027,2.852,8.092,8.232,2.122,2.154),pale_oak,.003),bpy.data.objects['Doors'])
box('Master bath low stone transition',(2.023,2.855,8.084,8.231,.018,.026),bone,.003)
for obj in master_door_parts:
    reparent(obj,bpy.data.objects['Doors'])

# Refit the existing common-bath room around its original doorway and window.
assign(bpy.data.objects['Floor_CommonBath'],bath_tile)
box('Common bathroom wet-zone finish',(.981,1.859,4.827,5.813,.018,.024),wet_tile,0)
box('Common shower south slim sill',(.981,1.869,5.800,5.831,.023,.044),bone,.003)
box('Common shower entry slim sill',(1.839,1.866,4.846,5.806,.023,.041),bone,.002)
box('Common shower drain strip',(1.067,1.743,4.903,4.941,.024,.029),bath_metal,.002)
for x in [1.086+i*.056 for i in range(12)]:
    box('Common shower drain slot',(x,x+.026,4.918,4.924,.029,.030),dark,0)
# Leave the shower entry opposite the bathroom door. The hinged pane parks inward.
for name,x1,x2,y in [('Common shower fixed south glass',.985,1.858,5.815),
                     ('Common shower door open inward',1.071,1.852,5.786)]:
    reparent(box(name,(x1,x2,y-.005,y+.005,.055,2.075),clear_bath,0),glazing_group)
    for x in [x1,x2-.012]:
        reparent(box('Common shower narrow glass stile',(x,x+.012,y-.010,y+.010,.047,2.09),bath_metal,.002),glazing_group)
reparent(box('Common shower upper crossbar',(.982,1.867,5.801,5.828,2.073,2.109),bath_metal,.003),glazing_group)
reparent(box('Common shower open door handle',(1.084,1.112,5.760,5.807,.955,1.13),bath_metal,.005),glazing_group)
cylinder('Common shower vertical rail',1.397,4.860,1.642,.011,.924,bath_metal)
box('Common shower rain arm',(1.382,1.415,4.859,5.076,2.085,2.111),bath_metal,.004)
box('Common shower rain plate',(1.294,1.504,5.012,5.220,2.066,2.092),bath_metal,.004)
box('Common shower control',(1.317,1.481,4.839,4.865,1.102,1.208),bath_metal,.008)
ceramic_shell('Common compact toilet',
              [(2.137,2.397,5.940,6.279,.123,.275),(2.052,2.484,5.729,6.291,.164,.431),
               (2.091,2.447,5.766,6.228,.138,.431),(2.144,2.396,5.836,6.171,.105,.31)])
box('Common wall-hung toilet support',(2.124,2.408,5.993,6.283,.170,.363),ceramic,.043)
box('Common toilet flush plate',(2.156,2.384,6.289,6.315,.929,1.050),bath_metal,.007)
box('Common shower towel rail',(1.129,1.716,6.275,6.299,1.758,1.780),bath_metal,.005)
box('Common dust-blue hanging towel',(1.232,1.586,6.265,6.276,1.375,1.763),fog_light,.006)

# Move the existing common-bath basin into the adjacent dry alcove.
box('Guest vanity wall splashback',(2.838,3.784,6.295,6.313,.856,1.272),bath_wall,.003)
guest_vanity=box('Guest vanity floating cabinet',(2.847,3.752,5.904,6.291,.574,.824),pale_oak,0)
cut_box(guest_vanity,(2.910,3.359,5.899,6.269,.763,.842))
box('Guest vanity blue front',(2.863,3.737,5.889,5.909,.593,.803),fog_lacquer,.004)
box('Guest vanity stone counter',(2.841,3.764,5.864,6.306,.818,.858),bone,.009)
cut_box(bpy.data.objects['Guest vanity stone counter'],(2.923,3.348,5.923,6.252,.800,.875))
basin('Guest offset basin',2.918,3.353,5.915,6.260,.857)
# Use a rear-facing spout because the user stands on the north side.
cylinder('Guest tap stem',3.131,6.274,.915,.016,.116,bath_metal)
box('Guest tap spout',(3.115,3.146,6.164,6.283,.957,.975),bath_metal,.008)
box('Guest vanity limestone back panel',(2.849,3.321,6.288,6.309,1.270,1.937),bone,.004)
guest_mirror_pivot=vanity_mirror_cabinet('Guest side mirror',3.329,3.669,6.288,.984,1.938,-1)
box('Guest vanity task light',(2.903,3.659,6.228,6.256,1.943,1.957),light,.004)
box('Guest vanity plumbing side bay',(2.858,3.192,6.134,6.282,.259,.574),pale_oak,.008)
box('Robot charging dock body',(3.302,3.693,6.111,6.279,.023,.326),fabric,.022)
box('Robot dock open return ramp',(3.297,3.700,5.894,6.131,.019,.052),dark,.009)
box('Robot dock sensor strip',(3.364,3.628,6.106,6.113,.211,.231),dark,.003)
cylinder('Robot vacuum body',3.496,5.970,.09,.171,.081,fabric)
cylinder('Robot vacuum lidar cap',3.496,6.018,.135,.039,.019,dark)

# The master bath recess and wine shelves stay in both layouts.
dining='Dining sideboard' if west else 'Dining laundry'
box(dining+' left gable',(3.31,4.057,6.52,6.554,.02,2.40),ivory)
box(dining+' right gable',(3.31,4.057,8.031,8.070,.02,2.40),ivory)
box(dining+' limestone counter',(3.31,4.073,6.52,8.07,.903,.94),bone,.008)
box('Wine cabinet sea-salt blue back',(3.316,3.345,6.556,8.03,1.36,2.40),sea_salt_inset)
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
# Close the top shelves against dust. Bronze-trimmed glass protects the stemware below.
for y1,y2 in [(6.563,7.288),(7.296,8.023)]:
    box('Sideboard high pantry',(3.711,3.732,y1,y2,2.032,2.393),ivory)
    for a,b in [(y1,y1+.014),(y2-.014,y2)]:
        box('Sideboard glass stile',(3.711,3.734,a,b,1.381,2.029),silver,.002)
    for z in [1.381,2.014]:
        box('Sideboard glass rail',(3.711,3.734,y1+.014,y2-.014,z,z+.015),silver,.002)
    box('Sideboard glass pane',(3.722,3.726,y1+.014,y2-.014,1.396,2.014),study_glass,.001)
if not west:
    reparent(box('Dining laundry cabinet crown',(3.31,4.055,6.52,8.07,2.401,2.79),ivory),facade)
    box('Dining laundry oak splashback',(3.316,3.343,6.555,8.03,.94,1.36),pale_oak)
for role,ref,y,back in [('washer','CGU12W-X1',6.907,3.440),
                        ('dryer','CHA12W-X1',7.677,3.365)]:
    name=f'COLMO {role}'
    body=box(f'{name} body',(back,4.018,y-.298,y+.298,.019,.869),appliance_white,.016)
    body['appearanceReference']=ref
    body['dimensions']='Planning envelope. Verify model, hoses and service clearances before sizing cabinets.'
    for label,x,radius,depth,mat in [('door surround',4.022,.226,.012,appliance_trim),
                                     ('black door fascia',4.031,.213,.014,appliance_graphite),
                                     ('recessed porthole',4.039,.168,.006,appliance_glass)]:
        drum=cylinder(f'{name} {label}',x,y,.449,radius,depth,mat)
        drum.rotation_euler.y=math.pi/2
    box(f'{name} touch panel',(4.018,4.022,y-.073,y+.251,.765,.832),appliance_glass,.003)
    box(f'{name} panel indicator',(4.022,4.023,y+.103,y+.185,.793,.799),appliance_trim,.001)
    box(f'{name} service drawer',(4.018,4.021,y-.253,y-.097,.766,.828),appliance_white,.002)
    box(f'{name} service drawer reveal',(4.020,4.022,y-.240,y-.114,.774,.777),appliance_trim,.001)
if west:
    # Give the recess back to dining. Paired drawer banks align with the wine cabinet.
    reparent(box('Sideboard soffit',(3.31,4.028,6.52,8.07,2.40,2.79),pale_oak),facade)
    for y1,y2 in [(6.52,7.289),(7.295,8.07)]:
        reparent(box('Sideboard flush upper fronts',(4.028,4.057,y1,y2,2.403,2.79),ivory,.002),facade)
    box('Sideboard inset shadow plinth',(3.37,3.966,6.58,8.00,.019,.113),dark)
    box('Sideboard oak carcass',(3.36,4.025,6.555,8.03,.113,.903),pale_oak)
    for y1,y2 in [(6.56,7.289),(7.295,8.025)]:
        for bottom,top in [(.118,.419),(.426,.705),(.714,.885)]:
            box('Sideboard cutlery and crockery drawers',(4.025,4.057,y1,y2,bottom,top),
                fog_lacquer if bottom>.71 else ivory,.004)
    box('Sideboard oak splashback',(3.316,3.343,6.555,8.03,.94,1.36),pale_oak)
    box('Sideboard concealed task light',(3.664,3.697,6.57,8.02,1.357,1.366),light)
    box('Sideboard walnut tea tray',(3.638,3.96,7.51,7.927,.94,.961),walnut,.012)
    for y in [7.623,7.795]:
        cylinder('Sideboard cup',3.813,y,1.006,.054,.09,ceramic_blue)
        cylinder('Sideboard tea surface',3.813,y,1.051,.048,.002,dark)
    for y,h in [(6.704,.214),(6.877,.145)]:
        cylinder('Sideboard stoneware caddy',3.624,y,.94+h/2,.072,h,soft_white)
        cylinder('Sideboard walnut lid',3.624,y,.947+h,.073,.014,walnut)

    # Use the existing door centreline. The user stands in the aisle to load the drums.
    # These are envelopes, not cabinet cut sizes or confirmed manufacturer clearances.
    front,axis=9.87,7.47
    bpy.context.view_layer.update()
    for role,y,rise in [('washer',6.907,0),('dryer',7.677,.891)]:
        turn=(Matrix.Translation(point(front,axis,rise)) @ Matrix.Rotation(math.pi,4,'Z')
              @ Matrix.Translation(-point(4.018,y,0)))
        for obj in bpy.data.objects:
            if obj.name.startswith('COLMO '+role+' '):
                obj.matrix_world=turn @ obj.matrix_world
    box('Laundry stacking kit placeholder',(front,10.445,axis-.298,axis+.298,.869,.910),appliance_trim)
    box('Laundry bridge above service gap',(10.11,10.616,7.12,7.82,2.028,2.052),pale_oak)
    # Twin adjustable shelf bays. Keep the face clear of both portholes and the service route.
    for i,(y1,y2) in enumerate([(6.667,7.12),(7.82,8.19)]):
        for y in (y1+.022,y2-.038):
            box('Utility twin hanging rail',(10.602,10.63,y,y+.016,.099,2.33),silver)
        box('Utility oak end',(10.15,10.608,y2-.018 if i==0 else y1,y2 if i==0 else y1+.018,.067,2.33),pale_oak)
        shelves=(.105,.505,.905,1.278,1.653,2.028,2.305) if i==0 else (.105,.596,1.28,1.653,2.028,2.305)
        for z in shelves:
            box('Utility adjustable oak shelf',(10.157,10.607,y1,y2,z,z+.024),pale_oak)
        for z in ((.129,.529,1.677) if i==0 else (.129,1.304,1.677)):
            box('Utility pull-out fabric bin',(10.165,10.56,y1+.027,y2-.027,z,z+.252),fog_lacquer if z>1.6 else fabric,.014)
            box('Utility bin handhold',(10.162,10.166,(y1+y2)/2-.053,(y1+y2)/2+.053,z+.172,z+.195),dark,.003)
        for y in [y1+.097,y1+.222]:
            z=.929 if i==0 else .620
            cylinder('Utility cleaning bottle',10.27,y,z+.117,.047,.234,soft_white)
            cylinder('Utility bottle cap',10.27,y,z+.249,.028,.03,silver)
    box('Utility wash light',(10.123,10.15,7.128,7.811,2.015,2.028),light)
else:
    box('Laundry central slim drawer carcass',(3.365,4.014,7.222,7.362,.078,.899),pale_oak,.002)
    box('Laundry central recessed plinth',(3.373,3.982,7.227,7.357,.022,.078),dark,.002)
    for z0,z1 in [(.084,.347),(.353,.620),(.626,.891)]:
        box('Laundry central oak drawer front',(4.013,4.041,7.226,7.358,z0,z1),pale_oak,.003)

    # Full storage version. Open floor for cases, a narrow tall cleaning compartment
    # and closed, shallow overflow storage above the daily-use shelves.
    for z in [.15,.52,.89,1.26,1.63,2.00,2.336]:
        box('Utility adjustable rear shelf',(10.158,10.62,6.661,7.316,z,z+.023),pale_oak)
    for y in [6.662,7.303,7.848,8.18]:
        box('Utility rear upright',(10.157,10.62,y,y+.018,.021,2.36),pale_oak)
    for y in [6.804,7.128]:
        for z in [.173,.543,1.283]:
            box('Utility labelled linen bin',(10.168,10.544,y-.131,y+.131,z,z+.248),fog_lacquer if z>.8 else fabric,.012)
            box('Utility recessed label',(10.165,10.17,y-.053,y+.053,z+.14,z+.168),dark,.003)
    for y in [7.445,7.707]:
        box('Utility rolling case',(10.19,10.603,y-.105,y+.105,.065,.695),slate,.032)
        box('Utility recessed case handle',(10.356,10.441,y-.054,y+.054,.695,.727),dark,.009)
        for x in [10.25,10.546]:
            cylinder('Utility luggage caster',x,y,.044,.028,.045,dark)
    for z in [.828,1.234,1.636,2.,2.336]:
        box('Utility shelf over cases',(10.158,10.62,7.321,7.847,z,z+.023),pale_oak)
    box('Utility top over brooms',(10.158,10.62,7.866,8.18,2.336,2.359),pale_oak)
    box('Utility tool hooks',(10.34,10.62,7.866,8.18,1.33,1.363),pale_oak)
    for y in [7.943,8.093]:
        cylinder('Utility cleaning handle',10.292,y,.784,.016,1.41,silver)
        box('Utility floor squeegee',(10.186,10.478,y-.035,y+.035,.045,.091),dark,.012)
    for y1,y2 in [(6.675,6.993),(6.999,7.309),(7.323,7.579),(7.585,7.845)]:
        box('Utility high flush door',(10.135,10.155,y1,y2,1.657,2.352),ivory,.003)
    box('Utility drawer over luggage',(10.156,10.57,7.329,7.842,.853,1.21),fog_lacquer,.005)
    box('Utility trunk pull',(10.154,10.156,7.48,7.691,1.14,1.161),dark,.001)

# U-shaped store: both perpendicular walls have full cabinet runs, facing each other.
# A shallow return reaches the back shelves without trapping the corner behind doors.
for side,wall_y,sign in [('North',6.65,1),('South',8.21,-1)]:
    def side_panel(part,x1,x2,back,face,z1,z2,mat,bevel=.002):
        y1,y2=sorted([wall_y+sign*back,wall_y+sign*face])
        return box('Utility '+side+' '+part,(x1,x2,y1,y2,z1,z2),mat,bevel)
    side_panel('closed plinth',9.511,10.117,0,.218,.019,.092,dark)
    side_panel('lower pullout body',9.501,10.124,0,.248,.092,.882,pale_oak)
    side_panel('upper cupboard',9.501,10.124,0,.248,1.494,2.36,pale_oak)
    side_panel('niche back',9.501,10.124,0,.015,.882,1.494,sea_salt_inset)
    for x in [9.501,10.106]:
        side_panel('niche end',x,x+.018,.015,.254,.882,1.494,pale_oak)
    for z in [.882,1.177,1.476]:
        side_panel('adjustable tray',9.519,10.106,.015,.258,z,z+.018,pale_oak)
    for x1,x2 in [(9.505,9.809),(9.815,10.120)]:
        side_panel('upper door',x1,x2,.248,.268,1.498,2.357,ivory)
        side_panel('inset finger pull',x1+.04,x2-.04,.267,.27,1.513,1.527,silver)
    for bottom,top in [(.097,.368),(.374,.646),(.652,.875)]:
        side_panel('shallow drawer',9.506,10.12,.248,.268,bottom,top,fog_lacquer if bottom>.65 else ivory)
        side_panel('recessed grip',9.725,9.901,.267,.270,top-.041,top-.027,silver)
    side_panel('work light',9.541,10.087,.191,.215,1.469,1.476,light)
    if side=='North':
        for x in [9.6,9.734,9.868,10.002]:
            cylinder('Utility refill canister',x,wall_y+sign*.132,1.003,.045,.206,soft_white)
            cylinder('Utility refill cap',x,wall_y+sign*.132,1.126,.026,.04,silver)
    else:
        for i in range(3):
            side_panel('folded linen',9.575,9.969,.047,.223,.903+i*.068,.968+i*.068,
                       fog_light if i==1 else fabric,.023)
    for x in [9.537,9.824]:
        side_panel('handled linen tray',x,x+.266,.036,.23,1.197,1.395,fabric,.012)
        side_panel('label',x+.092,x+.174,.228,.232,1.301,1.322,dark)

# Keep the original openings behind one continuous cabinet and wall-panel face.
tv_face=9.27
if not west:
    box('TV wall backing',(9.478,9.681,9.379,12.412,.02,2.418),pale_oak)
    box('TV media plinth',(9.365,9.66,9.40,12.385,.022,.087),dark)
    for i in range(4):
        y=9.395+i*.748
        box('TV dusty blue low push-to-open front',(tv_face,9.499,y,y+.742,.088,.513),fog_lacquer,.004)
    box('TV floating limestone ledge',(tv_face,9.687,9.389,12.401,.513,.548),bone,.006)
    box('TV top aligned cabinets',(tv_face,9.684,9.385,12.405,1.97,2.425),ivory,.005)
    for y1,y2 in [(9.385,9.496),(12.277,12.405)]:
        box('TV niche side panel',(tv_face,9.498,y1,y2,.548,1.97),ivory,.004)
    box('TV sea-salt blue niche accent',(9.472,9.478,11.985,12.277,.548,1.97),sea_salt_inset,.002)
    box('TV recessed display',(9.412,9.475,9.971,11.829,.795,1.865),dark,.021)
    box('TV glass',(9.404,9.413,9.994,11.806,.814,1.847),bpy.data.materials['Screen'],.016)
    box('TV niche light',(9.453,9.471,9.576,12.19,1.961,1.970),light)

# Extend the original doorway reveal to the cabinet face without changing the original opening.
for y1,y2 in [(8.325,8.500),(9.342,9.38)]:
    box('Hidden bedroom jamb lining',(tv_face,9.805,y1,y2,.02,2.22),ivory)
box('Hidden bedroom upper panel',(tv_face,9.823,8.323,9.382,2.222,2.425),ivory,.004)
hidden_leaf=box('Hidden bedroom flush leaf',(tv_face,tv_face+.046,8.502,9.339,.024,2.215),ivory,.003)
reparent(hidden_leaf,glazing_group)

for obj in list(bpy.data.objects):
    if obj.name.startswith('Door_Housekeeping_West') and not obj.get('wall'):
        bpy.data.objects.remove(obj,do_unlink=True)

radius=.178
curve_y=6.188
curve_x=tv_face+radius
entry_face=curve_y-radius
for y1,y2 in ((curve_y,7.118),(7.841,8.325)):
    reparent(box('Utility flush wall cladding',(tv_face,9.342,y1,y2,.019,2.425),ivory,.002),facade)
reparent(box('Utility flush header',(tv_face,9.346,7.118,7.841,2.222,2.425),ivory,.002),facade)
utility_hinge=group('UtilityDoorHinge',bpy.data.objects['Doors'])
utility_hinge.location=point(tv_face+.039,7.128,0)
# Both schemes use the same sliding panel to free both return cabinets.
utility_hinge['slideOutM']=.068
utility_hinge['slideNorthM']=.772
reparent(box('Utility concealed slide track',(9.275,9.313,6.317,7.844,2.216,2.222),dark,.001),facade)
use_pivot(box('Utility sliding flush leaf',(tv_face,tv_face+.041,7.123,7.837,.025,2.215),ivory,.003),utility_hinge)
use_pivot(box('Utility interior recessed pull',(tv_face+.040,tv_face+.046,7.709,7.793,1.020,1.055),silver,.002),utility_hinge)
for y1,y2 in ((7.083,7.118),(7.841,7.870)):
    reparent(box('Utility aligned jamb',(tv_face+.017,9.477,y1,y2,.02,2.222),ivory,.002),facade)

turn_angles=[math.pi+i*math.pi/64 for i in range(33)]
outer=[(curve_x+radius*math.cos(angle),curve_y+radius*math.sin(angle)) for angle in turn_angles]
inner=[(curve_x+(radius-.022)*math.cos(angle),curve_y+(radius-.022)*math.sin(angle)) for angle in reversed(turn_angles)]
curved_panel=reparent(slab('Rounded entry wall wrap',outer+inner,.019,2.406,ivory),facade)
for face in curved_panel.data.polygons:
    face.use_smooth=abs(face.normal.z)<.1
reparent(box('Entry bridge wall panel',(curve_x,9.643,entry_face,6.063,.019,2.425),ivory,.002),facade)

# Repeat the real jamb seams across the fixed panels and their heads.
reparent(box('Full height east filler',(9.27,9.327,curve_y,9.379,2.426,2.79),ivory),facade)
reparent(slab('Upper radius to ceiling',outer+inner,2.426,.364,ivory),facade)
reparent(box('Upper entry wall return',(curve_x,9.643,entry_face,6.063,2.426,2.79),ivory),facade)
if not west:
    reparent(box('TV flush top filler',(9.27,9.68,9.38,12.403,2.426,2.79),ivory),facade)
    for y in [9.788,10.417,11.044,11.668]:
        reparent(box('TV upper door seam',(9.268,9.27,y-.002,y+.002,2.426,2.79),silver,.001),facade)
for y in [6.639,7.120,7.839,8.096,8.501,9.339,9.788,11.668]:
    bottom=1.970 if y > 9.382 and not west else .026
    half_gap=.0015 if y in (7.120,7.839) else .0025
    reparent(box('TV wall charcoal vertical reveal',
                 (tv_face-.002,tv_face+.001,y-half_gap,y+half_gap,bottom,2.113 if west and y>9.38 else 2.420),
                 shadow_joint,0),facade)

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
    bpy.context.view_layer.update()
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
for obj in list(bpy.data.objects):
    if obj.name == 'Door_GuestNW_South' or obj.name.startswith('Door_GuestNW_South_handle'):
        bpy.data.objects.remove(obj,do_unlink=True)
guest_door_pivot=group('NorthwestGuestDoorHinge',bpy.data.objects['Doors'])
guest_door_pivot.location=point(3.874,4.647,0)
guest_door_pivot['openingDirection']='Inward; east hinge, verify on site'
guest_door_pivot['openAngleDegrees']=-90
use_pivot(box('Northwest guest inward door leaf',(2.854,3.874,4.625,4.669,.030,2.119),ivory,.006),guest_door_pivot)
for y1,y2 in ((4.599,4.625),(4.669,4.695)):
    use_pivot(box('Northwest guest bronze door lever',(2.916,3.025,y1,y2,1.014,1.045),silver,.009),guest_door_pivot)
for name,(x1,y1,x2,y2) in PLAN['doors'].items():
    if name in ('GuestSE_West','MasterBath_South','Housekeeping_West'):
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


sage_linen=material('Muted eucalyptus linen','89927E',.87)
oat=material('Toasted oat boucle','C4AB8F',.84)
blue_felt=material('Deep tidal blue upholstery','52697A',.81)
flax=material('Pearl linen','EEE9DE',.86)
cinnamon=material('Cinnamon wool','AC7053',.79)
brass=material('Aged champagne brass','A47B4B',.36)
brass.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.68
opal=material('Opal reading shade','F9E7C8',.35,1.15)
fluted=partition_glass('Satin fluted bedside glazing','DAE7E0',.39,.36)
reed=partition_glass('Reeded low iron glass','B5C8C4',.29,.42)

def bedcover(name,x1,x2,y1,y2,z,mat,lift=0):
    # Relaxed, finished hems and woven borders follow the folds of each cover.
    accent=name.endswith('woven throw')
    cols,rows=(54,81) if accent else (71,81)
    vertices=[]
    for row in range(rows):
        v=row/(rows-1)
        y=y1+(y2-y1)*v
        for col in range(cols):
            u=col/(cols-1)
            x=x1+(x2-x1)*u
            q=(x-.7)*17
            scallop=.009*math.sin(q+.55*v)+.004*math.cos(x*28+y*12)
            scallop+=.006*math.sin(40*v+2*math.cos(8*u))*(1-u)**2
            scallop+=.012*math.cos(47*u+3*v)*(abs(v-.5)*2)**4
            if accent:
                scallop+=.012+.009*math.sin(15*v+u*4)+.004*math.cos(36*v+.7*u)
            else:
                scallop+=.025*math.exp(-((u-.135)/.047)**2)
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
    if accent:
        obj.data.materials.append(flax)
        obj.data.materials.append(oat if mat!=sage_linen else walnut)
        for face in mesh.polygons:
            u=face.index%(cols-1)
            if u in (2,6,7,45,46,50):
                face.material_index=1
            if u in (4,48):
                face.material_index=2
    finish=obj.modifiers.new('Layered cloth hem','SOLIDIFY')
    finish.thickness=.013


# Three bedrooms share a west-oriented bed and flat-front storage.
def bedroom_bed(name,head_x,center_y,width,length,head_height,throw_mat):
    bounds=(center_y-width/2,center_y+width/2)
    y1,y2=bounds
    box(name+' sealed mattress base',(head_x+.055,head_x+length+.045,y1,y2,.019,.077),walnut,.008)
    box(name+' platform',(head_x+.01,head_x+length+.09,y1-.04,y2+.04,.06,.32),ivory,.032)
    box(name+' mattress',(head_x+.042,head_x+length+.052,y1,y2,.32,.513),fabric,.054)
    headmat=blue_felt if name.startswith('SE') else sage_linen if name.startswith('NW') else oat
    box(name+' linen headboard',(head_x-.018,head_x+.055,y1-.075,y2+.075,.215,head_height),headmat,.029)
    panels=5 if name.startswith('SE') else 2
    interval=(width+.116)/panels
    for j in range(panels):
        start=y1-.058+j*interval
        box(name+' tailored upholstered inset',(head_x+.043,head_x+.084,start,start+interval-.006,.508,head_height-.009),headmat,.017)
    box(name+' flush timber cap',(head_x-.016,head_x+.05,y1-.072,y2+.072,head_height,head_height+.021),pale_oak,.008)
    for i in [-1,1]:
        upholstered_cushion(name+' large back pillow',head_x+.174,center_y+i*width*.233,
                            .71,(.121,width*.203,.194),soft_white,-.21,.022*i)
    box(name+' sealed headboard foot',(head_x-.013,head_x+.017,y1-.06,y2+.06,.019,.25),walnut,.003)
    box(name+' duvet fill',(head_x+.52,head_x+length+.034,y1+.012,y2-.012,.49,.556),fabric,.031)
    bedcover(name+' duvet',head_x+.511,head_x+length+.075,y1-.036,y2+.036,.582,fabric)
    for shift in [-width*.226,width*.226]:
        y=center_y+shift
        upholstered_cushion(name+' pillow',head_x+.369,y,.613,(.164,.236,.081),fabric,-.11,.03)
    bedcover(name+' woven throw',head_x+length-.471,head_x+length+.064,y1-.044,y2+.044,.608,throw_mat)
    # One lumbar cushion keeps the sleeping side easy to make up.
    upholstered_cushion(name+' lumbar bolster',head_x+.516,center_y+.025,.697,
                         (.108,.305,.128),throw_mat,-.21,.052)
    if name.startswith('Master'):
        for d in [-.532,.532]:
            upholstered_cushion(name+' piped accent cushion',head_x+.41,center_y+d,.77,
                                 (.106,.177,.167),fog_light,-.28,.03*d)


def east_wardrobe(name,x1,x2,y_start,y_end,count):
    box(name+' recessed toe-kick',(x1+.061,x2,y_start+.013,y_end-.013,.02,.085),dark,.003)
    box(name+' body',(x1+.02,x2,y_start,y_end,.085,2.43),ivory,.006)
    box(name+' full height infill',(x1,x2,y_start,y_end,2.432,2.79),ivory)
    bay=(y_end-y_start)/count
    for i in range(count):
        y=y_start+i*bay
        box(name+f' panel {i+1}',(x1,x1+.020,y+.003,y+bay-.003,.09,2.421),ivory,.003)
        box(name+' recessed pull',(x1-.002,x1+.004,y+bay-.040,y+bay-.025,.924,1.125),silver,.002)


bedroom_bed('Master west-head bed',.28,10.73,1.8,2.0,1.04,fog_blue)
# Flat panel, no shelf behind the bed. Bronze reading light and warm wall wash.
box('Master headboard wall',(.241,.261,9.231,12.208,.025,1.225),pale_oak,.004)
box('Master headboard indirect edge',(.26,.277,9.235,12.204,1.217,1.226),light,.002)
for y in (9.464,11.948):
    box('Master bedside dimmer',(.262,.274,y-.060,y+.060,.82,.89),silver,.003)
    cylinder('Master reading halo',.359,y,1.126,.065,.121,opal)
    cylinder('Master bronze shade rim',.359,y,1.194,.064,.015,silver)
    box('Master sconce return',(.262,.359,y-.015,y+.015,1.18,1.201),silver)
box('Master north nightstand',(.263,.69,9.39,9.76,.05,.49),ivory,.032)
box('Master south nightstand',(.263,.69,11.69,12.09,.05,.49),ivory,.032)
# Short screen set against the bed head. Nothing projects across the foot aisle.
def screen_piece(label,bounds,mat,radius=.003):
    return box('Master bedside screen '+label,bounds,mat,radius)

screen_piece('closed oak base',(.268,1.006,9.322,9.374,.019,.569),pale_oak,.014)
screen_piece('lower brass fillet',(.275,1.004,9.32,9.376,.562,.572),brass)
for x in (.285,.99):
    cylinder('Master bedside screen rounded stile',x,9.348,1.031,.024,.928,walnut)
screen_piece('slim cap',(.276,1.002,9.325,9.371,1.48,1.511),walnut,.011)
screen_piece('reeded pane',(.301,.974,9.344,9.352,.571,1.482),fluted)
for i in range(32):
    cylinder('Master bedside screen fluting',.317+i*.0206,9.343,1.026,.0067,.91,reed)
for y in (9.577,11.886):
    box('Master floating drawer face',(.684,.699,y-.161,y+.161,.156,.427),pale_oak,.006)
    box('Master drawer bronze finger pull',(.697,.702,y-.062,y+.062,.389,.399),brass)
    box('Master nightstand shadow plinth',(.281,.653,y-.155,y+.155,.019,.056),dark)
    cylinder('Master bed ceramic coaster',.49,y,.498,.075,.016,ceramic_blue)
    cylinder('Master glass tumbler',.49,y,.566,.039,.122,study_glass)

east_wardrobe('Master east wardrobes',3.207,3.793,9.49,12.30,5)
# A compact dressing niche keeps the full wardrobe run along the east wall.
box('Master dressing upper worktop',(.727,1.837,8.271,8.704,.735,.771),dining_oak,.013)
box('Master dressing shallow suspended carcass',(.750,1.811,8.283,8.662,.605,.735),pale_oak,.007)
for x1,x2 in [(.754,1.272),(1.278,1.804)]:
    box('Master dressing blue drawers',(x1,x2,8.657,8.685,.616,.713),fog_lacquer,.004)
for x1,x2 in [(.749,.776),(1.789,1.811)]:
    box('Master dressing side support',(x1,x2,8.279,8.680,.024,.735),pale_oak,.004)
box('Master dressing limestone back panel',(.729,1.814,8.246,8.270,.771,1.689),bone,.004)
master_mirror_pivot=vanity_mirror_cabinet('Master dressing side mirror',1.452,1.813,8.257,.996,1.688,1)
cylinder('Master dressing dish',1.573,8.398,.795,.066,.044,ceramic_blue)
box('Master dressing small tray',(.861,1.057,8.349,8.491,.771,.789),fog_light,.008)
box('Master dressing tuck-in stool',(1.073,1.487,8.533,8.913,.355,.411),fabric,.030)
for x in [1.108,1.452]:
    for y in [8.559,8.881]:
        cylinder('Master dressing stool leg',x,y,.191,.015,.343,pale_oak)

bedroom_bed('NW west-head bed',1.002,3.13,1.5,2.0,.794,sage_linen)
box('NW bedside cabinet',(1.01,1.38,1.93,2.28,.05,.48),ivory,.022)
east_wardrobe('NW east wardrobes',3.683,4.27,1.62,3.50,4)
bedroom_bed('SE west-head bed',9.955,10.57,1.5,2.0,1.046,blue_felt)
box('SE bedside cabinet',(9.939,10.27,11.39,11.64,.05,.47),ivory,.023)
# The narrow southeast bedroom uses the north wall for its matching cabinet.
box('SE closed toe-kick',(10.49,12.52,8.456,9.02,.019,.066),dark)
box('SE above wardrobe infill',(10.48,12.54,8.455,9.077,2.41,2.79),ivory)
box('SE north wardrobe body',(10.48,12.54,8.455,9.054,.065,2.41),ivory,.008)
for i in range(4):
    x=10.49+i*.507
    box(f'SE north wardrobe front {i+1}',(x,x+.499,9.054,9.077,.087,2.402),ivory,.004)

# Layered landscape relief set against the west walls. All dimensions in metres.
def landscape(name,x,y,z,w,h,warm_sun):
    box(name+' walnut frame',(x,x+.033,y-w/2,y+w/2,z-h/2,z+h/2),walnut,.006)
    box(name+' linen ground',(x+.033,x+.036,y-w/2+.015,y+w/2-.015,z-h/2+.015,z+h/2-.015),flax,.001)
    sun=cylinder(name+' low sun',x+.039,y+w*.218,z+h*.147,min(w,h)*.127,.004,warm_sun)
    sun.rotation_euler.y=math.pi/2
    for i,color in enumerate((oat,fog_light,blue_felt)):
        verts=[]
        for j in range(51):
            t=j/50
            yy=y+(w-.062)*(t-.5)
            xx=x+.043+i*.003
            ridge=z+h*(.095-.149*i+.078*math.sin(6*t+i*2.33)+.023*math.cos(14*t+1.54*i))
            verts.extend([point(xx,yy,z-h/2+.03),point(xx,yy,ridge)])
        mesh=bpy.data.meshes.new(name+' relief')
        mesh.from_pydata(verts,[],[(i,i+1,i+3,i+2) for i in range(0,100,2)])
        mesh.update()
        part=bpy.data.objects.new(name+' relief',mesh)
        bpy.context.collection.objects.link(part)
        attach(part,name+' relief',color)
landscape('Master dusk',.241,10.737,1.817,1.38,.611,cinnamon)

# Short roman folds leave the west window and both original sills intact.
for i in range(4):
    z=2.273-i*.057
    box('NW west roman linen fold',(.93+i*.009,.967+i*.009,2.431,3.742,z,z+.077),flax,.016)
    box('NW north roman linen fold',(1.848,3.295,1.494+i*.008,1.53+i*.008,z,z+.077),flax,.016)
box('NW west shade binding',(.956,1.004,2.431,3.742,2.072,2.103),sage_linen,.006)
box('NW north shade binding',(1.848,3.295,1.515,1.567,2.072,2.103),sage_linen,.006)
box('NW bedside oak return',(.972,.998,1.759,2.365,.024,1.21),pale_oak)
box('NW bedside ledge',(1.01,1.382,1.93,2.28,.466,.482),pale_oak)
box('NW bedside drawer',(1.38,1.39,1.942,2.27,.197,.411),sage_linen)
box('NW rug',(1.317,3.379,2.164,4.135,.019,.029),rug_weave)
# A narrow botanical print on the solid return between the two real windows.
box('NW botanical timber frame',(.971,.993,1.882,2.334,1.357,1.942),walnut)
box('NW botanical paper',(.993,.996,1.894,2.322,1.369,1.930),flax,.001)
for j in range(3):
    y=2.11+.081*(j-1)
    h=[1.775,1.862,1.739][j]
    box('NW pressed stem',(.996,.998,y-.002,y+.002,1.426,h),sage_linen,.001)
    for i in range(5):
        sign=1 if i%2 else -1
        leaf=upholstery('NW printed olive leaf',1.000+j*.001,y+sign*.031,h-.047*i,
                        (.001,.018,.052),mat=sage_linen if j!=1 else fog_lacquer)
        leaf.rotation_euler.x=.79*sign

# A cool upholstered guest-room headboard, walnut wings and a pendant above the side table.
for a,b in [(9.445,9.743),(11.398,11.65)]:
    box('SE walnut wing',(9.917,9.946,a,b,.022,1.068),walnut)
box('SE soft blue drawer',(10.265,10.278,11.414,11.632,.15,.384),fog_lacquer)
box('SE rug',(10.352,12.274,9.671,11.46,.019,.03),rug_weave)
# Two tactile reliefs in muted blue and clay over the guest headboard.
for i,(cy,colour) in enumerate([(10.279,blue_felt),(10.837,cinnamon)]):
    box('SE framed relief',(9.916,9.939,cy-.235,cy+.235,1.353,1.962),walnut,.003)
    box('SE textured mount',(9.939,9.944,cy-.22,cy+.22,1.368,1.947),flax,.002)
    disk=cylinder('SE relief disc',9.947,cy,1.665,.147,.005,colour)
    disk.rotation_euler.y=math.pi/2
    box('SE rounded arch leg',(9.945,9.950,cy-.147,cy+.147,1.665 if i else 1.457,1.856 if i else 1.665),colour,.001)
    disk=cylinder('SE relief inset',9.953,cy,1.62 if i else 1.712,.066,.005,brass if i==0 else flax)
    disk.rotation_euler.y=math.pi/2
cylinder('SE pendant ceiling cup',10.09,11.495,2.772,.059,.051,brass)
cylinder('SE pendant cord',10.09,11.495,2.034,.004,1.434,walnut)
cylinder('SE pendant stem',10.09,11.495,1.297,.028,.159,brass)
upholstery('SE pendant opal',10.09,11.495,1.177,(.099,.099,.099),mat=opal)
cylinder('SE pendant disc',10.09,11.495,1.247,.13,.012,brass)
for z,mat in [(.476,flax),(.501,blue_felt)]:
    box('SE bedside book',(10.008,10.206,11.432,11.573,z,z+.022),mat)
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
    for y in [7.12,8.33]:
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

def tube_between(name,start,end,radius,mat):
    a,b=point(*start),point(*end)
    delta=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=radius,depth=delta.length,location=(a+b)/2)
    obj=attach(bpy.context.object,name,mat)
    obj.rotation_euler=delta.to_track_quat('Z','Y').to_euler()
    for face in obj.data.polygons:
        face.use_smooth=len(face.vertices)==4
    return obj


def sewn_welt(name,path,thickness):
    curve=bpy.data.curves.new(name,'CURVE')
    curve.dimensions='3D'
    curve.bevel_depth=thickness
    curve.bevel_resolution=2
    loop=curve.splines.new('POLY')
    loop.points.add(len(path)-1)
    for knot,xyz in zip(loop.points,path):
        knot.co=(*point(*xyz),1)
    loop.use_cyclic_u=True
    obj=bpy.data.objects.new(name,curve)
    bpy.context.collection.objects.link(obj)
    return attach(obj,name,welt)


def seat_welt(name,x,y,z,rx,ry,turn=0):
    coords=[]
    for index in range(56):
        a=math.tau*index/56
        dx=rx*math.copysign(abs(math.cos(a))**.71,math.cos(a))
        dy=ry*math.copysign(abs(math.sin(a))**.71,math.sin(a))
        coords.append((x+math.cos(turn)*dx-math.sin(turn)*dy,
                       y+math.sin(turn)*dx+math.cos(turn)*dy,z))
    return sewn_welt(name,coords,.0028)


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
    ('Master left stacked linen',.641,1.045,12.301,.592,2.490),
    ('Master right stacked linen',2.916,3.293,12.301,.592,2.490),
    ('Guest north left linen',1.660,1.994,1.603,.844,2.614),
    ('Guest north right linen',3.132,3.500,1.603,.844,2.614),
    ('Guest southeast left linen',10.280,10.624,11.582,.043,2.630),
    ('Guest southeast right linen',11.982,12.324,11.582,.043,2.630),
]:
    curtain(name,x1,x2,y,bottom,top)

# Living room textiles, a soft base under the existing L sofa and muted art.
seating_start=set(bpy.data.objects)
box('Living wool rug',(4.542,8.291,9.154,12.213,.020,.033),rug_weave,.011)
box('Cloud recessed base seal',(4.642,5.507,9.382,11.81,.031,.075),rug_weave,.012)
box('Cloud chaise base seal',(5.503,6.245,11.294,12.011,.031,.076),rug_weave,.012)
box('Cloud main upholstered base',(4.588,5.541,9.338,11.863,.051,.295),fabric,.090)
box('Cloud chaise upholstered base',(4.813,6.318,11.237,12.087,.051,.283),fabric,.088)
for y in [9.852,10.573]:
    upholstered_cushion('Soft sofa seat',5.126,y,.345,(.431,.376,.112),fabric)
    seat_welt('Sofa sewn seat welt',5.126,y,.342,.430,.375)
for y in [9.796,10.558,11.577]:
    upholstered_cushion('Soft sofa back',4.735,y,.559,(.214,.408,.291),fabric,-.16)
upholstered_cushion('Soft sofa chaise mattress',5.487,11.658,.355,(.843,.424,.113),fabric)
seat_welt('Chaise sewn seat welt',5.487,11.658,.352,.842,.423)
box('Sofa hidden fabric toe shadow',(4.655,5.498,9.403,11.831,.027,.058),rug_weave,.008)
upholstered_cushion('Soft sofa north arm',5.003,9.445,.435,(.445,.157,.243),fabric)
upholstered_cushion('Living fog-blue scatter cushion',5.034,10.478,.585,(.118,.231,.222),fog_blue,-.27,.19)
upholstered_cushion('Living light blue scatter cushion',5.060,11.717,.529,(.128,.222,.177),fog_light,-.21,-.21)
upholstered_cushion('Living warm linen cushion',5.013,9.873,.569,(.117,.207,.200),soft_white,-.19,.09)
# A compact La-Z-Boy-size recliner angles toward the TV at the north end of the seating group.
recliner_x,recliner_y,recliner_angle=7.52,9.586,math.radians(29)
recliner_pivot=point(recliner_x,recliner_y,0)
recliner_rotation=Matrix.Translation(recliner_pivot) @ Matrix.Rotation(-recliner_angle,4,'Z') @ Matrix.Translation(-recliner_pivot)
recliner_start=set(bpy.data.objects)
box('Recliner inset floor skirt',(7.178,7.86,9.209,9.952,.031,.085),dark,.015)
box('Recliner hidden support frame',(7.124,7.916,9.172,10.000,.070,.296),recliner_fabric,.079)
upholstered_cushion('Recliner full seat',7.588,9.586,.423,(.391,.344,.142),recliner_fabric)
upholstered_cushion('Recliner lumbar section',7.175,9.586,.661,(.189,.385,.246),recliner_fabric,-.18)
upholstered_cushion('Recliner pillow headrest',7.125,9.586,.922,(.171,.395,.208),recliner_fabric,-.27)
for y in [9.188,9.984]:
    upholstered_cushion('Recliner padded arm',7.513,y,.544,(.421,.115,.126),recliner_fabric)
upholstered_cushion('Recliner stowed footrest',7.934,9.586,.262,(.091,.353,.135),recliner_fabric,-.04)
seat_welt('Recliner seat upholstery seam',7.588,9.586,.428,.392,.344)
box('Recliner side lever',(7.597,7.722,10.082,10.119,.324,.375),dark,.009)
bpy.context.view_layer.update()
for obj in set(bpy.data.objects)-recliner_start:
    obj.matrix_world=recliner_rotation @ obj.matrix_world

if west:
    # Mirror only the seating, keeping the chaise on the terrace end. Leave both doorways clear.
    bpy.context.view_layer.update()
    for obj in set(bpy.data.objects)-seating_start:
        recliner=obj.name.startswith('Recliner')
        mirror=Matrix.Diagonal((-1,1,1,1))
        mirror.translation=Vector(((13.29 if recliner else 13.65)-2*6.425,-.062 if recliner else -.115,0))
        obj.matrix_world=mirror @ obj.matrix_world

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
if west:
    # Preserve both structural returns and the lintel. Hinge the bedroom door at the
    # south jamb, opening into the bedroom clear of the bath door and wardrobe.
    for obj in list(bpy.data.objects):
        if obj.name.startswith(('Door_MasterBedroom_East','Finished door head MasterBedroom_East')) and not obj.get('wall'):
            bpy.data.objects.remove(obj,do_unlink=True)
    master_hinge=group('MasterHiddenDoorHinge',bpy.data.objects['Doors'])
    master_hinge.location=point(4.007,9.208,0)
    master_hinge['openAngleDegrees']=90
    use_pivot(box('Master flush inward leaf',(4.007,4.057,8.289,9.208,.03,2.162),ivory,.002),master_hinge)
    use_pivot(box('Master flush edge pull',(4.057,4.059,8.305,8.321,.866,1.162),dark,.001),master_hinge)
    use_pivot(box('Master inner privacy lever',(3.958,4.007,8.358,8.485,1.01,1.032),silver,.003),master_hinge)
    for y1,y2 in [(8.07,8.284),(9.214,9.26)]:
        reparent(box('Master flush jamb',(3.912,4.057,y1,y2,.02,2.167),ivory,.002),facade)
    for y1,y2 in [(8.24,8.284),(9.214,9.26)]:
        reparent(box('Master return lining',(3.8,3.912,y1,y2,.02,2.167),ivory,.002),facade)
    reparent(box('Master door lining head',(3.80,4.007,8.24,9.26,2.167,2.20),ivory,.001),facade)
    for y1,y2 in [(8.07,8.284),(8.289,9.208),(9.214,9.26)]:
        reparent(box('Master flush transom',(3.986,4.057,y1,y2,2.167,2.79),ivory,.002),facade)

    # The same face runs through the door, the display and a narrow timber return at the window.
    for y1,y2,mat in [(9.26,10.198,ivory),(10.203,11.142,ivory),(11.147,12.086,ivory),(12.091,12.41,pale_oak)]:
        reparent(box('West media wall panel',(4.02,4.057,y1,y2,.019,2.79),mat,.002),facade)
    reparent(box('West media door head continuation',(4.056,4.058,9.215,12.086,2.163,2.166),silver,0),facade)
    for y in [9.211,10.2,11.144,12.088]:
        reparent(box('West media shadow seam',(4.031,4.054,y-.002,y+.002,2.168 if y<9.26 else .02,2.79),shadow_joint,0),facade)
    box('West TV concealed mounting rail',(4.057,4.101,10.125,11.224,1.028,1.422),dark)
    box('West TV recessed display',(4.101,4.162,9.742,11.6,.721,1.791),shadow_joint,.014)
    box('West TV glass',(4.162,4.17,9.759,11.583,.738,1.774),screen_mat,.007)
    box('West media floating oak carcass',(4.057,4.414,9.368,12.035,.195,.475),pale_oak,.008)
    for i in range(4):
        y=9.374+i*.664
        box('West media mist-blue drawer',(4.414,4.437,y,y+.658,.199,.461),fog_lacquer,.004)
    box('West media stone shelf',(4.057,4.443,9.36,12.043,.475,.499),bone,.006)
    box('West media indirect light',(4.108,4.125,9.42,11.98,.185,.195),light,.002)
    box('West media display books',(4.174,4.342,11.69,11.939,.499,.560),paper,.005)
    cylinder('West media ceramic vase',4.255,9.569,.59,.071,.182,ceramic_blue)
    cylinder('West media ceramic neck',4.255,9.569,.705,.034,.048,ceramic_blue)
    # Shallow storage and framed art now form the backdrop to the sofa.
    # No doors trapped behind the sofa. Fixed low panels, art in the middle and closed overhead bays.
    reparent(box('East linen cabinet body',(9.292,9.685,9.38,12.408,.024,2.79),pale_oak),facade)
    for y1,y2 in [(9.38,9.785),(9.791,11.665),(11.671,12.408)]:
        reparent(box('East fixed sofa back panel',(9.27,9.292,y1,y2,.024,1.02),ivory,.002),facade)
        mat=ivory if y1==9.791 else pale_oak
        reparent(box('East gallery backing',(9.27,9.292,y1,y2,1.024,2.113),mat,.002),facade)
    for i in range(5):
        y=9.383+i*.605
        reparent(box('East seasonal lift doors',(9.27,9.292,y,y+.6,2.12,2.785),ivory,.002),facade)
    reparent(box('East display shadow line',(9.261,9.271,9.385,12.402,2.113,2.12),dark,.001),facade)
    bpy.context.view_layer.update()
    for obj in bpy.data.objects:
        if obj.name.startswith('Living art'):
            rot=Matrix.Translation(point(9.27,10.822,0)) @ Matrix.Rotation(math.pi,4,'Z')
            obj.matrix_world=rot @ Matrix.Translation(-point(4.028,10.524,0)) @ obj.matrix_world
        if obj.name.startswith('Lounge '):
            obj.location+=Vector((.365,-2.427,0))
else:
    box('Media niche timber display books',(9.352,9.451,11.991,12.145,.550,.615),paper,.003)
    cylinder('Media niche short vessel',9.404,9.644,.615,.057,.134,ceramic_blue)

# A fitted entry cabinet puts a solid face and an oak drop niche at the front door.
box('Entry storage body',(9.643,10.630,entry_face+.026,6.478,.188,2.416),pale_oak,.008)
cut_box(bpy.data.objects['Entry storage body'],(9.675,10.599,entry_face+.017,6.450,.936,1.368))
box('Entry oak drop tray shelf',(9.666,10.608,entry_face+.003,6.455,.910,.943),pale_oak,.010)
for x1,x2 in [(9.646,10.132),(10.140,10.627)]:
    box('Entry flush shoe doors',(x1,x2,entry_face,entry_face+.028,.199,.906),ivory,.004)
    box('Entry flush upper doors',(x1,x2,entry_face,entry_face+.028,1.374,2.425),ivory,.004)
reparent(box('Entry flush top return',(9.643,10.63,entry_face,6.478,2.426,2.79),ivory),facade)
box('Entry recessed shoe plinth',(9.659,10.615,6.269,6.475,.028,.193),dark,.004)
box('Entry niche concealed diffuser',(9.690,10.589,6.148,6.160,1.360,1.370),light,.003)
box('Entry key tray',(9.778,10.096,6.180,6.379,.944,.964),fog_light,.013)
cylinder('Entry glazed vase',10.452,6.258,1.043,.068,.198,ceramic_blue)
for x,y in [(10.427,6.248),(10.457,6.278),(10.485,6.263)]:
    cylinder('Entry foliage stem',x,y,1.176,.004,.223,slate)
    upholstery('Entry simple foliage',x+.026,y,1.254,(.038,.016,.023),.22,.3,slate)

for y,h in [(1.238,.17),(1.421,.205),(1.594,.132)]:
    cylinder('Kitchen stoneware jar',8.999,y,.914+h/2,.054,h,ceramic_blue if y==1.421 else ceramic)
    cylinder('Kitchen oak jar lid',8.999,y,.918+h,.055,.012,dining_oak)
cylinder('Kitchen quiet soap pump',8.38,.332,.980,.031,.133,ceramic_blue)
box('Kitchen folded linen',(7.08,7.26,2.905,3.181,.913,.943),soft_white,.010)
box('Dining shallow place mat',(7.622,7.998,7.795,8.081,.758,.764),soft_white,.012)
cylinder('Dining matte dish',7.81,7.929,.775,.095,.022,paper)

for label,x,y,z in [('North guest',1.220,2.096,.48)]:
    cylinder(label+' ceramic lamp base',x,y,z+.046,.059,.092,ceramic_blue)
    cylinder(label+' linen bedside shade',x,y,z+.158,.090,.166,opal)
    cylinder(label+' bedside diffuser',x,y,z+.078,.078,.008,light)
box('Master dressing softly woven rug',(.594,3.153,9.624,11.952,.019,.032),rug_weave,.014)
box('Master bath folded blue towel',(2.910,3.092,7.894,7.985,.851,.886),fog_light,.010)
cylinder('Guest vanity soap ceramic',3.535,6.226,.920,.045,.124,ceramic_blue)
box('Guest vanity hand towel',(3.416,3.655,5.938,6.128,.861,.897),fog_light,.013)
# Compact camping furniture with folding frames and an aluminum slat table.
for y in [13.940+i*.069 for i in range(9)]:
    box('Terrace camping table aluminum slat',(6.948,7.948,y,y+.061,.626,.651),outdoor_metal,.006)
for x in [7.006,7.888]:
    tube_between('Projected camping table X-leg',(x,13.942,.048),(x,14.552,.611),.017,outdoor_metal)
    tube_between('Projected camping table X-leg',(x,14.552,.048),(x,13.942,.611),.017,outdoor_metal)
for y in [13.949,14.544]:
    tube_between('Camping table lower bar',(7.006,y,.063),(7.887,y,.063),.013,outdoor_metal)
for cx,facing in [(6.380,1),(8.518,-1)]:
    front=cx+facing*.304
    rear=cx-facing*.268
    back=cx-facing*.329
    for y in [14.011,14.481]:
        tube_between('Camping chair folding outer tube',(front,y,.064),(rear,y,.451),.015,outdoor_metal)
        tube_between('Camping chair rear support',(rear,y,.065),(front,y,.437),.015,outdoor_metal)
        tube_between('Camping chair angled back tube',(rear,y,.410),(back,y,.913),.013,outdoor_metal)
        tube_between('Camping chair arm',(back,y,.620),(front,y,.598),.012,outdoor_metal)
    box('Camping chair blue outdoor seat',(cx-.241,cx+.274,14.022,14.468,.416,.451),outdoor_canvas,.012)
    # Roll the back fabric slightly toward the chair, preserving the folding silhouette.
    panel=box('Camping chair blue back sling',(back-.019,back+.019,14.025,14.465,.505,.898),outdoor_canvas,.009)
    panel.rotation_euler.y=-facing*.123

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
box('Island silver pendant blade',(6.15,7.84,7.732,7.775,2.123,2.171),silver,.009)
box('Island pendant light',(6.20,7.79,7.74,7.767,2.114,2.124),light,.004)
for x in [6.26,7.71]:
    cylinder('Pendant suspension',x,7.754,2.477,.004,.617,silver)
# One coordinated move preserves the relationship of all six chairs to the island.
for obj in bpy.data.objects:
    if obj.name.startswith(('Island ','Dining matte dish','Dining shallow place mat',
                            'Dining outer inset','Attached lower dining','Pendant suspension')):
        obj.location.y+=.34

# A small olive branch in a fluted earthenware vase, off the main cutting area.
olive=material('Soft olive leaves','58684C',.72)
sage=material('New foliage','849267',.71)
for label,z,r,d in [('base',.957,.077,.064),('body',1.036,.091,.101),('neck',1.097,.047,.048)]:
    cylinder('Island stoneware '+label,5.551,7.090,z,r,d,ceramic_blue)
for i,(dx,dy,h) in enumerate([(-.13,-.033,.37),(.15,.064,.258),(.027,-.1,.443)]):
    tube_between('Olive stem',(5.551,7.09,1.115),(5.551+dx,7.09+dy,1.115+h),.0035,walnut)
    for j in range(6):
        t=.39+j*.112
        a=j*2.38+i
        p=point(5.551+dx*t,7.09+dy*t,1.115+h*t)
        axis=Vector((math.cos(a)*.082,math.sin(a)*.082,.044))
        tangent=Vector((-math.sin(a)*.017,math.cos(a)*.017,0))
        mesh=bpy.data.meshes.new('Olive foliage')
        mesh.from_pydata([p,p+axis*.5+tangent,p+axis*.5+Vector((0,0,.009)),p+axis*.5-tangent,p+axis],[],
                         [(0,1,2),(0,2,3),(1,4,2),(2,4,3)])
        obj=bpy.data.objects.new('Olive leaf',mesh)
        bpy.context.collection.objects.link(obj)
        attach(obj,'Olive leaf',olive if j%2 else sage)
for y in [7.593,7.149]:
    if y<7.4:
        box('Dining second linen mat',(7.622,7.998,y-.137,y+.137,.758,.764),soft_white,.012)
        cylinder('Dining second dish',7.81,y,.775,.095,.022,paper)
    cylinder('Dining shallow bowl',7.81,y,.8,.065,.026,ceramic_blue)
    for x in [7.94,7.948]:
        tube_between('Walnut chopstick',(x,y-.1,.77),(x,y+.10,.77),.0024,walnut)
# Quiet indirect lighting with serviceable trims. Recessed lights in the visualization only.
for x,y in [(4.76,7.3),(4.76,9.18),(4.76,10.75),(4.76,11.87),
            (8.61,9.18),(8.61,10.75),(8.61,11.87),(8.6,6.06),(5.3,5.93)]:
    cylinder('Small ceiling flange',x,y,2.791,.045,.014,dark)
    cylinder('Dimmable pin light',x,y,2.783,.033,.005,light)
# Hide whole luminaires in the viewer, including caps, supports and cables.
# Geometry visibility is independent of the scene's daylight and fill lighting.
fixture_names=('Lounge floor lamp','Lounge linen lamp','Master reading halo','Master bronze shade rim',
               'Master sconce return','North guest ceramic lamp','North guest linen bedside shade',
               'Island silver pendant','Pendant suspension','Small ceiling flange','SE pendant ')
for obj in bpy.data.objects:
    if obj.type=='MESH' and (obj.active_material in (light,opal) or obj.name.startswith(fixture_names)):
        obj['lightFixture']=True

# The viewer and both cutaways isolate the very same cabinets, without sectioning the mesh.
for obj in bpy.data.objects:
    if not west and obj.name.startswith('COLMO '):
        continue
    if obj.name.startswith(('Utility North','Utility South','Utility adjustable','Utility rear','Utility recessed',
                    'Utility labelled','Utility rolling','Utility luggage','Utility shelf','Utility top over','Utility tool',
                    'Utility cleaning','Utility floor','Utility high','Utility drawer','Utility trunk','Utility twin',
                    'Utility oak','Utility pull-out','Utility bin','Utility bottle','Utility refill','Utility wash light',
                    'COLMO washer','COLMO dryer','Laundry stacking','Laundry bridge','Floor_Housekeeping')):
        obj['utilityDisplay']=True
scene['bedsideScreen']='Short fluted bedside divider, top 1.51 m. Check anchoring and fit on site.'
scene['storageLayout']='Full depth rear functions and two 268 mm deep side runs with closed lower and upper sections.'
scene['islandShiftNorthM']=.34
scene['scheme']='Italian minimalism with a mineral greige base, pale oak and sea-salt blue cabinetry accents'
scene['kitchenNorthWindow']='Confirmed by owner; opening width and sill height are provisional'
scene['masterSouthWindow']='Original plan span; model sill 650 mm and frame division provisional'
scene['layout']=layout
scene['laundryLocation']=('Central utility bay, stacked dryer over washer. Verify kit, drainage, power and ventilation.' if west
                          else 'Two COLMO front-loaders with a center drawer stack. Verify appliance tolerances and plumbing.')
scene['kitchenAppliances']='COLMO CRBUS521-C3 cross-door size reference and JSQ30-CSE316-HS1 wall-mounted gas heater concept'
scene['doorFrameHeightM']=2.35
scene['partitionChange']='+420 mm east, conceptual and subject to wall verification'
scene['surveyed']=False
scene['westDeskLengthM']=desk_y2-desk_y1
scene['wrapFinish']='Continuous pale oak facing and aligned stone counters, intact bearing wall'
scene['islandHeightM']=.925
scene['diningWingHeightM']=.758
scene['bathRecessM']=bath_old_x-bath_new_x
scene['masterBathSouthDoorShiftM']=master_entry_x1-1.62
scene['masterBathFixtures']='South-facing compact toilet on the north wall, shallow basin offset on east wall; waste outlet unconfirmed'
scene['entryFacade']='One flush facade including the utility door and the curved entry return'
scene['reclinerExtendedReferenceM']=1.65
scene['studyDoorClearM']=round(5.459-4.542,2)
scene['kitchenDoorClearM']=round(8.593-7.474,2)
scene['kitchenParking']='Stack at the dining side of the existing right return, before the entry jamb'
draft='--draft' in args
render_only=next((arg.split('=',1)[1].split(',') for arg in args if arg.startswith('--view=')),None)
render_selected=next((arg.split('=',1)[1].split(',') for arg in args if arg.startswith('--render=')),None)
bpy.context.preferences.filepaths.save_version=0
if not draft and not render_only:
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(filepath=str(OUT/(layout+'-raw.glb')),export_format='GLB',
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
    for stop,pos,gain in zip(ramp.color_ramp.elements,[.20,.77],[.70,1.25]):
        stop.position = pos
        stop.color = (*(min(channel*gain,1) for channel in base[:3]),1)
    links.new(coord.outputs['Object'],scale.inputs[0])
    links.new(scale.outputs[0],grain.inputs['Vector'])
    links.new(grain.outputs['Fac'],ramp.inputs[0])
    links.new(ramp.outputs['Color'],shader.inputs['Base Color'])


for wood in [oak,walnut,bpy.data.materials['Wrap | white oak'],bpy.data.materials['Wrap | pale oak']]:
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


for cloth in [fabric,fog_blue,fog_light,soft_white,rug_weave,recliner_fabric,outdoor_canvas,sage_linen,oat,blue_felt,flax,cinnamon]:
    microtexture(cloth,225,.0015)
for finish in [bone,bath_tile,wet_tile,plaster]:
    microtexture(finish,72,.0008)
if not draft and not render_only:
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/('home-21101-'+layout+'.blend')))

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
warm=(1,.929,.832)
area('North kitchen daylight',(8.03,-.18,1.611),(8.07,2.8,.82),220,1.78,1.22,day)
area('North office daylight',(5.39,1.12,1.68),(5.39,3,.75),270,1.8,.96,day)
area('South daylight',(6.9,12.86,1.78),(6.7,8.6,.9),570,4.1,1.85,day)
area('Master daylight',(2.01,12.79,1.56),(2.21,10.00,.8),230,2.15,1.5,day)
area('Office ceiling wash',(5.18,3.1,2.70),(5.18,3.3,.64),66,1.1,1.7,warm)
area('Kitchen ceiling wash',(7.9,2.68,2.73),(7.85,2.65,0),104,1.6,3.0,warm)
area('Dining fill',(6.99,6.62,2.73),(6.93,6.6,.6),140,2.75,2.5,warm)
area('Living fill',(6.55,10.05,2.73),(6.95,10.05,.6),49,2.8,2.15,warm)
area('Laundry cabinet wash',(4.95,7.05,2.68),(3.75,7.30,.90),75,1.18,1.45,warm)
area('Utility ceiling fill',(10.04,7.43,2.68),(10.40,7.18,.9),24,.66,.88,warm)
area('Utility front bounce',(9.564,7.43,1.97),(10.38,7.45,.98),22,.16,.79,warm)
area('Island preparation light',(6.92,7.4,2.086),(6.98,7.4,.78),37,1.38,.14,warm)
area('Evening dining cove',(5.12,7.19,2.66),(3.81,7.33,1.65),22,.14,1.12,warm)
area('Master bath ceiling fill',(1.68,7.30,2.69),(1.56,7.00,.65),104,1.4,.93,warm)
area('Master bath right-side fill',(2.71,7.31,2.69),(2.60,7.04,.65),70,.95,.75,warm)
area('Common bath ceiling fill',(1.82,5.50,2.66),(1.68,5.66,.70),94,1.36,1.10,warm)
area('Master dressing soft fill',(1.36,9.12,2.64),(1.31,8.39,1.23),54,.86,.73,warm)
area('Guest washbasin alcove',(3.37,5.41,2.67),(3.33,6.13,.63),57,.65,.70,warm)
area('Entry wall wash',(10.33,5.57,2.67),(10.23,6.36,1.17),64,.68,.68,warm)
area('North guest daylight',(2.55,1.153,1.56),(2.40,3.60,.80),140,1.52,1.10,day)
area('North guest ceiling bounce',(2.60,2.61,2.70),(2.19,3.40,.72),67,1.45,1.61,warm)
area('South guest daylight',(11.28,12.08,1.29),(11.08,10.12,.70),173,1.65,1.35,day)
area('South guest ceiling bounce',(11.23,9.94,2.68),(11.19,10.48,.70),62,1.34,1.40,warm)
if west:
    area('Warm lounge lamp',(4.705,12.079,1.362),(4.74,11.68,.66),14,.14,.12,(1,.88,.76))
    area('Media soft wash',(4.59,10.73,2.68),(4.05,10.74,.76),42,.25,2.18,warm)
    area('East gallery lighting',(8.73,10.78,2.67),(9.28,10.78,1.43),28,.26,1.62,warm)
    area('Sideboard countertop wash',(3.706,7.30,1.337),(3.762,7.30,.95),8,.06,1.31,warm)
else:
    area('Warm lounge lamp',(4.34,9.67,1.362),(4.53,10.20,.66),18,.14,.12,(1,.88,.76))
    area('Media warm niche wash',(9.37,10.91,1.93),(9.15,10.91,.91),23,2.20,.16,warm)
area('Master headboard glow',(.318,10.731,1.276),(.195,10.73,1.816),14,.09,2.74,(1,.79,.588))
area('Master bedside wash',(.366,11.948,1.045),(.432,11.94,.492),3,.114,.10,(1,.81,.642))
area('Master bedside screen glow',(.407,9.53,1.04),(.623,9.391,.594),3,.134,.115,(1,.83,.645))
area('Master picture wash',(.818,10.73,2.582),(.247,10.73,1.773),16,.18,1.12,(1,.902,.792))
area('SE bedside shade light',(10.096,11.444,1.026),(10.095,11.50,.49),5,.166,.146,(1,.813,.62))
area('North guest reading light',(1.29,2.147,.774),(1.29,2.113,.479),3,.125,.145,(1,.868,.685))
area('Master fill',(2.65,9.7,2.73),(2.03,10.83,.75),86,1.95,1.55,warm)
area('Terrace soft sky',(7.56,17.96,5.72),(7.59,13.08,.35),740,7.6,5.2,day)
bpy.ops.object.light_add(type='SUN',rotation=(math.radians(32),math.radians(-26),math.radians(-30)))
terrace_sun=bpy.context.object
terrace_sun.name='Terrace sunlight'
terrace_sun.data.energy=0
terrace_sun.data.angle=math.radians(7)
terrace_sun.data.color=(1,.95,.88)
scene.world.use_nodes=True
world=scene.world.node_tree.nodes['Background']
world.inputs[0].default_value=(.79,.85,.94,1)
world.inputs[1].default_value=.48
scene.render.engine='CYCLES'
scene.cycles.samples=38 if not draft else 9
scene.render.use_persistent_data=True
scene.cycles.use_denoising=True
scene.cycles.adaptive_threshold=.034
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
scene.view_settings.exposure=-.54
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.resolution_x=1800
scene.render.resolution_y=1125
scene.render.resolution_percentage=48 if draft else 100
views={
    '01-island-and-doors':((4.84,10.36,1.65),(6.94,6.34,1.08),22),
    '02-office':((6.20,4.405,1.65),(5.27,2.00,.94),18),
    '03-master-bedroom':((3.112,8.661,1.51),(1.30,10.862,1.061),19),
    '28-bedside-screen':((2.55,8.636,1.417),(.741,9.668,1.056),21),
    '04-kitchen-door-closed':((6.05,8.20,1.60),(6.67,4.62,1.23),26),
    '05-kitchen-north-window':((7.38,2.71,1.63),(8.37,.44,1.42),17),
    '06-laundry':((5.172,7.41,1.44),(3.93,7.30,1.22),16),
    '07-tv-hidden-door':((5.53,9.54,1.61),(9.27,9.24,1.22),17),
    '08-tv-hidden-door-open':((5.31,10.85,1.59),(9.34,9.96,1.18),23),
    '09-laundry-detail':((5.49,7.87,1.13),(4.01,7.29,.55),19),
    '10-utility-store':((9.59,7.72,1.51),(10.60,7.45,1.13),16),
    '11-master-bath':((2.55,8.03,1.58),(2.03,6.89,.89),14),
    '12-wall-wrap':((5.90,7.55,1.61),(6.91,4.63,1.26),22),
    '13-guest-vanity':((3.465,5.030,1.54),(3.29,6.12,.944),16),
    '15-living-room':((8.80,8.79,1.73),(6.47,10.73,1.02),16),
    '16-north-guest':((3.58,4.51,1.46),(1.88,3.006,1.09),19),
    '17-southeast-guest':((12.484,9.249,1.463),(10.39,10.695,1.112),20),
    '18-south-terrace':((11.61,14.59,1.63),(6.79,13.97,.88),21),
    '19-entrance':((9.70,4.76,1.47),(9.84,6.14,1.29),13),
    '20-whole-home':((13.6,22.5,25.0),(6.40,7.79,.50),20),
    '21-master-dressing':((3.092,9.275,1.55),(1.39,8.62,1.12),17),
    '22-common-bath':((2.631,5.125,1.56),(1.63,5.66,.89),15),
    '23-master-door':((1.763,9.959,1.52),(2.395,8.147,1.149),20),
    '24-north-guest-doorway':((3.50,4.04,1.56),(3.36,5.84,1.29),15),
    '25-master-dressing-open':((1.282,9.676,1.52),(1.396,8.425,1.179),21),
    '26-guest-vanity-open':((3.12,5.14,1.54),(3.25,6.12,1.30),15),
    '14-master-bath-plan':((1.71,7.28,7.0),(1.71,7.28,0),16),
    '27-kitchen-appliances':((7.96,5.25,1.55),(8.04,2.42,1.26),14),
}
if west:
    views.update({
        '01-island-and-doors':((5.19,10.43,1.62),(6.69,6.2,1.07),22),
        '06-laundry':((5.51,7.53,1.32),(3.91,7.30,1.221),19),
        '07-tv-hidden-door':((8.89,9.41,1.63),(4.05,9.55,1.28),26),
        '08-tv-hidden-door-open':((8.89,9.41,1.63),(4.05,9.55,1.28),26),
        '09-laundry-detail':((8.356,7.47,1.22),(9.97,7.47,1.12),18),
        '10-utility-store':((9.52,7.44,1.22),(10.4,7.44,1.22),15),
        '15-living-room':((6.91,7.47,1.652),(6.72,10.899,1.046),16),
    })

# These views are identical for both layouts. Render the store as a cutaway by
# hiding the enclosing shell; its cabinetry and appliances stay at actual model coordinates.
views['10-utility-store']=((8.30,7.43,1.26),(10.1,7.43,1.26),15)
comparison={
    'compare-living':((6.86,7.72,1.63),(6.774,10.90,1.00),15),
    'compare-westwall':((8.90,9.56,1.62),(4.06,9.50,1.27),25),
    'compare-eastwall':((4.78,9.71,1.64),(9.27,9.43,1.25),23),
    'compare-store':((8.04,7.43,2.94),(10.00,7.43,1.14),21.5),
    'compare-dining':((6.51,10.71,1.61),(6.65,5.38,1.143),17),
}
views={**comparison,**views}
def swing_about(obj, pivot, angle):
    obj.matrix_world = Matrix.Translation(pivot) @ Matrix.Rotation(angle,4,'Z') @ Matrix.Translation(-pivot) @ obj.matrix_world


master_door_closed_matrices=[(part,part.matrix_world.copy()) for part in master_door_parts]
hidden_leaf_closed=hidden_leaf.matrix_world.copy()
for name,(location,target,lens) in views.items():
    if (render_only or render_selected) and name not in (render_only or render_selected):
        continue
    for part,matrix in master_door_closed_matrices:
        part.matrix_world=matrix
    hidden_leaf.matrix_world=hidden_leaf_closed
    if west:
        master_hinge.rotation_euler.z=math.radians(master_hinge['openAngleDegrees']) if name=='08-tv-hidden-door-open' else 0
    opened=name=='10-utility-store' or (west and name=='09-laundry-detail')
    utility_hinge.location=point(tv_face+.039-utility_hinge['slideOutM']*opened,7.128-utility_hinge['slideNorthM']*opened,0)
    guest_door_pivot.rotation_euler.z=math.radians(-90) if name in ('16-north-guest','24-north-guest-doorway') else 0
    guest_mirror_pivot.rotation_euler.z=math.radians(-106) if name=='26-guest-vanity-open' else 0
    master_mirror_pivot.rotation_euler.z=math.radians(92) if name=='25-master-dressing-open' else 0
    if name=='23-master-door':
        for obj in master_door_parts:
            swing_about(obj,point(2.841,8.181,0),math.radians(78))
    if not west and name=='08-tv-hidden-door-open':
        swing_about(hidden_leaf,point(tv_face+.024,9.312,0),-math.pi/2)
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
            if obj.name.startswith(('Master bath moved outward door','Master bath bronze privacy lever','Proposed master bath door head',
                                     'Master bath lined head','Master shower upper sliding rail')):
                obj.hide_render=True
        cam.data.type='ORTHO'
        cam.data.ortho_scale=3.40
    elif name=='10-utility-store':
        cam.data.lens=lens
        cam.data.sensor_fit='VERTICAL'
    elif name=='20-whole-home':
        bpy.data.objects['Render ceiling'].hide_render=True
        cam.data.type='ORTHO'
        cam.data.ortho_scale=21.3
    else:
        bpy.data.objects['Render ceiling'].hide_render=False
        cam.data.lens=lens
    cam.data.clip_start=1.187 if name=='10-utility-store' else .05
    cam.rotation_euler=(point(*target)-cam.location).to_track_quat('-Z','Y').to_euler()
    if name=='14-master-bath-plan':
        cam.rotation_euler=(0,0,0)
    scene.camera=cam
    scene.render.resolution_x=1125 if name in ('06-laundry','09-laundry-detail','10-utility-store','11-master-bath','13-guest-vanity') else 1800
    scene.render.resolution_y=1540 if name=='20-whole-home' else 1125
    scene.cycles.samples=(48 if name in comparison else 32) if not draft else 9
    if name=='10-utility-store':
        scene.render.resolution_x=1140
        scene.render.resolution_y=1490
    if name=='compare-store':
        scene.render.resolution_x=1440
        scene.render.resolution_y=1440
    key=('west' if west else 'classic')
    filename=('compare-'+key+'-'+name[8:] if name in comparison else ('west-' if west else '')+name)
    scene.render.filepath=str(OUT/(filename+('-draft' if draft else '')+'.png'))
    hidden=[]
    if name in ('compare-store','10-utility-store'):
        for obj in bpy.data.objects:
            if obj.type in ('MESH','CURVE') and not obj.hide_render:
                keep=obj.get('utilityDisplay')
                if not keep:
                    obj.hide_render=True
                    hidden.append(obj)
        # A neutral sweep behind the sections avoids showing unrelated rooms through the cut.
        scene.render.film_transparent=False
        world.inputs[0].default_value=(.89,.87,.84,1)
        world.inputs[1].default_value=.88
    bpy.ops.render.render(write_still=True)
    for obj in hidden:
        obj.hide_render=False
    if name=='14-master-bath-plan':
        for obj in bpy.data.objects:
            if obj.name.startswith(('Master bath moved outward door','Master bath bronze privacy lever','Proposed master bath door head',
                                    'Master bath lined head','Master shower upper sliding rail')):
                obj.hide_render=False


