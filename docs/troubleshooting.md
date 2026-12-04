# 트러블슈팅 (2026-11-30 노트북 셋업 중 실제로 겪은 것)

환경: Ubuntu 22.04, ROS2 Humble, 조이스틱 Logitech Extreme 3D Pro, ESP32 (USB 칩 CH340)

## 한눈에

| # | 증상 | 원인 | 해결 |
|---|---|---|---|
| 1 | 시리얼 포트를 열 때 Permission denied | 계정이 `dialout` 그룹에 없음 | `sudo usermod -aG dialout $USER` 후 재로그인 |
| 2 | `/dev/ttyUSB0`가 안 보임 | `brltty`가 포트를 빼앗아 감 | `sudo apt remove brltty` 후 USB 다시 꽂기 |
| 3 | `joystick_pantilt` 실행 시 "모듈을 찾을 수 없다" | `pyserial` 미설치 | `pip3 install --user "pyserial>=3.5"` |
| 4 | 노드는 돌고 `[JOY]` 로그도 나오는데 안 움직임 (처음부터, 또는 잘 되다가 갑자기) | 모터 토크가 꺼진 상태. ESP32가 모터 전원보다 먼저 켜졌거나, 모터 전원만 끊겼다 들어옴 (추정) | 노드 끄고 확인 스크립트로 ESP32 리셋(DTR/RTS) → 노드 다시 켜기 |
| 5 | ESP32 USB를 다시 꽂았는데도 안 움직임 | ESP32가 USB 재연결로 재부팅되지 않음. `joystick_pantilt`는 USB를 뽑는 순간 종료됨 | DTR/RTS 리셋 후 `joystick_pantilt` 다시 실행 (EN 버튼은 아직 안 눌러봄) |
| 6 | 카메라 영상이 안 나옴 (`ping 10.0.0.230` 응답 없음, LiDAR는 정상) | 카메라 전원 커넥터가 빠져 전원이 안 들어옴 (커넥터 전압 약 0V) | 커넥터 다시 연결 → 전원 투입 약 20초 뒤 `ping` 응답, 영상 정상 |
| 7 | (2026-12-01) `joy_node` 입력은 들어오는데 ESP32가 안 따라감 | 4·5번과 같음: ESP32가 모터를 못 잡은 상태 (모터 토크 OFF) | 노드 끄고 DTR/RTS 리셋 → `motor found` 확인 → 노드 다시 실행 |

## 1. 시리얼 권한 (`dialout`)

리눅스에서는 `dialout` 그룹에 속한 계정만 `/dev/ttyUSB0` 같은 시리얼 포트를 열 수 있습니다.

```bash
sudo usermod -aG dialout $USER
```

- **일반 터미널에서 실행할 것.** Claude Code의 `!`로는 sudo 비밀번호를 입력할 수 없어서 `sudo: a terminal is required to read the password` 에러가 납니다.
- 적용하려면 로그아웃 후 다시 로그인 (터미널만 새로 여는 걸로는 안 됨)
- 확인: `groups` 출력에 `dialout`이 있으면 끝

급하게 쓰려면 `sudo chmod 666 /dev/ttyUSB0`도 되지만, USB를 다시 꽂거나 재부팅하면 원래대로 돌아갑니다.

## 2. ESP32 포트가 1초 만에 사라짐

`lsusb`에는 `QinHeng Electronics CH340 serial converter`가 보이는데 `/dev/ttyUSB0`가 없었습니다. 커널 로그(`journalctl -k`):

```
ch341-uart converter now attached to ttyUSB0
usbfs: interface 0 claimed by ch341 while 'brltty' sets config #1
ch341-uart ttyUSB0: ch341-uart converter now disconnected from ttyUSB0
```

Ubuntu 22.04에 기본으로 깔린 점자 디스플레이 프로그램 `brltty`가 CH340 칩을 점자 장치로 착각하고 가져갑니다. 아두이노/ESP32를 쓸 때 흔한 문제입니다.

```bash
sudo apt remove brltty
```

- 노트북의 프로그램 하나만 지우는 것. 팬틸트나 ESP32는 건드리지 않음
- 같이 지워지는 다른 패키지 없음 (`apt-get -s remove brltty`로 미리 확인함)
- 지운 뒤 "더 이상 필요 없는 패키지"로 `libfwupd2` 등이 나와도 `autoremove`는 하지 않아도 됨
- 다시 필요하면 `sudo apt install brltty`
- 지우기 싫으면 대신: `sudo systemctl mask brltty-udev.service && sudo systemctl stop brltty-udev.service` (업데이트 후 다시 켜질 수 있음)

다른 Ubuntu PC에 팬틸트를 연결할 때도 같은 문제가 생길 수 있습니다.

## 3. `No module named 'serial'`

`joystick_pantilt`가 시리얼 통신에 `pyserial`을 쓰는데 설치돼 있지 않았습니다.

```bash
pip3 install --user "pyserial>=3.5"
```

연구실 문서는 `pip3 install --user -r requirements.txt`로 한 번에 설치하라고 되어 있습니다 (numpy는 1.x 유지). 자동추적까지 쓸 거면 그쪽으로 전부 설치하는 게 좋습니다.

## 4. 명령은 나가는데 팬틸트가 안 움직임

노트북 쪽은 전부 정상이었습니다 (`/joy` 입력 들어옴, `[JOY]` 로그 나옴, 포트 열려 있음).

ESP32 펌웨어(`firmware/pantilt_wifi/pantilt_wifi.ino`)는 켜질 때 `setup()`에서 **한 번만** Dynamixel을 ping하고 토크를 겁니다. ESP32가 USB 전원으로 먼저 켜지고 그때 모터 전원이 없었다면 모터를 못 잡고 넘어간 것으로 추정합니다 (그때의 부팅 로그는 남아 있지 않아서 확정은 아님).

ESP32를 리셋시키고 부팅 로그를 확인하니 정상:

```
=== Boot: USB Serial PanTilt ===
[DXL] Init start
[DXL] Tilt motor found
[DXL] Pan motor found
[DXL] Profile Velocity/Acceleration set
[DXL] Torque ON
=== Ready ===
```

그 뒤로는 잘 움직였습니다.

**예방:** 팬틸트 전원 먼저 → ESP32 USB 나중. 이미 꽂혀 있으면 아래 확인 스크립트로 ESP32 리셋 (USB 재연결로는 재부팅이 안 됨, 5번 참고).

### ESP32 상태 직접 확인하는 법

팬틸트 노드를 **전부 끈 상태에서** (포트는 한 프로그램만 열 수 있음):

```bash
python3 - <<'EOF'
import serial, time
s = serial.Serial('/dev/ttyUSB0', 115200, timeout=0.1)
s.dtr = False; s.rts = True; time.sleep(0.1); s.rts = False   # ESP32 리셋 → 부팅 로그 보기
t0 = time.time(); buf = b''
while time.time() - t0 < 4:
    buf += s.read(512)
s.write(b"PING\n")
time.sleep(0.5); buf += s.read(4096)
s.close()
print(buf.decode(errors='replace'))
EOF
```

- `Tilt/Pan motor found`와 `PONG`이 나오면 ESP32와 모터 정상
- `[DXL][WARN] ... motor not responding`이면 모터 전원이나 통신선 확인
- `[RUN] T=... P=...`는 ESP32가 모터에 보내고 있는 목표 각도 (200ms마다 출력)
- 리셋하면 목표가 0, 0이 되므로 팬틸트가 정면으로 이동할 수 있음

### 확인된 것

| 시점 | 상황 |
|---|---|
| 안 움직일 때 | 노트북 정상 (`/joy` 들어옴, `[JOY]` 로그, 포트 열림). ESP32 `[RUN]` 로그의 목표가 `P=0.4277` → **명령은 ESP32까지 도착**했는데 모터가 안 따라감 |
| ESP32 USB를 다시 꽂고 노드 재시작 | 여전히 안 움직임 |
| 노드 끄고 ESP32 리셋 (DTR/RTS) | 부팅 로그 `Tilt/Pan motor found`, `Torque ON`, `PONG` 정상 |
| 리셋 후 `P 0.2` → `P 0.0` 직접 전송 | 정상으로 움직임 → 조이스틱도 다시 됨 |

- 모터가 ping에 응답했고, 모터 전원을 끄지 않고 ESP32 리셋만으로 풀렸으므로 Dynamixel 하드웨어 에러(과부하 등으로 잠김)는 아닌 것으로 봄. 그런 에러는 모터 재부팅이나 전원 재투입이 필요함
- 따라서 **모터 토크가 꺼져 있었고, ESP32 재부팅의 `torqueOn()`으로 다시 켜진 것**으로 판단

### 원인 (추정)

- Dynamixel은 **전원이 끊겼다 들어오면 토크 OFF 상태로 시작**함
- 펌웨어(`pantilt_wifi.ino`)는 `setup()`에서 **부팅 때 한 번만** ping과 `torqueOn()`을 하고, 그 뒤로는 모터 상태를 확인하지 않음
- ESP32는 노트북 USB 전원으로 계속 켜져 있으므로, **모터 쪽 전원만 끊겼다 들어오면** (본체 전원 껐다 켜기, 시가잭 버튼, 접촉 불량 등) ESP32는 모르고 목표 각도만 계속 보냄 → 모터는 토크 OFF라 안 움직임
- USB를 다시 꽂았을 때도 안 풀린 건 USB 재연결로 ESP32가 재부팅되지 않았기 때문으로 보임 (5번 참고)

### 해결

1. `joystick_pantilt` 끄기 (`Ctrl+C`)
2. 팬틸트 본체 전원이 완전히 들어와 있는지 확인
3. 위 확인 스크립트로 **ESP32 리셋 (DTR/RTS)**. USB 재연결로는 안 풀렸음. EN(RST) 버튼도 같은 효과일 것으로 보이나 아직 안 눌러봄
4. 노드 다시 켜기

ESP32 리셋 후에는 목표가 0, 0이 되므로 팬틸트가 정면으로 이동할 수 있음. 직접 확인하려면 4번 절의 확인 스크립트 사용.

### 근본 해결 (미적용, 선배와 상의 필요)

펌웨어 `loop()`에서 주기적으로(예: 1초마다) 모터 토크 상태를 읽어서, 꺼져 있으면 다시 `torqueOn()` 하도록 수정. 연구실 펌웨어 변경 + ESP32 재업로드가 필요함.

## 5. ESP32 USB를 다시 꽂았는데도 안 움직임

- `joystick_pantilt`는 ESP32 USB를 뽑는 순간 시리얼 오류로 **종료**됨. 다시 꽂아도 자동으로 안 켜지므로 직접 다시 실행해야 함
- 2026-11-30 08:37 재연결 후 ESP32의 목표 각도가 뽑기 전 값(`P=0.87`)으로 남아 있었음 → **USB 재연결로 ESP32가 재부팅되지 않았음.** 센서/모터 전원이 들어온 상태에서는 ESP32가 USB 말고 다른 경로로도 전원을 받는 것으로 추정
- 지금까지 해본 건 **USB 뽑았다 꽂기뿐**이고, 이걸로는 풀리지 않았음. **EN(RST) 버튼은 아직 눌러보지 않음**
- 실제로 풀린 방법은 4번 절 확인 스크립트의 **DTR/RTS 리셋**. 리셋 후 부팅 로그에서 `Tilt/Pan motor found`, `Torque ON` 확인
- EN 버튼도 같은 리셋이라 효과가 같을 것으로 예상하지만 확인 전

## 6. 카메라 영상이 안 나옴 (전원 커넥터)

LiDAR는 점군이 잘 들어오는데 카메라만 안 됐습니다.

| 확인 | 결과 |
|---|---|
| `ping 10.0.0.230` | 응답 없음 |
| `ip neigh` | `10.0.0.230 INCOMPLETE` → 카메라가 네트워크에 아예 없음 |
| 10.0.0.1~254 전체 ping | 노트북(10.0.0.100) 말고 응답 없음 |
| `ping 192.168.1.114` (LiDAR) | 정상 → 노트북·랜 어댑터·스위치는 문제없음 |

랜선이 다 꽂혀 있는데도 안 잡혀서 카메라 전원 쪽을 확인했습니다.

- 카메라 **전원 커넥터가 빠져 있었음**
- 커넥터는 글루건으로 고정돼 있고 선이 꼬여 있어서 **색으로 +/−를 구분할 수 없음**
- 멀티미터(DC V)로 커넥터 전압을 재니 **0.165V** → 사실상 0V, 전원이 안 오고 있었음
- 카메라는 차갑고 탄 냄새 없음

### 해결

커넥터를 다시 연결하고 전원을 넣자 **약 20초 뒤 `ping 10.0.0.230` 응답**, 카메라 영상 정상.

### 주의

- 커넥터가 **글루건·꼬인 선이라 극성 표시가 없음.** 다시 꽂을 일이 있으면 카메라를 뺀 상태로 멀티미터(DC V)로 극성을 먼저 확인할 것 (빨간 프로브 쪽이 +면 양수, 반대면 음수로 표시)
- 멀티미터 프로브가 커넥터 구멍보다 굵어서 **가는 전선이나 점퍼선 핀을 끼워** 측정함. 두 선이 서로 닿지 않게(합선 주의), 연결은 전원 끈 상태에서
- 카메라 전원 단자는 약하므로 충격 주지 말 것 ([camera.md](camera.md))
- `wiris_stream.launch.py`는 실행 후 **30초 뒤에** 영상 노드를 켬. 그 사이 영상 창이 비어 있는 건 정상

## 7. (2026-12-01) ESP32가 `joy_node` 입력을 안 먹음

4·5번과 같은 증상이 2026-12-01에 다시 생겼습니다.

| 확인 | 결과 |
|---|---|
| `/joy` | 약 67Hz로 정상 입력 |
| `ros2 node list` | `/joy_node`, `/joy_to_serial_pantilt` 둘 다 실행 중 |
| `/dev/ttyUSB0` | `joystick_pantilt`가 열고 있음 |
| 팬틸트 | 안 움직임 |

- 팬틸트 전원이 들어온 상태에서 ESP32 USB를 뽑았다 꽂은 뒤였음 → USB 재연결로는 ESP32가 재부팅되지 않음 (5번)
- 노트북 쪽은 정상이므로 ESP32가 모터를 못 잡은 상태로 판단

### 해결

1. `joystick_pantilt` 끄기 (`Ctrl+C`) — 포트를 비워야 리셋 가능
2. 4번 절 확인 스크립트로 **DTR/RTS 리셋** → 부팅 로그에서 확인
   ```
   [DXL] Tilt motor found
   [DXL] Pan motor found
   [DXL] Torque ON
   === Ready ===
   ```
3. `joystick_pantilt` 다시 실행 → 정상 동작 (Docker 컨테이너 안에서도 동일)

같은 날 카메라 전원 작업 후 한 번 더 안 움직였고, 같은 방법(리셋 → `motor found`, `PONG` 확인)으로 해결.

**예방:** 모터·센서 전원 먼저 → ESP32 USB 나중. 전원이 들어온 상태에서 USB를 다시 꽂았거나 전원을 만졌으면 리셋부터.

## 8. (2026-12-04) `colcon build` 실패 / 빌드된 패키지를 ROS가 못 찾음

### 8-1. Python 패키지 빌드 실패: `error: option --uninstall not recognized`

- **원인:** `~/.local`에 setuptools **84.2.1**이 깔려 있어서 시스템 것(59.6)보다 먼저 잡힘. setuptools 80부터 `colcon build --symlink-install`이 쓰는 `develop --uninstall` 옵션이 없어짐
- **해결:** setuptools를 **79.0.1**로 고정 (옵션이 남아 있는 마지막 버전이면서 torch 요구 조건 ≥77.0.3도 만족)
  ```bash
  pip3 install --user "setuptools==79.0.1" "packaging>=24.2"
  ```
- **이어서 난 에러:** setuptools 79는 `packaging` ≥ 24.2가 필요한데 시스템 것은 21.3 (`strip_trailing_zero` 에러) → `packaging` 26.4를 `--user`로 설치
- 둘 다 **사용자 Python 전체**에 영향을 줌 (이 프로젝트만이 아님)
- 남은 경고(에러 아님): `pantilt_system`의 `tests_require`, `livox_ros2_driver`의 CMake `PCL_ROOT` 정책 경고

### 8-2. `wiris_enterprise_cam_driver_ros2_interfaces`가 `ros2 pkg list`에 없음

- **증상:** 빌드는 성공하는데 `ros2 pkg list`에 안 나오고, 메시지 파이썬 모듈이 엉뚱한 곳(`local/lib`)에 설치됨. 빌드 로그에 `CATKIN_*` 경고
- **원인:** 패키지 설정에 ROS 2 표준 줄이 빠져 있어서 colcon이 **ROS 1(catkin) 패키지로 빌드**함
- **해결:** `Pan_Tilt_System_with_Sensor_Fusion/wiris-enterprise-cam-driver-ros2/wiris_enterprise_cam_driver_ros2_interfaces/` 두 파일 수정

  `CMakeLists.txt`
  ```cmake
  project(wiris_enterprise_cam_driver_ros2_interfaces)

  find_package(ament_cmake REQUIRED)          # 추가
  find_package(rosidl_default_generators REQUIRED)
  ...
  ament_export_dependencies(rosidl_default_runtime)

  ament_package()                             # 추가
  ```

  `package.xml` (`</package>` 바로 위)
  ```xml
  <export>
    <build_type>ament_cmake</build_type>
  </export>
  ```

  그다음 예전 빌드 결과를 지우고 다시 빌드
  ```bash
  cd ~/colcon_ws
  rm -rf build/wiris_enterprise_cam_driver_ros2_interfaces install/wiris_enterprise_cam_driver_ros2_interfaces
  colcon build --symlink-install
  source install/setup.bash
  ros2 pkg list | grep wiris     # interfaces 패키지가 보여야 함
  ```
- 이 수정은 연구실 저장소(`wang` 브랜치)에는 **아직 커밋 안 함** (로컬 변경 상태)

**결과:** 6개 패키지 모두 빌드, 소싱 후 전부 인식, 메시지·서비스·파이썬 import 정상.

## 9. (2026-12-04) `sahi_main` 실행 시 `Ultralytics requirement ['tensorrt>7.0.0,!=10.1.0'] not found, attempting AutoUpdate...`

```
[INFO] [tree]: [Yolo_Detection] 🔹 Detection initialise
Loading /home/dotorimango/pantilt_models/drone_v1.engine for TensorRT inference...
requirements: Ultralytics requirement ['tensorrt>7.0.0,!=10.1.0'] not found, attempting AutoUpdate...
```

- **원인:** `sahi_main`의 실시간 YOLO 단계는 `drone_v1.engine`(TensorRT)을 쓰는데 이 PC에 `tensorrt` 파이썬 패키지가 없음 → ultralytics가 첫 프레임에서 `pip install tensorrt`를 **알아서 실행**
- 카메라 없이 띄웠을 때는 프레임이 안 들어와서 이 단계까지 안 가므로 보이지 않음. 카메라 프레임이 들어와야 나타남
- **설치가 끝나도 받은 엔진은 안 맞음:** 선배 PC(RTX 3060 + TensorRT 8.6.1)에서 만든 파일이라 RTX 5060에서는 로드 에러나 종료 가능성이 큼
- **해결 (예정):** 자동 설치가 끝날 때까지 두고 노드는 Ctrl+C → TensorRT 확인 → 이 PC에서 엔진 다시 만들기 (`--imgsz 1920` 필수) → `sahi_main` 재실행. 자세한 명령은 [auto_tracking.md](auto_tracking.md) "다음 할 일"
- 그 전까지는 `.pt`로 실행 (`yolo_detect_node --ros-args -p model_path:=drone_v1.pt`)
