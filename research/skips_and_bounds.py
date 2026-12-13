"""Original skip provenance audit & non-parametric selection bounds (Requirement 4).

Strict rules:
- Keeps all 13,177 skips outside primary calibration/scoring model fitting.
- Verifies whether contemporaneous pre-key skip choices can be distinguished from compiled fields.
- Reports descriptive choice counts (key-free) separately from Manski/conditional bounds.
"""
from __future__ import annotations

import csv
import io
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

PENALTIES = [(4, 1), (3, 1), (4, 2)]
CONFS = [0, 20, 25, 40, 60, 80, 100]


def run_skips_and_bounds(root: Path, out_dir: Path, old_zip: Path | None = None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    old_utcs = set()
    if old_zip and old_zip.exists():
        with zipfile.ZipFile(old_zip) as z:
            for name in z.namelist():
                if name.endswith(".csv"):
                    old_utcs.update(
                        r["utc"] for r in csv.DictReader(io.StringIO(z.read(name).decode("utf-8-sig")))
                    )

    rows = []
    extra_cols_found = set()
    for path in sorted(root.glob("p[0-9][0-9]/*_combined.csv")):
        with path.open(encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            extra_cols_found.update(reader.fieldnames or [])
            rows.extend(reader)

    # Check if provenance/checkpoint columns exist (e.g. record_origin, skip_key)
    has_provenance_cols = any(c in extra_cols_found for c in ("record_origin", "skip_key", "skip_best_correct"))
    skips = [r for r in rows if r["decision"] == "Skip"]
    atts = [r for r in rows if r["decision"] == "Attempt"]
    skip_old_utc_matches = sum(1 for r in skips if r["utc"] in old_utcs)

    # Check exact answer/key/result completeness on skips
    skip_populated = sum(
        1 for r in skips if all(r[k] for k in ("answer", "key", "confidence_pct", "result"))
    )
    skip_exact_25 = sum(1 for r in skips if r["result"] == "Correct")

    # Descriptive table (reads no keys/results)
    desc_rows = []
    for c in CONFS:
        n_a = sum(1 for r in atts if int(r["confidence_pct"]) == c)
        n_s = sum(1 for r in skips if int(r["confidence_pct"]) == c)
        tot = n_a + n_s
        desc_rows.append(
            {
                "confidence_pct": c,
                "attempts": n_a,
                "skips": n_s,
                "total": tot,
                "skip_share_pct": round(100.0 * n_s / tot, 2) if tot else 0.0,
            }
        )
    desc_rows.append(
        {
            "confidence_pct": "ALL",
            "attempts": len(atts),
            "skips": len(skips),
            "total": len(rows),
            "skip_share_pct": round(100.0 * len(skips) / len(rows), 2),
        }
    )

    # Manski identification bounds on total population accuracy (Attempt + Skip) per confidence tier
    # Since skips are excluded from primary fitting, true P(Correct | conf=c) lies in:
    #   [ k_att / N_total , (k_att + N_skip) / N_total ]
    bound_rows = []
    for c in CONFS + ["ALL"]:
        sub_a = atts if c == "ALL" else [r for r in atts if int(r["confidence_pct"]) == c]
        sub_s = skips if c == "ALL" else [r for r in skips if int(r["confidence_pct"]) == c]
        n_a = len(sub_a)
        n_s = len(sub_s)
        n_t = n_a + n_s
        k_a = sum(1 for r in sub_a if r["result"] == "Correct")
        obs_att_acc = k_a / n_a if n_a else 0.0
        lb = k_a / n_t if n_t else 0.0
        ub = (k_a + n_s) / n_t if n_t else 0.0
        chance_25 = (k_a + 0.25 * n_s) / n_t if n_t else 0.0
        logged_skip_k = sum(1 for r in sub_s if r["result"] == "Correct")
        bound_rows.append(
            {
                "confidence_pct": str(c),
                "n_attempts": n_a,
                "n_skips": n_s,
                "attempt_acc_pct": round(100.0 * obs_att_acc, 2),
                "manski_lower_bound_pct": round(100.0 * lb, 2),
                "manski_upper_bound_pct": round(100.0 * ub, 2),
                "manski_width_pp": round(100.0 * (ub - lb), 2),
                "conditional_25pct_guess_pct": round(100.0 * chance_25, 2),
                "unverified_logged_skip_acc_pct": round(100.0 * logged_skip_k / n_s, 2) if n_s else "",
            }
        )

    # Conditional mark scenarios for forcing attempts on all 13,177 skips (and on 40%-tier 6,663 skips)
    scenario_rows = []
    for label, subset_s in [("all_skips", skips), ("40pct_skips", [r for r in skips if int(r["confidence_pct"]) == 40])]:
        n_s = len(subset_s)
        # Compute observed attempt accuracy at matched confidence tier within profile for matched-rate scenario
        att_rate_pk = {}
        for p in sorted({r["participant_id"] for r in atts}):
            for c in CONFS:
                sa = [r for r in atts if r["participant_id"] == p and int(r["confidence_pct"]) == c]
                if sa:
                    att_rate_pk[(p, c)] = sum(1 for r in sa if r["result"] == "Correct") / len(sa)
        for win, loss in PENALTIES:
            scenarios = [
                ("manski_worst_case_p0", 0.0),
                ("adverse_selection_p15", 0.15 * n_s),
                ("random_4choice_p25", 0.25 * n_s),
                ("unverified_logged_fields", sum(1 for r in subset_s if r["result"] == "Correct")),
                ("70pct_of_profile_attempt_rate", 0.70 * sum(att_rate_pk.get((r["participant_id"], int(r["confidence_pct"])), 0.25) for r in subset_s)),
                ("100pct_of_profile_attempt_rate_MAR", sum(att_rate_pk.get((r["participant_id"], int(r["confidence_pct"])), 0.25) for r in subset_s)),
                ("manski_best_case_p1", float(n_s)),
            ]
            for sname, exp_corr in scenarios:
                net = win * exp_corr - loss * (n_s - exp_corr)
                scenario_rows.append(
                    {
                        "skip_subset": label,
                        "n_skips": n_s,
                        "win": win,
                        "loss": loss,
                        "scenario": sname,
                        "implied_skip_acc_pct": round(100.0 * exp_corr / n_s, 2),
                        "expected_marks_delta_vs_0": round(net, 1),
                    }
                )

    def save_csv(fname: str, data: list[dict]) -> None:
        with (out_dir / fname).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()), lineterminator="\n")
            w.writeheader()
            w.writerows(data)

    save_csv("skip_provenance.csv",[dict(skips=len(skips),populated=skip_populated,logged_correct=skip_exact_25,
        has_provenance_cols=has_provenance_cols,archive_unique_utc=len(old_utcs),
        overlap=skip_old_utc_matches if old_utcs else "unchecked",
        missing_rate_fallback=sum((r["participant_id"],int(r["confidence_pct"])) not in att_rate_pk for r in skips))])
    save_csv("skip_descriptive_counts.csv", desc_rows)
    save_csv("skip_manski_bounds.csv", bound_rows)
    save_csv("skip_conditional_scenarios.csv", scenario_rows)

    return {
        "has_provenance_cols": has_provenance_cols,
        "skip_total": len(skips),
        "skip_populated": skip_populated,
        "skip_exact_correct": skip_exact_25,
        "skip_old_utc_matches": skip_old_utc_matches,
    }


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 skips_and_bounds.py <logs_dir> [optional_old_zip]")
    root_path = Path(sys.argv[1])
    zip_path = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    out_path = Path(__file__).resolve().parent / "tables"
    res = run_skips_and_bounds(root_path, out_path, zip_path)
    print("Skip provenance audit:", res)
