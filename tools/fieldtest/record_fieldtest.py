#!/usr/bin/env python3
"""record_fieldtest.py — Ghi dữ liệu serial và đánh dấu sự thật mặt đất (DMXT-85).

Đọc dòng FT từ sensor-node (env yolo_uno_fieldlog) và tùy chọn màn hình,
gắn mốc thời gian PC (recv_epoch_ms), cho phép bấm phím đánh dấu:
  e : mục tiêu qua vạch 1,0 m (vào vùng cảnh báo)
  d : mục tiêu qua vạch 0,3 m (vào vùng DANGER)
  x : mục tiêu ra khỏi vùng
  n : thêm ghi chú văn bản
  q : kết thúc ghi

Ví dụ:
  python tools/fieldtest/record_fieldtest.py --out data/fieldtest/b1_01.jsonl ^
      --trial-id B1_01 --section B --target pedestrian --trajectory B1 ^
      --speed 1.3 --repeat 1 --operator khuong --temp-c 30.5 --show-clock
"""
from __future__ import annotations

import argparse
import datetime
import contextlib
import os
import json
import math
import re
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from serial_ports import resolve_port  # noqa: E402

DEFAULT_BAUD = 115200
DEFAULT_OUT_DIR = ROOT / "data" / "fieldtest"

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

_FT_RE = re.compile(
    r"FT\s+t=(\d+)\s+"
    r"raw=\[([^\]]+)\]\s+"
    r"cls=\[([^\]]+)\]\s+"
    r"out=\[([^\]]+)\]\s+"
    r"h=\[([^\]]+)\]\s+"
    r"zone=(\d+)\s+"
    r"buz=(\d+)\s+"
    r"hold=\[([^\]]+)\]"
)


def _parse_float_list(raw: str) -> list[float | None]:
    vals: list[float | None] = []
    for tok in raw.split(","):
        tok = tok.strip().lower()
        if tok in ("nan", "none", "null", ""):
            vals.append(None)
        else:
            v = float(tok)
            vals.append(None if math.isnan(v) else v)
    return vals


def _parse_int_list(raw: str) -> list[int]:
    return [int(tok.strip()) for tok in raw.split(",")]


def parse_ft_line(line: str) -> dict[str, Any] | None:
    """Parse một dòng log FT từ firmware yolo_uno_fieldlog -> dict chuẩn."""
    m = _FT_RE.search(line)
    if not m:
        return None
    raw = _parse_float_list(m.group(2))
    cls = [c.strip() for c in m.group(3).split(",")]
    out = _parse_float_list(m.group(4))
    health = _parse_int_list(m.group(5))
    hold = _parse_int_list(m.group(8))
    if not (len(raw) == len(cls) == len(out) == len(health) == len(hold) == 6):
        return None
    return {
        "t_ms": int(m.group(1)),
        "raw": raw,
        "cls": cls,
        "out": out,
        "h": health,
        "zone": int(m.group(6)),
        "buz": int(m.group(7)),
        "hold": hold,
    }


def detect_git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except OSError:
        pass
    return "unknown"


def build_meta_record(
    *,
    trial_id: str,
    section: str,
    target: str,
    trajectory: str,
    speed: str,
    repeat: int,
    operator: str,
    temp_c: float | None,
    fw_commit: str,
    grid_id: str | None = None,
    grid_x_m: float | None = None,
    grid_y_m: float | None = None,
    recv_epoch_ms: int | None = None,
) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "type": "meta",
        "recv_epoch_ms": recv_epoch_ms if recv_epoch_ms is not None else int(time.time() * 1000),
        "trial_id": trial_id,
        "section": section,
        "target": target,
        "trajectory": trajectory,
        "speed": speed,
        "repeat": repeat,
        "operator": operator,
        "temp_c": temp_c,
        "fw_commit": fw_commit,
    }
    if grid_id is not None:
        rec["grid_id"] = grid_id
    if grid_x_m is not None:
        rec["grid_x_m"] = grid_x_m
    if grid_y_m is not None:
        rec["grid_y_m"] = grid_y_m
    return rec


def build_marker_record(key: str, note: str = "", recv_epoch_ms: int | None = None) -> dict[str, Any]:
    return {
        "type": "marker",
        "recv_epoch_ms": recv_epoch_ms if recv_epoch_ms is not None else int(time.time() * 1000),
        "key": key,
        "note": note,
    }


def format_sync_clock(epoch_ms: int | None = None) -> str:
    """Định dạng đồng hồ PC cỡ lớn để quay vào video đồng bộ đầu mỗi lượt."""
    now_s = (epoch_ms / 1000.0) if epoch_ms is not None else time.time()
    dt = datetime.datetime.fromtimestamp(now_s)
    return f"=== PC CLOCK: {dt.strftime('%Y-%m-%d  %H:%M:%S')}.{dt.microsecond // 1000:03d}  (epoch_ms={int(now_s * 1000)}) ==="


@contextlib.contextmanager
def marker_terminal(stream=None):
    """Đọc phím ngay trên Unix và khôi phục terminal, kể cả khi lỗi."""
    stream = stream or sys.stdin
    if sys.platform == "win32" or not stream.isatty():
        yield
        return
    import termios
    import tty
    fd = stream.fileno()
    previous = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        yield
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, previous)


def _read_key_nonblocking(stream=None) -> str | None:
    if sys.platform == "win32":
        import msvcrt
        if msvcrt.kbhit():
            return msvcrt.getwch().lower()
        return None
    import select
    stream = stream or sys.stdin
    if select.select([stream], [], [], 0)[0]:
        return os.read(stream.fileno(), 1).decode("utf-8", errors="replace").lower()
    return None


def _serial_reader(
    port: str,
    baud: int,
    source: str,
    stop_event: threading.Event,
    write_record,
) -> None:
    import serial  # lazy: test không cần pyserial

    with serial.Serial(port, baud, timeout=0.2) as ser:
        while not stop_event.is_set():
            raw = ser.readline()
            if not raw:
                continue
            ts = int(time.time() * 1000)
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            if source == "sensor":
                parsed = parse_ft_line(line)
                if parsed is not None:
                    write_record({"type": "ft", "recv_epoch_ms": ts, **parsed})
                    continue
            write_record({"type": source, "recv_epoch_ms": ts, "line": line})


def _clock_printer(stop_event: threading.Event) -> None:
    while not stop_event.is_set():
        sys.stdout.write("\r" + format_sync_clock() + "   ")
        sys.stdout.flush()
        stop_event.wait(0.1)
    sys.stdout.write("\n")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Ghi log hiện trường DMXT-85 (JSONL).")
    ap.add_argument("--sensor-port", default="auto", help="Cổng sensor-node (mặc định auto)")
    ap.add_argument("--screen-port", default=None, help="Cổng màn hình Waveshare (tùy chọn)")
    ap.add_argument("--baud", type=int, default=DEFAULT_BAUD)
    ap.add_argument("--out", type=Path, default=None, help="File JSONL đầu ra")
    ap.add_argument("--trial-id", default="T001")
    ap.add_argument("--section", default="B", choices=["A", "B", "C", "D", "E", "BENCH"])
    ap.add_argument("--target", default="pedestrian")
    ap.add_argument("--trajectory", default="B1")
    ap.add_argument("--speed", default="1.3")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--operator", default="unknown")
    ap.add_argument("--temp-c", type=float, default=None)
    ap.add_argument("--fw-commit", default=None)
    ap.add_argument("--grid-id", default=None)
    ap.add_argument("--grid-x", type=float, default=None)
    ap.add_argument("--grid-y", type=float, default=None)
    ap.add_argument("--duration", type=float, default=0.0, help="Tự dừng sau N giây (0 = bấm q)")
    ap.add_argument("--show-clock", action="store_true", help="Hiện đồng hồ PC cỡ lớn để quay video")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    sensor_port = resolve_port(args.sensor_port, "sensor")
    screen_port = resolve_port(args.screen_port, "screen") if args.screen_port else None

    out_path = args.out
    if out_path is None:
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = DEFAULT_OUT_DIR / f"{args.trial_id}_{stamp}.jsonl"
    else:
        out_path.parent.mkdir(parents=True, exist_ok=True)

    fw_commit = args.fw_commit or detect_git_commit()
    meta = build_meta_record(
        trial_id=args.trial_id,
        section=args.section,
        target=args.target,
        trajectory=args.trajectory,
        speed=args.speed,
        repeat=args.repeat,
        operator=args.operator,
        temp_c=args.temp_c,
        fw_commit=fw_commit,
        grid_id=args.grid_id,
        grid_x_m=args.grid_x,
        grid_y_m=args.grid_y,
    )

    lock = threading.Lock()
    stop_event = threading.Event()
    counts = {"ft": 0, "marker": 0}

    with out_path.open("a", encoding="utf-8") as fh:
        def write_record(rec: dict[str, Any]) -> None:
            with lock:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush()
                t = rec.get("type")
                if t in counts:
                    counts[t] += 1

        write_record(meta)
        print(format_sync_clock())
        print(f"Đang ghi -> {out_path} | sensor={sensor_port} screen={screen_port or '-'}")
        print("Phím đánh dấu: [e]=vào 1.0m  [d]=vào 0.3m  [x]=ra khỏi vùng  [n]=ghi chú  [q]=dừng")

        threads = [
            threading.Thread(
                target=_serial_reader,
                args=(sensor_port, args.baud, "sensor", stop_event, write_record),
                daemon=True,
            )
        ]
        if screen_port:
            threads.append(
                threading.Thread(
                    target=_serial_reader,
                    args=(screen_port, args.baud, "screen", stop_event, write_record),
                    daemon=True,
                )
            )
        if args.show_clock:
            threads.append(threading.Thread(target=_clock_printer, args=(stop_event,), daemon=True))
        for th in threads:
            th.start()

        start_s = time.monotonic()
        try:
            with marker_terminal():
                while not stop_event.is_set():
                    if args.duration > 0 and (time.monotonic() - start_s) >= args.duration:
                        break
                    ch = _read_key_nonblocking()
                    if ch == "q":
                        break
                    if ch in ("e", "d", "x"):
                        rec = build_marker_record(ch)
                        write_record(rec)
                        print(f"\n[MARKER] {ch.upper()} @ {rec['recv_epoch_ms']}")
                    elif ch == "n":
                        ts = int(time.time() * 1000)
                        # Chế độ cbreak vẫn nhận Enter; đọc từng ký tự để không mất phím.
                        note = input("\nGhi chú: ").strip()
                        write_record(build_marker_record("n", note=note, recv_epoch_ms=ts))
                    time.sleep(0.02)
        except KeyboardInterrupt:
            pass
        finally:
            stop_event.set()
            for th in threads:
                th.join(timeout=1.0)

    print(f"Hoàn tất: {counts['ft']} mẫu FT, {counts['marker']} mốc sự kiện -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
