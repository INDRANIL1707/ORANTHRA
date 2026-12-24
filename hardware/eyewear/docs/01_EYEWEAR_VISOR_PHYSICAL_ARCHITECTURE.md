# ORANTHRA Eyewear Visor — Physical Product Architecture

**Product identity:** the ORANTHRA eyewear visor is Node A, the physical optical/spatial endpoint. ORANTHRA is the platform identity; NEXUS is preserved as historical architectural lineage. The visor is not a separate OS or intelligence product.

## 1. System boundary
The eyewear is Node A, the primary physical human-facing endpoint of a distributed human–world–compute environment. It is not the whole product. ORANTHRA preserves four deployment domains:

| Node | Physical domain | Main responsibilities |
|---|---|---|
| A | Eyewear: front chassis, lenses/guide, temples, hinges, bridge and embedded electronics | ODE output; OIS capture; local pose, timing and deterministic visual path; safe source gate |
| B | Body modules: wrist, forearm, ear or detachable acquisition pods | EEG/EOG/sEMG or other modality-specific acquisition, haptics and peripheral sensing |
| C | Compute reservoir: pocket/belt/docked host or workstation | Heavy inference, NIRA/IIPE, world state, memory, applications and orchestration |
| D | External ecosystem | PCs, phones, displays, machines, robots and permissioned service capabilities |

They are deployment domains, not four mandatory products. Compute may be redistributed only through measured workload contracts.

## 2. Node A subassemblies
1. Optical front: carriers, guide/combiner, prescription interface, surface protection, datum features.
2. Source/relay module: image source, driver, collimator, freeform/aspheric relay, polarization conditioning and thermal path.
3. OIS inward optics: eye cameras, illuminators, filters, baffles, mounts and calibration target/datum.
4. OIS outward optics: mono/stereo cameras, optional depth/proximity, IMU and ambient-light sensor.
5. Bridge/nose support: repeatable fit, adjustable pads and optical positioning stability.
6. Hinge/flex: knuckles, pin, hard stops, flex radius, connector/service route and cycle life.
7. Temples: sensor hub, local display/pose controller, power, memory, radio, audio and optional modest compute.
8. Thermal/power: driver/SoC/radio heat spreaders, PMIC, voltage domains, battery reservation, monitors and safe-off.
9. Audio/controls: microphones, speakers, physical/touch controls, status and haptics.
10. Service: connectors, module identity, sealing, repair and calibration revision.

The frame is a metrology structure. Camera-to-eye, guide-to-eye, source-to-guide, IMU-to-frame, hinge state, flex routing and thermal deformation share physical datums. A remount or thermal shift may invalidate dependent calibrations without invalidating unrelated channels.

## 3. ODE and OIS are separate optical engines
- ODE is the outgoing image-generation and transport system from source/driver through modulation, relay, coupling, guide, pupil expansion and eye-box.
- OIS is the incoming eye/world measurement system from eye-facing and world-facing optics through timestamped calibrated observations.
They share mechanical datums, timing, eye pose, temperature and calibration dependencies. They do not share one performance metric or one software responsibility.

## 4. Local critical path
Keep sensor capture/timestamps, IMU integration, short-horizon pose, deterministic display timing/late-latching, calibration validity lookup, watchdogs, thermal monitors and independent source-disable on Node A. Heavy perception, large models, long-horizon world models and memory may live on Node C. Node A must preserve local visual stabilization and safe source shutdown if Node C/network is absent.

No learned model may issue raw laser current, source drive, scan waveform or arbitrary phase values. It produces a typed semantic presentation request; the local provider and interlock determine whether a supported mode may run.

## 5. Sensor and model partition
- OIS: eye segmentation, pupil/corneal features, gaze vector/covariance, world camera, VIO/SLAM, exposure and time metadata.
- NIRA: modality-specific neural/somatic acquisition and reconstruction; EEG, EOG and sEMG are not interchangeable.
- IIPE: multimodal evidence fusion over gaze, scene, voice, gesture, movement, task and optional neural cues; supports NONE, ABSTAIN and disambiguation.
- SIE: world/body/eye/display frame transforms with covariance and validity.
- OS CommandAuthority: capability, risk, permission, commitment, confirmation and outcome verification.
Gaze indicates attention/referent, not intent. Neural output is evidence, not permission.

## 6. Timing and metrology
Each source retains native capture time, clock ID, epoch, sample/frame index, exposure semantics, clock mapping, uncertainty, arrival time and calibration ID. Do not replace sensor capture time with host receive time. Cross-domain transform records preserve source/destination frame, covariance, validity domain and invalidation triggers.

## 7. Product progression
- P0: rigid calibrated optical/electrical bench, external power/compute, source-disable, pupil stage and common trigger.
- P1: host-assisted monocular engineering mule with local deterministic control; heavy models and battery may remain external.
- P2: binocular spatial system only after P0/P1 optical, spatial, power, thermal, mass, comfort, safety and reliability gates close.

This is an engineering sequence, not approval of final specifications.