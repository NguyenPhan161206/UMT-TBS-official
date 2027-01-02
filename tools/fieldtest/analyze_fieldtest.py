#!/usr/bin/env python3
"""analyze_fieldtest.py — Tính vùng phủ, bỏ sót, độ trễ và báo nhầm (DMXT-85/86).

Định nghĩa chính thức (khớp docs/FIELD_TEST.md và Jira DMXT-85):
  - Phát hiện theo lượt [t_e, t_x]: phát hiện nếu có mẫu zone >= 1 trong [t_e - 300 ms, t_x].
    Nếu có mốc d: phát hiện DANGER nếu có mẫu zone >= 2 trong [t_d - 300 ms, t_x].
  - Trễ phát hiện: thời điểm mẫu cảnh báo đầu tiên trong cửa sổ trừ t_e (ms).
  - Báo nhầm: cạnh lên của zone >= 1 (và riêng zone >= 2) nằm ngoài mọi khoảng
    [t_e - 1000 ms, t_x + 1000 ms]. Báo số lần/giờ, % thời gian báo giả, và slot gây ra.
  - Vùng phủ tĩnh: với mỗi ô lưới, tỷ lệ mẫu zone >= 1 trong 5 s (hoặc toàn cửa sổ ô);
    ô được phủ nếu tỷ lệ >= 80%. Xuất CSV và bản đồ SVG có đường bao xe & 6 cảm biến.
  - Khoảng tin cậy Wilson 95% cho mọi tỷ lệ k/n.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "latency"))
from measure_latency import describe  # noqa: E402

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

SLOT_NAMES = ("FRONT", "REAR", "LEFT_FRONT", "LEFT_REAR", "RIGHT_FRONT", "RIGHT_REAR")
ENTER_TOL_MS = 300
FALSE_ALARM_GUARD_MS = 1000
COVERAGE_THRESHOLD = 0.80
MAX_SAMPLE_GAP_MS = 1000  # Ngưỡng kiểm tra dữ liệu, không phải tiêu chí hiệu năng.
WILSON_Z_95 = 1.959963984540054


def _load_thresholds_cm() -> tuple[float, float]:
    txt = (ROOT / "firmware" / "shared" / "thresholds.h").read_text(encoding="utf-8")
    caution = float(re.search(r"#define\s+SENSOR_CAUTION_CM\s+(\d+)", txt).group(1))
    danger = float(re.search(r"#define\s+SENSOR_DANGER_CM\s+(\d+)", txt).group(1))
    return caution, danger


CAUTION_CM, DANGER_CM = _load_thresholds_cm()


def wilson_ci(k: int, n: int, z: float = WILSON_Z_95) -> tuple[float, float]:
    """Khoảng tin cậy Wilson 95% cho tỷ lệ k/n. Trả về (lo, hi) trong [0, 1]."""
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


@dataclass
class TrialResult:
    trial_id: str
    trajectory: str
    target: str
    speed: str
    t_e: int
    t_x: int
    t_d: int | None
    detected_caution: bool | None
    latency_caution_ms: float | None
    detected_danger: bool | None
    latency_danger_ms: float | None
    invalid_reason: str | None = None


@dataclass
class FalseAlarmEvent:
    ts_ms: int
    level: str  # "CAUTION" | "DANGER"
    slots: list[str]


@dataclass
class CoverageCell:
    grid_id: str
    x_m: float
    y_m: float
    samples_total: int
    samples_alert: int
    ratio: float
    covered: bool


@dataclass
class AnalysisReport:
    total_ft_samples: int = 0
    trials: list[TrialResult] = field(default_factory=list)
    false_alarms_caution: list[FalseAlarmEvent] = field(default_factory=list)
    false_alarms_danger: list[FalseAlarmEvent] = field(default_factory=list)
    bg_duration_s: float = 0.0
    bg_false_caution_s: float = 0.0
    bg_false_danger_s: float = 0.0
    coverage_cells: list[CoverageCell] = field(default_factory=list)


def load_jsonl_records(paths: list[Path]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for path in paths:
        if not path.exists():
            continue
        for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
            raw = raw.strip()
            if not raw:
                continue
            try:
                records.append(json.loads(raw))
            except json.JSONDecodeError:
                continue
    return records


def _extract_trials(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    meta: dict[str, Any] = {}
    trials: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    seq = 0
    for rec in records:
        rtype = rec.get("type")
        if rtype == "meta":
            meta = rec
        elif rtype == "marker":
            key = str(rec.get("key", "")).lower()
            ts = int(rec["recv_epoch_ms"])
            if key == "e":
                seq += 1
                cur = {
                    "trial_id": f"{meta.get('trial_id', 'T')}#{seq}",
                    "trajectory": str(meta.get("trajectory", "unknown")),
                    "target": str(meta.get("target", "unknown")),
                    "speed": str(meta.get("speed", "unknown")),
                    "t_e": ts,
                    "t_d": None,
                    "t_x": None,
                }
            elif key == "d" and cur is not None and cur["t_d"] is None:
                cur["t_d"] = ts
            elif key == "x" and cur is not None:
                cur["t_x"] = ts
                trials.append(cur)
                cur = None
    return trials


def _triggering_slots(sample: dict[str, Any], min_zone: int) -> list[str]:
    thr = DANGER_CM if min_zone >= 2 else CAUTION_CM
    outs = sample.get("out") or []
    health = sample.get("h") or [0] * 6
    slots: list[str] = []
    for idx in range(min(6, len(outs))):
        val = outs[idx]
        h = health[idx] if idx < len(health) else 0
        if val is not None and val > 0 and h not in (2, 3) and val <= thr:
            slots.append(SLOT_NAMES[idx])
    return slots or ["UNKNOWN"]


def _in_any_guard_window(ts: int, trials: list[dict[str, Any]]) -> bool:
    for tr in trials:
        if (tr["t_e"] - FALSE_ALARM_GUARD_MS) <= ts <= (tr["t_x"] + FALSE_ALARM_GUARD_MS):
            return True
    return False


def _analyze_coverage(records: list[dict[str, Any]]) -> list[CoverageCell]:
    cells: dict[str, dict[str, Any]] = {}
    cur_grid: str | None = None
    for rec in records:
        rtype = rec.get("type")
        if rtype == "meta":
            if rec.get("section") == "A" or rec.get("grid_id") is not None:
                gid = str(rec.get("grid_id") or f"{rec.get('grid_x_m', 0)}_{rec.get('grid_y_m', 0)}")
                cur_grid = gid
                cells.setdefault(
                    gid,
                    {
                        "x_m": float(rec.get("grid_x_m", 0.0)),
                        "y_m": float(rec.get("grid_y_m", 0.0)),
                        "samples": [],
                    },
                )
            else:
                cur_grid = None
        elif rtype == "ft" and cur_grid is not None:
            cells[cur_grid]["samples"].append(rec)

    out: list[CoverageCell] = []
    for gid, info in cells.items():
        samples = sorted(info["samples"], key=lambda r: int(r["recv_epoch_ms"]))
        if not samples:
            out.append(CoverageCell(gid, info["x_m"], info["y_m"], 0, 0, 0.0, False))
            continue
        t0 = int(samples[0]["recv_epoch_ms"])
        window = [s for s in samples if int(s["recv_epoch_ms"]) - t0 <= 5000]
        total = len(window)
        alert = sum(1 for s in window if int(s.get("zone", 0)) >= 1)
        ratio = alert / total if total else 0.0
        out.append(CoverageCell(gid, info["x_m"], info["y_m"], total, alert, ratio, ratio >= COVERAGE_THRESHOLD))
    return out


def _trial_data_error(samples: list[dict[str, Any]], t_e: int, t_x: int,
                      max_gap_ms: int = MAX_SAMPLE_GAP_MS) -> str | None:
    if t_x < t_e:
        return "invalid marker order"
    times = sorted(int(s["recv_epoch_ms"]) for s in samples
                   if t_e <= int(s["recv_epoch_ms"]) <= t_x)
    if not times:
        return "no samples during trial"
    boundaries = [t_e, *times, t_x]
    if any(b - a > max_gap_ms for a, b in zip(boundaries, boundaries[1:])):
        return f"sample gap exceeds {max_gap_ms} ms"
    return None


def analyze_records(records: list[dict[str, Any]]) -> AnalysisReport:
    report = AnalysisReport()
    ft_samples = sorted(
        [r for r in records if r.get("type") == "ft" and "recv_epoch_ms" in r],
        key=lambda r: int(r["recv_epoch_ms"]),
    )
    report.total_ft_samples = len(ft_samples)
    raw_trials = _extract_trials(records)

    for tr in raw_trials:
        t_e, t_x, t_d = tr["t_e"], tr["t_x"], tr["t_d"]
        invalid_reason = _trial_data_error(ft_samples, t_e, t_x)
        c_hits = [
            s for s in ft_samples
            if (t_e - ENTER_TOL_MS) <= int(s["recv_epoch_ms"]) <= t_x and int(s.get("zone", 0)) >= 1
        ]
        det_c = bool(c_hits) if invalid_reason is None else None
        lat_c = float(int(c_hits[0]["recv_epoch_ms"]) - t_e) if c_hits and invalid_reason is None else None

        det_d: bool | None = None
        lat_d: float | None = None
        if t_d is not None and invalid_reason is None:
            d_hits = [
                s for s in ft_samples
                if (t_d - ENTER_TOL_MS) <= int(s["recv_epoch_ms"]) <= t_x and int(s.get("zone", 0)) >= 2
            ]
            det_d = bool(d_hits)
            lat_d = float(int(d_hits[0]["recv_epoch_ms"]) - t_d) if d_hits else None

        report.trials.append(
            TrialResult(
                trial_id=tr["trial_id"],
                trajectory=tr["trajectory"],
                target=tr["target"],
                speed=tr["speed"],
                t_e=t_e,
                t_x=t_x,
                t_d=t_d,
                detected_caution=det_c,
                latency_caution_ms=lat_c,
                detected_danger=det_d,
                latency_danger_ms=lat_d,
                invalid_reason=invalid_reason,
            )
        )

    # Chỉ section C được giao thức xác định là cảnh trống; A/B/D/E có mục tiêu.
    # Mỗi metadata mở một phiên mới, không cộng thời gian qua ranh giới phiên.
    context_by_sample = {}
    current_section, session_id = None, 0
    for rec in records:
        if rec.get("type") == "meta":
            current_section = rec.get("section")
            session_id += 1
        elif rec.get("type") == "ft":
            context_by_sample[id(rec)] = (current_section, session_id)
    prev_c = prev_d = False
    previous_session = None
    for idx, sample in enumerate(ft_samples):
        ts = int(sample["recv_epoch_ms"])
        section, session = context_by_sample.get(id(sample), (None, 0))
        if section != "C":
            previous_session = None
            continue
        if session != previous_session:
            prev_c = prev_d = False
        previous_session = session
        zone = int(sample.get("zone", 0))
        is_c, is_d = zone >= 1, zone >= 2
        if not _in_any_guard_window(ts, raw_trials):
            if is_c and not prev_c:
                report.false_alarms_caution.append(FalseAlarmEvent(ts, "CAUTION", _triggering_slots(sample, 1)))
            if is_d and not prev_d:
                report.false_alarms_danger.append(FalseAlarmEvent(ts, "DANGER", _triggering_slots(sample, 2)))
            if idx + 1 < len(ft_samples):
                next_sample = ft_samples[idx + 1]
                next_context = context_by_sample.get(id(next_sample), (None, 0))
                if next_context == ("C", session):
                    dt_ms = max(0, min(1000, int(next_sample["recv_epoch_ms"]) - ts))
                    dt_s = dt_ms / 1000.0
                    report.bg_duration_s += dt_s
                    if is_c:
                        report.bg_false_caution_s += dt_s
                    if is_d:
                        report.bg_false_danger_s += dt_s
        prev_c, prev_d = is_c, is_d

    report.coverage_cells = _analyze_coverage(records)
    return report


def export_coverage_csv(cells: list[CoverageCell], out_csv: Path) -> None:
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["grid_id", "x_m", "y_m", "samples_total", "samples_alert", "ratio", "covered"])
        for c in cells:
            w.writerow([c.grid_id, f"{c.x_m:.2f}", f"{c.y_m:.2f}", c.samples_total,
                        c.samples_alert, f"{c.ratio:.4f}", int(c.covered)])


def export_coverage_svg(cells: list[CoverageCell], out_svg: Path) -> None:
    """Vẽ bản đồ vùng phủ nhìn từ trên (SVG thuần stdlib, không phụ thuộc matplotlib)."""
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    w, h, scale = 520, 680, 50.0
    cx, cy = w / 2.0, h / 2.0
    truck_w, truck_l = 2.08, 6.99  # EX8 kích thước tham chiếu (m)
    sensors = [
        ("F", 0.0, truck_l / 2),
        ("R", 0.0, -truck_l / 2),
        ("LF", -truck_w / 2, truck_l * 0.25),
        ("LR", -truck_w / 2, -truck_l * 0.25),
        ("RF", truck_w / 2, truck_l * 0.25),
        ("RR", truck_w / 2, -truck_l * 0.25),
    ]

    def px(xm: float, ym: float) -> tuple[float, float]:
        return (cx + xm * scale, cy - ym * scale)

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="16" y="24" font-family="sans-serif" font-size="14" font-weight="bold">Static Coverage Map (covered &gt;= 80%)</text>',
    ]
    tx, ty = px(-truck_w / 2, truck_l / 2)
    lines.append(
        f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{truck_w * scale:.1f}" height="{truck_l * scale:.1f}" '
        'fill="#e2e8f0" stroke="#1e293b" stroke-width="2"/>'
    )
    for sx, sy, label in ((x, y, lb) for lb, x, y in sensors):
        x0, y0 = px(sx, sy)
        lines.append(f'<circle cx="{x0:.1f}" cy="{y0:.1f}" r="5" fill="#2563eb"/>')
        lines.append(f'<text x="{x0 + 7:.1f}" y="{y0 + 4:.1f}" font-family="sans-serif" font-size="10">{label}</text>')
    for c in cells:
        x0, y0 = px(c.x_m, c.y_m)
        color = "#16a34a" if c.covered else "#dc2626"
        lines.append(
            f'<circle cx="{x0:.1f}" cy="{y0:.1f}" r="7" fill="{color}" opacity="0.85">'
            f'<title>{c.grid_id}: {c.samples_alert}/{c.samples_total} ({c.ratio * 100:.1f}%)</title></circle>'
        )
    lines.append("</svg>")
    out_svg.write_text("\n".join(lines) + "\n", encoding="utf-8")


def format_summary(report: AnalysisReport) -> str:
    valid_trials = [t for t in report.trials if t.invalid_reason is None]
    invalid_trials = [t for t in report.trials if t.invalid_reason is not None]
    n = len(valid_trials)
    k_c = sum(1 for t in valid_trials if t.detected_caution)
    lo_c, hi_c = wilson_ci(k_c, n)
    d_trials = [t for t in report.trials if t.detected_danger is not None]
    k_d = sum(1 for t in d_trials if t.detected_danger)
    lo_d, hi_d = wilson_ci(k_d, len(d_trials))
    lats = [t.latency_caution_ms for t in report.trials if t.latency_caution_ms is not None]
    lat_stats = describe(lats)
    bg_h = report.bg_duration_s / 3600.0
    fa_c_rate = (len(report.false_alarms_caution) / bg_h) if bg_h > 0 else 0.0
    fa_d_rate = (len(report.false_alarms_danger) / bg_h) if bg_h > 0 else 0.0
    fa_c_pct = (100.0 * report.bg_false_caution_s / report.bg_duration_s) if report.bg_duration_s > 0 else 0.0
    fa_d_pct = (100.0 * report.bg_false_danger_s / report.bg_duration_s) if report.bg_duration_s > 0 else 0.0

    lines = [
        f"FT samples: {report.total_ft_samples}",
        (f"Detection CAUTION+: {k_c}/{n} ({100.0 * k_c / n:.1f}%, Wilson 95% [{lo_c*100:.1f}%, {hi_c*100:.1f}%])"
         if n else "Detection CAUTION+: 0/0 (unavailable: no valid trials)"),
        (f"Detection DANGER:   {k_d}/{len(d_trials)} ({100.0 * k_d / len(d_trials):.1f}%, Wilson 95% [{lo_d*100:.1f}%, {hi_d*100:.1f}%])"
         if d_trials else "Detection DANGER:   0/0 (unavailable: no valid trials)"),
    ]
    lines.append(f"Invalid trials: {len(invalid_trials)}")
    lines.extend(f"  {t.trial_id}: {t.invalid_reason}" for t in invalid_trials)
    if lat_stats.get("n", 0) > 0:
        lines.append(
            f"Latency (t_alert - t_e, ms): n={lat_stats['n']} p50={lat_stats['p50']:.1f} "
            f"p95={lat_stats['p95']:.1f} max={lat_stats['max']:.1f}"
        )
    if report.bg_duration_s > 0:
        lines.append(
            f"False alarms (bg={report.bg_duration_s:.1f}s): "
            f"CAUTION+={len(report.false_alarms_caution)} ({fa_c_rate:.2f}/h, {fa_c_pct:.2f}% time) | "
            f"DANGER={len(report.false_alarms_danger)} ({fa_d_rate:.2f}/h, {fa_d_pct:.2f}% time)"
        )
    else:
        lines.append("False alarms: unavailable (no section C background duration)")
    if report.false_alarms_caution:
        slot_counts: dict[str, int] = {}
        for ev in report.false_alarms_caution:
            for sl in ev.slots:
                slot_counts[sl] = slot_counts.get(sl, 0) + 1
        by_slot = ", ".join(f"{k}={v}" for k, v in sorted(slot_counts.items()))
        lines.append(f"False alarm slots: {by_slot}")
    if report.coverage_cells:
        cov_k = sum(1 for c in report.coverage_cells if c.covered)
        cov_n = len(report.coverage_cells)
        lo_g, hi_g = wilson_ci(cov_k, cov_n)
        lines.append(
            f"Static coverage: {cov_k}/{cov_n} cells >= 80% "
            f"(Wilson 95% [{lo_g*100:.1f}%, {hi_g*100:.1f}%])"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Phân tích dữ liệu hiện trường DMXT-85/86.")
    ap.add_argument("inputs", nargs="+", type=Path, help="Các file JSONL đầu vào")
    ap.add_argument("--out-dir", type=Path, default=None, help="Thư mục xuất coverage.csv và coverage_map.svg")
    args = ap.parse_args(argv)

    records = load_jsonl_records(args.inputs)
    report = analyze_records(records)
    print(format_summary(report))

    if args.out_dir is not None and report.coverage_cells:
        export_coverage_csv(report.coverage_cells, args.out_dir / "coverage.csv")
        export_coverage_svg(report.coverage_cells, args.out_dir / "coverage_map.svg")
        print(f"Đã xuất coverage.csv và coverage_map.svg -> {args.out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
