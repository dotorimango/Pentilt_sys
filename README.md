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
| [docs/auto_tracking.md](docs/auto_tracking.md) | YOLO 드론 탐지 + 자동추적: 모델 설치, SAHI, 실행, GPU 설정 |
| [docs/rosbag.md](docs/rosbag.md) | rosbag 녹화, 확인·재생, 메일로 보내기(CSV 변환) |
| [docs/zero_offset.md](docs/zero_offset.md) | 팬틸트 영점 측정값(pan -3.225°, tilt +0.495°), .bat/전시회 업무, 선배께 물어볼 것 |
| [docs/exhibit.md](docs/exhibit.md) | **전시용**: 아이콘 더블클릭 → 도커 → 조이스틱, 실행 시 영점 자동, 다른 PC 설치법 |
| [docs/exhibit_report.md](docs/exhibit_report.md) | 전시용 조이스틱 **선배님 보고 글** (영상과 함께 보낼 내용) |
| [docs/code_review.md](docs/code_review.md) | 연구실 저장소 전체 코드 검토 결과 (wang 브랜치) |
| [docs/troubleshooting.md](docs/troubleshooting.md) | 실제로 겪은 문제와 해결 |

## 지금 이 노트북에서 되는 것

| 기능 | 상태 |
|---|---|
| 조이스틱 조종 | ✅ |
| 전시용 아이콘 실행 (도커 + 영점 자동) | ✅ 실장비 확인 (2026-12-06) — [exhibit.md](docs/exhibit.md) |
| 카메라 영상 + 조이스틱 줌 | ✅ (1280×720, 약 18Hz, 영상 보며 조종 확인) |
| LiDAR | ✅ 드라이버 실행 + RViz 점군 확인 (2026-11-30) |
| Docker 컨테이너에서 실행 | ✅ 조이스틱·카메라·LiDAR 모두 컨테이너 안에서 동작 (2026-12-01) — [docker.md](docs/docker.md) |
| 워크스페이스 빌드 | ✅ 6개 패키지 모두 빌드·소싱 (2026-12-04, setuptools·wiris interfaces 수정 — [troubleshooting.md 8번](docs/troubleshooting.md)) |
| YOLO 탐지 / 자동추적 | ⚠️ 모델(`drone_v1`)·SAHI 설치, `.pt`로 탐지·자동추적 실행 (2026-12-04). NVIDIA 드라이버 ✅, TensorRT·엔진 재빌드 전 — [auto_tracking.md](docs/auto_tracking.md) |
| rosbag 녹화 | ✅ `record_bag.sh`로 2개 녹화, 메일용 CSV 변환 (2026-12-04) — [rosbag.md](docs/rosbag.md) |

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
| setuptools / packaging | `pip3 install --user "setuptools==79.0.1" "packaging>=24.2"` (colcon `--symlink-install` 빌드용, 80 이상 금지) |
| NVIDIA 드라이버 | `sudo apt install nvidia-driver-595-open` 후 재부팅 (595.99.02) |
| 이더넷 IP | `pantilt` 연결 프로필 (10.0.0.100, 192.168.1.5) — [network.md](docs/network.md) |

sudo가 필요한 명령은 Claude Code의 `!`가 아니라 일반 터미널(`Ctrl + Alt + T`)에서 실행해야 합니다.

## 기록

- 2026-11-30: 노트북 셋업, 조이스틱 조종 첫 성공, 이더넷/IP 설정, 카메라 영상과 LiDAR 드라이버 실행 성공. 자세한 경과는 [troubleshooting.md](docs/troubleshooting.md)
- 2026-12-01: Docker + VS Code 개발환경 구성, 컨테이너 안에서 조이스틱·카메라·LiDAR 동작 확인 ([docker.md](docs/docker.md)). ESP32가 조이스틱을 안 따라간 문제는 [troubleshooting.md 7번](docs/troubleshooting.md)
- 2026-12-04: 드론 모델 `drone_v1` 설치, ultralytics 설치, 탐지 노드 실행 확인 ([auto_tracking.md](docs/auto_tracking.md))
- 2026-12-04 오후:
  - NVIDIA 드라이버 595 설치 → GPU(RTX 5060) 인식, `torch.cuda` 사용 가능
  - 워크스페이스 빌드 복구: setuptools 84 → 79.0.1 고정, `wiris_enterprise_cam_driver_ros2_interfaces`가 catkin으로 빌드되던 문제 수정 ([troubleshooting.md 8번](docs/troubleshooting.md))
  - SAHI 설치(opencv/numpy 안 깨지게 `--no-deps`), `sahi_main`·`sahi_main_v2` 실행 확인
  - `yolo_detect_node`(`.pt`), `yolo_to_serial_pantilt`, `bbox_zoom`, `pantilt_position_ukf` 실행
  - rosbag 2개 녹화(12분, 5분), 최근 것을 메일용 CSV/zip으로 변환 ([rosbag.md](docs/rosbag.md))
  - `sahi_main`이 `.engine` 로드 때 TensorRT 자동 설치 시도 확인 ([troubleshooting.md 9번](docs/troubleshooting.md))
  - **다음:** TensorRT 설치 → `export_engine.py --imgsz 1920`으로 엔진 재빌드 → launch로 자동추적, LiDAR 퓨전 거리 토픽 확인
- 2026-12-06:
  - 연구실 저장소 전체 코드 검토 ([code_review.md](docs/code_review.md))
  - 선배 지시 2가지: 팬틸트 완전 영점화, joy_node 따로 안 켜고 .bat처럼 한 번에 실행 (전시회 대비로 추정)
  - 영점 측정: pan -3.225°, tilt +0.495° → `~/Documents/pantilt_offset_current.json` 저장, 조이스틱 노드가 읽도록 수정·launch 초안 작성 (실기 확인 전) ([zero_offset.md](docs/zero_offset.md))
  - 선배 답변: 전시 PC 리눅스, 아이콘 하나로 도커→조이스틱, 영점은 프로그램 실행 시, 전시는 조이스틱만
  - 전시용 실행 완성: 바탕화면 아이콘 → 도커 → 조이스틱, 시작 시 ESP32 자동 리셋 + 영점 2초마다 재전송. 실장비로 영점 확인 ([exhibit.md](docs/exhibit.md))
  - 연구실 저장소엔 올리지 않고 이 노트북에만 커밋, 변경분은 [exhibit/exhibit_joystick.patch](exhibit/exhibit_joystick.patch)
  - **다음:** 전시 PC 정해지면 설치·테스트
