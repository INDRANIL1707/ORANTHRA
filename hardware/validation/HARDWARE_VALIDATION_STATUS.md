# Hardware R&D validation — v0.2.0

Verified local reference status: 75 Python tests (12 hardware/simulation subset), five CPU-only notebooks executed without cell errors, package validation and T0/T1 output generation. These validate software reference contracts and synthetic arithmetic only.

Not run/claimed: Icarus/Verilator/formal proof, FPGA synthesis/place/route/STA, Isaac Lab, Unreal build, Blender USD export, physical optical hardware, neural receiver, user/clinical study or certification. The authoring environment lacked those target tools/devices.

Promotion gates: (1) pinned T2 engine/config run with assets/seeds/manifests; (2) HDL simulation, lint, assertions and CDC/RDC; (3) selected board/FPGA and synthesis/routed timing; (4) calibrated optical/acquisition bench with preregistered criteria; (5) separate approved human studies where applicable. T0 analytic, T1 synthetic, T2 engine, T3 digital, T4 bench and T5 human evidence must never be conflated.
