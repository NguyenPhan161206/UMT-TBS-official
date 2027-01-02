#!/usr/bin/env python3
"""Unit tests cho tools/latency/analyze_alert_latency.py (DMXT-82).

Chạy bằng pytest:  python -m pytest tools/latency -q
Chạy trực tiếp:    python tools/latency/test_alert_latency.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "latency"))

import analyze_alert_latency as aal  # noqa: E402


def _parse_lines(lines: list[str]) -> list[aal.AlertEvent]:
    out = []
    for ln in lines:
        ev = aal.parse_alert_line(ln)
        if ev is not None:
            out.append(ev)
    return out


def test_parse_all_8_al_events_and_rtt() -> None:
    lines = [
        "AL RD s=2 t=1000000 cls=V raw=25.0",
        "AL OUT s=2 t=1120000 zone=2 d=25.5",
        "AL BUZ t=1135000 st=CONT",
        "AL TX seq=42 t=1150000 zone=2",
        "AL LOOP dt=48500",
        "LAT RTT seq=42 us=6400",
        "I (1234) AL: RX seq=42 t=9000000 zone=2",
        "I (1250) AL: UI seq=42 t=9030000 zone=2",
        "I (1270) AL: FLUSH t=9045000",
        "unrelated log line",
    ]
    evs = _parse_lines(lines)
    assert [e.kind for e in evs] == ["RD", "OUT", "BUZ", "TX", "LOOP", "RTT", "RX", "UI", "FLUSH"]
    assert evs[0].slot == 2 and evs[0].extra == "V"
    assert evs[2].extra == "CONT"
    assert evs[5].seq == 42 and evs[5].t_us == 6400


def test_end_to_end_budget_and_clock_offset_independence() -> None:
    def run_with_screen_offset(offset_us: int) -> aal.AlertLatencySummary:
        lines = [
            "AL RD s=0 t=1000000 cls=V raw=24.0",
            "AL OUT s=0 t=1100000 zone=2 d=24.0",    # RD->OUT = 100 ms
            "AL BUZ t=1115000 st=CONT",              # OUT->BUZ = 15 ms, RD->BUZ = 115 ms
            "AL TX seq=10 t=1140000 zone=2",         # OUT->TX = 40 ms, sensor TX-RD = 140 ms
            "LAT RTT seq=10 us=4000",                # radio = 2 ms
            f"I (1) AL: RX seq=10 t={offset_us + 500000} zone=2",
            f"I (2) AL: UI seq=10 t={offset_us + 530000} zone=2",    # RX->UI = 30 ms
            f"I (3) AL: FLUSH t={offset_us + 545000}",               # UI->FLUSH = 15 ms, screen = 45 ms
            "AL LOOP dt=52000",                                      # LOOP = 52 ms
        ]
        return aal.analyze_alert_events(_parse_lines(lines))

    s1 = run_with_screen_offset(0)
    s2 = run_with_screen_offset(999_000_000)

    assert s1.segments_ms["rd_to_out"] == [100.0]
    assert s1.segments_ms["out_to_buz"] == [15.0]
    assert s1.segments_ms["out_to_tx"] == [40.0]
    assert s1.segments_ms["radio"] == [2.0]
    assert s1.segments_ms["rx_to_ui"] == [30.0]
    assert s1.segments_ms["ui_to_flush"] == [15.0]
    assert s1.segments_ms["rd_to_buz"] == [115.0]
    # Tổng RD->FLUSH = 140 + 2 + 45 = 187.0 ms, độc lập độ lệch đồng hồ giữa 2 board
    assert s1.segments_ms["rd_to_flush"] == [187.0]
    assert s2.segments_ms["rd_to_flush"] == [187.0]
    assert s1.segments_ms["loop_ms"] == [52.0]


def test_seq16_wraparound_and_dropped_lines() -> None:
    lines = [
        # Lượt 1: seq=65535 đầy đủ
        "AL RD s=1 t=1000000 cls=V raw=80.0",
        "AL OUT s=1 t=1050000 zone=1 d=80.0",
        "AL TX seq=65535 t=1080000 zone=1",
        "LAT RTT seq=65535 us=6000",
        "I (1) AL: RX seq=65535 t=2000000 zone=1",
        "I (2) AL: UI seq=65535 t=2020000 zone=1",
        "I (3) AL: FLUSH t=2030000",
        # Lượt 2: seq=0 bị rớt dòng FLUSH -> không được tính vào rd_to_flush
        "AL RD s=1 t=5000000 cls=V raw=20.0",
        "AL OUT s=1 t=5040000 zone=2 d=20.0",
        "AL TX seq=0 t=5060000 zone=2",
        "LAT RTT seq=0 us=4000",
        "I (4) AL: RX seq=0 t=6000000 zone=2",
        "I (5) AL: UI seq=0 t=6025000 zone=2",
        # Lượt 3: seq=1 sau tràn 16-bit đầy đủ
        "AL RD s=1 t=9000000 cls=V raw=25.0",
        "AL OUT s=1 t=9030000 zone=2 d=25.0",
        "AL TX seq=1 t=9050000 zone=2",
        "LAT RTT seq=1 us=8000",
        "I (6) AL: RX seq=1 t=10000000 zone=2",
        "I (7) AL: UI seq=1 t=10010000 zone=2",
        "I (8) AL: FLUSH t=10025000",
    ]
    summary = aal.analyze_alert_events(_parse_lines(lines))
    # Lượt 1: (80) + 3 + (30) = 113 ms; Lượt 2 rớt FLUSH -> bỏ; Lượt 3: (50) + 4 + (25) = 79 ms
    assert summary.segments_ms["rd_to_flush"] == [113.0, 79.0]
    assert summary.segments_ms["rx_to_ui"] == [20.0, 25.0, 10.0]
    assert summary.segments_ms["ui_to_flush"] == [10.0, 15.0]


def test_csv_export_and_empty_table(tmp_path: Path) -> None:
    evs = _parse_lines(["AL LOOP dt=100000"])
    csv_path = tmp_path / "events.csv"
    aal.export_events_csv(evs, csv_path)
    text = csv_path.read_text(encoding="utf-8")
    assert "source,kind,t_us" in text and "sensor,LOOP,100000" in text
    tbl = aal.format_table(aal.analyze_alert_events([]))
    assert "rd_to_flush" in tbl


def main() -> int:
    test_parse_all_8_al_events_and_rtt()
    test_end_to_end_budget_and_clock_offset_independence()
    test_seq16_wraparound_and_dropped_lines()
    with tempfile.TemporaryDirectory() as td:
        test_csv_export_and_empty_table(Path(td))
    print("TEST-ALERT-LATENCY OK (4 passed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
