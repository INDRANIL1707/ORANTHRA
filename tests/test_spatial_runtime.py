from __future__ import annotations

import pytest

from oranthra.presentation_admission import (
    AnchorMode, Fallback, InterlockState, OpticalQuality, OpticalStateReport,
    PresentationPlan, AdmissionStatus,
)
from oranthra.spatial_runtime import SpatialRuntime, SpatialSceneRegistration
from oranthra.spatial_sdk import (
    Handedness, LocalizationEstimate, ScaleStatus, SceneNode, SceneSnapshot,
    TrackingState, UpAxis,
)

I4=((1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1))
Z6=tuple(tuple(0.0 for _ in range(6)) for _ in range(6))


def scene():
    root=SceneNode("/World","/","Xform",I4)
    child=SceneNode("/World/Desk","/World","Xform",I4,{"semantic":"desk"})
    return SceneSnapshot("scene-1","stage.usda","source:scene",100,10,UpAxis.Y,Handedness.RIGHT,1.0,(root,child))


def pose(*,tracking=TrackingState.TRACKING,scale=ScaleStatus.METRIC,frame="world"):
    return LocalizationEstimate(
        "vins_fusion",110,10,frame,"camera",(0,0,0),(0,0,0,1),Z6,
        tracking,scale,"pose-cal-1","map-1",("camera:1","imu:1")
    )


def registration(frame="world"):
    return SpatialSceneRegistration(
        "reg-1",scene(),frame,"scene-cal-1",I4,Z6,0,None
    )


def test_registered_scene_target_is_bound_in_world_frame():
    runtime=SpatialRuntime()
    runtime.register_scene(registration())
    runtime.update_localization(pose())
    target=runtime.bind_target(
        target_id="desk-1",scene_path="/World/Desk",event_time_ns=110,
        timestamp_uncertainty_ns=10,source_event_ids=("gaze:1","vio:1"),now_ns=120,
    )
    assert target.target_id=="desk-1"
    assert target.world_frame_id=="world"
    assert target.calibration_refs==("scene-cal-1","pose-cal-1")
    assert target.translation_error_upper_bound_m==pytest.approx(0.0)


@pytest.mark.parametrize("tracking,scale",[
    (TrackingState.DEGRADED,ScaleStatus.METRIC),
    (TrackingState.TRACKING,ScaleStatus.UNOBSERVABLE),
])
def test_world_target_rejects_unqualified_tracking_or_unobservable_scale(tracking,scale):
    runtime=SpatialRuntime()
    runtime.register_scene(registration())
    runtime.update_localization(pose(tracking=tracking,scale=scale))
    with pytest.raises(RuntimeError):
        runtime.bind_target(
            target_id="desk-1",scene_path="/World/Desk",event_time_ns=110,
            timestamp_uncertainty_ns=10,source_event_ids=("gaze:1",),now_ns=120,
        )


def test_scene_and_pose_world_frames_must_match():
    runtime=SpatialRuntime()
    runtime.register_scene(registration("world-a"))
    runtime.update_localization(pose(frame="world-b"))
    with pytest.raises(RuntimeError,match="different world frames"):
        runtime.bind_target(
            target_id="desk-1",scene_path="/World/Desk",event_time_ns=110,
            timestamp_uncertainty_ns=10,source_event_ids=("gaze:1",),now_ns=120,
        )


def test_optical_presentation_is_still_separately_admitted():
    plan=PresentationPlan(
        "plan-1","intent-1",1,"content:desk",AnchorMode.WORLD_LOCKED,"world",
        100,1000,50,50,20,0.1,(Fallback.AUDIO,Fallback.DEFER),
    )
    optical=OpticalStateReport(
        "report-1","a"*64,("cal-1",),110,"clock-1",1,5,
        OpticalQuality.QUALIFIED,True,InterlockState.CLEAR,16_000_000,
        110,1,"world",0.01,"test",
    )
    result=SpatialRuntime.admit_presentation(plan,optical,now_ns=120)
    assert result.status is AdmissionStatus.ADMITTED_WORLD_LOCKED
