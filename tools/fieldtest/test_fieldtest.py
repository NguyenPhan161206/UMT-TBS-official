#!/usr/bin/env python3
"""Unit tests cho tools/fieldtest (DMXT-85).

Chạy bằng pytest:  python -m pytest tools/fieldtest -q
Chạy trực tiếp:    python tools/fieldtest/test_fieldtest.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fieldtest"))

import analyze_fieldtest as af  # noqa: E402
import record_fieldtest as rf  # noqa: E402


def _ft(ts_ms: int, zone: int, out_slot0: float | None = None, out_slot2: float | None = None) -> dict:
    outs = [out_slot0, None, out_slot2, None, None, None]
    health = [0 if v is not None else 1 for v in outs]
    return {
        "type": "ft",
        "recv_epoch_ms": ts_ms,
        "t_ms": ts_ms,
        "raw": outs,
        "cls": ["V" if v is not None else "N" for v in outs],
        "out": outs,
        "h": health,
        "zone": zone,
        "buz": zone,
        "hold": [0, 0, 0, 0, 0, 0],
    }


def _meta(**kwargs) -> dict:
    defaults = dict(
        trial_id="B1_01",
        section="B",
        target="pedestrian",
        trajectory="B1",
        speed="1.3",
        repeat=1,
        operator="test",
        temp_c=30.0,
        fw_commit="abc1234",
        recv_epoch_ms=0,
    )
    defaults.update(kwargs)
    return rf.build_meta_record(**defaults)


def test_parse_ft_line_valid_and_nan() -> None:
    line = (
        "FT t=12345 raw=[25.5,nan,80.0,nan,nan,nan] "
        "cls=[V,N,V,S,S,S] out=[26.0,nan,82.1,nan,nan,nan] "
        "h=[0,1,0,2,2,2] zone=2 buz=2 hold=[0,0,0,0,0,0]"
    )
    rec = rf.parse_ft_line(line)
    assert rec is not None
    assert rec["t_ms"] == 12345
    assert rec["raw"][0] == 25.5 and rec["raw"][1] is None
    assert rec["cls"] == ["V", "N", "V", "S", "S", "S"]
    assert rec["out"][2] == 82.1 and rec["out"][3] is None
    assert rec["h"] == [0, 1, 0, 2, 2, 2]
    assert rec["zone"] == 2 and rec["buz"] == 2
    assert rec["hold"] == [0, 0, 0, 0, 0, 0]
    assert rf.parse_ft_line("DIST: [10, 20, 30]") is None


def test_wilson_ci_bounds() -> None:
    assert af.wilson_ci(0, 0) == (0.0, 0.0)
    lo0, hi0 = af.wilson_ci(0, 10)
    assert lo0 == 0.0 and 0.20 < hi0 < 0.35
    lo1, hi1 = af.wilson_ci(10, 10)
    assert 0.65 < lo1 < 0.80 and abs(hi1 - 1.0) < 1e-9
    lo8, hi8 = af.wilson_ci(8, 10)
    assert 0.45 < lo8 < 0.55 and 0.90 < hi8 < 0.98


def test_trial_detection_miss_and_danger() -> None:
    records = [
        _meta(trial_id="B1", recv_epoch_ms=0),
        # Lượt 1: e=1000, d=2000, x=3000 -> phát hiện CAUTION ở 1150 (+150ms) và DANGER ở 2100 (+100ms)
        rf.build_marker_record("e", recv_epoch_ms=1000),
        _ft(1150, zone=1, out_slot2=85.0),
        rf.build_marker_record("d", recv_epoch_ms=2000),
        _ft(2100, zone=2, out_slot2=22.0),
        rf.build_marker_record("x", recv_epoch_ms=3000),
        # Lượt 2: e=6000, x=8000 -> không có cảnh báo trong [5700, 8000] -> bỏ sót
        rf.build_marker_record("e", recv_epoch_ms=6000),
        _ft(6500, zone=0),
        _ft(7500, zone=0),
        rf.build_marker_record("x", recv_epoch_ms=8000),
        # Lượt 3: e=11000, x=13000 -> cảnh báo sớm 200ms (10800 >= 10700) vẫn tính phát hiện
        _ft(10800, zone=1, out_slot0=90.0),
        rf.build_marker_record("e", recv_epoch_ms=11000),
        _ft(11500, zone=0),
        _ft(12500, zone=0),
        rf.build_marker_record("x", recv_epoch_ms=13000),
    ]
    rep = af.analyze_records(records)
    assert len(rep.trials) == 3
    t1, t2, t3 = rep.trials
    assert t1.detected_caution is True and t1.latency_caution_ms == 150.0
    assert t1.detected_danger is True and t1.latency_danger_ms == 100.0
    assert t2.detected_caution is False and t2.latency_caution_ms is None
    assert t2.detected_danger is None
    assert t3.detected_caution is True and t3.latency_caution_ms == -200.0


def test_false_alarms_between_trials() -> None:
    records = [
        _meta(trial_id="B2", section="C", recv_epoch_ms=0),
        # Lượt thật [5000, 7000] -> vùng bảo vệ [4000, 8000]
        rf.build_marker_record("e", recv_epoch_ms=5000),
        rf.build_marker_record("x", recv_epoch_ms=7000),
        # Ngoài vùng bảo vệ: 0 -> 1 (CAUTION giả, slot FRONT) tại 1000ms
        _ft(500, zone=0),
        _ft(1000, zone=1, out_slot0=80.0),
        _ft(1500, zone=0),
        # Trong vùng bảo vệ [4000, 8000]: KHÔNG tính báo nhầm
        _ft(4500, zone=1, out_slot0=75.0),
        _ft(7500, zone=0),
        # Sau vùng bảo vệ: 0 -> 2 (cả CAUTION+ và DANGER giả, slot LEFT_FRONT) tại 10000ms
        _ft(9500, zone=0),
        _ft(10000, zone=2, out_slot2=20.0),
        _ft(10500, zone=0),
    ]
    rep = af.analyze_records(records)
    assert len(rep.false_alarms_caution) == 2
    assert rep.false_alarms_caution[0].slots == ["FRONT"]
    assert rep.false_alarms_caution[1].slots == ["LEFT_FRONT"]
    assert len(rep.false_alarms_danger) == 1
    assert rep.false_alarms_danger[0].slots == ["LEFT_FRONT"]
    assert rep.bg_duration_s > 0.0
    assert rep.bg_false_caution_s > 0.0
    assert rep.bg_false_danger_s > 0.0
    summary = af.format_summary(rep)
    assert "False alarm slots:" in summary and "FRONT=1" in summary and "LEFT_FRONT=1" in summary


def test_static_coverage_grid_and_exports(tmp_path: Path) -> None:
    records = [
        # Ô G1: 8/10 mẫu >= CAUTION (80%) -> covered = True
        _meta(trial_id="A1", section="A", grid_id="G1", grid_x_m=-1.5, grid_y_m=1.0, recv_epoch_ms=0),
        *[_ft(1000 + i * 200, zone=(1 if i < 8 else 0), out_slot2=85.0) for i in range(10)],
        # Ô G2: 6/10 mẫu >= CAUTION (60%) -> covered = False
        _meta(trial_id="A2", section="A", grid_id="G2", grid_x_m=1.5, grid_y_m=-1.0, recv_epoch_ms=10000),
        *[_ft(11000 + i * 200, zone=(1 if i < 6 else 0), out_slot0=95.0) for i in range(10)],
    ]
    rep = af.analyze_records(records)
    by_id = {c.grid_id: c for c in rep.coverage_cells}
    assert by_id["G1"].covered is True and abs(by_id["G1"].ratio - 0.8) < 1e-6
    assert by_id["G2"].covered is False and abs(by_id["G2"].ratio - 0.6) < 1e-6

    csv_path = tmp_path / "coverage.csv"
    svg_path = tmp_path / "coverage_map.svg"
    af.export_coverage_csv(rep.coverage_cells, csv_path)
    af.export_coverage_svg(rep.coverage_cells, svg_path)
    assert "G1,-1.50,1.00,10,8,0.8000,1" in csv_path.read_text(encoding="utf-8")
    svg_text = svg_path.read_text(encoding="utf-8")
    assert "<svg" in svg_text and "G1:" in svg_text and "G2:" in svg_text


def test_empty_and_background_only_edge_cases() -> None:
    empty_rep = af.analyze_records([])
    assert empty_rep.total_ft_samples == 0
    assert empty_rep.trials == []
    assert "FT samples: 0" in af.format_summary(empty_rep)
    assert "False alarms: unavailable" in af.format_summary(empty_rep)

    bg_only = [_meta(section="C"), _ft(1000, zone=0), _ft(2000, zone=0), _ft(3000, zone=0)]
    bg_rep = af.analyze_records(bg_only)
    assert bg_rep.total_ft_samples == 3
    assert len(bg_rep.false_alarms_caution) == 0
    assert bg_rep.bg_duration_s == 2.0


def main() -> int:
    test_parse_ft_line_valid_and_nan()
    test_wilson_ci_bounds()
    test_trial_detection_miss_and_danger()
    test_false_alarms_between_trials()
    with tempfile.TemporaryDirectory() as td:
        test_static_coverage_grid_and_exports(Path(td))
    test_empty_and_background_only_edge_cases()
    print("TEST-FIELDTEST OK (6 passed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())


def test_marker_terminal_reads_single_key_and_restores():
    import os
    import pty
    import termios
    import pytest
    if sys.platform == "win32":
        pytest.skip("Unix pseudo-terminal only")
    master, slave = pty.openpty()
    try:
        with os.fdopen(os.dup(slave), "r") as stream:
            original = termios.tcgetattr(slave)
            with rf.marker_terminal(stream):
                os.write(master, b"e")
                assert rf._read_key_nonblocking(stream) == "e"
            assert termios.tcgetattr(slave) == original
            with pytest.raises(RuntimeError):
                with rf.marker_terminal(stream):
                    raise RuntimeError("test")
            assert termios.tcgetattr(slave) == original
    finally:
        os.close(master)
        os.close(slave)


def test_coverage_section_is_not_false_alarm_background():
    records = [
        _meta(trial_id="A1", section="A", grid_id="G1", recv_epoch_ms=0),
        _ft(1000, zone=1, out_slot0=50.0),
        _ft(2000, zone=1, out_slot0=50.0),
        _meta(trial_id="C1", section="C", recv_epoch_ms=3000),
        _ft(3000, zone=0),
        _ft(4000, zone=1, out_slot0=50.0),
        _ft(5000, zone=0),
    ]
    report = af.analyze_records(records)
    assert report.coverage_cells[0].covered
    assert [e.ts_ms for e in report.false_alarms_caution] == [4000]
    assert report.bg_duration_s == 2.0


def test_missing_and_gapped_trials_are_not_counted_as_misses():
    missing = [_meta(), rf.build_marker_record("e", recv_epoch_ms=1000),
               rf.build_marker_record("x", recv_epoch_ms=3000)]
    gap = [_meta(), rf.build_marker_record("e", recv_epoch_ms=1000),
           _ft(1100, 0), _ft(2900, 0), rf.build_marker_record("x", recv_epoch_ms=3000)]
    for records in (missing, gap):
        report = af.analyze_records(records)
        assert report.trials[0].detected_caution is None
        assert report.trials[0].invalid_reason
        assert "Detection CAUTION+: 0/0 (unavailable: no valid trials)" in af.format_summary(report)
        assert "Detection DANGER:   0/0 (unavailable: no valid trials)" in af.format_summary(report)
        assert "Invalid trials: 1" in af.format_summary(report)


def test_only_explicit_empty_scene_c_counts_false_alarms():
    records = []
    for section, ts in [("A", 1000), ("B", 4000), ("D", 7000), ("E", 10000), ("C", 13000)]:
        records += [_meta(section=section, trial_id=section, recv_epoch_ms=ts),
                    _ft(ts, zone=0), _ft(ts + 500, zone=2, out_slot0=20),
                    _ft(ts + 1000, zone=0)]
    report = af.analyze_records(records)
    assert [e.ts_ms for e in report.false_alarms_caution] == [13500]
    assert [e.ts_ms for e in report.false_alarms_danger] == [13500]
    assert report.bg_duration_s == 1.0
