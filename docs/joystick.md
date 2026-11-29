# 조이스틱으로 팬틸트 조종하기

조이스틱 조종만 할 때 기준입니다. WIRIS 카메라, LiDAR, YOLO 자동추적은 켜지 않아도 됩니다.

## 구조

```
조이스틱 → joy_node → /joy 토픽 → joystick_pantilt → 시리얼(/dev/ttyUSB0, 115200) → ESP32 → Dynamixel (tilt=ID 1, pan=ID 2)
```

- `joy_node`: 조이스틱 입력을 읽어서 `/joy`로 발행 (`ros-humble-joy` 패키지)
- `joystick_pantilt`: `/joy`를 받아서 ESP32에 `T <rad>`, `P <rad>` 명령을 보냄 (`pantilt_system` 패키지)

## 준비물 (한 번만)

| 항목 | 확인 방법 |
|---|---|
| ROS2 Humble, `ros-humble-joy` | `ros2 pkg executables joy` |
| `pantilt_system` 빌드 | `ros2 pkg executables pantilt_system`에 `joystick_pantilt`가 보이는지 |
| 시리얼 권한 | `groups`에 `dialout`이 있는지 (없으면 `sudo usermod -aG dialout $USER` 후 재로그인) |
| `brltty` 제거 | `dpkg -l brltty`가 설치 안 됨으로 나오는지 ([트러블슈팅](troubleshooting.md#2-esp32-포트가-1초-만에-사라짐) 참고) |
| `pyserial` | `python3 -c "import serial"`이 에러 없이 끝나는지 (없으면 `pip3 install --user "pyserial>=3.5"`) |

## 켜는 순서

1. 케이블 연결
   - 이더넷: 메인컴퓨터 1번, WIRIS 2번, LiDAR 3번 (조이스틱만 쓸 땐 없어도 됨)
   - 조이스틱 USB를 노트북에 연결
2. **팬틸트 본체 전원 켜기**
   - WIRIS 전원 단자가 약하니 본체에 충격 주지 말 것
   - LiDAR나 이더넷에 전원이 안 들어오면 팬틸트 안쪽 시가잭 버튼을 한 번 꾹 누름
3. **그다음에 ESP32 USB를 노트북에 연결**
   - ESP32는 켜질 때 딱 한 번만 모터를 찾고 토크를 겁니다. 모터 전원보다 먼저 켜지면 모터를 못 찾아서 명령을 받아도 안 움직입니다.
   - 이미 꽂혀 있었다면 노트북 쪽 USB를 한 번 뽑았다 꽂기
4. 장치 확인
   ```bash
   ls /dev/ttyUSB* /dev/input/js*
   ```
   `/dev/ttyUSB0`(ESP32)과 `/dev/input/js0`(조이스틱)이 둘 다 보여야 합니다.

## 실행

Claude Code의 `!` 말고 **일반 터미널**(`Ctrl + Alt + T`)을 2개 엽니다.

**터미널 1**
```bash
source ~/colcon_ws/install/setup.bash
ros2 run joy joy_node
```

**터미널 2**
```bash
source ~/colcon_ws/install/setup.bash
ros2 run pantilt_system joystick_pantilt --ros-args -p axis_deadband:=0.25 -p pan_speed_rad_s:=0.3 -p tilt_speed_rad_s:=0.3
```

- 켜는 순간 팬틸트가 정면(0, 0)으로 한 번 이동할 수 있으니 주변을 먼저 확인
- 스틱을 밀면 터미널 2에 `[JOY] pan=... tilt=... | send P=... T=...` 로그가 올라옵니다
- 터미널 2에 실수로 `joy_node`를 한 번 더 켜지 않도록 주의 (`ros2 node list`로 확인)

## 조이스틱 조작

| 입력 | 동작 |
|---|---|
| 스틱 좌우 (axis 0) | pan |
| 스틱 앞뒤 (axis 1) | tilt |
| 0번 버튼 (방아쇠) | 정면(0, 0)으로 복귀 |
| axis 5 (모자 스위치) | WIRIS 줌 (WIRIS 드라이버가 켜져 있을 때만) |

스틱은 **속도**를 정합니다. 민 만큼 그 방향으로 계속 돌고, 놓으면 멈춥니다. 스틱 위치가 곧 각도가 되는 방식이 아닙니다.

## 조작감 조정 (파라미터)

기본값 그대로 켜면 너무 예민합니다 (스틱을 8%만 기울여도 움직임). 켤 때 `--ros-args -p 이름:=값`으로 바꿀 수 있습니다. 코드는 안 고쳐도 됩니다.

| 파라미터 | 기본값 | 추천 시작값 | 의미 |
|---|---|---|---|
| `axis_deadband` | 0.08 | 0.25 | 이 값 이상 기울여야 움직임. 예민하면 올리기 (0.3~0.4) |
| `pan_speed_rad_s` | 0.8 | 0.3 | 끝까지 밀었을 때 pan 속도 (rad/s) |
| `tilt_speed_rad_s` | 0.8 | 0.3 | 끝까지 밀었을 때 tilt 속도 (rad/s) |
| `enable_button` | -1 (안 씀) | 1 | 이 버튼을 누르고 있을 때만 움직임. 실수 방지용 |
| `pan_axis` / `tilt_axis` | 0 / 1 | | 축 번호. `ros2 topic echo /joy`로 확인 |
| `pan_axis_sign` / `tilt_axis_sign` | -1.0 / 1.0 | | 방향이 반대면 부호 바꾸기 |

- 스틱을 놓아도 한참 더 가면 속도(`*_speed_rad_s`)를 낮추기. 노드가 목표 각도를 모터보다 빨리 올려서 모터가 뒤늦게 따라가는 현상입니다.
- 버튼 0번(방아쇠)은 이미 정면 복귀에 쓰이니 `enable_button`으로 쓰지 말 것

> TODO: 실제로 써 보고 딱 맞는 deadband와 속도 값을 정하면 여기에 적기

## 끄는 순서

1. 방아쇠(0번 버튼)로 정면 복귀. 전원을 끄면 모터 힘이 빠져서 tilt가 카메라 무게로 처질 수 있으니, 필요하면 손으로 받치기
2. 터미널 2 (`joystick_pantilt`) → `Ctrl+C`
3. 터미널 1 (`joy_node`) → `Ctrl+C`
4. 팬틸트 본체 전원 끄기
5. 필요하면 케이블 정리 (USB는 노트북 쪽에서 뽑기)

## 주의

- 시리얼 포트는 **한 노드만** 열 수 있습니다 (`serial_guard.py`, exclusive). 조이스틱, 키보드(`keyboard_to_serial_pantilt`), 자동추적(`yolo_to_serial_pantilt`)은 동시에 못 켭니다. 이미 켜진 게 있으면 나중에 켠 쪽이 pid를 출력하고 바로 종료됩니다.
- 자동추적 launch를 켜 둔 상태에서 조이스틱 노드를 끄면, 그 순간 자동추적이 포트를 잡고 팬틸트를 움직이기 시작합니다.
- 명령(`[JOY]` 로그)은 나가는데 안 움직이면: `joystick_pantilt` 끄기 → ESP32 **EN(RST) 버튼** → 노드 다시 켜기. 전원이 다 들어온 상태에서는 USB를 뽑았다 꽂아도 ESP32가 재부팅되지 않을 수 있음 ([트러블슈팅 8, 10](troubleshooting.md))
- ESP32 USB를 뽑으면 `joystick_pantilt`는 종료됨. 다시 꽂은 뒤 노드를 다시 켜야 함
- 조이스틱 노드는 영점 오프셋 파일을 읽지 않습니다. 정확한 정면 기준이 필요하면 `keyboard_to_serial_pantilt`로 영점을 맞추고 끈 다음 조이스틱 노드를 켜세요.
