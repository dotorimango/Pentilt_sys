# WIRIS Enterprise 카메라

Workswell WIRIS Enterprise. 팬틸트 시스템에서는 EO(가시광) 영상을 탐지 입력으로 쓰고, 줌을 조이스틱/자동추적에서 제어합니다.
먼저 [network.md](network.md)대로 이더넷과 IP가 잡혀 있어야 합니다 (`ping 10.0.0.230`).

## 실행 (순서 중요)

터미널마다 먼저 `source ~/colcon_ws/install/setup.bash`

**터미널 1: 명령 노드 (먼저)**
```bash
ros2 launch wiris_enterprise_cam_driver_ros2 wiris_service.launch.py
```
`EO video mode enable -> OK`가 나오면 정상. **30초 기다림.**

**터미널 2: 영상 노드 (30초 뒤)**
```bash
ros2 launch wiris_enterprise_cam_driver_ros2 wiris_stream.launch.py
```

**터미널 3: 영상 보기**
```bash
ros2 run rqt_image_view rqt_image_view /wiris/eo/image_raw_reliable
```

- 영상 노드만 켜면 영상이 안 나옴. 카메라는 명령 노드가 이더넷 모드(`SETH TRUE`)를 켜야 RTSP 영상을 내보냄
- 토픽 이름은 **`/wiris/eo/image_raw_reliable`** (밑줄). `/wiris/eo/image_raw/reliable`(슬래시)이 아님
- 2026-11-30 확인: 1280×720, bgr8, 약 18Hz

## 확인

| 명령 | 정상 |
|---|---|
| `ros2 node list` | `/wiris_service`, `/wiris_stream_eo` |
| `ros2 topic hz /wiris/eo/image_raw_reliable` | 15Hz 이상 |
| `ping 10.0.0.230` | 응답 있음 |

## 조이스틱 줌

카메라 노드가 켜진 상태에서 `joystick_pantilt`를 켜면 **모자 스위치(axis 5)**로 줌 인/아웃 ([joystick.md](joystick.md)). 줌 서비스: `/wiris_cam/srv/zoom_ctrl`, 현재 줌 단계: `/wiris_cam/pub/eo_zoom_index`

## 끄는 순서

영상 보기 창 닫기 → 터미널 2 `Ctrl+C` → 터미널 1 `Ctrl+C`

## 사양 참고

| 항목 | 값 | 출처 |
|---|---|---|
| 입력 전압 | 9~36 V DC (일반 Enterprise) / 12 V DC (Enterprise G, 예비 데이터시트) | Workswell 데이터시트(2021), Harris Aerial, Enterprise G preliminary datasheet(2026-02) |
| 소비 전력 | 평균 약 18~19 W, 최대 21 W | 위와 같음 |
| 커넥터 | 자료마다 다름 (동축 2.1×5.5mm / HARTING 2핀) | 위와 같음 |

- 연구실 카메라가 일반형인지 G형인지는 본체 라벨로 확인할 것
- 팬틸트 안에서는 이미 배선돼 있으므로 따로 전원을 줄 일은 보통 없음. **전원 단자가 약하니 충격 주지 말 것**
- 카메라 본체에 "Ethernet SDK Protocol" 라이선스가 없으면 명령이 전부 `ERR`. 드라이버 라이선스 키는 연구실 저장소 `config/full_params.yaml`에 있음 (그래서 연구실 저장소는 private 유지)
