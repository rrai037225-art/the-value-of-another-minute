#!/usr/bin/env python3
"""Single-command reproducibility runner for empirical calibration, timing, bounds, and power scripts.

Usage:
  python3 research/run_all.py "/path/to/private_logs"
  python3 research/run_all.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib
import random
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lopo_and_models import run_lopo_and_adaptation
from prospective_power import run_prospective_power
from skips_and_bounds import run_skips_and_bounds
from timing_sensitivity import run_timing_sensitivity


def _write_synthetic_fixture(data_dir: Path, n_profiles: int = 8) -> None:
    """Create a minimal clearly synthetic fixture in a temporary directory for --self-test."""
    rng = random.Random(20261213)
    subjects = ["Maths", "Physics", "Chemistry"]
    conf_levels = [0, 20, 25, 40, 60, 80, 100]
    true_probs = {0: 0.08, 20: 0.18, 25: 0.25, 40: 0.42, 60: 0.63, 80: 0.84, 100: 0.96}

    # Generate dates spanning Apr 1 .. Dec 10, 2026 so 14d, 30d, 60d, Apr-Aug, Sep-Dec are populated
    start_date = dt.date(2026, 4, 1)
    practice_days = [start_date + dt.timedelta(days=d) for d in range(0, 255, 7)]

    fieldnames = [
        "set", "question", "utc", "answer", "confidence_pct", "decision",
        "key", "subject", "label", "result", "practice_date",
        "participant_id", "source_platform", "marking_scheme",
        "doubted_or_review", "solve_sec",
    ]

    for p_idx in range(1, n_profiles + 1):
        pid = f"p{p_idx:02d}"
        prof_dir = data_dir / pid
        prof_dir.mkdir(parents=True, exist_ok=True)
        # Personal calibration shift across synthetic profiles
        p_bias = (p_idx - 4.5) * 0.04
        rows = []
        for day_i, pdate in enumerate(practice_days):
            set_ts = dt.datetime.combine(pdate, dt.time(10, 0, 0), tzinfo=dt.timezone.utc)
            set_name = f"SYNTHETIC_SET_{set_ts.strftime('%Y-%m-%dT%H:%M:%S.000Z')}"
            cur_t = set_ts
            for q_idx in range(1, 9):
                # Inject realistic gap, plus one long break (>1200s) and one out-of-order question label
                step_sec = 90 + rng.randint(10, 120)
                if day_i == 0 and q_idx == 5:
                    step_sec = 1500
                cur_t = cur_t + dt.timedelta(seconds=step_sec)
                q_num = 4 if (day_i == 1 and q_idx == 5) else (5 if (day_i == 1 and q_idx == 4) else q_idx)

                conf = rng.choices(conf_levels, weights=[2, 4, 6, 12, 26, 32, 18], k=1)[0]
                is_skip = (conf <= 25 and rng.random() < 0.72) or (conf == 40 and rng.random() < 0.45)
                decision = "Skip" if is_skip else "Attempt"
                p_corr = min(0.98, max(0.02, true_probs[conf] + p_bias))
                is_corr = rng.random() < p_corr
                key = rng.choice(["A", "B", "C", "D"])
                if decision == "Attempt":
                    ans = key if is_corr else rng.choice([x for x in ["A", "B", "C", "D"] if x != key])
                    res = "Correct" if is_corr else "Wrong"
                else:
                    ans = ""
                    res = "Unattempted"

                rows.append({
                    "set": set_name,
                    "question": str(q_num),
                    "utc": cur_t.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                    "answer": ans,
                    "confidence_pct": str(conf),
                    "decision": decision,
                    "key": key,
                    "subject": subjects[(q_idx + day_i) % 3],
                    "label": f"Q{q_num:02d}",
                    "result": res,
                    "practice_date": pdate.isoformat(),
                    "participant_id": pid,
                    "source_platform": "SYNTHETIC_SELF_TEST_FIXTURE",
                    "marking_scheme": "+4 / -1 / 0",
                    "doubted_or_review": "0",
                    "solve_sec": "",
                })
        with (prof_dir / f"{pid}_combined.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(rows)


def run_pipeline(
    data_dir: Path,
    tables_dir: Path,
    figures_dir: Path,
    old_zip: Path | None = None,
    run_baseline_repro: bool = False,
) -> dict:
    """Execute all statistical, sensitivity, design, and figure steps."""
    if not data_dir.exists():
        raise FileNotFoundError(f"Input directory not found: {data_dir}")

    tables_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/5] Running LOPO cold-start, adaptation & Hier-EB models on {data_dir} ...")
    lopo_res = run_lopo_and_adaptation(data_dir, tables_dir)

    print("[2/5] Running consecutive-gap timing audit & cutoff sensitivity ...")
    timing_res = run_timing_sensitivity(data_dir, tables_dir)

    print("[3/5] Running skip provenance check, Manski bounds & counterfactual scenarios ...")
    skips_res = run_skips_and_bounds(data_dir, tables_dir, old_zip=old_zip)

    print("[4/5] Running prospective fixed-budget checkpoint power & UI-tax simulation ...")
    power_res = run_prospective_power(tables_dir)

    fig_paths: list[Path] = []
    if (HERE / "build_figures.py").exists():
        print("[5/5] Building & XML-validating SVG figures ...")
        build_figures = importlib.import_module("build_figures")
        fig_paths = build_figures.build_all_figures(tables_dir, figures_dir)
        for p in fig_paths:
            ET.parse(p)
    else:
        print("[5/5] build_figures.py not present; skipping SVG generation.")

    paper_md = HERE.parent / "paper" / "MANUSCRIPT.md"
    paper_html = HERE.parent / "paper" / "index.html"
    if figures_dir.parent.resolve() == HERE.resolve() and paper_md.exists() and (HERE / "export_html.py").exists():
        export_html = importlib.import_module("export_html")
        export_html.markdown_to_html(paper_md, paper_html)

    if run_baseline_repro:
        repro_dir = HERE / "baseline_repro"
        if repro_dir.exists():
            print("[extra] Re-verifying baseline_repro scripts against supplied dataset ...")
            for script in ["audit.py", "decision_check.py", "session_check.py", "choices.py"]:
                sp = repro_dir / script
                if sp.exists():
                    cmd = [sys.executable, str(sp), str(data_dir)]
                    if script == "audit.py" and old_zip:
                        cmd.append(str(old_zip))
                    subprocess.run(cmd, check=True)
                else:
                    raise FileNotFoundError(sp)
        else:
            raise FileNotFoundError(f"baseline_repro directory not found: {repro_dir}")

    return {
        "lopo": lopo_res,
        "timing": timing_res,
        "skips": skips_res,
        "power": power_res,
        "figures": [str(p) for p in fig_paths],
    }


def run_self_test() -> None:
    """Execute full pipeline on temporary clearly-synthetic fixtures without touching empirical tables."""
    with tempfile.TemporaryDirectory(prefix="research_next_selftest_") as tmp:
        tmp_path = Path(tmp)
        syn_data = tmp_path / "synthetic_logs"
        syn_tables = tmp_path / "tables"
        syn_figures = tmp_path / "figures"
        _write_synthetic_fixture(syn_data)
        res = run_pipeline(syn_data, syn_tables, syn_figures, old_zip=None, run_baseline_repro=False)

        expected_tables = [
            "partial_pool_m_cv.csv", "skip_provenance.csv",
            "lopo_model_summary.csv",
            "lopo_model_contrasts.csv",
            "hierarchical_params.csv",
            "adaptation_learning_curve.csv",
            "monthly_refit_contrasts.csv",
            "timing_gap_audit.csv",
            "timing_cutoff_sensitivity.csv",
            "timing_regression_sensitivity.csv",
            "skip_descriptive_counts.csv",
            "skip_manski_bounds.csv",
            "skip_conditional_scenarios.csv",
            "prospective_power_curve.csv",
            "prospective_budget_sim.csv",
        ]
        for fname in expected_tables:
            fp = syn_tables / fname
            if not fp.exists() or len(fp.read_text().splitlines()) < 2:
                raise AssertionError(f"Missing or empty synthetic output table: {fp}")

        assert res["lopo"]["prefix"][0]["target_train_attempts"] == 0
        assert len({r["test_brier"] for r in res["lopo"]["prefix"][:4]}) == 1
        assert res["timing"]["audit_all"]["q_step_down"] == 8
        assert res["timing"]["audit_all"]["gaps_gt_1200"] == 8
        assert res["timing"]["total_rows"] == res["lopo"]["train_n"]+res["lopo"]["test_n"]+res["skips"]["skip_total"]
        if len(res.get("figures", [])) != 4:
            raise AssertionError(f"Expected 4 XML-validated SVG figures, got {len(res.get('figures', []))}")
        if res["skips"].get("has_provenance_cols"):
            raise AssertionError("Synthetic fixture unexpectedly flagged source provenance columns")

        print(f"[SELF-TEST PASSED] Verified {len(expected_tables)} tables and {len(res['figures'])} SVGs cleanly in {tmp_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Reproduce all research analyses cleanly.")
    parser.add_argument(
        "data_dir",
        nargs="?",
        default=None,
        help="Path to private 8-profile compilation directory (omit only with --self-test).",
    )
    parser.add_argument(
        "--out-dir",
        default=str(HERE),
        help="Output research directory (tables/ and figures/ will be created here).",
    )
    parser.add_argument(
        "--old-zip",
        default=None,
        help="Optional path to original-practice-csv.zip for skip timestamp overlap check.",
    )
    parser.add_argument(
        "--with-baseline-repro",
        action="store_true",
        help="Also execute baseline_repro scripts when pointing at the default dataset.",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run end-to-end test on temporary synthetic fixtures without reading private data.",
    )
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return

    if not args.data_dir:
        raise SystemExit(
            "No empirical data directory provided (private logs are excluded from public releases).\n"
            "Run synthetic verification instead:  python3 research/run_all.py --self-test\n"
            "Or pass your local logs directory:    python3 research/run_all.py /path/to/logs"
        )

    out_root = Path(args.out_dir)
    old_zip_path = Path(args.old_zip) if args.old_zip else None
    if old_zip_path is None:
        default_zip = HERE.parent / "analysis" / "original-practice-csv.zip"
        if default_zip.exists():
            old_zip_path = default_zip

    run_pipeline(
        data_dir=Path(args.data_dir),
        tables_dir=out_root / "tables",
        figures_dir=out_root / "figures",
        old_zip=old_zip_path,
        run_baseline_repro=args.with_baseline_repro,
    )
    print(f"[ALL DONE] Outputs written under {out_root / 'tables'} and {out_root / 'figures'}")


if __name__ == "__main__":
    main()
