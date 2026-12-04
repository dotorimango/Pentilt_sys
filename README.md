# Pentilt_sys

how to run pentilt_sys

연구실 팬틸트 시스템(WIRIS EO 카메라 + ESP32/Dynamixel 2축 팬틸트 + Livox Tele-15 LiDAR)을 직접 돌려 보면서 정리한 개인 노트입니다.
원본 코드와 공식 문서는 연구실 저장소 `Pan_Tilt_System_with_Sensor_Fusion`(`pantilt_system/docs/`)에 있고, 이 노트북에는 `~/colcon_ws/Pan_Tilt_System_with_Sensor_Fusion/`에 있습니다.

## 문서

| 문서 | 내용 |
|---|---|
| [docs/joystick.md](docs/joystick.md) | 조이스틱으로 팬틸트 조종: 켜는 순서, 실행, 조작감 파라미터, 끄는 순서 |
| [docs/network.md](docs/network.md) | 이더넷 연결 구조, 센서 전원(인버터) 구조, 노트북 IP 설정 |
| [docs/camera.md](docs/camera.md) | WIRIS Enterprise 카메라 실행, 영상 보기, 줌, 사양 |
| [docs/lidar.md](docs/lidar.md) | Livox Tele-15 LiDAR 실행 |
| [docs/docker.md](docs/docker.md) | Docker + VS Code(Dev Containers) 개발환경 — 설정 파일은 [devcontainer/](devcontainer/) |
| [docs/auto_tracking.md](docs/auto_tracking.md) | YOLO 드론 탐지 + 자동추적: 모델 설치, 실행, GPU 설정 |
| [docs/troubleshooting.md](docs/troubleshooting.md) | 실제로 겪은 문제와 해결 |

## 지금 이 노트북에서 되는 것

| 기능 | 상태 |
|---|---|
| 조이스틱 조종 | ✅ |
| 카메라 영상 + 조이스틱 줌 | ✅ (1280×720, 약 18Hz, 영상 보며 조종 확인) |
| LiDAR | ✅ 드라이버 실행 + RViz 점군 확인 (2026-11-30) |
| Docker 컨테이너에서 실행 | ✅ 조이스틱·카메라·LiDAR 모두 컨테이너 안에서 동작 (2026-12-01) — [docker.md](docs/docker.md) |
| YOLO 탐지 / 자동추적 | ⚠️ 모델(`drone_v1`) 설치, 탐지 노드 실행 확인 (2026-12-04). GPU 드라이버 전이라 CPU로 약 3Hz — [auto_tracking.md](docs/auto_tracking.md) |

`python3 ~/colcon_ws/Pan_Tilt_System_with_Sensor_Fusion/pantilt_system/scripts/check_setup.py --target drone_v1`로 한 번에 점검 가능 (2026-11-30: OK 19, WARN 1, FAIL 6 — FAIL은 전부 모델/GPU)

## 빠른 실행

**전원:** 모터 전원과 센서 전원(인버터) 둘 다 켜기 → ESP32 USB 꽂기

터미널마다 먼저 `source ~/colcon_ws/install/setup.bash`

```bash
# 조이스틱
ros2 run joy joy_node
ros2 run pantilt_system joystick_pantilt --ros-args -p axis_deadband:=0.25 -p pan_speed_rad_s:=0.3 -p tilt_speed_rad_s:=0.3

# 카메라 (service 켜고 30초 뒤 stream)
ros2 launch wiris_enterprise_cam_driver_ros2 wiris_service.launch.py
ros2 launch wiris_enterprise_cam_driver_ros2 wiris_stream.launch.py
ros2 run rqt_image_view rqt_image_view /wiris/eo/image_raw_reliable

# LiDAR (한 번만)
ros2 launch pantilt_system lidar.launch.py
```

## 이 노트북에서 한 1회성 설정

| 설정 | 명령 / 내용 |
|---|---|
| 시리얼 권한 | `sudo usermod -aG dialout $USER` 후 재로그인 |
| brltty 제거 | `sudo apt remove brltty` (CH340을 빼앗아 감) |
| pyserial | `pip3 install --user "pyserial>=3.5"` |
| 이더넷 IP | `pantilt` 연결 프로필 (10.0.0.100, 192.168.1.5) — [network.md](docs/network.md) |

sudo가 필요한 명령은 Claude Code의 `!`가 아니라 일반 터미널(`Ctrl + Alt + T`)에서 실행해야 합니다.

## 기록

- 2026-11-30: 노트북 셋업, 조이스틱 조종 첫 성공, 이더넷/IP 설정, 카메라 영상과 LiDAR 드라이버 실행 성공. 자세한 경과는 [troubleshooting.md](docs/troubleshooting.md)
- 2026-12-01: Docker + VS Code 개발환경 구성, 컨테이너 안에서 조이스틱·카메라·LiDAR 동작 확인 ([docker.md](docs/docker.md)). ESP32가 조이스틱을 안 따라간 문제는 [troubleshooting.md 7번](docs/troubleshooting.md)
- 2026-12-04: 드론 모델 `drone_v1` 설치, ultralytics 설치, 탐지 노드 실행 확인. 다음은 NVIDIA 드라이버 설치 → 엔진 재빌드 ([auto_tracking.md](docs/auto_tracking.md))
