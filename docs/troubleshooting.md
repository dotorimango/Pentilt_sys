# 트러블슈팅 (2026-11-30 노트북 셋업 중 실제로 겪은 것)

환경: Ubuntu 22.04, ROS2 Humble, 조이스틱 Logitech Extreme 3D Pro, ESP32 (USB 칩 CH340)

## 한눈에

| # | 증상 | 원인 | 해결 |
|---|---|---|---|
| 1 | 시리얼 포트를 열 때 Permission denied | 계정이 `dialout` 그룹에 없음 | `sudo usermod -aG dialout $USER` 후 재로그인 |
| 2 | `/dev/ttyUSB0`가 안 보임 | `brltty`가 포트를 빼앗아 감 | `sudo apt remove brltty` 후 USB 다시 꽂기 |
| 3 | `joystick_pantilt` 실행 시 "모듈을 찾을 수 없다" | `pyserial` 미설치 | `pip3 install --user "pyserial>=3.5"` |
| 4 | 노드는 돌고 `[JOY]` 로그도 나오는데 안 움직임 | ESP32가 모터 전원보다 먼저 켜짐 (추정) | 팬틸트 전원 켠 상태에서 ESP32 USB 다시 꽂기 |
| 5 | 스틱과 상관없이 지 멋대로 움직이는 느낌 | 너무 예민함 (deadband 0.08) | `axis_deadband`를 올리고 속도를 낮춰서 실행 |
| 6 | 노드를 켰는데 조이스틱만 반응하고 팬틸트 명령이 안 나감 | 터미널 2에 `joy_node`를 또 켬 | `ros2 node list` 확인, 터미널 2에서 `joystick_pantilt` 실행 |
| 7 | Ubuntu에 "ros2 has stopped unexpectedly" 팝업 | `timeout`으로 `ros2 topic echo`를 강제 종료함 | 무시해도 됨. `ros2 topic echo --once` 쓰기 |
| 8 | 잘 되다가 갑자기 안 움직임 (명령은 들어감) | 모터 토크가 꺼진 상태 (모터 전원이 끊겼다 들어온 것으로 추정) | 노드 끄고 ESP32 EN/RST 버튼 또는 USB 다시 꽂기 → 노드 다시 켜기 |
| 9 | 이더넷 링크가 전혀 안 잡힘 (`carrier=0`) | 센서 쪽 전원(인버터)이 안 켜져 스위치와 LiDAR가 꺼져 있었음 | 센서 전원 켜기, 인버터 확인 ([network.md](network.md)) |
| 10 | ESP32 USB를 다시 꽂았는데도 안 움직임 | ESP32가 USB 재연결로 재부팅되지 않음. `joystick_pantilt`는 USB를 뽑는 순간 종료됨 | ESP32 EN 버튼(또는 DTR 리셋) 후 `joystick_pantilt` 다시 실행 |
| 11 | 카메라 영상이 rqt에 안 나옴 | 명령 노드(`wiris_service`) 없이 영상 노드만 켬 + 토픽 이름 틀림 | service → 30초 → stream, 토픽 `/wiris/eo/image_raw_reliable` |
| 12 | `ros2 node list`에 "share an exact name" 경고 | `lidar.launch.py`를 두 번 실행 | 하나만 남기고 `Ctrl+C` |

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

**예방:** 팬틸트 전원 먼저 → ESP32 USB 나중. 이미 꽂혀 있으면 노트북 쪽 USB를 뽑았다 꽂기.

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

## 5. 지 멋대로 움직이는 느낌

고장이 아니라 설정 문제였습니다. 기본값은 스틱이 중앙에서 8%만 벗어나도 움직이고(`axis_deadband = 0.08`), 속도도 0.8 rad/s로 빠른 편입니다.

```bash
ros2 run pantilt_system joystick_pantilt --ros-args -p axis_deadband:=0.25 -p pan_speed_rad_s:=0.3 -p tilt_speed_rad_s:=0.3
```

스틱을 놓아도 한참 더 가는 경우, 노드가 목표 각도를 모터가 따라가는 속도보다 빨리 올리기 때문입니다. 속도를 낮추면 줄어듭니다.

참고: 펌웨어의 모터 속도 램프 `PROFILE_VELOCITY_VAL = 60`, `PROFILE_ACCELERATION_VAL = 20`은 주석상 X-series 단위 기준입니다. 실제 모터 모델은 아직 확인 못 했습니다. 모터 자체를 더 빠르게 하려면 펌웨어 값을 바꾸고 다시 업로드해야 하므로 선배와 먼저 확인할 것.

## 6. 노드 중복 실행

터미널 2에 `joystick_pantilt` 대신 `joy_node`를 또 켜서, `joy_node`만 2개 돌고 팬틸트 명령을 보내는 노드는 없었습니다.

```bash
ros2 node list
```

정상이면 `/joy_node`와 `/joy_to_serial_pantilt`가 하나씩 보여야 합니다. (`joystick_pantilt`의 노드 이름은 `joy_to_serial_pantilt`)

## 7. "ros2 has stopped unexpectedly" 팝업

`timeout 3 ros2 topic echo ...`처럼 ros2 명령을 강제로 끄면 Ubuntu 오류 보고(apport)가 비정상 종료로 보고 팝업을 띄웁니다. 팬틸트와는 무관합니다.

- 어떤 프로그램이 죽었는지는 `/var/crash/`의 `.crash` 파일에서 `ProcCmdline:` 줄로 확인 가능
- 값 한 번만 볼 때는 `ros2 topic echo --once /joy` 사용

## 8. 잘 되다가 갑자기 안 움직임 (명령은 들어감)

조이스틱으로 잘 움직이다가 (중간에 팬틸트 전원을 껐다 켬) 다시 안 움직였습니다. 4번과 증상은 같습니다.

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
- USB를 다시 꽂았을 때도 안 풀린 이유는 확인 못 함 (그때의 부팅 로그 없음). 그 순간 모터 전원이 아직 안정되지 않았던 것으로 추정

### 해결

1. `joystick_pantilt` 끄기 (`Ctrl+C`)
2. 팬틸트 본체 전원이 완전히 들어와 있는지 확인
3. ESP32 보드의 **EN(RST) 버튼**을 한 번 누르기 (USB를 뽑았다 꽂아도 같음)
4. 노드 다시 켜기

ESP32 리셋 후에는 목표가 0, 0이 되므로 팬틸트가 정면으로 이동할 수 있음. 직접 확인하려면 4번 절의 확인 스크립트 사용.

### 근본 해결 (미적용, 선배와 상의 필요)

펌웨어 `loop()`에서 주기적으로(예: 1초마다) 모터 토크 상태를 읽어서, 꺼져 있으면 다시 `torqueOn()` 하도록 수정. 연구실 펌웨어 변경 + ESP32 재업로드가 필요함.

## 9. 이더넷 링크가 전혀 안 잡힘

USB-C 랜 어댑터는 인식되는데(`lsusb`에 RTL8153) `carrier=0`, `NO-CARRIER`. IP 설정 이전 단계 문제로, 케이블 반대편에서 신호가 안 오는 상태.

### 경과 (2026-11-30)

| 시간 | 내용 |
|---|---|
| 06:05 | 노트북 부팅. 이 시점부터 08:16까지 이더넷 링크 기록 **한 번도 없음** (NetworkManager/커널 로그 확인) |
| 07:41 | USB-C 어댑터 다시 꽂음 → 인식은 되지만 링크 없음 |
| ~08:00 | TP-Link 스위치가 차갑고 포트 LED 전부 꺼짐, LiDAR 전원도 안 들어온 것 확인 |
| ~08:10 | 사진으로 전원 구조 확인: 스위치와 LiDAR 어댑터가 **둘 다 차량용 인버터 콘센트**에 꽂혀 있음. 인버터 화면에 23.9V 표시 |
| 08:16 | 센서 전원을 제대로 켜자 링크 1Gbps로 잡힘 |
| 이후 | `pantilt` 프로필로 IP 설정, LiDAR(192.168.1.114) broadcast 수신, 카메라(10.0.0.230) ping 응답 |

### 정리

- 원인: **센서 쪽 전원이 켜지지 않았던 것.** 스위치와 LiDAR가 동시에 꺼져 있었던 건 둘 다 같은 인버터에서 전원을 받기 때문
- 장비 고장 아님. 스위치(TP-Link LS1005G)는 손대지 않았고, 전원을 켠 뒤 정상 동작
- Livox 컨버터를 3D 프린팅 케이스에서 빼면서 케이스를 톱으로 자르고 L렌치로 지렛대처럼 뽑았음. 플라스틱 가루가 포트에 들어갔다가 제거함. **전원을 켠 뒤 LiDAR가 정상으로 broadcast를 보내고 있어서 이 작업으로 인한 문제는 없는 것으로 보임.** PLA 가루는 부도체라 합선 위험은 없음
- 인버터 화면의 23.9V는 아직 해석 못 함 ([network.md](network.md)의 확인 필요 항목)

### 다음에 같은 증상이면

1. 센서 전원이 켜졌는지: 인버터 화면, 스위치 LED, LiDAR 팬 소리
2. 인버터 버튼 2~3초 길게
3. `cat /sys/class/net/enx00e04c3a7390/carrier`가 1이 되는지

## 10. ESP32 USB를 다시 꽂았는데도 안 움직임

- `joystick_pantilt`는 ESP32 USB를 뽑는 순간 시리얼 오류로 **종료**됨. 다시 꽂아도 자동으로 안 켜지므로 직접 다시 실행해야 함
- 2026-11-30 08:37 재연결 후 ESP32의 목표 각도가 뽑기 전 값(`P=0.87`)으로 남아 있었음 → **USB 재연결로 ESP32가 재부팅되지 않았음.** 센서/모터 전원이 들어온 상태에서는 ESP32가 USB 말고 다른 경로로도 전원을 받는 것으로 추정
- 따라서 8번(토크 꺼짐)을 풀 때는 USB 재연결보다 **ESP32 EN(RST) 버튼**이 확실함. 4번 절의 스크립트(DTR/RTS 리셋)도 같은 효과이며, 리셋 후 부팅 로그에서 `Tilt/Pan motor found`, `Torque ON` 확인

## 11. 카메라 영상이 안 나옴

- 영상 노드(`wiris_stream.launch.py`)만 켜고 명령 노드(`wiris_service.launch.py`)를 안 켰음 → 카메라가 RTSP를 안 열어서 영상 토픽 자체가 생성 안 됨
- rqt에서 `/wiris/eo/image_raw/reliable`(슬래시)을 보고 있었음. 실제는 `/wiris/eo/image_raw_reliable`
- 해결: service → 30초 → stream → rqt에서 올바른 토픽 선택 ([camera.md](camera.md))

## 12. 노드 이름 중복 경고

`lidar.launch.py`를 08:19, 08:28 두 번 실행해서 같은 노드가 두 개씩 떴음. 확인:

```bash
ps -eo pid,lstart,cmd | grep "ros2 launch" | grep -v grep
```

하나만 남기고 끌 것.
