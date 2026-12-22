# ADR-0002: Four-plane connectivity model

- Status: Proposed for owner approval
- Date: 2026-12-22

## Decision proposal

Architect connectivity around four logically distinct planes even where one physical medium carries more than one plane.

1. **Payload plane:** pixels, camera frames, IMU samples, biosignal blocks, tensors and rendering assets. Use descriptors plus out-of-line buffers; declare shape, layout, units, time span and digest.
2. **Command/control plane:** small bounded instructions, configuration, cancellation, capability grant, health, commit/receipt and recovery messages. Must not block behind bulk payload.
3. **Time/event plane:** hardware timestamps, clock-domain mappings, sync quality, sequence/epoch, trigger markers, reset and causal association. It needs independent monitoring and graceful loss of sync behavior.
4. **Power/reset/safety plane:** physical power domains, brownout/reset propagation, interlocks, source-enable, watchdog and safe fallback. It is not represented by network success flags alone.

## Mapping guidance, not final component selection

- MIPI CSI-2 over supported D-PHY/C-PHY: local image/event-sensor ingestion.
- MIPI DSI-2 or display bridge: local display module.
- MIPI A-PHY: longer-reach camera/display cable only if target devices support the profile.
- PCIe: local high-rate accelerator and DMA path where cost/energy/board routing permit.
- Ethernet with IEEE 802.1AS-capable endpoints: distributed synchronized bench and fixed spatial systems when measured need justifies it.
- USB4: lab tether/expansion, not the local safety authority.
- BLE: low-rate user inputs/status/haptics; no safety-critical hard deadline on an unbounded wireless round trip.
- Wi-Fi: bulk/remote service and optional remote compute, with local fallback for time-critical interaction.

## Consequences

Every link choice receives a workload-specific budget and a failure-mode table. “Supports 80 Gbps” or “128 GT/s” does not prove application throughput, bounded latency, clock alignment, EMI robustness or power suitability. Any controller or agent may propose links but cannot classify an unmeasured network as deterministic.
