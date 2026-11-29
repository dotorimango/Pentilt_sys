# Pentilt_sys

how to run pentilt_sys

연구실 팬틸트 시스템(WIRIS EO 카메라 + ESP32/Dynamixel 2축 팬틸트 + Livox LiDAR)을 직접 돌려 보면서 정리한 개인 노트입니다.
원본 코드와 공식 문서는 연구실 저장소 `Pan_Tilt_System_with_Sensor_Fusion`(`pantilt_system/docs/`)에 있습니다.

## 문서

| 문서 | 내용 |
|---|---|
| [docs/joystick.md](docs/joystick.md) | 조이스틱으로 팬틸트 조종하기: 켜는 순서, 실행 명령, 조작감 조정, 끄는 순서 |
| [docs/troubleshooting.md](docs/troubleshooting.md) | 처음 셋업하면서 실제로 겪은 문제와 해결 방법 |

## 빠른 실행 (조이스틱)

팬틸트 전원을 먼저 켜고 ESP32 USB를 꽂은 뒤, 일반 터미널 2개에서:

```bash
# 터미널 1
source ~/colcon_ws/install/setup.bash
ros2 run joy joy_node
```

```bash
# 터미널 2
source ~/colcon_ws/install/setup.bash
ros2 run pantilt_system joystick_pantilt --ros-args -p axis_deadband:=0.25 -p pan_speed_rad_s:=0.3 -p tilt_speed_rad_s:=0.3
```

## 기록

- 2026-11-30: 노트북 셋업, 조이스틱 조종 첫 성공
