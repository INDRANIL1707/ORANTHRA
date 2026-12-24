/--
ORANTHRA optical safety abstraction — Lean 4 core theorem source.
This proves only a Boolean interlock invariant of the declared abstract model.
It is not a proof of circuit implementation, eye safety, a source standard, or
hardware verification. Compile with Lean 4 before treating it as proof evidence.
-/

namespace ORANTHRA.Optics

structure InterlockState where
  watchdog_ok : Bool
  driver_ok : Bool
  monitor_ok : Bool
  thermal_ok : Bool
  calibration_valid : Bool
  profile_authorized : Bool
  command_fresh : Bool
  fault_latched : Bool
  deriving DecidableEq, Repr

/-- Conservative source gate: every permissive condition must be true and no fault latched. -/
def sourceEnable (s : InterlockState) : Bool :=
  s.watchdog_ok && s.driver_ok && s.monitor_ok && s.thermal_ok &&
  s.calibration_valid && s.profile_authorized && s.command_fresh &&
  (!s.fault_latched)

/-- Any failed watchdog forces the source gate low. -/
theorem watchdogFailureDisables (s : InterlockState)
    (h : s.watchdog_ok = false) : sourceEnable s = false := by
  simp [sourceEnable, h]

/-- Any latched fault forces the source gate low. -/
theorem latchedFaultDisables (s : InterlockState)
    (h : s.fault_latched = true) : sourceEnable s = false := by
  simp [sourceEnable, h]

/-- A stale command cannot open the source gate. -/
theorem staleCommandDisables (s : InterlockState)
    (h : s.command_fresh = false) : sourceEnable s = false := by
  simp [sourceEnable, h]

/-- Enabling the source entails a valid calibration epoch. -/
theorem enableRequiresCalibration (s : InterlockState)
    (h : sourceEnable s = true) : s.calibration_valid = true := by
  simp [sourceEnable] at h
  exact h.2.2.2.2.1

/-- Enabling the source entails a healthy independent watchdog. -/
theorem enableRequiresWatchdog (s : InterlockState)
    (h : sourceEnable s = true) : s.watchdog_ok = true := by
  simp [sourceEnable] at h
  exact h.1

end ORANTHRA.Optics
