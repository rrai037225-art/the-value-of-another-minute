"""Generate publication-quality XML-validated SVG figures from tables/*.csv."""
from __future__ import annotations

import csv
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _svg_header(width: int, height: int, title: str, subtitle: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="Helvetica, Arial, sans-serif">',
        f'  <rect width="{width}" height="{height}" fill="#ffffff"/>',
        f'  <text x="36" y="34" font-size="18" font-weight="bold" fill="#102a43">{escape(title)}</text>',
        f'  <text x="36" y="54" font-size="12" fill="#486581">{escape(subtitle)}</text>',
    ]


def _write_svg(out_path: Path, lines: list[str]) -> Path:
    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    ET.parse(out_path)
    return out_path


def _nice_ticks(vmin: float, vmax: float, count: int = 5) -> list[float]:
    span = max(vmax - vmin, 1e-9)
    raw_step = span / max(count - 1, 1)
    mag = 10 ** math.floor(math.log10(raw_step))
    norm = raw_step / mag
    step = (1 if norm < 1.5 else (2 if norm < 3.5 else (5 if norm < 7.5 else 10))) * mag
    start = math.floor(vmin / step) * step
    ticks = []
    cur = start
    while cur <= vmax + 0.5 * step:
        if cur >= vmin - 1e-9 and cur <= vmax + 1e-9:
            ticks.append(round(cur, 6))
        cur += step
    if not ticks:
        ticks = [vmin, vmax]
    return ticks


def build_fig1_lopo_cold_start(tables_dir: Path, figures_dir: Path) -> Path:
    rows = _read_csv(tables_dir / "lopo_model_contrasts.csv")
    lopo_raw = [
        r for r in rows
        if r["win"] == "4" and r["loss"] == "1"
        and r["model_a"] == "lopo_shared" and r["model_b"] == "raw"
    ]
    eb_raw = {
        r["scope"]: r for r in rows
        if r["win"] == "4" and r["loss"] == "1"
        and r["model_a"] == "hier_eb_shift" and r["model_b"] == "raw"
    }
    order = ["p01", "p02", "p03", "p04", "p05", "p06", "p07", "p08", "ALL"]
    lopo_map = {r["scope"]: r for r in lopo_raw}
    scopes = [s for s in order if s in lopo_map]

    w, h = 1180, 480
    lines = _svg_header(
        w, h,
        "Figure 1. Leave-One-Participant-Out Cold-Start Calibration and Empirical-Bayes Shrinkage",
        "Sep-Dec attempted items (test split); positive values indicate lower Brier error than raw self-confidence. Panel A: 95% day-cluster bootstrap.",
    )

    # Panel A: LOPO shared vs Raw (x10^-3)
    px0, py0, pw, ph = 80, 96, 480, 310
    vals_a = [float(lopo_map[s]["brier_reduction_a_over_b"]) * 1000 for s in scopes]
    lo_a = [float(lopo_map[s]["brier_ci_lo"]) * 1000 for s in scopes]
    hi_a = [float(lopo_map[s]["brier_ci_hi"]) * 1000 for s in scopes]
    ymin_a = min(-10.0, min(lo_a) - 1.5)
    ymax_a = max(12.0, max(hi_a) + 2.0)

    def ymap_a(v: float) -> float:
        return py0 + ph - ((v - ymin_a) / (ymax_a - ymin_a)) * ph

    lines.append(f'  <text x="{px0}" y="82" font-size="13.5" font-weight="bold" fill="#102a43">A. Cold-Start LOPO-Shared vs. Raw Confidence (Brier x10^-3)</text>')
    lines.append(f'  <rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="#fbfdff" stroke="#d9e2ec"/>')

    for t in _nice_ticks(ymin_a, ymax_a, 6):
        yy = ymap_a(t)
        col = "#334e68" if abs(t) < 1e-6 else "#e6edf3"
        sw = "1.4" if abs(t) < 1e-6 else "1"
        lines.append(f'  <line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw}" y2="{yy:.1f}" stroke="{col}" stroke-width="{sw}"/>')
        lines.append(f'  <text x="{px0 - 8}" y="{yy + 4:.1f}" font-size="10.5" text-anchor="end" fill="#486581">{t:+.0f}</text>')

    y0_line = ymap_a(0.0)
    bw = pw / max(len(scopes), 1)
    for i, s in enumerate(scopes):
        v, lo, hi = vals_a[i], lo_a[i], hi_a[i]
        cx = px0 + (i + 0.5) * bw
        bar_w = bw * 0.56
        y_top = min(ymap_a(v), y0_line)
        bar_h = max(abs(ymap_a(v) - y0_line), 1.5)
        fill = "#1f4e78" if s == "ALL" else ("#b23a48" if v < 0 else "#0b6e4f")
        lines.append(f'  <rect x="{cx - bar_w / 2:.1f}" y="{y_top:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" fill="{fill}" opacity="0.88"/>')
        y_lo, y_hi = ymap_a(lo), ymap_a(hi)
        lines.append(f'  <line x1="{cx:.1f}" y1="{y_lo:.1f}" x2="{cx:.1f}" y2="{y_hi:.1f}" stroke="#102a43" stroke-width="1.3"/>')
        lines.append(f'  <line x1="{cx - 4:.1f}" y1="{y_lo:.1f}" x2="{cx + 4:.1f}" y2="{y_lo:.1f}" stroke="#102a43" stroke-width="1.3"/>')
        lines.append(f'  <line x1="{cx - 4:.1f}" y1="{y_hi:.1f}" x2="{cx + 4:.1f}" y2="{y_hi:.1f}" stroke="#102a43" stroke-width="1.3"/>')
        lbl_y = (y_hi - 6) if v >= 0 else (y_lo + 13)
        lines.append(f'  <text x="{cx:.1f}" y="{lbl_y:.1f}" font-size="9.5" text-anchor="middle" fill="#102a43">{v:+.1f}</text>')
        fw = "bold" if s == "ALL" else "normal"
        lines.append(f'  <text x="{cx:.1f}" y="{py0 + ph + 16}" font-size="11" font-weight="{fw}" text-anchor="middle" fill="#102a43">{escape(s)}</text>')

    lines.append(f'  <text x="24" y="{py0 + ph / 2:.1f}" font-size="11.5" fill="#334e68" text-anchor="middle" transform="rotate(-90 24 {py0 + ph / 2:.1f})">Brier Reduction vs. Raw (x10^-3)</text>')
    lines.append(f'  <text x="{px0 + 12}" y="{py0 + ph - 12}" font-size="10.5" fill="#b23a48">Negative values indicate higher Brier error than raw confidence.</text>')

    # Panel B: Cold-Start LOPO vs Hierarchical EB Shift (full Apr-Aug training)
    qx0, qy0, qw, qh = 645, 96, 500, 310
    vals_b1 = vals_a
    vals_b2 = [float(eb_raw[s]["brier_reduction_a_over_b"]) * 1000 if s in eb_raw else 0.0 for s in scopes]
    ymin_b = min(-8.0, min(vals_b1 + vals_b2) - 2.0)
    ymax_b = max(30.0, max(vals_b1 + vals_b2) + 4.0)

    def ymap_b(v: float) -> float:
        return qy0 + qh - ((v - ymin_b) / (ymax_b - ymin_b)) * qh

    lines.append(f'  <text x="{qx0}" y="82" font-size="13.5" font-weight="bold" fill="#102a43">B. Cold start vs. adapted shift (Brier reduction x10^-3)</text>')
    lines.append(f'  <rect x="{qx0}" y="{qy0}" width="{qw}" height="{qh}" fill="#fbfdff" stroke="#d9e2ec"/>')

    for t in _nice_ticks(ymin_b, ymax_b, 6):
        yy = ymap_b(t)
        col = "#334e68" if abs(t) < 1e-6 else "#e6edf3"
        sw = "1.4" if abs(t) < 1e-6 else "1"
        lines.append(f'  <line x1="{qx0}" y1="{yy:.1f}" x2="{qx0 + qw}" y2="{yy:.1f}" stroke="{col}" stroke-width="{sw}"/>')
        lines.append(f'  <text x="{qx0 - 8}" y="{yy + 4:.1f}" font-size="10.5" text-anchor="end" fill="#486581">{t:+.0f}</text>')

    y0_b = ymap_b(0.0)
    gw = qw / max(len(scopes), 1)
    for i, s in enumerate(scopes):
        v1, v2 = vals_b1[i], vals_b2[i]
        cx = qx0 + (i + 0.5) * gw
        sub_w = gw * 0.34
        # Bar 1: LOPO shared
        y1_t = min(ymap_b(v1), y0_b)
        h1 = max(abs(ymap_b(v1) - y0_b), 1.5)
        c1 = "#b23a48" if v1 < 0 else "#9fb3c8"
        lines.append(f'  <rect x="{cx - sub_w - 1:.1f}" y="{y1_t:.1f}" width="{sub_w:.1f}" height="{h1:.1f}" fill="{c1}"/>')
        # Bar 2: Hier EB shift
        y2_t = min(ymap_b(v2), y0_b)
        h2 = max(abs(ymap_b(v2) - y0_b), 1.5)
        lines.append(f'  <rect x="{cx + 1:.1f}" y="{y2_t:.1f}" width="{sub_w:.1f}" height="{h2:.1f}" fill="#1f4e78"/>')
        lbl_y2 = y2_t - 5 if v2 >= 0 else (y0_b + h2 + 12)
        lines.append(f'  <text x="{cx + 1 + sub_w / 2:.1f}" y="{lbl_y2:.1f}" font-size="9.5" text-anchor="middle" fill="#102a43">{v2:+.1f}</text>')
        fw = "bold" if s == "ALL" else "normal"
        lines.append(f'  <text x="{cx:.1f}" y="{qy0 + qh + 16}" font-size="11" font-weight="{fw}" text-anchor="middle" fill="#102a43">{escape(s)}</text>')

    # Legend Panel B (placed upper-right where p06-p08+ALL bars are < +10)
    lines.append(f'  <rect x="{qx0 + qw - 255}" y="{qy0 + 12}" width="12" height="12" fill="#9fb3c8"/>')
    lines.append(f'  <text x="{qx0 + qw - 237}" y="{qy0 + 22}" font-size="11" fill="#334e68">LOPO-Shared (0d; red if &lt; 0)</text>')
    lines.append(f'  <rect x="{qx0 + qw - 255}" y="{qy0 + 30}" width="12" height="12" fill="#1f4e78"/>')
    lines.append(f'  <text x="{qx0 + qw - 237}" y="{qy0 + 40}" font-size="11" fill="#334e68">Hier-EB Shift (adapted)</text>')
    lines.append(f'  <text x="36" y="{h - 14}" font-size="10.5" fill="#627d98">Source: tables/lopo_model_contrasts.csv (skips excluded from primary calibration fit).</text>')

    return _write_svg(figures_dir / "fig1_lopo_cold_start.svg", lines)


def build_fig2_adaptation_curves(tables_dir: Path, figures_dir: Path) -> Path:
    curve_rows = _read_csv(tables_dir / "adaptation_learning_curve.csv")
    monthly_rows = _read_csv(tables_dir / "monthly_refit_contrasts.csv")
    horizons = ["0d_cold_start", "14d_history", "30d_history", "60d_history", "153d_full_apr_aug"]
    h_labels = ["0d (Cold)", "14d", "30d", "60d", "153d (Apr-Aug)"]

    lookup = {(r["horizon"], r["model"]): r for r in curve_rows}
    if not lookup:
        raise ValueError("adaptation_learning_curve.csv is empty")

    models = [
        ("lopo_shared", "LOPO-Shared (fixed)", "#627d98", "6,4"),
        ("personal_pava", "Personal PAVA", "#d97706", "5,3"),
        ("hier_eb_shift", "Hier-EB Shift", "#1f4e78", ""),
        ("hier_eb_platt", "Hier-EB Platt", "#0b6e4f", "2,3"),
    ]

    w, h = 1180, 480
    lines = _svg_header(
        w, h,
        "Figure 2. Target Adaptation Horizon Curves and Penalty-Threshold Score Stability",
        "Strict chronological evaluation on Sep-Dec attempts using only prefixes of each target participant's earlier Apr-Aug data.",
    )

    # Panel A: Test Brier vs horizon
    px0, py0, pw, ph = 85, 96, 475, 310
    all_b = [float(lookup[(hz, m)]["test_brier"]) for hz in horizons for m, *_ in models if (hz, m) in lookup]
    ymin_a = min(all_b) - 0.001
    ymax_a = max(all_b) + 0.001

    def xmap_a(idx: int) -> float:
        return px0 + 40 + idx * ((pw - 80) / max(len(horizons) - 1, 1))

    def ymap_a(v: float) -> float:
        return py0 + ph - ((v - ymin_a) / max(ymax_a - ymin_a, 1e-9)) * ph

    lines.append(f'  <text x="{px0}" y="82" font-size="13.5" font-weight="bold" fill="#102a43">A. Sep-Dec Brier Error vs. Target History Horizon</text>')
    lines.append(f'  <rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="#fbfdff" stroke="#d9e2ec"/>')

    for t in _nice_ticks(ymin_a, ymax_a, 6):
        yy = ymap_a(t)
        lines.append(f'  <line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw}" y2="{yy:.1f}" stroke="#e6edf3"/>')
        lines.append(f'  <text x="{px0 - 8}" y="{yy + 4:.1f}" font-size="10.5" text-anchor="end" fill="#486581">{t:.4f}</text>')

    for idx, lbl in enumerate(h_labels):
        xx = xmap_a(idx)
        lines.append(f'  <line x1="{xx:.1f}" y1="{py0}" x2="{xx:.1f}" y2="{py0 + ph}" stroke="#f0f4f8"/>')
        lines.append(f'  <text x="{xx:.1f}" y="{py0 + ph + 18}" font-size="10.5" text-anchor="middle" fill="#102a43">{escape(lbl)}</text>')

    for m, m_lbl, col, dash in models:
        pts = [(xmap_a(i), ymap_a(float(lookup[(hz, m)]["test_brier"]))) for i, hz in enumerate(horizons) if (hz, m) in lookup]
        pstr = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        sw = "2.6" if m == "hier_eb_shift" else "2.0"
        lines.append(f'  <polyline fill="none" stroke="{col}" stroke-width="{sw}"{da} points="{pstr}"/>')
        for x, y in pts:
            lines.append(f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="{col}"/>')

    # Legend Panel A (placed mid-right gap between LOPO 0.1809 and adapted ~0.176 curves)
    ly = py0 + 96
    for idx, (m, m_lbl, col, dash) in enumerate(models):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        lines.append(f'  <line x1="{px0 + pw - 175}" y1="{ly + idx * 18}" x2="{px0 + pw - 148}" y2="{ly + idx * 18}" stroke="{col}" stroke-width="2.4"{da}/>')
        lines.append(f'  <text x="{px0 + pw - 142}" y="{ly + idx * 18 + 4}" font-size="10.5" fill="#102a43">{escape(m_lbl)}</text>')

    # Panel B: +4/-1 Marks Delta vs lopo_shared across horizons + Monthly Refit
    qx0, qy0, qw, qh = 640, 96, 505, 310
    pava_deltas = [
        int(lookup[(hz, "personal_pava")]["test_marks_4_1"]) - int(lookup[(hz, "lopo_shared")]["test_marks_4_1"])
        for hz in horizons
    ]
    eb_deltas = [
        int(lookup[(hz, "hier_eb_shift")]["test_marks_4_1"]) - int(lookup[(hz, "lopo_shared")]["test_marks_4_1"])
        for hz in horizons
    ]
    m_map = {r["model_a"]: int(r["marks_a_minus_b"]) for r in monthly_rows if r["model_b"] == "lopo_shared"}
    pava_deltas.append(m_map["personal_pava"])
    eb_deltas.append(m_map["hier_eb_shift"])
    x_cats = ["0d", "14d", "30d", "60d", "153d", "Monthly Refit"]

    ymin_b = min(-50, min(pava_deltas + eb_deltas) - 18)
    ymax_b = max(45, max(pava_deltas + eb_deltas) + 15)

    def ymap_b(v: float) -> float:
        return qy0 + qh - ((v - ymin_b) / (ymax_b - ymin_b)) * qh

    lines.append(f'  <text x="{qx0}" y="82" font-size="13.5" font-weight="bold" fill="#102a43">B. +4 / -1 Marks Delta vs. LOPO-Shared Across Adaptation &amp; Refit</text>')
    lines.append(f'  <rect x="{qx0}" y="{qy0}" width="{qw}" height="{qh}" fill="#fbfdff" stroke="#d9e2ec"/>')

    for t in _nice_ticks(ymin_b, ymax_b, 6):
        yy = ymap_b(t)
        col = "#334e68" if abs(t) < 1e-6 else "#e6edf3"
        sw = "1.4" if abs(t) < 1e-6 else "1"
        lines.append(f'  <line x1="{qx0}" y1="{yy:.1f}" x2="{qx0 + qw}" y2="{yy:.1f}" stroke="{col}" stroke-width="{sw}"/>')
        lines.append(f'  <text x="{qx0 - 8}" y="{yy + 4:.1f}" font-size="10.5" text-anchor="end" fill="#486581">{t:+.0f}</text>')

    y0_b = ymap_b(0.0)
    gw = qw / len(x_cats)
    for i, cat in enumerate(x_cats):
        cx = qx0 + (i + 0.5) * gw
        sub_w = gw * 0.30
        for j, (val, col) in enumerate([(pava_deltas[i], "#d97706"), (eb_deltas[i], "#1f4e78")]):
            bx = cx - sub_w - 2 if j == 0 else cx + 2
            yt = min(ymap_b(val), y0_b)
            bh = abs(ymap_b(val) - y0_b)
            lines.append(f'  <rect x="{bx:.1f}" y="{yt:.1f}" width="{sub_w:.1f}" height="{bh:.1f}" fill="{col}" opacity="0.9"/>')
            ly_txt = yt - 5 if val >= 0 else (yt + bh + 12)
            lines.append(f'  <text x="{bx + sub_w / 2:.1f}" y="{ly_txt:.1f}" font-size="9.5" text-anchor="middle" fill="#102a43">{val:+d}</text>')
        lines.append(f'  <text x="{cx:.1f}" y="{qy0 + qh + 18}" font-size="10.5" text-anchor="middle" fill="#102a43">{escape(cat)}</text>')

    lines.append(f'  <rect x="{qx0 + 185}" y="{qy0 + qh - 54}" width="12" height="12" fill="#d97706"/>')
    lines.append(f'  <text x="{qx0 + 203}" y="{qy0 + qh - 44}" font-size="10.5" fill="#334e68">Personal PAVA</text>')
    lines.append(f'  <rect x="{qx0 + 185}" y="{qy0 + qh - 34}" width="12" height="12" fill="#1f4e78"/>')
    lines.append(f'  <text x="{qx0 + 203}" y="{qy0 + qh - 24}" font-size="10.5" fill="#334e68">Hier-EB Shift</text>')
    lines.append(f'  <text x="36" y="{h - 14}" font-size="10.5" fill="#627d98">All bars compare with the seven-peer model under the corresponding schedule. See the tables for paired intervals.</text>')

    return _write_svg(figures_dir / "fig2_adaptation_learning_curves.svg", lines)


def build_fig3_timing_and_skips(tables_dir: Path, figures_dir: Path) -> Path:
    t_rows = _read_csv(tables_dir / "timing_cutoff_sensitivity.csv")
    reg_rows = _read_csv(tables_dir / "timing_regression_sensitivity.csv")
    m_rows = _read_csv(tables_dir / "skip_manski_bounds.csv")

    cutoffs = ["5min", "10min", "15min", "20min", "unrestricted"]
    c_labels = ["5 min", "10 min", "15 min", "20 min", "Unrest."]
    subjs = [("Maths", "#1f4e78"), ("Physics", "#0b6e4f"), ("Chemistry", "#d97706")]
    t_map = {(r["cutoff"], r["subject"], r["decision"]): r for r in t_rows}

    w, h = 1180, 480
    lines = _svg_header(
        w, h,
        "Figure 3. Timing Cutoff Sensitivity and Manski Identification Bounds on Omitted Skips",
        "Left: Attempt median gap by subject across positive consecutive-gap cutoffs (within participant, set, date). Right: Attempt-only accuracy vs. worst/best bounds including skips.",
    )

    # Panel A: Subject Attempt medians across cutoffs
    px0, py0, pw, ph = 80, 96, 470, 310
    meds = [float(t_map[(c, s, "Attempt")]["median_sec"]) for c in cutoffs for s, _ in subjs if (c, s, "Attempt") in t_map]
    ymin_a, ymax_a = 80.0, max(225.0, max(meds) + 30.0)

    def xmap_a(i: int) -> float:
        return px0 + 45 + i * ((pw - 90) / max(len(cutoffs) - 1, 1))

    def ymap_a(v: float) -> float:
        return py0 + ph - ((v - ymin_a) / (ymax_a - ymin_a)) * ph

    lines.append(f'  <text x="{px0}" y="82" font-size="13.5" font-weight="bold" fill="#102a43">A. Attempt Median Consecutive Gap (s) Across Cutoffs</text>')
    lines.append(f'  <rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="#fbfdff" stroke="#d9e2ec"/>')

    for t in _nice_ticks(ymin_a, ymax_a, 6):
        yy = ymap_a(t)
        lines.append(f'  <line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw}" y2="{yy:.1f}" stroke="#e6edf3"/>')
        lines.append(f'  <text x="{px0 - 8}" y="{yy + 4:.1f}" font-size="10.5" text-anchor="end" fill="#486581">{t:.0f}s</text>')

    for i, c in enumerate(cutoffs):
        xx = xmap_a(i)
        pct_all = t_map.get((c, "ALL", "ALL"), {}).get("pct_of_all_76550_rows", "")
        lines.append(f'  <line x1="{xx:.1f}" y1="{py0}" x2="{xx:.1f}" y2="{py0 + ph}" stroke="#f0f4f8"/>')
        lines.append(f'  <text x="{xx:.1f}" y="{py0 + ph + 16}" font-size="10.5" text-anchor="middle" fill="#102a43">{escape(c_labels[i])}</text>')
        lines.append(f'  <text x="{xx:.1f}" y="{py0 + ph + 30}" font-size="9" text-anchor="middle" fill="#627d98">({pct_all}%)</text>')

    for s, col in subjs:
        pts = [(xmap_a(i), ymap_a(float(t_map[(c, s, "Attempt")]["median_sec"]))) for i, c in enumerate(cutoffs) if (c, s, "Attempt") in t_map]
        lines.append(f'  <polyline fill="none" stroke="{col}" stroke-width="2.4" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}"/>')
        for x, y in pts:
            lines.append(f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="3.8" fill="{col}"/>')

    # Legend Panel A (horizontal at top clearance above 186s)
    for idx, (s, col) in enumerate(subjs):
        lx = px0 + 18 + idx * 115
        lines.append(f'  <line x1="{lx}" y1="{py0 + 18}" x2="{lx + 24}" y2="{py0 + 18}" stroke="{col}" stroke-width="2.4"/>')
        lines.append(f'  <text x="{lx + 30}" y="{py0 + 22}" font-size="11" fill="#102a43">{escape(s)}</text>')

    z_max = max(abs(float(r["z_stat"])) for r in reg_rows) if reg_rows else 0.0
    lines.append(f'  <rect x="{px0 + 14}" y="{py0 + ph - 50}" width="{pw - 28}" height="38" rx="4" fill="#f0f4f8" stroke="#bcccdc"/>')
    lines.append(f'  <text x="{px0 + 24}" y="{py0 + ph - 32}" font-size="10.5" font-weight="bold" fill="#102a43">Confidence-adjusted log(gap) effect on accuracy across all cutoffs:</text>')
    lines.append(f'  <text x="{px0 + 24}" y="{py0 + ph - 17}" font-size="10.5" fill="#334e68">Largest absolute model-based z statistic = {z_max:.2f}</text>')

    # Panel B: Manski bounds by confidence tier
    qx0, qy0, qw, qh = 640, 96, 505, 310
    tier_order = ["0", "20", "25", "40", "60", "80", "100", "ALL"]
    m_map = {r["confidence_pct"]: r for r in m_rows}
    tiers = [t for t in tier_order if t in m_map]

    def ymap_b(pct: float) -> float:
        return qy0 + qh - (pct / 100.0) * qh

    lines.append(f'  <text x="{qx0}" y="82" font-size="13.5" font-weight="bold" fill="#102a43">B. Observed Accuracy vs. Manski Bounds Including Skips (%)</text>')
    lines.append(f'  <rect x="{qx0}" y="{qy0}" width="{qw}" height="{qh}" fill="#fbfdff" stroke="#d9e2ec"/>')

    for pct in [0, 20, 40, 60, 80, 100]:
        yy = ymap_b(pct)
        lines.append(f'  <line x1="{qx0}" y1="{yy:.1f}" x2="{qx0 + qw}" y2="{yy:.1f}" stroke="#e6edf3"/>')
        lines.append(f'  <text x="{qx0 - 8}" y="{yy + 4:.1f}" font-size="10.5" text-anchor="end" fill="#486581">{pct}%</text>')

    gw = qw / max(len(tiers), 1)
    for i, t in enumerate(tiers):
        r = m_map[t]
        cx = qx0 + (i + 0.5) * gw
        lo = ymap_b(float(r["manski_lower_bound_pct"]))
        hi = ymap_b(float(r["manski_upper_bound_pct"]))
        obs = ymap_b(float(r["attempt_acc_pct"]))
        g25 = ymap_b(float(r["conditional_25pct_guess_pct"]))
        width_pp = float(r["manski_width_pp"])

        # Shaded Manski interval band
        lines.append(f'  <rect x="{cx - 14:.1f}" y="{hi:.1f}" width="28" height="{lo - hi:.1f}" fill="#bcccdc" opacity="0.65" stroke="#829ab1"/>')
        # Observed attempt acc dot
        lines.append(f'  <circle cx="{cx:.1f}" cy="{obs:.1f}" r="5" fill="#1f4e78"/>')
        # Conditional 25% guess diamond
        lines.append(f'  <polygon points="{cx:.1f},{g25 - 5:.1f} {cx + 5:.1f},{g25:.1f} {cx:.1f},{g25 + 5:.1f} {cx - 5:.1f},{g25:.1f}" fill="#ffffff" stroke="#d97706" stroke-width="2"/>')
        lbl = f"{t}%" if t != "ALL" else "ALL"
        lines.append(f'  <text x="{cx:.1f}" y="{qy0 + qh + 16}" font-size="11" font-weight="{"bold" if t == "ALL" else "normal"}" text-anchor="middle" fill="#102a43">{lbl}</text>')
        lines.append(f'  <text x="{cx:.1f}" y="{qy0 + qh + 30}" font-size="9" text-anchor="middle" fill="#627d98">w={width_pp:.0f}pp</text>')

    # Legend Panel B (placed bottom-right in empty 0-45% region under 60-100% tiers)
    bx_leg, by_leg = qx0 + qw - 245, qy0 + qh - 57
    lines.append(f'  <rect x="{bx_leg}" y="{by_leg}" width="12" height="12" fill="#bcccdc" stroke="#829ab1"/>')
    lines.append(f'  <text x="{bx_leg + 18}" y="{by_leg + 10}" font-size="10.5" fill="#334e68">Worst-to-best Manski interval (width w in pp)</text>')
    lines.append(f'  <circle cx="{bx_leg + 6}" cy="{by_leg + 24}" r="4.5" fill="#1f4e78"/>')
    lines.append(f'  <text x="{bx_leg + 18}" y="{by_leg + 28}" font-size="10.5" fill="#334e68">Observed attempt-only accuracy</text>')
    lines.append(f'  <polygon points="{bx_leg + 6},{by_leg + 37} {bx_leg + 11},{by_leg + 42} {bx_leg + 6},{by_leg + 47} {bx_leg + 1},{by_leg + 42}" fill="#ffffff" stroke="#d97706" stroke-width="2"/>')
    lines.append(f'  <text x="{bx_leg + 18}" y="{by_leg + 46}" font-size="10.5" fill="#334e68">Total rate if skips equal 25% random chance</text>')
    lines.append(f'  <text x="36" y="{h - 14}" font-size="10.5" fill="#627d98">Source: timing_cutoff_sensitivity.csv &amp; skip_manski_bounds.csv. Bracketed numbers under cutoffs are % of all rows retained.</text>')

    return _write_svg(figures_dir / "fig3_timing_sensitivity_and_skips.svg", lines)


def build_fig4_prospective_design(tables_dir: Path, figures_dir: Path) -> Path:
    p_rows = _read_csv(tables_dir / "prospective_power_curve.csv")
    b_rows = _read_csv(tables_dir / "prospective_budget_sim.csv")

    w, h = 1180, 480
    lines = _svg_header(
        w, h,
        "Figure 4. Proposed Prospective Checkpoint Power and Model-Based Fixed-Budget Simulation",
        "Design Calculations Only (Not Empirical Data). Left: Concealed 30/70 checkpoint trial power. Right: Simulated 3,600s session score across UI tax and rules.",
    )

    # Panel A: Power vs N
    px0, py0, pw, ph = 80, 96, 465, 310
    ns = sorted({int(r["n_total"]) for r in p_rows})
    p_map = {(int(r["n_total"]), float(r["true_interaction_pp"])): r for r in p_rows}

    def xmap_a(n: int) -> float:
        return px0 + 30 + ((n - min(ns)) / max(max(ns) - min(ns), 1)) * (pw - 60)

    def ymap_a(pct: float) -> float:
        return py0 + ph - (pct / 120.0) * ph

    lines.append(f'  <text x="{px0}" y="82" font-size="13.5" font-weight="bold" fill="#102a43">A. Checkpoint Interaction Power vs. Total Checkpoints N</text>')
    lines.append(f'  <rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="#fbfdff" stroke="#d9e2ec"/>')

    for pct in [0, 20, 40, 60, 80, 100]:
        yy = ymap_a(pct)
        col = "#b23a48" if pct == 80 else "#e6edf3"
        da = ' stroke-dasharray="5,4"' if pct == 80 else ""
        lines.append(f'  <line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw}" y2="{yy:.1f}" stroke="{col}"{da}/>')
        lines.append(f'  <text x="{px0 - 8}" y="{yy + 4:.1f}" font-size="10.5" text-anchor="end" fill="#486581">{pct}%</text>')

    for n in ns:
        xx = xmap_a(n)
        lines.append(f'  <text x="{xx:.1f}" y="{py0 + ph + 18}" font-size="10.5" text-anchor="middle" fill="#102a43">{n}</text>')

    series = [
        (20.0, "power_within_trial_dy_pct", "Within-trial Delta Y (20 pp)", "#1f4e78", ""),
        (15.0, "power_within_trial_dy_pct", "Within-trial Delta Y (15 pp)", "#0b6e4f", ""),
        (20.0, "power_between_arm_pct", "Between-arm only (20 pp)", "#d97706", "5,4"),
        (15.0, "power_between_arm_pct", "Between-arm only (15 pp)", "#b23a48", "5,4"),
    ]
    for diff, key, lbl, col, dash in series:
        pts = [(xmap_a(n), ymap_a(float(p_map[(n, diff)][key]))) for n in ns if (n, diff) in p_map]
        da = f' stroke-dasharray="{dash}"' if dash else ""
        lines.append(f'  <polyline fill="none" stroke="{col}" stroke-width="2.3"{da} points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}"/>')
        for x, y in pts:
            lines.append(f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{col}"/>')

    for idx, (_, _, lbl, col, dash) in enumerate(series):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        col_i = idx // 2
        row_i = idx % 2
        lx = px0 + 14 + col_i * 225
        ly = py0 + 18 + row_i * 17
        lines.append(f'  <line x1="{lx}" y1="{ly}" x2="{lx + 24}" y2="{ly}" stroke="{col}" stroke-width="2.3"{da}/>')
        lines.append(f'  <text x="{lx + 30}" y="{ly + 4}" font-size="10.5" fill="#102a43">{escape(lbl)}</text>')

    # Panel B: Horizontal bars of 3600s simulated marks
    qx0, qy0, qw, qh = 785, 96, 360, 310
    nice_names = {
        "always_extra_60s": "Always +60s (0s tax)",
        "forecast_all_items_10s_tax": "Forecast all items (10s tax)",
        "conf_band_20_65_no_forecast": "Conf band 20-65% (0s tax)",
        "forecast_selective_c_lt_75_10s_tax": "Selective C<75% (10s tax)",
        "forecast_selective_c_lt_75_5s_tax": "Selective C<75% (5s tax)",
        "uniform_stop_at_75s": "Uniform stop at 75s (baseline)",
        "next_step_c20_65_2s_tax": "Next-step tap 20-65% (2s tax)",
        "greedy_true_gain": "Greedy true lift (0s tax)",
    }
    b_sorted = sorted(b_rows, key=lambda r: float(r["mean_3600s_expected_marks"]))
    xmin_b, xmax_b = 0.0, 100.0

    def xmap_b(m: float) -> float:
        return qx0 + ((m - xmin_b) / (xmax_b - xmin_b)) * qw

    lines.append(f'  <text x="{qx0 - 135}" y="82" font-size="13.5" font-weight="bold" fill="#102a43">B. Model-Based 3,600s Expected Marks (UI-Tax Frontier)</text>')
    lines.append(f'  <rect x="{qx0}" y="{qy0}" width="{qw}" height="{qh}" fill="#fbfdff" stroke="#d9e2ec"/>')

    for tick in [0,20,40,60,80,100]:
        xx = xmap_b(tick)
        lines.append(f'  <line x1="{xx:.1f}" y1="{qy0}" x2="{xx:.1f}" y2="{qy0 + qh}" stroke="#e6edf3"/>')
        lines.append(f'  <text x="{xx:.1f}" y="{qy0 + qh + 16}" font-size="10.5" text-anchor="middle" fill="#486581">{tick}</text>')

    base_row = next((r for r in b_sorted if r["policy"].startswith("uniform_stop")), None)
    if base_row:
        bx_ref = xmap_b(float(base_row["mean_3600s_expected_marks"]))
        lines.append(f'  <line x1="{bx_ref:.1f}" y1="{qy0}" x2="{bx_ref:.1f}" y2="{qy0 + qh}" stroke="#334e68" stroke-dasharray="4,3"/>')

    row_h = qh / max(len(b_sorted), 1)
    for i, r in enumerate(b_sorted):
        pol = r["policy"]
        val = float(r["mean_3600s_expected_marks"])
        cy = qy0 + (i + 0.5) * row_h
        bh = row_h * 0.58
        x1 = xmap_b(xmin_b)
        x2 = xmap_b(val)
        if pol == "next_step_c20_65_2s_tax":
            col = "#0b6e4f"
        elif pol == "greedy_true_gain":
            col = "#1f4e78"
        elif pol.startswith("uniform_stop"):
            col = "#486581"
        elif val < 85:
            col = "#b23a48"
        else:
            col = "#d97706"
        lines.append(f'  <rect x="{x1:.1f}" y="{cy - bh / 2:.1f}" width="{max(x2 - x1, 2.0):.1f}" height="{bh:.1f}" fill="{col}" opacity="0.88"/>')
        lbl = nice_names.get(pol, pol)
        lines.append(f'  <text x="{qx0 - 8}" y="{cy + 4:.1f}" font-size="10.5" text-anchor="end" fill="#102a43">{escape(lbl)}</text>')
        lines.append(f'  <text x="{x2 + 5:.1f}" y="{cy + 4:.1f}" font-size="10" font-weight="bold" fill="#102a43">{val:.2f}</text>')

    lines.append(f'  <text x="36" y="{h - 14}" font-size="10.5" fill="#627d98">Source: prospective_power_curve.csv (3,000 Monte Carlo runs) &amp; prospective_budget_sim.csv (2,000 70-item 3,600s sessions).</text>')

    return _write_svg(figures_dir / "fig4_prospective_design.svg", lines)


def build_all_figures(tables_dir: Path, figures_dir: Path) -> list[Path]:
    figures_dir.mkdir(parents=True, exist_ok=True)
    return [
        build_fig1_lopo_cold_start(tables_dir, figures_dir),
        build_fig2_adaptation_curves(tables_dir, figures_dir),
        build_fig3_timing_and_skips(tables_dir, figures_dir),
        build_fig4_prospective_design(tables_dir, figures_dir),
    ]


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    paths = build_all_figures(root / "tables", root / "figures")
    for p in paths:
        print("Wrote & validated SVG:", p)
