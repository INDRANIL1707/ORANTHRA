#!/usr/bin/env python3
"""Build an original ORANTHRA eyewear visor concept assembly from canonical JSON.

Nominal multi-body envelope only. Optical, sensor, PCB and battery geometry are
reservations, not vendor parts or a prescription. Not fit/DFM/FEA/optical validation.
"""
from __future__ import annotations
import json, hashlib
from pathlib import Path
import cadquery as cq
import trimesh

ROOT=Path(__file__).resolve().parents[2]
CFG=ROOT/"cad/parameters/eyewear_design.json"
OUT=ROOT/"cad/build/cadquery"
OUT.mkdir(parents=True,exist_ok=True)
D=json.loads(CFG.read_text(encoding="utf-8"))
f,l,t,h=D["front"],D["lens"],D["temple"],D["hinge"]
o,s,e,oe=D["optical_envelope"],D["sensor_placeholders"],D["electronics_placeholders"],D["optical_engine"]
parts=[]

def add(name,shape,color=(.12,.15,.19)):
    if shape is None or not shape.isValid() or not shape.Solids():
        raise RuntimeError(f"invalid CAD solid: {name}")
    parts.append((name,shape,color))

def box(name,dx,dy,dz,origin,radius=0.0,color=(.12,.15,.19)):
    obj=cq.Workplane("XY").box(dx,dy,dz,centered=(False,False,False)).translate(origin)
    if radius>0 and radius<min(dx,dy,dz)/2:
        try: obj=obj.edges().fillet(radius)
        except Exception: pass
    shape=obj.val(); add(name,shape,color); return shape

def cyl(name,radius,length,start,direction,color=(.12,.15,.19)):
    shape=cq.Solid.makeCylinder(radius,length,cq.Vector(*start),cq.Vector(*direction))
    add(name,shape,color); return shape

def ellipse_solid(name,cx,y0,cz,rx,rz,thickness,color=(.15,.18,.22)):
    shape=cq.Workplane("XZ",origin=(cx,y0,cz)).ellipse(rx,rz).extrude(thickness).val()
    add(name,shape,color); return shape

def ellipse_ring(name,cx,y0,cz,rx,rz,rim,thickness,color=(.10,.13,.17)):
    outer=cq.Workplane("XZ",origin=(cx,y0,cz)).ellipse(rx,rz).extrude(thickness+.2).val()
    inner=cq.Workplane("XZ",origin=(cx,y0+.1,cz)).ellipse(rx-rim,rz-rim).extrude(thickness+.4).val()
    shape=outer.cut(inner); add(name,shape,color); return shape

def temple_loft(sign):
    hinge_x=sign*(f["hinge_span"]/2-5)
    stations=[(4,4.6,5.4,0),(22,4.35,5,-.2),(62,4,4.7,-.5),
              (104,3.65,4.2,-1.8),(132,3.2,3.8,-3),(t["length"],2.7,3.2,-4.3)]
    wires=[]
    for y,rx,rz,zoff in stations:
        xoff=sign*(0 if y<60 else min(1.8,(y-60)*.025))
        wires.append(cq.Workplane("XZ",origin=(hinge_x-xoff,y,zoff)).ellipse(rx,rz).val())
    shape=cq.Solid.makeLoft(wires,ruled=False)
    add(f"temple_shell_{'L' if sign<0 else 'R'}",shape,(.10,.13,.17))
    return shape

# Coordinates: +X wearer left/right; +Y toward ear; +Z up; outside is -Y.
spacing=l["center_spacing"]
centres=(-spacing/2,spacing/2)
for side,x in zip(("L","R"),centres):
    ellipse_ring(f"front_rim_{side}",x,0,0,l["width"]/2,l["height"]/2,
                 f["rim_thickness"],f["rim_thickness"],(.11,.14,.18))
    ellipse_solid(f"lens_placeholder_{side}",x,1.1,0,
                  (l["width"]-2*l["edge_margin"])/2,
                  (l["height"]-2*l["edge_margin"])/2,l["thickness"],(.42,.72,.83))
    box(f"brow_boss_{side}",29,3.2,4,(x-14.5,-2.4,l["height"]/2-1.2),
        1.1,(.08,.11,.15))

for sign,side in ((-1,"L"),(1,"R")):
    x0=sign*(l["center_spacing"]/2+l["width"]/2-2)
    x1=sign*(f["hinge_span"]/2-5)
    box(f"front_hinge_endpiece_{side}",abs(x1-x0)+2,5,8.5,
        (min(x0,x1)-1,-1.7,-4.25),1.3,(.10,.13,.17))

box("bridge_core",f["bridge_width"],4.2,f["bridge_height"],
    (-f["bridge_width"]/2,-1.8,-f["bridge_height"]/2),1.7,(.09,.12,.16))
for sign in (-1,1):
    cyl(f"nose_pad_stalk_{sign}",1.1,6,(sign*6.8,3,-4),(0,0,-1),(.13,.16,.20))
    pad=cq.Workplane("XY").ellipse(3.3,2.2).extrude(1.2).translate(
        (sign*9.2,8.2,-f["nose_pad_drop"]-7)).val()
    add(f"nose_pad_contact_{sign}",pad,(.32,.35,.38))

hx=f["hinge_span"]/2-5
for sign,side in ((-1,"L"),(1,"R")):
    x=sign*hx
    for idx,z in enumerate((-2.5,0,2.5)):
        cyl(f"hinge_knuckle_{side}_{idx+1}",h["barrel_radius"],1.9,
            (x,-1,z-.95),(0,0,1),(.08,.10,.14))
    cyl(f"hinge_pin_{side}",h["pin_radius"],8.5,(x,-1,-4.25),(0,0,1),(.55,.58,.61))
    cyl(f"hinge_outer_cap_{side}",h["barrel_radius"]*1.12,1.1,
        (x,-2.3,3.1),(0,0,1),(.16,.19,.23))
    cyl(f"hinge_pin_head_{side}",h["pin_radius"]*1.7,.8,
        (x,-2.6,-4.4),(0,0,1),(.45,.48,.50))

for sign in (-1,1): temple_loft(sign)

for sign,side in ((-1,"L"),(1,"R")):
    x=sign*hx
    box(f"pcb_reservation_{side}",e["pcb_width"],e["pcb_length"],1.2,
        (x-e["pcb_width"]/2,25,-.7),.35,(.12,.34,.58))
    box(f"battery_reservation_{side}",e["battery_width"],e["battery_length"],e["battery_height"],
        (x-e["battery_width"]/2,66,-e["battery_height"]/2),1.4,(.32,.48,.30))
    box(f"speaker_chamber_{side}",6,12,5,(x-3,113,-1),2.1,(.22,.25,.28))
    cyl(f"temple_audio_port_{side}",1.1,1,(x,119,4),(0,0,1),(.06,.07,.08))
    box(f"touch_surface_{side}",5,e["touch_surface_length"],.55,
        (x-2.5,83,4.3),.25,(.20,.25,.30))
    cyl(f"status_window_{side}",e["status_window_diameter"]/2,.8,
        (x,17,5.7),(0,0,1),(.18,.60,.80))

for idx,x in enumerate((-18,18)):
    cyl(f"world_camera_bezel_{idx}",s["outward_camera_diameter"]/2+.9,1.8,
        (x,-3,f["brow_height"]+3),(0,1,0),(.07,.09,.12))
    cyl(f"world_camera_aperture_{idx}",s["outward_camera_diameter"]/2,.7,
        (x,-3.4,f["brow_height"]+3),(0,1,0),(.02,.03,.04))
    cyl(f"eye_camera_bezel_{idx}",s["inward_camera_diameter"]/2+.7,1.8,
        (x,3,-l["height"]*.30),(0,1,0),(.07,.09,.12))
    cyl(f"eye_camera_aperture_{idx}",s["inward_camera_diameter"]/2,.7,
        (x,4,-l["height"]*.30),(0,1,0),(.02,.03,.04))

for sign,side in ((-1,"L"),(1,"R")):
    px=sign*(spacing/2+o["carrier_width"]/2-4)
    box(f"ode_source_pod_{side}",oe["pod_width"],oe["pod_depth"],oe["pod_height"],
        (px-oe["pod_width"]/2,2.5,5),1.4,(.14,.23,.34))
    cyl(f"ode_relay_barrel_{side}",e["status_window_diameter"]*1.7,oe["pod_depth"]*.65,
        (px-sign*oe["pod_depth"]*.35,5,7.5),(sign,0,0),(.20,.30,.42))
    cyl(f"ode_relay_aperture_{side}",2,.7,
        (px-sign*oe["pod_depth"]*.65,5,7.5),(sign,0,0),(.04,.05,.07))

for sign,side in ((-1,"L"),(1,"R")):
    box(f"waveguide_datum_{side}",18,.25,1.8,(sign*35-9,1.4,10),.2,(.20,.63,.78))
    for j in range(3):
        box(f"waveguide_alignment_mark_{side}_{j}",.8,.2,.8,
            (sign*35-8+j*7,1.6,10),.08,(.75,.55,.22))

for x in (-47,-39,39,47):
    cyl(f"front_microphone_{int(x)}",s["microphone_diameter"]/2,.8,
        (x,-2.8,-12),(0,1,0),(.025,.03,.04))

compound=cq.Compound.makeCompound([shape for _,shape,_ in parts])
if not compound.isValid(): raise RuntimeError("assembly compound invalid")
step=OUT/"oranthra_eyewear_visor_concept_A0.step"
stl=OUT/"oranthra_eyewear_visor_concept_A0.stl"
glb=OUT/"oranthra_eyewear_visor_concept_A0.glb"
cq.exporters.export(compound,str(step))
cq.exporters.export(compound,str(stl),tolerance=.08,angularTolerance=.12)

scene=trimesh.Scene()
for idx,(name,shape,rgb) in enumerate(parts):
    verts,tris=shape.tessellate(.08,.12)
    tm=trimesh.Trimesh(vertices=[(v.x,v.y,v.z) for v in verts],
        faces=[tuple(t) for t in tris],process=False)
    alpha=105 if "lens_placeholder" in name else (90 if "waveguide_datum" in name else 255)
    tm.visual.face_colors=tuple(int(max(0,min(1,c))*255) for c in rgb)+(alpha,)
    scene.add_geometry(tm,geom_name=name,node_name=f"{idx:03d}_{name}")
scene.export(str(glb))

# Independent B-rep round-trip validity check.
reloaded=cq.importers.importStep(str(step)).val()
solids=reloaded.Solids()
if not reloaded.isValid() or not solids or any(not sh.isValid() for sh in solids):
    raise RuntimeError("STEP re-import validity failure")
bb=reloaded.BoundingBox()
metrics={"design_id":D["design_id"],"maturity":D["maturity"],
 "coordinate_convention":{"x":"wearer-left/right","y":"front-to-ear positive","z":"up","unit":"mm"},
 "part_count":len(parts),"step_reimport_solid_count":len(solids),"face_count":sum(len(sh.Faces()) for sh in solids),
 "edge_count":sum(len(sh.Edges()) for sh in solids),"is_valid":reloaded.isValid(),
 "bbox_mm":{"size":[bb.xlen,bb.ylen,bb.zlen]},"volume_mm3":sum(sh.Volume() for sh in solids),
 "step_sha256":hashlib.sha256(step.read_bytes()).hexdigest(),
 "stl_sha256":hashlib.sha256(stl.read_bytes()).hexdigest(),
 "glb_sha256":hashlib.sha256(glb.read_bytes()).hexdigest(),
 "limitations":["Concept envelope only; no ergonomic fit, tolerance, structural, thermal, optical, EMC or manufacturing validation.",
 "Source/relay/coupler/sensor geometries are packaging reservations only."]}
(OUT/"cadquery_export_audit.json").write_text(json.dumps(metrics,indent=2)+"\n",encoding="utf-8")
(OUT/"cadquery_parts_manifest.json").write_text(json.dumps(
 {"parts":[{"name":n,"color":list(c)} for n,_,c in parts]},indent=2)+"\n",encoding="utf-8")
print(json.dumps(metrics,indent=2))
