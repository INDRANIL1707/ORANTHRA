/-- ORANTHRA optical source gate abstraction. This proves only Boolean model properties. -/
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

def sourceEnable (s : InterlockState) : Bool :=
  s.watchdog_ok && s.driver_ok && s.monitor_ok && s.thermal_ok &&
  s.calibration_valid && s.profile_authorized && s.command_fresh &&
  (!s.fault_latched)

theorem watchdogFailureDisables (s : InterlockState)
    (h : s.watchdog_ok = false) : sourceEnable s = false := by
  simp [sourceEnable, h]

theorem latchedFaultDisables (s : InterlockState)
    (h : s.fault_latched = true) : sourceEnable s = false := by
  simp [sourceEnable, h]

theorem staleCommandDisables (s : InterlockState)
    (h : s.command_fresh = false) : sourceEnable s = false := by
  simp [sourceEnable, h]

theorem enableRequiresCalibration (s : InterlockState)
    (h : sourceEnable s = true) : s.calibration_valid = true := by
  simp [sourceEnable] at h
  exact h.1.2.2.2.1

end ORANTHRA.Optics