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
