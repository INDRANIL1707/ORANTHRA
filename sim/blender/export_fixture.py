"""Blender-side metric fixture exporter; run with the target Blender Python interpreter."""
import json
from pathlib import Path
try:
    import bpy
except ImportError as exc:
    raise SystemExit("Run inside Blender's Python environment; Blender is not a pip dependency.") from exc
out=Path(bpy.path.abspath("//oranthra_usd_fixture.usda"))
# Keep coordinates in metres; Blender scenes often model units differently, so record scale explicitly.
scene=bpy.context.scene
manifest={"blender_version":bpy.app.version_string,"scene_name":scene.name,
          "unit_system":scene.unit_settings.system,"scale_length":scene.unit_settings.scale_length,
          "active_camera":scene.camera.name if scene.camera else None}
bpy.ops.wm.usd_export(filepath=str(out),selected_objects_only=False,export_materials=True)
Path(str(out)+".manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
print("USD fixture exported:",out)
print("Exporter feature coverage and units must be round-trip tested in the selected target engine.")
