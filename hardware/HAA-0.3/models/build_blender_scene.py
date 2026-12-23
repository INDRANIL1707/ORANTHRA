"""Blender scene assembly helper. Prepared for a Blender-enabled workstation; not run here."""
import argparse, sys
from pathlib import Path
import bpy
from mathutils import Vector

def main():
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",required=True)
    parser.add_argument("--output",required=True)
    args=parser.parse_args(argv)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.wm.stl_import(filepath=str(Path(args.input).resolve()))
    for obj in bpy.context.selected_objects:
        obj.name="ORANTHRA_HAA03_"+obj.name
    bpy.ops.object.camera_add(location=(0,-250,190))
    cam=bpy.context.object
    cam.rotation_euler=(Vector((0,-55,0))-cam.location).to_track_quat("-Z","Y").to_euler()
    bpy.context.scene.camera=cam
    bpy.ops.object.light_add(type="AREA",location=(0,-150,170))
    light=bpy.context.object; light.data.energy=1600; light.data.shape="DISK"; light.data.size=130
    bpy.context.scene.render.engine="CYCLES"; bpy.context.scene.cycles.samples=64
    bpy.context.scene.render.resolution_x=1600; bpy.context.scene.render.resolution_y=1000
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args.output).resolve()))

if __name__=="__main__": main()
