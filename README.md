# ORANTHRA

## SIE/OIS spatial software reference

The spatial foundation branch adds covariance-aware rigid transforms, explicit calibration validity, 3D point covariance propagation, gaze-ray coordinate transformation and time/uncertainty-aware gaze fusion. These are CPU reference contracts only: no camera/IMU capture, VIO/SLAM, calibrated eye-tracker hardware or physical latency result is included.

The SIE/OIS branch also provides `notebooks/06_sie_ois_spatial_smoke.ipynb` and `datasets/synthetic_sie_ois_gaze.csv` for reproducible CPU-side tests of coordinate mapping, covariance propagation and gaze fusion. The CSV is synthetic, not sensor data.
