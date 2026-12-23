# IPP-05A — Bounded Control Precedence and Queue Fairness

**Status:** behavioural scheduling policy for refinement; not a timing guarantee or RTL proof.

A dedicated control queue protects cancellation, reset/fault receipts and critical control messages from payload descriptor exhaustion. However, strict unbounded priority is not an acceptable global arbitration rule: a sustained control/fault interrupt storm could starve capture, display and signal service. Therefore the candidate fabric reserves control capacity but caps consecutive control dequeues when non-control work is pending.

The Python reference's \`max_control_burst\` default is two. This is a simulation parameter, not a product timing requirement. It must be selected from fault arrival/service analysis and then replaced by a proven bound for the actual implementation. A separate electrical source-disable/watchdog path is outside the queue and remains independent of arbitration.

Required properties for an RTL refinement:
1. CONTROL descriptors have reserved capacity and cannot be displaced by payload.
2. At least one non-control scheduling opportunity occurs after at most \(B_c\) consecutive CONTROL grants whenever eligible non-control work is pending; \(B_c\) is an explicit parameter.
3. Queue overflow produces producer backpressure; no consumer-owned descriptor is overwritten.
4. Epoch reset invalidates all outstanding descriptors and requires a fresh qualified time mapping.
5. Expired or stale descriptors are rejected before consumer ownership.
6. The source-disable interlock is not scheduled through this descriptor fabric.

New focused test file: \`hardware/HAA-0.3/tests/test_ipp_reference_fabric_fairness.py\`. It exercises persistent control backlog with active capture traffic, independent reserved control capacity and parameter validation.

The Python behavioural model is a reference for interface semantics. It does not prove bounded latency under real clock-domain crossings, AXI/NoC arbitration, DDR refresh, interrupt masking or hardware reset. Those require a formal/RTL model and implementation-level traces.
