# Livox Tele-15 LiDAR

먼저 [network.md](network.md)대로 이더넷과 IP(`192.168.1.5`)가 잡혀 있고, LiDAR 전원(팬 소리)이 들어와 있어야 합니다.

## 실행

```bash
source ~/colcon_ws/install/setup.bash
ros2 launch pantilt_system lidar.launch.py
```

이 명령 하나로 아래가 같이 켜지고 RViz 창이 뜹니다 (내부적으로 `livox_ros2_driver/launch/tele15_rviz_launch.py` 사용).

| 노드 | 역할 |
|---|---|
| `livox_lidar_publisher` | Tele-15 드라이버 (PointCloud2, 10Hz, frame `livox_frame`) |
| `imu_preprocessor`, `imu_filter` (madgwick) | LiDAR 내장 IMU → `/imu/data` (팬틸트 IMU feedforward 입력) |
| `distance_colorizer`, `ground_filter` | 거리 색칠, 지면 제거 (`/livox/lidar_distance` → `/livox/lidar_filtered`) |
| `centroid_publisher`, `cluster_distance_fusion` | 클러스터 중심, LiDAR-카메라 거리 융합 |
| RViz | 점군 표시 |

## 확인

```bash
ros2 topic hz /imu/data
ros2 node list | grep livox
```

## 주의

- **한 번만 실행할 것.** 2026-11-30에 두 터미널에서 두 번 실행해서 같은 노드(`cluster_distance_fusion`, `world_origin_static_tf` 등)가 두 개씩 뜬 적 있음. `ros2 node list`에 "share an exact name" 경고가 나오면 중복 실행된 것
- 실행 중 `ground_filter`에서 `TF(world<-livox_frame) 조회 실패 ... extrapolation into the future` 경고가 반복됨. 필터링 없이 그대로 통과시킨다는 경고라 점군 보기에는 지장 없는 것으로 보이나 원인은 아직 확인 안 함
- `centroid_publisher`의 `게이트 통과 클러스터 없음` 경고는 추적 대상이 없을 때 나오는 것
- 이 노트북에서 2026-11-27에 RViz가 비정상 종료된 기록이 있음 (`/var/crash/_opt_ros_humble_lib_rviz2_rviz2.1000.crash`). NVIDIA 드라이버가 없어 Intel 그래픽으로 돌고 있음

> 2026-11-30: RViz에서 점군이 정상으로 잡히는 것 확인함
