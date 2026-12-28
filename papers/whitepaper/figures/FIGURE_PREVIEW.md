# ORANTHRA White Paper — Initial Figure Preview

**Status:** conceptual architecture previews for internal review; not evidence of implemented integration.

These Mermaid blocks are preview copies of the editable sources in the adjacent source directory. Edit the source files first, then update this preview. The solid connectors represent intended logical relationships and do not imply completed hardware/software integration.

## FIG-002 — Human–world–compute interaction loop

~~~mermaid
flowchart LR
    H["Human<br/>goals, attention, action"] -->|interaction evidence| R["ORANTHRA interaction environment"]
    W["Physical and digital world<br/>objects, spaces, applications"] -->|observations and state| R
    D["Devices and sensors<br/>visor, body modules, hosts"] -->|timestamped evidence| R
    C["Computing resources<br/>local, puck, external"] <-->|bounded workloads and state| R
    R -->|situated information and feedback| H
    R -->|authorized capability requests| W
    W -->|observed outcome| R
~~~

## FIG-003 — Typed interaction lifecycle

~~~mermaid
flowchart TD
    O["Observation captured"] --> E["Evidence qualified<br/>time, quality, calibration, provenance"]
    E --> H["Hypothesis formed<br/>alternatives and uncertainty retained"]
    H -->|ambiguous or insufficient| Q["Clarify or abstain"]
    Q -->|new user input| O
    H -->|candidate intent| I["Intent proposal"]
    I --> A["Capability and policy evaluation"]
    A -->|not permitted| X["Reject / explain / safe no-op"]
    A -->|confirmation required| C["Request user confirmation"]
    C -->|declined or expired| X
    C -->|confirmed| K["Commit authorized operation"]
    A -->|pre-authorized low-risk operation| K
    K --> V["Execute through owning provider"]
    V --> R["Verify provider receipt and observed outcome"]
    R -->|success| S["Record outcome and update task"]
    R -->|failure or uncertain| F["Reconcile / recover / notify"]
    F --> S
~~~

## FIG-004 — Four-domain product context

~~~mermaid
flowchart TB
    subgraph ORA["ORANTHRA — one coordinated human–computer environment"]
      subgraph A["Node A — Eyewear visor"]
        A1["ODE<br/>optical presentation"]
        A2["OIS<br/>eye and world sensing"]
        A3["Local timing, pose and deterministic presentation"]
      end
      subgraph B["Node B — Body modules"]
        B1["Physiological / neuromotor acquisition"]
        B2["Optional haptics and peripheral sensing"]
      end
      subgraph C["Node C — Compute puck / reservoir"]
        C1["Task and application coordination"]
        C2["Heavier local computation and persistent services"]
      end
      subgraph D["Node D — External ecosystem"]
        D1["Phones and desktops"]
        D2["Workstations and displays"]
        D3["Instruments, machines and authorized services"]
      end
      RT["Shared interaction runtime<br/>state, time, capability, policy and outcome"]
    end
    A1 --> RT
    A2 --> RT
    A3 <--> RT
    B1 --> RT
    B2 <--> RT
    C1 <--> RT
    C2 <--> RT
    D1 <--> RT
    D2 <--> RT
    D3 <--> RT
    A3 -. "local safety and presentation must not depend on remote inference" .-> A1
~~~

## FIG-006 — Integrated logical architecture

~~~mermaid
flowchart LR
    subgraph INPUT["Acquisition and evidence"]
      S1["World cameras / IMU"]
      S2["Eye sensing / gaze"]
      S3["Voice / audio"]
      S4["Gesture / movement"]
      S5["Optional physiological / neural"]
      T["Capture time, clock map,<br/>calibration, quality, provenance"]
    end
    subgraph LOCAL["Node A local deterministic path"]
      P["Pose / spatial state"]
      L["Presentation admission"]
      DISP["ODE display / scanout"]
      SAFE["Independent source disable<br/>watchdog and safe-state"]
    end
    subgraph RUNTIME["ORANTHRA interaction runtime"]
      F["Evidence association and state"]
      I["Intent hypothesis and disambiguation"]
      TASK["Task continuity and user correction"]
      CAP["Capability resolution"]
      AUTH["Policy / user authorization"]
      OUT["Outcome receipt and reconciliation"]
    end
    subgraph COMPUTE["Compute and ecosystem"]
      PUCK["Compute puck / host"]
      APPS["Applications and providers"]
      DEV["External devices / machines"]
    end
    S1 --> T
    S2 --> T
    S3 --> T
    S4 --> T
    S5 --> T
    T --> P
    P --> L
    L --> DISP
    SAFE --> DISP
    T --> F
    F --> I
    I <--> TASK
    I --> CAP
    CAP --> AUTH
    AUTH --> APPS
    AUTH --> DEV
    APPS --> OUT
    DEV --> OUT
    OUT --> TASK
    PUCK <--> F
    PUCK <--> I
    PUCK <--> TASK
    TASK --> L
~~~

## FIG-007 — Sensor event-time pipeline

~~~mermaid
flowchart LR
    S["Physical sensor<br/>native samples and tick"] --> ACQ["Acquisition boundary<br/>sample counter and source epoch"]
    ACQ --> TS["Timestamp mapping<br/>clock-map ID, offset, drift and uncertainty"]
    TS --> CAL["Calibration and quality<br/>units, frame, covariance, signal health"]
    CAL --> ENV["Evidence envelope<br/>source ID, sequence, event time, provenance, expiry"]
    ENV --> ASSOC["Temporal association<br/>watermark, late-data and reorder policy"]
    ASSOC --> STATE["Runtime evidence/state"]
    ARR["Receive/arrival timestamp"] -. "diagnostic only; does not overwrite event time" .-> ASSOC
    RESET["Clock reset / epoch change"] -->|invalidate prior map| TS
    LOSS["Dropped or duplicated samples"] -->|sequence and gap report| ENV
~~~

## FIG-010 — ODE/OIS functional split

~~~mermaid
flowchart LR
    subgraph ODE["ODE — Optical Display Engine (outgoing path)"]
      SRC["Image source / illumination"] --> MOD["Image modulation and drive"]
      MOD --> RELAY["Collection, relay and conditioning"]
      RELAY --> IN["In-coupler / injection"]
      IN --> GUIDE["Guide / propagation / folding"]
      GUIDE --> EXP["Extraction and pupil expansion"]
      EXP --> COMB["Combiner / eye-box"]
      COMB --> EYE["Eye pupil and retinal image"]
    end
    subgraph OIS["OIS — Optical Instrumentation System (incoming measurement paths)"]
      WORLD["External scene"] --> OUTCAM["Outward camera(s)"]
      OUTCAM --> WOBS["World observations<br/>intrinsics, pose, event time"]
      EYES["User eye"] --> EYCAM["Inward eye camera(s)"]
      EYCAM --> GAZE["Eye observations<br/>pupil/glint/features and uncertainty"]
      IMU["IMU and timing"] --> WOBS
      IMU --> GAZE
    end
    DATUM["Shared mechanical datums,<br/>clock/epoch, calibration lineage and temperature"]
    DATUM -.-> COMB
    DATUM -.-> OUTCAM
    DATUM -.-> EYCAM
~~~

## FIG-020 — Independent local safety boundary

~~~mermaid
flowchart LR
    MODEL["Remote or local inference"] -->|typed semantic presentation request only| GATE["Local presentation admission"]
    POSE["Local pose and calibration validity"] --> GATE
    WATCH["Watchdog / health / thermal state"] --> GATE
    POLICY["Local range, mode and policy checks"] --> GATE
    GATE -->|valid bounded mode| DRIVER["Display source driver"]
    STOP["Independent source-disable / fault latch"] -->|hardware inhibit| DRIVER
    HOST["Host / compute puck / network"] -. "may be absent or delayed" .-> MODEL
    FAULT["Clock invalid / pose stale / overtemperature / watchdog fault"] --> STOP
~~~

## Review status

All seven figures are initial conceptual architecture sources. Before the first public PDF:
- compare each edge and node against current interface contracts;
- correct ambiguities and missing ownership;
- render vector SVG from the canonical source;
- review at final page width;
- update the figure manifest with exact hashes and reviewer disposition;
- use a different evidence label for CAD, simulation, photograph and measured plot.
