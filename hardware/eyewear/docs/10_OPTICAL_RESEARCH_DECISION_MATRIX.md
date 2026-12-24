# ORANTHRA ODE — Optical Research Decision Matrix

**Status:** candidate selection framework; no source, substrate, coupler or prescription selected.

## Comparison unit

The optical chain is source/illumination → image modulation → relay/collimation → in-coupler → guided transport → pupil expansion/out-coupler → eye-box → eye. The functional roles remain separate even where a supplier integrates them.

## Candidate families

| Candidate | Strong contribution | Open issue | Programme role |
|---|---|---|---|
| Micro-OLED + relay + inspectable combiner | practical non-laser raster reference | eye-plane brightness after coupling, thermal and usable pupil/FOV | P0 baseline |
| MicroLED/CMOS | high-radiance emissive potential | transfer/bonding yield, pixel defects, alignment/interconnect and heat | parallel source research |
| LCoS/SLM + illumination | independent source and image modulation | polarization/illumination, relay volume and system power | comparator |
| geometric-array guide | reflective transport and 1D/2D pupil expansion | ghosts, partial-reflector tolerances, transparency and full-colour proof | serious guide candidate |
| SRG | thin diffractive coupling | RGB/angular dispersion, polarization, parasitic orders and yield | guide candidate |
| PVG input + 2D SRG output | separates injection from extraction shaping | polarization/spectral response and exact system-efficiency definition | hybrid coupler candidate |
| stacked VHG | spectral/angular selectivity | layer alignment, thickness, eye-box and process stability | independent branch |
| metasurface/metagrating | phase/dispersion/polarization/coupling control | efficiency, bandwidth, tolerance and large-area yield | research branch |
| freeform relay + 1D geometric guide | pupil-aware relay and source-side co-design | field limit, stray paths and assembly tolerances | source-side co-design |
| PIC/laser + LCoS, scanned/retinal, OPA | compact illumination or steerable wavefront potential | source/scan failure, eye safety, speckle, power and active control | research-only; separate safety case |

## Recent research signals

- Qiao et al., first published 1 Dec 2026, report a 1.7 mm single-layer 2D geometric-array guide prototype with 50°H x 30°V FOV, 12 x 12 mm² eye-box, 18 mm eye relief, 86% visible transmission, 82% global brightness uniformity and 320:1 contrast under paper-specific definitions. The maximum design case is 50°H x 40°V; the fabricated prototype is 50°H x 30°V and uses white/green pattern imaging, not proof of full-colour wearable product performance. DOI 10.1002/nap2.70365.
- Wang & Luo, first published 14 May 2026, use a PVG input coupler plus 2D SRG out-coupler; report 8x input-coupling improvement against a conventional SRG comparator, 5% system optical efficiency and 45% eye-box uniformity. These are paper-defined metrics and cannot be directly compared with the Qiao 82% global brightness uniformity. DOI 10.1002/lpor.71296.
- Tian et al. (2025) demonstrate metasurface couplers for achromatic waveguide angular deflection; important for RGB alignment but not a universal source/guide solution. DOI 10.1038/s41377-025-01761-w.
- Shen et al. report a stacked VHG prototype with 234.9 nit/lm, 18 mm eye relief, 14 x 10 mm² eye-box and 28° diagonal FOV under paper conditions. DOI 10.1016/j.displa.2025.103247.
- Wang et al. report a two-element freeform projector with a 1D geometric guide, 28° FOV and 0.77 g optical-element mass; 0.77 g is not complete wearable mass. DOI 10.1016/j.optlaseng.2026.110121 (January 2027 issue, online-first DOI registered 2026).
- Park et al. review microLED/CMOS scaling constraints including bonding yield, interconnect, alignment, process integration and thermal budget. DOI 10.1002/lpor.71634.
- Sun et al., SIGGRAPH Asia 2026, co-design a nanophotonic eye-facing element, sensor pixel pitch and gaze reconstruction network to distinguish eye rotation from glasses slippage. Their external prototype reports 0.75° 3D gaze error at 480 MMACs with 20 subjects; not an ORANTHRA result.

## Matched measurement protocol

A comparative result must identify FOV axis and convention; spectrum/color mode; source/guide/eye-plane location and aperture; pupil grid and eye relief; local/global uniformity definition; efficiency numerator/denominator; transmission/haze/ghost/contrast; MTF field and pupil position; wavelength, polarization, incidence angle, temperature; instrument calibration, uncertainty, fabrication sample count and process.

Do not rank 82% global brightness uniformity, 45% eye-box uniformity, 234.9 nit/lm and 5% system optical efficiency as one metric.

## ORANTHRA route

- P0: non-laser Micro-OLED/emissive source, relay and inspectable combiner/guide coupon; external power/compute, pupil stage, common hardware trigger and independent source-disable.
- P0 coupons: retain geometric-array, SRG/PVG hybrid and an achromatic/metasurface candidate where access permits; VHG as independent branch.
- P1: host-assisted monocular mule only after a task-specific P0 eye-plane map and provider API acceptance.
- P2: binocular architecture only after bilateral color/distortion/MTF/FOV/eye-box, vergence/accommodation, registration, thermal, comfort and safety evidence.
- Dynamic steering, foveation, active extraction and varifocal remain optional: measure task utility and total sensing/control energy before adding them.

First hardware prototype remains non-laser. No component is selected by paper headline metrics alone.