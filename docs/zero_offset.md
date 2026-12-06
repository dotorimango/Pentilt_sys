# 팬틸트 영점 맞추기 (2026-12-06)

선배 지시: **1. 팬틸트 완전 영점화**, **2. joy_node를 따로 안 켜고 .bat처럼 파일 하나로 조이스틱 실행**.
전시회에 나갈 예정이라고 들음 (지난번 도커 작업도 이것 때문인 듯).

## 영점이 틀어지는 이유

- 팬틸트의 0점은 **모터(Dynamixel) 안에 정해진 고정 위치**다. 켰던 자리나 껐던 자리가 0이 되는 게 아니다.
- ESP32(`pantilt_wifi.ino`)는 켜질 때마다 보정값(offset)을 0으로 초기화하고 모터 원점(0,0)으로 간다.
  PC가 시리얼 포트를 열 때도 ESP32가 리셋되어 보정값이 0이 된다.
- 그런데 모터 원점이 진짜 정면과 조금 어긋나 있어서, 켤 때마다 **항상 같은 만큼** 삐뚤어져 있다.
- 노드별 보정값 적용 (2026-12-06 기준 원본 코드)

| 노드 | 보정값 파일 읽음 | 0의 의미 |
|---|---|---|
| 키보드 `keyboard_to_serial_pantilt` / 자동추적 `yolo_to_serial_pantilt` | O | 사람이 맞춘 정면 |
| 조이스틱 `joystick_pantilt` | X | 모터 원점 (삐뚤어져 있음) |

보정값 파일: `~/Documents/pantilt_offset_current.json` (원래 이 노트북엔 없었음)

## 측정 결과

`tools/pantilt_measure.py`(ROS 없이 ESP32에 각도를 그대로 보내는 스크립트, 시작 시 보정값 0으로 리셋)로 측정.

| 축 | 보정값 | rad | 측정 방법 |
|---|---|---|---|
| pan (좌우, yaw) | **-3.225°** | -0.056287 | `p -3.225`에서 육안 정면 |
| tilt (위아래, pitch) | **+0.495°** | +0.008639 | `t 0.495`에서 수평계로 수평 |

- 0을 보냈을 때 정면이 아니었으므로 **0점 자체가 어긋난 것(영점 오프셋)**이 맞다.
- 각도 크기(스케일) 오차는 따로 재지 않았다. 의심되면 `p 90`/`p -90`이 실제로 90°인지 확인.
- 펌웨어 기준 부호 그대로 잰 값이므로 ESP32 `PO`/`TO`에 그대로 넣으면 된다.

```bash
python3 ~/pantilt_tools/pantilt_measure.py   # 일반 터미널에서 (Python >>> 창 안에서 치면 invalid syntax)
# p -3.225 / t 0.495 / 0 / q    ← p와 숫자 사이 띄어쓰기 필수, 한/영 확인
```
- 시작할 때 `ERR CMD: (깨진 글자)`가 한두 번 뜨는 건 리셋 중 들어간 쓰레기 바이트라 무시해도 된다.

## 해둔 것 (연구실 저장소에는 커밋 안 함)

> 이후 실장비 확인 완료·자동 리셋/주기 재전송 추가 → 최신은 [exhibit.md](exhibit.md)와 [exhibit/exhibit_joystick.patch](../exhibit/exhibit_joystick.patch). 아래 drafts는 옛 초안.

| 무엇 | 위치 | 상태 |
|---|---|---|
| 보정값 파일 저장 | `~/Documents/pantilt_offset_current.json`, 기록 `~/Documents/pantilt_offset_log.jsonl` | 저장됨 |
| 조이스틱 노드가 시작 시 보정값 재전송 (PING→PONG으로 ESP32 부팅 끝날 때까지 기다린 뒤 TO/PO 2회) | `pantilt_system/joystick_pantilt.py`, 변경분 [drafts/joystick_pantilt_offset.patch](../drafts/joystick_pantilt_offset.patch) | 가짜 시리얼로만 확인, **실기 확인 전** |
| joy_node + joystick_pantilt 한 번에 실행 (업무 2 초안) | `pantilt_system/launch/joystick.launch.py`, 사본 [drafts/joystick.launch.py](../drafts/joystick.launch.py) | **빌드 안 함**, 아직 실행 불가 |

되돌리기: 연구실 저장소에서 `git checkout pantilt_system/pantilt_system/joystick_pantilt.py`, launch 파일·json 삭제.

## 영점을 넣을 수 있는 곳

| 어디 | 효과 | 주의 |
|---|---|---|
| 펌웨어 시작 보정값 (`tilt_offset`/`pan_offset` 초기값) | **전원 켜자마자 정면**, 어떤 PC/노드든 | ESP32 재업로드 필요. 저장소 .ino가 실제 ESP32 것과 같은지 모름 → **먼저 `esptool read_flash`로 백업** |
| 노드가 보정값 파일 전송 (지금 한 것) | 노드 켠 뒤부터 정면 | PC마다 파일 필요 |
| 모터 Homing Offset | 가장 근본적 | 모터 설정을 직접 건드림 |

## .bat 이야기 (업무 2)

- 선배가 **확실히 ".bat"**이라고 함. `.bat`은 Windows 배치 파일(더블클릭으로 명령 묶음 실행) → **전시 PC가 Windows**일 가능성이 높음.
- 예상 구성: Windows PC → `start_joystick.bat` 더블클릭 → 도커 컨테이너 → joy_node + joystick_pantilt + 영점 보정.
- 난관: Windows 도커(Docker Desktop/WSL2)는 USB를 자동으로 안 넘긴다.
  - ESP32 시리얼: `usbipd-win`으로 넘기기 가능 (.bat 안에 넣을 수 있음)
  - 조이스틱: WSL 기본 커널에 조이스틱 드라이버가 없어 **안 될 수도 있음** → 직접 시험 필요
  - 안 되면 B안: 조이스틱만 Windows 쪽 작은 프로그램이 읽어 도커로 전달
- Ubuntu라면 `.sh` + 바탕화면 아이콘(.desktop)으로 간단히 끝남.

## 전시용으로 챙기면 좋을 것 (제안)

1. 영점은 펌웨어에 (전원만 켜도 정면)
2. 안전장치: 조이스틱 입력이 끊기면 멈춤(지금은 joy_node가 죽으면 마지막 입력대로 ±3rad까지 계속 돎), 회전 범위·속도 축소
3. 켜는 순서 실수 대비: ESP32가 모터를 못 찾으면 DTR 리셋 자동화
4. (선택) 일정 시간 조작 없으면 정면 복귀

## 선배께 물어볼 것 → 답변 받음, 결과는 [exhibit.md](exhibit.md)

1. 전시회 때 돌릴 PC가 **Windows**인가요? 미리 받아서 시험해 볼 수 있나요?
2. .bat 하나 더블클릭하면 **도커 켜지고 조이스틱까지 바로** 되게 하면 되나요?
3. 영점은 **전원 켜자마자** 정면이어야 하나요, **프로그램 실행 시** 정면이면 되나요? (전자면 펌웨어 수정, 백업 후 진행)
4. 전시 때 **조이스틱만** 보여주나요, **자동추적**도 보여주나요?
