# 자동추적 (YOLO 드론 탐지 → 팬틸트 추적)

2026-12-04 정리. 선배에게 받은 드론 모델(`drone_v1`)을 이 노트북에 넣고 탐지 노드 실행까지 확인한 상태입니다.
GPU(NVIDIA 드라이버)가 아직 없어서 **지금은 CPU로만 돌아가고 느립니다** (아래 "지금 상태").

## 받은 파일 (선배 메일 1/4)

| 파일 | 내용 |
|---|---|
| `drone_v1.pt` | 드론 탐지 모델 원본. 클래스 0 drone, 1 bird, 2 OPPAV, 3 CB_UAM, 4 VS210 → 팬틸트는 0번 drone만 따라감 |
| `drone_v1.engine` | 위 모델을 TensorRT로 변환한 것. **선배 PC(RTX 3060 + TensorRT 8.6.1) 전용이라 이 노트북에선 못 씀** |
| `MODELS.md` | 모델 목록 설명 (연구실 저장소 `pantilt_system/docs/08_모델목록.md`와 같은 내용) |
| `README_인수인계_모델설명.md` | 인수인계 설명. 메일 2~4/4(헬기 등 다른 모델)는 아직 안 받음 |

## 이 노트북에서 한 설치 (2026-12-04)

```bash
# 1. 모델 폴더 (코드가 모델을 찾는 기본 위치)
mkdir -p ~/pantilt_models
cp ~/Downloads/drone_v1.pt ~/Downloads/drone_v1.engine ~/Downloads/MODELS.md ~/pantilt_models/

# 2. ultralytics (YOLO 라이브러리)
#    그냥 pip install 하면 numpy 2.x / pip opencv 가 깔려 cv_bridge 가 깨질 수 있어서
#    의존성 없이 설치하고, 필요한 것만 numpy 1.21.5 고정해서 따로 설치
pip3 install --user --no-deps "ultralytics==8.3.94" ultralytics-thop py-cpuinfo
echo "numpy==1.21.5" > /tmp/c.txt
pip3 install --user -c /tmp/c.txt tqdm "pandas<2" "seaborn<0.13"
```

확인:

```bash
python3 -c "from ultralytics import YOLO; print(YOLO('$HOME/pantilt_models/drone_v1.pt').names)"
# {0: 'drone', 1: 'bird', 2: 'OPPAV', 3: 'CB_UAM', 4: 'VS210'}
```

## 지금 상태

| 항목 | 상태 |
|---|---|
| 모델 로드, 클래스 확인 | ✅ |
| `yolo_detect_node` 실행 (`.pt`) | ✅ |
| 탐지 속도 | ⚠️ CPU 1920 해상도 약 0.34초/장 (≈3Hz) — 추적용으로는 느림 |
| NVIDIA 드라이버 | ❌ 미설치 (그래픽카드: RTX 50 계열, PCI ID 2d19) |
| `.engine` (TensorRT) | ❌ 받은 파일은 이 GPU에서 못 씀 → 드라이버 설치 후 다시 만들어야 함 |
| launch (`tracking` / `bringup_all`) | ❌ 기본으로 `.engine`을 불러오므로 엔진 다시 만들기 전엔 실패 |

## 지금 실행하는 법 (CPU, 느림)

카메라를 먼저 켜고([camera.md](camera.md)), **조이스틱 노드는 끈 상태**에서 (시리얼 포트를 한 노드만 쓸 수 있음).

터미널마다 먼저 `source ~/colcon_ws/install/setup.bash`

```bash
# 터미널 A: 드론 탐지 (.pt 사용)
ros2 run pantilt_system yolo_detect_node --ros-args -p model_path:=drone_v1.pt

# 탐지 화면 보기
ros2 run rqt_image_view rqt_image_view /yolo/pantilt/debug_image

# 터미널 B: 팬틸트 자동추적 — 실행하면 바로 움직이니 주변 확인
ros2 run pantilt_system yolo_to_serial_pantilt
```

끌 때: 터미널 B(자동추적)부터 Ctrl+C → 터미널 A.

## 다음 할 일: GPU 설정

### 1. NVIDIA 드라이버 설치 (일반 터미널에서, sudo 필요)

```bash
sudo apt install nvidia-driver-595-open
sudo reboot
```

재부팅 후 확인:

```bash
nvidia-smi                                                   # 그래픽카드 정보가 나와야 함
python3 -c "import torch; print(torch.cuda.is_available())"  # True 여야 함
```

### 2. 이 GPU용 엔진 다시 만들기 (드라이버 설치 후)

TensorRT 설치 후 연구실 스크립트로 변환합니다. **imgsz는 반드시 1920** (다르게 넣으면 에러 없이 탐지가 크게 빠짐).

```bash
python3 ~/colcon_ws/Pan_Tilt_System_with_Sensor_Fusion/pantilt_system/scripts/export_engine.py \
    ~/pantilt_models/drone_v1.pt --imgsz 1920 --force
```

엔진이 만들어지면 원래 방법대로 실행:

```bash
ros2 launch pantilt_system bringup_all.launch.py target:=drone_v1
```

### 참고

- Docker 개발환경([docker.md](docker.md))에는 GPU 연결을 안 해 뒀으므로, 자동추적은 당분간 도커 밖에서 실행합니다.
- 점검 스크립트: `python3 ~/colcon_ws/Pan_Tilt_System_with_Sensor_Fusion/pantilt_system/scripts/check_setup.py --target drone_v1`
