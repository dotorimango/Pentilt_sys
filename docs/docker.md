# Docker + VS Code 개발환경

팬틸트 코드를 노트북에 직접 설치한 ROS 대신 **도커 컨테이너** 안에서 빌드하고 실행하는 환경입니다.
VS Code의 **Dev Containers** 확장이 컨테이너를 만들어 주고, VS Code 창이 그 컨테이너 안에서 열립니다.

> 도커를 쉽게 말하면, ROS2 Humble과 필요한 라이브러리를 미리 설치해 둔 "작은 리눅스 상자"입니다.
> 노트북 환경을 건드리지 않고, 다른 컴퓨터에서도 같은 환경을 그대로 만들 수 있습니다.

## 구성 파일

이 저장소의 [`devcontainer/`](../devcontainer/) 폴더 → 노트북의 `~/colcon_ws/.devcontainer/`에 둡니다.

| 파일 | 역할 |
|---|---|
| `Dockerfile` | `osrf/ros:humble-desktop` 기반. joy, cv_bridge, PCL, GStreamer, pyserial 등 설치. GPU(CUDA) 없음 |
| `devcontainer.json` | 소스 연결, 장치·네트워크 권한, 첫 빌드 명령 |
| `install_docker.sh` | 노트북에 Docker를 설치하는 스크립트 (한 번만) |

선배 저장소 루트의 `Dockerfile`은 CUDA·PyTorch(YOLO 자동추적용)를 전제로 해서 쓰지 않았습니다.

### devcontainer.json 주요 설정

- **소스**: `~/colcon_ws/Pan_Tilt_System_with_Sensor_Fusion` → 컨테이너 `~/ws/src/`에 연결(bind). 노트북에서 고친 코드가 바로 반영됨
- **빌드 결과**: `build/`, `install/`, `log/`는 도커 볼륨(`pantilt-build`, `pantilt-install`, `pantilt-log`)에 보관 → 노트북의 기존 빌드와 섞이지 않음
- **네트워크**: `--network=host` → 카메라(10.0.0.230), LiDAR(192.168.1.114)에 노트북 IP 설정 그대로 접근
- **장치**: `--privileged` + `/dev` 연결 → 조이스틱(`/dev/input/js0`), ESP32(`/dev/ttyUSB0`)
- **화면**: X11 연결 → RViz, rqt 창이 노트북 화면에 뜸
- **첫 생성 시**: `colcon build --symlink-install` 자동 실행

## 설치 (한 번만)

1. **Docker 설치** — 일반 터미널(`Ctrl + Alt + T`)에서
   ```bash
   sudo bash ~/colcon_ws/.devcontainer/install_docker.sh
   ```
   끝나면 **로그아웃 후 다시 로그인** (sudo 없이 `docker` 쓰려면 필요). `docker ps`가 에러 없이 나오면 OK
2. **VS Code 설치** — code.visualstudio.com에서 Linux용 다운로드.
   이 노트북은 `.tar.gz` 판을 `~/.local/share/VSCode-linux-x64/`에 풀고 `~/.local/bin/code`로 연결해 둠
3. **Dev Containers 확장 설치**
   ```bash
   code --install-extension ms-vscode-remote.remote-containers
   ```
4. (선택) 기본 이미지 미리 받기 — 약 4.9GB
   ```bash
   docker pull osrf/ros:humble-desktop
   ```

## 컨테이너로 열기

보통은 `code ~/colcon_ws` → **`Ctrl + Shift + P`** → `Dev Containers: Reopen in Container`.

메뉴가 안 보이면 터미널에서 바로 컨테이너 모드로 열 수 있습니다:

```bash
HEX=$(printf '%s' ~/colcon_ws | xxd -p | tr -d '\n')
code --folder-uri "vscode-remote://dev-container+${HEX}/home/user/ws"
```

- 처음 한 번은 이미지 빌드 + 전체 `colcon build`로 수 분 걸림 (2026-12-01: colcon 빌드 약 2분 15초)
- 다 되면 VS Code 왼쪽 아래에 `Dev Container: pantilt (ROS2 Humble)` 표시
- 빌드된 패키지: `pantilt_system`, `livox_ros2_driver`, `livox_interfaces`, `livox_sdk_vendor`, `wiris_enterprise_cam_driver_ros2`, `wiris_enterprise_cam_driver_ros2_interfaces`

## 동작 확인 (2026-12-01)

장비를 노트북에 연결하고 컨테이너 안에서 실행해 확인했습니다.

| 기능 | 결과 |
|---|---|
| 조이스틱 → 팬틸트 조종 | ✅ (ESP32가 모터를 못 잡았을 땐 리셋 후 정상 — [troubleshooting.md 7번](troubleshooting.md#7-2026-12-01-esp32가-joy_node-입력을-안-먹음)) |
| 카메라 영상 (`rqt_image_view`) | ✅ |
| LiDAR 점군 (RViz) | ✅ |

## 컨테이너 안에서 실행

VS Code 터미널(`` Ctrl + ` ``)을 열면 ROS 환경(`setup.bash`)이 자동으로 잡혀 있습니다.
명령은 노트북에서 쓰던 것과 같습니다 — [joystick.md](joystick.md), [camera.md](camera.md), [lidar.md](lidar.md).

```bash
ros2 run joy joy_node
ros2 run pantilt_system joystick_pantilt --ros-args -p axis_deadband:=0.25 -p pan_speed_rad_s:=0.3 -p tilt_speed_rad_s:=0.3
```

코드를 고친 뒤 다시 빌드:

```bash
cd ~/ws && colcon build --symlink-install
```

## 주의

- 시리얼 포트(`/dev/ttyUSB0`)는 한 프로그램만 열 수 있음 → 노트북과 컨테이너에서 `joystick_pantilt`를 **동시에 실행하지 말 것**
- 장비 전원 순서는 노트북에서 실행할 때와 같음 (모터·센서 전원 먼저 → ESP32 USB)
- 컨테이너를 지우고 다시 만들려면 `Ctrl + Shift + P` → `Dev Containers: Rebuild Container`. 빌드 볼륨까지 초기화하려면 `docker volume rm pantilt-build pantilt-install pantilt-log`
