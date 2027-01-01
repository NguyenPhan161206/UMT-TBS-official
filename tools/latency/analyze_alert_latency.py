#!/usr/bin/env python3
"""analyze_alert_latency.py — Phân tích probe độ trễ cảnh báo đầu–cuối (DMXT-82).

Đọc log từ 2 board chạy env yolo_uno_alertprobe:
  sensor-node:
    AL RD s=<i> t=<us> cls=<V|B|N|O|K> raw=<cm>
    AL OUT s=<i> t=<us> zone=<n> d=<cm>
    AL BUZ t=<us> st=<OFF|BEEP|CONT>
    AL TX seq=<n> t=<us> zone=<n>
    AL LOOP dt=<us>
    LAT RTT seq=<n> us=<U>
  màn hình:
    AL: RX seq=<n> t=<us> zone=<n>
    AL: UI seq=<n> t=<us> zone=<n>
    AL: FLUSH t=<us>

Hai board dùng hai đồng hồ esp_timer độc lập nên KHÔNG trừ chéo mốc thời gian:
  RD -> FLUSH = (t_TX - t_RD) [sensor] + (RTT / 2) [radio] + (t_FLUSH - t_RX) [screen],
  ghép theo seq đã mở vòng 16-bit.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "latency"))
from measure_latency import SEQ16, describe, parse_line as parse_lat_line  # noqa: E402

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

_AL_RE = re.compile(r"AL:?\s+(RD|OUT|BUZ|TX|LOOP|RX|UI|FLUSH)\b(.*)")
_KV_RE = re.compile(r"(\w+)=([^\s]+)")

MAX_MATCH_US = 2_000_000  # 2 s cửa sổ ghép nội bộ để tránh ghép nhầm khi rớt dòng


@dataclass
class AlertEvent:
    source: str   # "sensor" | "screen"
    kind: str     # RD | OUT | BUZ | TX | LOOP | RX | UI | FLUSH | RTT
    t_us: int     # esp_timer us (hoặc dt us với LOOP, rtt us với RTT)
    seq: int | None = None
    slot: int | None = None
    zone: int | None = None
    extra: str = ""


def parse_alert_line(line: str, source: str = "auto") -> AlertEvent | None:
    """Parse 1 dòng log AL hoặc LAT RTT -> AlertEvent, hoặc None nếu không khớp."""
    m = _AL_RE.search(line)
    if m:
        kind, rest = m.group(1), m.group(2)
        kv = dict(_KV_RE.findall(rest))
        src = source if source != "auto" else ("screen" if kind in ("RX", "UI", "FLUSH") else "sensor")
        if kind == "LOOP":
            if "dt" not in kv:
                return None
            return AlertEvent(src, "LOOP", int(kv["dt"]))
        if "t" not in kv:
            return None
        t_us = int(kv["t"])
        if kind == "RD":
            return AlertEvent(src, "RD", t_us, slot=int(kv["s"]), extra=kv.get("cls", ""))
        if kind == "OUT":
            return AlertEvent(src, "OUT", t_us, slot=int(kv["s"]), zone=int(kv["zone"]))
        if kind == "BUZ":
            return AlertEvent(src, "BUZ", t_us, extra=kv.get("st", ""))
        if kind in ("TX", "RX", "UI"):
            return AlertEvent(src, kind, t_us, seq=int(kv["seq"]), zone=int(kv["zone"]))
        if kind == "FLUSH":
            return AlertEvent(src, "FLUSH", t_us)
        return None

    lat = parse_lat_line(line)
    if lat and lat[0] == "RTT" and "us" in lat[2]:
        return AlertEvent("sensor", "RTT", int(lat[2]["us"]), seq=lat[1])
    return None


def _unwrap_events_seq(events: list[AlertEvent]) -> dict[int, AlertEvent]:
    """Mở vòng seq 16-bit trên một chuỗi sự kiện cùng loại -> map unwrapped_seq -> event."""
    out: dict[int, AlertEvent] = {}
    offset = 0
    prev_unwrapped: int | None = None
    for ev in events:
        if ev.seq is None:
            continue
        cur = ev.seq + offset
        if prev_unwrapped is not None and cur < prev_unwrapped - SEQ16 // 2:
            offset += SEQ16
            cur = ev.seq + offset
        prev_unwrapped = cur
        out[cur] = ev
    return out


def _align_seq_maps(ref: dict[int, AlertEvent], other: dict[int, AlertEvent]) -> dict[int, AlertEvent]:
    """Đảm bảo cùng gốc vòng 16-bit khi 1 trong 2 bên rớt gói ở biên tràn 65535->0."""
    if not ref or not other:
        return other
    # Thử độ lệch 0, +SEQ16, -SEQ16 chọn cái khớp nhiều khóa nhất với ref
    best = other
    best_hits = len(set(ref) & set(other))
    for shift in (SEQ16, -SEQ16):
        shifted = {k + shift: v for k, v in other.items()}
        hits = len(set(ref) & set(shifted))
        if hits > best_hits:
            best_hits = hits
            best = shifted
    return best


@dataclass
class AlertLatencySummary:
    segments_ms: dict[str, list[float]] = field(default_factory=lambda: {
        "rd_to_out": [],
        "out_to_buz": [],
        "out_to_tx": [],
        "radio": [],
        "rx_to_ui": [],
        "ui_to_flush": [],
        "rd_to_buz": [],
        "rd_to_flush": [],
        "loop_ms": [],
    })

    def stats(self) -> dict[str, dict[str, float]]:
        return {k: describe(v) for k, v in self.segments_ms.items()}


def analyze_alert_events(events: list[AlertEvent]) -> AlertLatencySummary:
    res = AlertLatencySummary()
    seg = res.segments_ms

    last_rd_by_slot: dict[int, int] = {}
    last_out_alert: tuple[int, int | None] | None = None  # (t_out, t_rd)
    last_out_by_zone: dict[int, tuple[int, int | None]] = {}
    tx_meta: dict[int, tuple[int, int | None]] = {}  # unwrapped_seq -> (t_tx, t_rd)

    tx_events = [e for e in events if e.kind == "TX"]
    rtt_events = [e for e in events if e.kind == "RTT"]
    rx_events = [e for e in events if e.kind == "RX"]
    ui_events = [e for e in events if e.kind == "UI"]
    flush_events = [e for e in events if e.kind == "FLUSH"]

    tx_map = _unwrap_events_seq(tx_events)
    rtt_map = _align_seq_maps(tx_map, _unwrap_events_seq(rtt_events))
    rx_map = _align_seq_maps(tx_map, _unwrap_events_seq(rx_events))
    ui_map = _align_seq_maps(rx_map or tx_map, _unwrap_events_seq(ui_events))

    # Gán lại unwrapped seq cho TX theo đúng thứ tự xuất hiện
    tx_seq_iter = iter(tx_map.keys())
    for ev in events:
        if ev.kind == "LOOP":
            seg["loop_ms"].append(ev.t_us / 1000.0)
        elif ev.kind == "RD" and ev.slot is not None:
            last_rd_by_slot[ev.slot] = ev.t_us
        elif ev.kind == "OUT" and ev.slot is not None and ev.zone is not None:
            t_rd = last_rd_by_slot.get(ev.slot)
            matched_rd: int | None = None
            if t_rd is not None and 0 <= (ev.t_us - t_rd) <= MAX_MATCH_US:
                seg["rd_to_out"].append((ev.t_us - t_rd) / 1000.0)
                matched_rd = t_rd
            last_out_by_zone[ev.zone] = (ev.t_us, matched_rd)
            if ev.zone >= 1:
                last_out_alert = (ev.t_us, matched_rd)
        elif ev.kind == "BUZ" and ev.extra in ("BEEP", "CONT"):
            if last_out_alert is not None:
                t_out, t_rd = last_out_alert
                if 0 <= (ev.t_us - t_out) <= MAX_MATCH_US:
                    seg["out_to_buz"].append((ev.t_us - t_out) / 1000.0)
                    if t_rd is not None and 0 <= (ev.t_us - t_rd) <= MAX_MATCH_US:
                        seg["rd_to_buz"].append((ev.t_us - t_rd) / 1000.0)
        elif ev.kind == "TX" and ev.zone is not None:
            useq = next(tx_seq_iter, None)
            t_rd_matched: int | None = None
            if ev.zone in last_out_by_zone:
                t_out, t_rd = last_out_by_zone[ev.zone]
                if 0 <= (ev.t_us - t_out) <= MAX_MATCH_US:
                    seg["out_to_tx"].append((ev.t_us - t_out) / 1000.0)
                    t_rd_matched = t_rd
            if useq is not None:
                tx_meta[useq] = (ev.t_us, t_rd_matched)

    # Ghép FLUSH cho từng UI (FLUSH đầu tiên sau t_UI trong 1 s)
    flush_times = sorted(e.t_us for e in flush_events)
    ui_flush_map: dict[int, int] = {}
    f_idx = 0
    for useq, ui_ev in sorted(ui_map.items(), key=lambda kv: kv[1].t_us):
        while f_idx < len(flush_times) and flush_times[f_idx] < ui_ev.t_us:
            f_idx += 1
        if f_idx < len(flush_times):
            dt = flush_times[f_idx] - ui_ev.t_us
            if 0 <= dt <= 1_000_000:
                ui_flush_map[useq] = flush_times[f_idx]
                seg["ui_to_flush"].append(dt / 1000.0)
                f_idx += 1

    # Radio + RX->UI + tổng RD->FLUSH ghép theo unwrapped seq
    for useq, rx_ev in rx_map.items():
        if useq in ui_map:
            dt_ui = ui_map[useq].t_us - rx_ev.t_us
            if 0 <= dt_ui <= MAX_MATCH_US:
                seg["rx_to_ui"].append(dt_ui / 1000.0)
    for useq, rtt_ev in rtt_map.items():
        if useq in tx_map:
            seg["radio"].append((rtt_ev.t_us / 2.0) / 1000.0)

    for useq, (t_tx, t_rd) in tx_meta.items():
        if t_rd is None or useq not in rtt_map or useq not in rx_map or useq not in ui_flush_map:
            continue
        sensor_us = t_tx - t_rd
        radio_us = rtt_map[useq].t_us / 2.0
        screen_us = ui_flush_map[useq] - rx_map[useq].t_us
        if 0 <= sensor_us <= MAX_MATCH_US and 0 <= screen_us <= MAX_MATCH_US:
            seg["rd_to_flush"].append((sensor_us + radio_us + screen_us) / 1000.0)

    return res


def export_events_csv(events: list[AlertEvent], out_csv: Path) -> None:
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["source", "kind", "t_us", "seq", "slot", "zone", "extra"])
        for e in events:
            w.writerow([e.source, e.kind, e.t_us, "" if e.seq is None else e.seq,
                        "" if e.slot is None else e.slot, "" if e.zone is None else e.zone, e.extra])


def format_table(summary: AlertLatencySummary) -> str:
    rows = ["Segment       |  n |   min |   p50 |   p95 |   p99 |   max (ms)",
            "--------------+----+-------+-------+-------+-------+----------"]
    for name, st in summary.stats().items():
        n = int(st.get("n", 0))
        if n == 0:
            rows.append(f"{name:<13} |  0 |     - |     - |     - |     - |        -")
        else:
            rows.append(
                f"{name:<13} | {n:2d} | {st['min']:5.1f} | {st['p50']:5.1f} | "
                f"{st['p95']:5.1f} | {st['p99']:5.1f} | {st['max']:8.1f}"
            )
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Phân tích log probe độ trễ cảnh báo (DMXT-82).")
    ap.add_argument("logs", nargs="+", type=Path, help="Các file log serial (sensor + screen)")
    ap.add_argument("--csv-out", type=Path, default=None, help="Xuất CSV sự kiện đã parse")
    args = ap.parse_args(argv)

    events: list[AlertEvent] = []
    for p in args.logs:
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            ev = parse_alert_line(line)
            if ev is not None:
                events.append(ev)

    if args.csv_out is not None:
        export_events_csv(events, args.csv_out)
    print(format_table(analyze_alert_events(events)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
