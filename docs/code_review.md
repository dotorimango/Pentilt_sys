# 연구실 저장소 전체 코드 검토 (2026-12-06)

- 대상: `JINyL29/Pan_Tilt_System_with_Sensor_Fusion` (private), 로컬 `~/colcon_ws/Pan_Tilt_System_with_Sensor_Fusion`
- 브랜치 **`wang`** (커밋 `81ffd65`, origin/wang과 같음). main과는 `pantilt_system/` 안에서 `droneD.yaml`, `bag_to_csv.py`, `requirements.txt` 3개만 다름
- 범위: 직접 작성된 코드·launch·설정·문서 전부. livox C++ 드라이버와 rapidjson/rapidxml은 원본 그대로인지만 확인
- **코드만 읽은 결과**. 실기 테스트로 확인한 것은 아님. 수정은 아직 안 함

## 자동추적 관련 (드론 자동추적 목표에 직접 영향)

1. **위치형 P 제어** (`yolo_to_serial_pantilt.py`): 명령 = 고정 기준각 + kp·오차. 기준각이 안 갱신되고 오차는 ±1로 잘려서, 타겟 각도의 약 25~39%만 따라감. 타겟이 zoom0 48°, zoom3 27°, zoom5 12°, zoom8 7° 넘게 벗어나면 화면 밖으로 나감 (09-09 사고 설명됨)
2. **줌아웃 비활성** (`bbox_zoom.py`): 2026-09-08 "사용자 요청 임시"로 줌아웃 무시 → 줌이 올라가기만 함. 문서 03/06은 줌아웃이 되는 것처럼 적혀 있음. 줌 판단도 선택된 타겟이 아니라 가장 큰 bbox 기준
3. **UKF 설정** (`pantilt_position_ukf.py`): `max_range_m=500`이라 먼 거리 관측이 버려짐, 초기 P·거리 잡음이 작아 재초기화가 잦을 수 있음, 실제 서보 위치가 아니라 명령각 사용
4. **arbitration 좌표계 불일치**: LIDAR_DIRECT 점과 UKF 출력이 다른 좌표계인데 둘 다 `pantilt_camera`로 발행. 카메라 분기는 `/bt/video_ok`(sahi_main만 발행)가 필요해 `use_sahi:=false`면 항상 LOST

## LiDAR / IMU

5. **LiDAR 장착 위치 가정이 코드마다 다름**: `ukf_lidar_fusion`·`bbox_lidar_projection`·IMU 캘리브레이션은 "LiDAR가 헤드에 같이 달림", `cluster_distance_fusion`은 "LiDAR 고정"으로 계산. 헤드에 달렸다면 pan/tilt 0 근처에서만 맞음. 09-10 보정값(tilt +3.14°)은 그 bag의 평균 tilt를 흡수한 값일 수 있음 → **실물 확인 필요 (답 대기)**
6. 클러스터 `min_samples=60`인데 드론 100m≈30점, 200m≈20점 → 드론급은 거의 안 잡힘. `centroid_publisher`는 쓰는 곳 없이 CPU만 사용
7. `bbox_lidar_projection`은 1920x1080 가정, 실제 카메라는 1280x720

## WIRIS 카메라

8. `wiris_service_node`: TCP 하나·스레드 하나에서 GLRD 10Hz(레이저 없어 항상 ERR), 줌 조회 1Hz×2, ping을 차단 방식으로 처리. 한 번 늦으면 응답이 밀려 다른 명령 응답을 읽을 수 있음 → "같은 명령이 OK/ERR 들쑥날쑥"의 원인 후보. 줌 단계도 최대 1초 늦음
9. EO 스트림 노드는 RTSP가 끊겨도 재연결 안 함 (IR 노드는 함) → 영상만 조용히 멈춤

## 설치 / 빌드

10. `install.sh`: README대로 `~/colcon_ws/src/`에 clone하면 src 안에서 빌드됨. pip opencv 지운 뒤 ultralytics가 다시 깔아버림
11. `Dockerfile`: torch cu124 → RTX 50 계열(이 노트북 RTX 5060) GPU 못 씀 (cu128 이상 필요). 라이선스 키가 든 `full_params.yaml`이 이미지에 들어감
12. wiris interfaces 수정(`ament_package()` 등)은 로컬에만 있음 → 커밋해야 남의 빌드가 안 깨짐
13. `check_setup.py`: requirements가 `>=`로 바뀌어 버전 점검이 사실상 안 됨, TensorRT 없으면 `.pt`만 써도 FAIL

## 안전 / 검증

14. `joystick_pantilt`: 마지막 입력 시각을 안 봄 → joy_node가 죽으면 마지막 입력대로 ±3rad까지 계속 돎 (`enable_button`으로 완화 가능). 영점 파일도 안 읽음 → [zero_offset.md](zero_offset.md)
15. `replay.launch.py`: bag에 녹화된 `selected_detection`을 써서 새 모델/거리 계수를 bag으로 검증할 수 없음
16. `sahi_main`은 결과를 디스크와 디버그 토픽에만 냄 (제어에 안 쓰임). GPU 부담만 커서 8GB 노트북에선 `use_sahi:=false` 권장 (단 4번 참고)
17. 센서 launch 지연이 겹쳐(25s/30s + 30s) 기동에 약 60초

## 다음 단계 제안

- 자동추적을 하려면 1(제어 구조)·2(줌아웃)를 먼저, 10~12(빌드)는 별도로 바로 처리 가능
- 5번은 LiDAR가 헤드 위에서 같이 움직이는지 실물로 확인한 뒤 결정
