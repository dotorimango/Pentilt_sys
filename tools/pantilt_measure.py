#!/usr/bin/env python3
"""팬틸트 영점/스케일 측정용 (ROS 불필요).

ESP32 펌웨어에 각도를 '그대로' 보낸다 (노드들의 부호 반전 없음, 오프셋은 0으로 리셋).
  python3 pantilt_measure.py [--port /dev/ttyUSB0]

입력 예:
  p 0      -> pan 0도        t 0     -> tilt 0도
  p 90     -> pan +90도      p -90   -> pan -90도
  t 10     -> tilt +10도 (부호 방향은 직접 보고 기록)
  0        -> pan 0, tilt 0
  q        -> 종료 (pan/tilt 0으로 돌려놓고 끝냄)
"""
import argparse
import math
import sys
import threading
import time

import serial

MAX_PAN_DEG = 100.0
MAX_TILT_DEG = 30.0


def reader(ser, stop):
    buf = b""
    while not stop.is_set():
        try:
            data = ser.read(256)
        except Exception:
            return
        if not data:
            continue
        buf += data
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            text = line.decode(errors="replace").strip()
            # 200ms 주기 [RUN] 로그와 OK 응답은 너무 많아서 생략
            if text and not text.startswith("[RUN]") and not text.startswith("OK "):
                print(f"  [ESP32] {text}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="/dev/ttyUSB0")
    a = ap.parse_args()

    try:
        ser = serial.Serial(a.port, 115200, timeout=0.1, exclusive=True)
    except serial.SerialException as e:
        sys.exit(f"시리얼 열기 실패: {e}\n -> 다른 팬틸트 노드(조이스틱/키보드/자동추적)가 켜져 있으면 끄고 다시 실행")

    stop = threading.Event()
    threading.Thread(target=reader, args=(ser, stop), daemon=True).start()

    print("ESP32 리셋 대기 중 (3초)... 'Tilt/Pan motor found' 가 보여야 정상")
    time.sleep(3.0)

    def send(line):
        ser.write((line + "\n").encode())
        ser.flush()

    send("Z")  # 오프셋 포함 전부 0
    send("PING")
    time.sleep(0.3)

    pan = tilt = 0.0
    print("\n준비 완료. 지금 pan=0, tilt=0 (오프셋 0 = 모터 원점).")
    print("명령: p <도>, t <도>, 0, q   (pan 최대 ±%d도, tilt 최대 ±%d도)\n" % (MAX_PAN_DEG, MAX_TILT_DEG))
    try:
        while True:
            try:
                cmd = input(f"[pan {pan:+.1f}° tilt {tilt:+.1f}°] > ").strip().lower()
            except EOFError:
                break
            if not cmd:
                continue
            if cmd == "q":
                break
            if cmd == "0":
                pan = tilt = 0.0
            else:
                parts = cmd.split()
                if len(parts) != 2 or parts[0] not in ("p", "t"):
                    print("  형식: p 90 / t -10 / 0 / q")
                    continue
                try:
                    deg = float(parts[1])
                except ValueError:
                    print("  숫자를 넣어주세요")
                    continue
                lim = MAX_PAN_DEG if parts[0] == "p" else MAX_TILT_DEG
                if abs(deg) > lim:
                    print(f"  안전 제한 ±{lim:.0f}도 초과 - 무시")
                    continue
                if parts[0] == "p":
                    pan = deg
                else:
                    tilt = deg
            send(f"P {math.radians(pan):.6f}")
            send(f"T {math.radians(tilt):.6f}")
            print(f"  보냄: P {math.radians(pan):+.4f} rad ({pan:+.1f}°), T {math.radians(tilt):+.4f} rad ({tilt:+.1f}°)")
    finally:
        print("원점(0,0)으로 복귀 후 종료")
        send("P 0")
        send("T 0")
        time.sleep(1.5)
        stop.set()
        ser.close()


if __name__ == "__main__":
    main()
