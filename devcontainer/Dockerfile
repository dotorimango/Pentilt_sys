# 팬틸트 개발용 도커 이미지 (GPU 없이: 조이스틱 + 카메라 + LiDAR + RViz)
# VS Code "Dev Containers"가 이 파일로 이미지를 만든다. 직접 빌드할 일은 없음.

FROM osrf/ros:humble-desktop

ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8

# ROS 패키지 + 빌드 도구 + 파이썬 라이브러리 (apt로 설치)
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-humble-joy \
      ros-humble-vision-msgs \
      ros-humble-cv-bridge \
      ros-humble-pcl-conversions \
      ros-humble-tf2-geometry-msgs \
      ros-humble-imu-filter-madgwick \
      ros-humble-py-trees-ros \
      libpcl-dev libapr1-dev \
      python3-colcon-common-extensions \
      python3-pip python3-opencv python3-serial python3-scipy python3-yaml \
      gstreamer1.0-plugins-good gstreamer1.0-plugins-bad \
      gstreamer1.0-plugins-ugly gstreamer1.0-libav gstreamer1.0-rtsp \
      git cmake build-essential joystick iputils-ping nano \
    && rm -rf /var/lib/apt/lists/*

# 노트북 사용자와 같은 UID(1000)로 사용자 생성 → 마운트한 소스 파일 권한 문제 없음
ARG USERNAME=user
RUN useradd -m -u 1000 -s /bin/bash -G dialout,video,plugdev ${USERNAME} \
    && echo "${USERNAME} ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/${USERNAME}

# 터미널 열 때마다 ROS 환경 자동 적용
RUN echo 'source /opt/ros/humble/setup.bash' >> /home/${USERNAME}/.bashrc \
 && echo '[ -f ~/ws/install/setup.bash ] && source ~/ws/install/setup.bash' >> /home/${USERNAME}/.bashrc

USER ${USERNAME}
WORKDIR /home/${USERNAME}/ws
