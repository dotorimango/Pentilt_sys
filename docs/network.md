# 네트워크와 센서 전원 (카메라, LiDAR 공통)

WIRIS 카메라와 Livox LiDAR는 **이더넷**으로 연결됩니다. 조이스틱(ESP32)은 USB라서 이 문서와 상관없습니다.

## 연결 구조

```
노트북 ─ USB-C 랜 어댑터 ─ 랜선 ─ [TP-Link LS1005G 스위치] ─┬─ WIRIS 카메라 (10.0.0.230)
                                                         └─ Livox 컨버터 ─ Tele-15 LiDAR (192.168.1.114)
```

- 이 노트북(Legion 5)에는 랜포트가 없는 것으로 보고 USB-C 랜 어댑터(Realtek RTL8153, `enx00e04c3a7390`)를 씁니다. 어댑터에 LED가 없어서 연결 여부는 노트북에서 확인해야 합니다.
- 연구실 매뉴얼의 포트 번호: 메인컴퓨터 1번, WIRIS 2번, LiDAR 3번

## 센서 쪽 전원 구조 (2026-11-30 사진으로 확인)

**모터(ESP32, Dynamixel)와 센서는 전원이 따로입니다.** 모터가 움직인다고 센서 전원이 들어온 게 아닙니다.

```
센서용 전원 → 시거잭 → [차량용 인버터: 12V/24V DC → 220V AC] ─┬─ 콘센트 → 5V 어댑터 → TP-Link 스위치
                                                            └─ 콘센트 → 어댑터 → Livox 컨버터(LiDAR)
```

- 가운데 장치는 **차량용 인버터**입니다. 화면 위 `电压显示` = "전압 표시" (입력 전압이 표시됨)
- 스위치와 LiDAR가 **둘 다 인버터 콘센트**에 꽂혀 있어서, 인버터가 안 켜지면 둘 다 꺼집니다 → 노트북에 이더넷 링크가 전혀 안 잡힘
- 매뉴얼의 "시가잭 버튼을 한 번 꾹 누르기"는 이 인버터 쪽 이야기로 보임
- 인버터 USB 포트에서 휴대폰이 충전돼도 **콘센트 출력이 나온다는 뜻은 아님** (USB와 AC 출력은 별개)
- TP-Link LS1005G 입력: **5V DC / 0.6A** (공식 사양). 정상이면 켜졌을 때 LED가 들어오고 살짝 따뜻함

> 확인 필요: 2026-11-30에 인버터 화면에 **23.9V**가 표시됨. 시거잭 입력이 12V가 아니라 24V일 수 있음. 인버터 라벨의 INPUT 정격(12V 전용인지, 12V/24V 겸용인지)을 확인하고 선배와 상의할 것.

### 켜는 순서 (센서까지 쓸 때)

1. 모터 전원, 센서 전원 **둘 다** 켜기
2. 인버터 화면이 켜지고, 스위치 LED와 LiDAR 팬 소리 확인
3. 안 켜지면 인버터 버튼을 2~3초 길게 누르기
4. 노트북에서 링크 확인 (아래)

## 노트북 IP 설정 (한 번만, 완료됨)

카메라와 LiDAR는 고정 IP이고 DHCP가 없어서 노트북 IP를 직접 맞춰야 합니다.

| 장비 | 장비 IP | 노트북 IP |
|---|---|---|
| WIRIS 카메라 | `10.0.0.230` (명령 TCP 2240, RTSP 8554) | `10.0.0.100/24` |
| Livox Tele-15 | `192.168.1.114` (broadcast code `1PQDK1C001Q8141`) | `192.168.1.5/24` |

기존 유선 설정을 덮어쓰지 않고 **`pantilt`라는 연결 프로필을 새로 만들어** USB-C 어댑터에 묶었습니다. 어댑터를 꽂으면 자동 적용되고, 와이파이(인터넷)와 기본 경로는 그대로입니다.

```bash
nmcli con add type ethernet con-name pantilt ifname enx00e04c3a7390 \
  ipv4.method manual ipv4.addresses "10.0.0.100/24,192.168.1.5/24" \
  ipv4.never-default yes ipv6.method disabled \
  connection.autoconnect yes connection.autoconnect-priority 10
nmcli con up pantilt
```

- 되돌리기: `nmcli con delete pantilt`
- 다른 랜 어댑터를 쓰면 `ifname`을 그 장치 이름으로 바꿔서 다시 만들어야 함 (`ip -br link`로 확인)

## 연결 확인

```bash
cat /sys/class/net/enx00e04c3a7390/carrier   # 1 = 링크 있음, 0 = 없음 (케이블 반대편 전원/스위치 확인)
ip -br addr show enx00e04c3a7390             # 10.0.0.100, 192.168.1.5 가 보여야 함
ping -c 2 10.0.0.230                         # WIRIS 카메라 (켜지고 1분 정도 걸릴 수 있음)
```

LiDAR는 ping 대신 broadcast로 찾습니다. 아래를 실행하면 `{'192.168.1.114': b'1PQDK1C001Q8141'}`처럼 나와야 합니다 (LiDAR 드라이버가 꺼져 있을 때).

```bash
python3 - <<'EOF'
import socket, time
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("", 55000)); s.settimeout(0.5)
seen = {}; t0 = time.time()
while time.time() - t0 < 4:
    try:
        d, a = s.recvfrom(2048); seen[a[0]] = d[11:27].split(b'\0')[0]
    except socket.timeout:
        pass
print(seen or "Livox broadcast 없음")
EOF
```
