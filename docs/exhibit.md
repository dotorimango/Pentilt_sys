# 전시용 조이스틱 실행 (2026-12-06)

바탕화면 아이콘 **"팬틸트 조이스틱"** 더블클릭 → 도커 → 조이스틱 조작. 실행할 때 영점이 자동으로 맞춰진다.

## 선배 답변 (2026-12-06)

| 질문 | 답 |
|---|---|
| 전시 PC OS | **리눅스** → `.bat` 대신 `.sh` + 바탕화면 아이콘(`.desktop`) |
| 실행 범위 | 파일 하나 더블클릭 → 도커 → 조이스틱 조작까지. 방법은 알아서 |
| 영점 시점 | **프로그램 실행 시** 맞으면 됨 → 펌웨어 수정 안 함 |
| 전시 내용 | 조이스틱 조작까지만 (자동추적 X). 조작 안 할 수도 있음 (대비용) |

## 쓰는 법 (이 노트북)

1. 팬틸트 전원 켜기 → ESP32 USB, 조이스틱 USB 꽂기
2. 바탕화면 **팬틸트 조이스틱** 더블클릭 (처음엔 "실행 허용" 물어보면 허용)
3. 터미널 창에서 확인
   - `[ESP32] [DXL] Tilt motor found` / `Pan motor found`
   - `[OFFSET] 저장된 오프셋 적용: TO=+0.008639 PO=-0.056287 rad`
4. 방아쇠(0번) = 정면 복귀
5. 끝낼 때: 방아쇠로 정면 복귀 → **창 닫기** (Ctrl+C도 됨) → 전원 off

USB를 안 꽂고 실행하면 "USB를 꽂아 주세요"라고 뜨고 꽂을 때까지 기다린다.

## 동작 방식

| 무엇 | 내용 |
|---|---|
| 도커 이미지 `pantilt_joystick` | 조이스틱 전용 (ROS humble + joy + pyserial). GPU·torch 없음. 선배 원본 Dockerfile(자동추적용)은 그대로 둠 |
| 처음 실행 | 이미지가 없으면 자동 빌드 (인터넷 필요, 몇 분) |
| ESP32 자동 리셋 | 시작할 때 DTR/RTS로 ESP32를 리셋 → 모터 전원보다 ESP32가 먼저 켜져 모터를 못 잡는 문제 해결. **리셋 버튼 누를 필요 없음** |
| 영점 | 시작 시 + **2초마다** ESP32에 다시 보냄 → 누가 리셋 버튼을 눌러도 2초 안에 복구 |
| 영점 파일 | `~/Documents/pantilt_offset_current.json` 있으면 그것, 없으면 저장소의 `exhibit/pantilt_offset.json` (같은 팬틸트면 그대로 씀) |
| 노드가 죽으면 | 2초 뒤 자동 재시작 (USB 흔들림 대비) |
| 창 닫기 | 도커 컨테이너까지 정리 (시리얼 포트 안 붙잡음) |

### 실장비 확인 (2026-12-06)

- 아이콘 실행 → 모터 2개 found, ESP32가 실제로 들고 있는 값 `TO=0.0086 PO=-0.0563` 확인 (영점 정상)
- 처음 버전에서 영점이 안 맞았던 이유: 실행 후 ESP32가 작동을 안 해 리셋 버튼을 눌렀고, ESP32는 부팅 때 영점을 0으로 초기화함 → 자동 리셋 + 2초마다 재전송으로 해결

## 다른 리눅스 PC에서 쓰기

이 코드는 **연구실 저장소에 올리지 않았다** (이 노트북에만 커밋 `ff0b640`).
그래서 연구실 저장소를 받은 뒤, 이 저장소의 [exhibit/exhibit_joystick.patch](../exhibit/exhibit_joystick.patch)를 덮어씌워야 한다.

### 한 번만 할 것

```bash
# 1. 도커 설치 (devcontainer/install_docker.sh 또는 공식 문서) 후
sudo usermod -aG docker $USER        # 그 다음 로그아웃/로그인

# 2. brltty 제거 (ESP32 USB를 가로챔)
sudo apt remove brltty

# 3. 코드 받기 (두 저장소 모두 private → GitHub 로그인 필요)
git clone -b wang https://github.com/JINyL29/Pan_Tilt_System_with_Sensor_Fusion.git ~/Pan_Tilt_System_with_Sensor_Fusion
git clone https://github.com/dotorimango/Pentilt_sys.git ~/Pentilt_sys
cd ~/Pan_Tilt_System_with_Sensor_Fusion
git apply ~/Pentilt_sys/exhibit/exhibit_joystick.patch

# 4. 바탕화면 아이콘 만들기
bash exhibit/install_icon.sh
```

그다음은 위 "쓰는 법"과 같다. 첫 실행 때 이미지를 빌드하므로 인터넷이 필요하다.

### 주의

- 전시장에 인터넷이 없으면: 이 노트북에서 이미지를 파일로 저장해 USB로 옮긴다
  ```bash
  docker save pantilt_joystick | gzip > pantilt_joystick.tar.gz   # 이 노트북
  docker load < pantilt_joystick.tar.gz                           # 전시 PC
  ```
- USB 시리얼 장치가 여러 개면 ESP32가 `ttyUSB0`가 아닐 수 있다 → `PANTILT_SERIAL_DEV=/dev/ttyUSB1 bash exhibit/run_joystick.sh`
- 오류 보고 팝업(System program problem detected)이 거슬리면: `sudo systemctl disable --now apport`
- 연구실 저장소에 올리게 되면 패치 단계 없이 `git clone`만으로 된다

## 남은 것 (선택)

- 조이스틱 입력이 끊겼을 때 멈추는 안전장치가 없다 (joy_node가 죽으면 마지막 입력 방향으로 계속 움직일 수 있음). 무인 전시라면 넣는 게 좋음
- 다른 PC에서 실제 테스트는 전시 PC가 정해진 뒤
