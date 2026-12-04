# rosbag 녹화 · 확인 · 메일로 보내기

2026-12-04 정리. 자동추적을 돌리면서 처음으로 rosbag을 녹화해 봤습니다.

## 녹화

연구실 스크립트 `record_bag.sh`를 씁니다. 디스크 여유공간(기본 50GB)을 확인하고, 녹화 중에도 부족해지면 알아서 멈춥니다.
(예전에 `ros2 bag record -a`로 디스크가 세 번 가득 차고 bag 하나가 손상된 적이 있어서 만든 스크립트)

```bash
source ~/colcon_ws/install/setup.bash
cd ~/colcon_ws/Pan_Tilt_System_with_Sensor_Fusion/pantilt_system/scripts
bash record_bag.sh                 # 영상 제외 (수십 MB/분) — 기본
bash record_bag.sh --with-image    # 영상+LiDAR 점군 포함 (1분에 10GB 이상!)
```

- 저장 위치: `~/pantilt_bags/` (환경변수 `OUT_DIR`로 변경)
- 녹화되는 토픽: `/yolo/pantilt/*`(탐지, 선택된 탐지, 각도, 추적 오차, 거리 추정, UKF), `/wiris_cam/pub/eo_zoom_index`, `/imu/data`, `/bt/video_ok`, `/fusion/*`(LiDAR 거리), `/pantilt/*`, `/tf`, `/tf_static`
- **기본 녹화에는 카메라 영상이 없음** → 나중에 재생해서 YOLO/SAHI를 다시 돌려 볼 수는 없음. 그게 필요하면 `--with-image`
- 끝낼 때: Ctrl+C

## 오늘 녹화한 것 (2026-12-04)

| bag | 녹화 | 길이 | 크기 | 메시지 |
|---|---|---|---|---|
| `rosbag2_2026_12_04-14_51_18` | 14:51 – 15:03 | 약 12.3분 | 86 MiB | 331,357 |
| `rosbag2_2026_12_04-15_14_21` | 15:14 – 15:19 | 약 5.0분 | 36 MiB | 140,613 |

- 두 번째 bag에만 `/bt/video_ok`(SAHI 노드의 영상 상태)가 있음
- **LiDAR 거리 토픽이 거의 비어 있음:** `/fusion/target_distance_lidar`가 첫 번째 0개, 두 번째 6개 → LiDAR 퓨전이 제대로 안 돌았던 것으로 보임. 다음 녹화 때 LiDAR 노드가 켜져 있는지 먼저 확인
- 두 번째 bag 녹화 중에 TensorRT 자동 설치 로그가 떴음 ([troubleshooting.md 9번](troubleshooting.md))

확인 / 재생:

```bash
ros2 bag info ~/pantilt_bags/rosbag2_2026_12_04-15_14_21
ros2 bag play ~/pantilt_bags/rosbag2_2026_12_04-15_14_21 --clock
```

## 메일로 보내기 (CSV 변환 + 압축)

가장 최근 bag을 변환해서 같은 경로에 `_mail` 폴더를 만들었습니다. 원본 bag 폴더는 그대로 둠.

`~/pantilt_bags/rosbag2_2026_12_04-15_14_21_mail/`

| 파일 | 크기 | 내용 |
|---|---|---|
| `rosbag2_2026_12_04-15_14_21_csv.zip` | 10 MB | 토픽별 CSV 12개 (엑셀로 바로 열림) |
| `ukf_summary.csv` | 0.5 MB | UKF·거리·각도·LiDAR를 시간순으로 모은 요약 (연구실 `bag_to_csv.py`로 만듦) |
| `rosbag2_2026_12_04-15_14_21_rosbag.zip` | 8.9 MB | 원본 rosbag 압축 (받는 사람이 ROS2로 재생할 때) |
| `README.txt` | - | 파일·열 설명, 재생 방법 |

- 합계 **약 19 MB** → Gmail 첨부 한도(25 MB) 안. ROS를 안 쓰는 사람에게는 CSV zip + `ukf_summary.csv`만 보내도 됨
- CSV 첫 열 `bag_time_sec` = 녹화 시각(UNIX 초), 나머지 = 메시지 필드를 펼친 것 (예: `angle_rad`의 `vector.x` = pan, `vector.y` = tilt)
- `detections` CSV는 한 프레임에 탐지가 여러 개면 `detections[0]`, `detections[1]`처럼 열이 옆으로 늘어남
- 받는 쪽 재생: `unzip` 후 `ros2 bag play rosbag2_2026_12_04-15_14_21 --clock` (ROS2 Humble, sqlite3)
