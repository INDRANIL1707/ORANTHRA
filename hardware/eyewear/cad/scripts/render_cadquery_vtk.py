#!/usr/bin/env python3
"""Full-geometry VTK inspection renders from the CadQuery GLB; not Blender/Cycles."""
from pathlib import Path
import numpy as np
import trimesh
import vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray

ROOT=Path(__file__).resolve().parents[2]
GLB=ROOT/"cad/build/cadquery/oranthra_iware_concept_A0.glb"
OUT=ROOT/"cad/build/cadquery"
scene=trimesh.load(GLB,force="scene")
vertices_all=[]; actors=[]
for node in scene.graph.nodes_geometry:
    transform,name=scene.graph[node]
    geom=scene.geometry[name].copy(); geom.apply_transform(transform)
    vertices=np.asarray(geom.vertices,dtype=np.float64); faces=np.asarray(geom.faces,dtype=np.int64)
    if len(vertices)==0 or len(faces)==0: continue
    vertices_all.append(vertices)
    points=vtk.vtkPoints(); points.SetData(numpy_to_vtk(vertices,deep=True))
    cells=vtk.vtkCellArray(); offsets=np.arange(0,3*len(faces)+1,3,dtype=np.int64)
    cells.SetData(numpy_to_vtkIdTypeArray(offsets,deep=True),numpy_to_vtkIdTypeArray(faces.ravel(),deep=True))
    poly=vtk.vtkPolyData(); poly.SetPoints(points); poly.SetPolys(cells)
    normals=vtk.vtkPolyDataNormals(); normals.SetInputData(poly); normals.ConsistencyOn(); normals.AutoOrientNormalsOn(); normals.SplittingOff(); normals.Update()
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(normals.GetOutputPort()); mapper.ScalarVisibilityOff()
    actor=vtk.vtkActor(); actor.SetMapper(mapper)
    rgba=np.asarray(geom.visual.face_colors[0],dtype=float)/255 if hasattr(geom.visual,"face_colors") and len(geom.visual.face_colors) else np.array([.13,.17,.22,1.])
    prop=actor.GetProperty(); prop.SetColor(*rgba[:3])
    alpha=float(rgba[3])
    if "lens_placeholder" in name: alpha=.19; prop.SetColor(.20,.52,.65)
    elif "waveguide" in name or "datum" in name: alpha=.43
    prop.SetOpacity(alpha); prop.SetAmbient(.22); prop.SetDiffuse(.72); prop.SetSpecular(.22 if alpha>.8 else .08); prop.SetSpecularPower(28); prop.SetInterpolationToPhong()
    actors.append(actor)
allv=np.vstack(vertices_all); lo,hi=allv.min(0),allv.max(0); center=(lo+hi)/2; radius=float(np.linalg.norm(hi-lo)/2)
views={"hero":((1.28,-1.85,1.),(0,0,1)),"front":((0,-1,.05),(0,0,1)),
       "side":((1,-.18,.1),(0,0,1)),"top":((0,0,1),(0,1,0)),"rear":((0,1,.05),(0,0,1))}
for name,(direction,up) in views.items():
    renderer=vtk.vtkRenderer(); renderer.SetBackground(.965,.975,.988); renderer.SetBackground2(.82,.88,.94); renderer.GradientBackgroundOn()
    for actor in actors: renderer.AddActor(actor)
    cam=renderer.GetActiveCamera(); d=np.asarray(direction,dtype=float); d/=np.linalg.norm(d)
    cam.SetFocalPoint(*center); cam.SetPosition(*(center+d*radius*3.3)); cam.SetViewUp(*up)
    cam.ParallelProjectionOn(); cam.SetParallelScale(max(hi-lo)*.72)
    key=vtk.vtkLight(); key.SetLightTypeToSceneLight(); key.SetPosition(*(center+d*radius*2.4+np.array([radius*.7,-radius*.5,radius*.9]))); key.SetFocalPoint(*center); key.SetColor(1,.96,.90); key.SetIntensity(.85); renderer.AddLight(key)
    fill=vtk.vtkLight(); fill.SetLightTypeToSceneLight(); fill.SetPosition(*(center+np.array([-radius*1.5,-radius*1.5,radius*.3]))); fill.SetFocalPoint(*center); fill.SetColor(.78,.88,1); fill.SetIntensity(.42); renderer.AddLight(fill)
    window=vtk.vtkRenderWindow(); window.SetOffScreenRendering(1); window.SetSize(1800,1350); window.SetMultiSamples(8); window.AddRenderer(renderer); renderer.ResetCameraClippingRange(); window.Render()
    capture=vtk.vtkWindowToImageFilter(); capture.SetInput(window); capture.SetInputBufferTypeToRGBA(); capture.ReadFrontBufferOff(); capture.Update()
    writer=vtk.vtkPNGWriter(); writer.SetFileName(str(OUT/f"oranthra_iware_vtk_{name}.png")); writer.SetInputConnection(capture.GetOutputPort()); writer.Write(); window.Finalize()
print(f"Rendered {len(views)} review views from {len(actors)} component bodies.")
