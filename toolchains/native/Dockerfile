# Reproducible native SLAM build image for ORANTHRA validation.
# ROS Noetic is used because the pinned VINS-Fusion upstream is a ROS 1 catkin package.
# OpenUSD and the Python >=3.10 SDK run in the host/notebook environment.
FROM ros:noetic-ros-base-focal
ARG DEBIAN_FRONTEND=noninteractive
ARG BUILD_JOBS=4
ENV ORANTHRA_NATIVE_ROOT=/opt/oranthra-native
ENV CATKIN_WS=/opt/catkin_ws
ENV BUILD_JOBS=$BUILD_JOBS
ENV LIBGL_ALWAYS_SOFTWARE=1
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential cmake git git-lfs pkg-config curl wget ca-certificates \
    unzip zip tar xz-utils python3-pip python3-dev python3-numpy python3-yaml \
    libeigen3-dev libopencv-dev libboost-all-dev libgoogle-glog-dev libgflags-dev \
    libatlas-base-dev libsuitesparse-dev libceres-dev libglew-dev \
    libgl1-mesa-dev libegl1-mesa-dev libwayland-dev libxkbcommon-dev wayland-protocols \
    libavcodec-dev libavformat-dev libavutil-dev libswscale-dev libjpeg-dev \
    libpng-dev libtiff5-dev libopenexr-dev libblas-dev liblapack-dev \
    ros-noetic-cv-bridge ros-noetic-image-transport ros-noetic-tf \
    ros-noetic-tf-conversions ros-noetic-roscpp ros-noetic-std-msgs \
    ros-noetic-sensor-msgs ros-noetic-nav-msgs ros-noetic-geometry-msgs \
    ros-noetic-visualization-msgs ros-noetic-rviz ros-noetic-rosbag ros-noetic-pcl-ros \
  && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/oranthra
COPY toolchains/native/orb_slam3_headless.patch /opt/oranthra/toolchains/native/orb_slam3_headless.patch
COPY toolchains/spatial_validation_manifest.v1.json /opt/oranthra/toolchains/spatial_validation_manifest.v1.json
COPY scripts/spatial_validation/build_native_engines.sh /opt/oranthra/scripts/build_native_engines.sh
COPY scripts/spatial_validation/run_native_kitti.py /opt/oranthra/scripts/run_native_kitti.py
COPY scripts/spatial_validation/verify_kitti_dataset.py /opt/oranthra/scripts/verify_kitti_dataset.py
COPY scripts/spatial_validation/verify_euroc_dataset.py /opt/oranthra/scripts/verify_euroc_dataset.py
COPY scripts/spatial_validation/euroc_to_rosbag.py /opt/oranthra/scripts/euroc_to_rosbag.py
COPY scripts/spatial_validation/run_native_euroc.py /opt/oranthra/scripts/run_native_euroc.py
COPY scripts/spatial_validation/record_vins_odometry.py /opt/oranthra/scripts/record_vins_odometry.py
RUN chmod +x /opt/oranthra/scripts/build_native_engines.sh \
  && /opt/oranthra/scripts/build_native_engines.sh
ENTRYPOINT ["bash", "-lc"]
CMD ["source /opt/ros/noetic/setup.bash && echo 'Native SLAM toolchain image ready; mount KITTI data at /data/kitti and run run_native_kitti.py.'"]
