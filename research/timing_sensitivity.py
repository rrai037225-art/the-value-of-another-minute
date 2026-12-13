"""Timing and consecutive-gap sensitivity analysis (Requirement 3).

Strict rules:
- Derives consecutive gaps within (participant_id, set, practice_date).
- Audits missing starts, duplicates, non-monotonic timestamps, and question ordering.
- Compares 5, 10, 15, 20 min cutoffs against unrestricted positive gaps.
- Retains all 76,550 rows for all non-duration analyses; never uses eventual duration as a stopping rule.
"""
from __future__ import annotations

import csv
import math
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean, median

CUTOFFS = [
    ("5min", 300.0),
    ("10min", 600.0),
    ("15min", 900.0),
    ("20min", 1200.0),
    ("unrestricted", float("inf")),
]


def quantile(sorted_xs: list[float], q: float) -> float:
    if not sorted_xs:
        return 0.0
    pos = q * (len(sorted_xs) - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_xs[lo]
    return sorted_xs[lo] * (hi - pos) + sorted_xs[hi] * (pos - lo)


def fit_logit_slope(rows: list[tuple[str, int, str, float, int]]) -> tuple[float, float]:
    """Fit Attempt Correctness ~ intercept + conf/10 + log(gap) + subject + profile_FE; return (beta_log_gap, se)."""
    # Simple 12-param Newton-Raphson with Hessian SE (robust check across cutoffs)
    ids = sorted({r[0] for r in rows})
    p_map = {p: i for i, p in enumerate(ids[1:])}

    k_dim = 5 + len(ids) - 1
    beta = [0.0] * k_dim
    X = []
    y = []
    for p, c, s, t, res in rows:
        row = [1.0, c / 10.0, math.log(t), 1.0 if s == "Physics" else 0.0, 1.0 if s == "Chemistry" else 0.0]
        fe = [0.0] * (len(ids) - 1)
        if p in p_map:
            fe[p_map[p]] = 1.0
        X.append(row + fe)
        y.append(float(res))

    n = len(y)
    for _ in range(18):
        g = [0.0] * k_dim
        H = [[0.0] * k_dim for _ in range(k_dim)]
        for i in range(n):
            eta = max(-20.0, min(20.0, sum(beta[j] * X[i][j] for j in range(k_dim))))
            mu = 1.0 / (1.0 + math.exp(-eta))
            w = mu * (1.0 - mu)
            diff = y[i] - mu
            xi = X[i]
            for j in range(k_dim):
                if xi[j]:
                    g[j] += xi[j] * diff
                    for k in range(j, k_dim):
                        if xi[k]:
                            H[j][k] += w * xi[j] * xi[k]
        for j in range(k_dim):
            for k in range(j):
                H[j][k] = H[k][j]
        # Solve H * step = g
        M = [H[r][:] + [g[r]] for r in range(k_dim)]
        for col in range(k_dim):
            piv = max(range(col, k_dim), key=lambda r: abs(M[r][col]))
            M[col], M[piv] = M[piv], M[col]
            div = M[col][col]
            for j in range(col, k_dim + 1):
                M[col][j] /= div
            for r in range(k_dim):
                if r != col and M[r][col]:
                    fac = M[r][col]
                    for j in range(k_dim + 1):
                        M[r][j] -= fac * M[col][j]
        step = [M[r][k_dim] for r in range(k_dim)]
        for j in range(k_dim):
            beta[j] += step[j]
        if max(abs(s) for s in step) < 1e-7:
            break

    # Invert H for naive SE (for comparison across cutoffs)
    H = [[0.0] * k_dim for _ in range(k_dim)]
    for i in range(n):
        eta = max(-20.0, min(20.0, sum(beta[j] * X[i][j] for j in range(k_dim))))
        mu = 1.0 / (1.0 + math.exp(-eta))
        w = mu * (1.0 - mu)
        xi = X[i]
        for j in range(k_dim):
            if xi[j]:
                for k in range(j, k_dim):
                    if xi[k]:
                        H[j][k] += w * xi[j] * xi[k]
    for j in range(k_dim):
        for k in range(j):
            H[j][k] = H[k][j]
    M = [H[r][:] + [1.0 if r == j else 0.0 for j in range(k_dim)] for r in range(k_dim)]
    for col in range(k_dim):
        piv = max(range(col, k_dim), key=lambda r: abs(M[r][col]))
        M[col], M[piv] = M[piv], M[col]
        div = M[col][col]
        for j in range(2 * k_dim):
            M[col][j] /= div
        for r in range(k_dim):
            if r != col and M[r][col]:
                fac = M[r][col]
                for j in range(2 * k_dim):
                    M[r][j] -= fac * M[col][j]
    se_log_t = math.sqrt(max(0.0, M[2][k_dim + 2]))
    return beta[2], se_log_t


def run_timing_sensitivity(root: Path, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    groups: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    total_rows = 0
    for path in sorted(root.glob("p[0-9][0-9]/*_combined.csv")):
        with path.open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                total_rows += 1
                groups[(r["participant_id"], r["set"], r["practice_date"])].append(r)

    audit_by_p: dict[str, Counter] = defaultdict(Counter)
    pos_gaps = []  # (pid, subject, decision, conf, gap_sec, correct)

    for (p, s, d), rs in groups.items():
        prev_t = None
        prev_q = 0
        for idx, r in enumerate(rs, 1):
            t = datetime.fromisoformat(r["utc"].replace("Z", "+00:00"))
            q = int(r["question"])
            audit_by_p[p]["rows"] += 1
            if q < prev_q:
                audit_by_p[p]["q_step_down"] += 1
            if q != idx:
                audit_by_p[p]["q_not_seq_idx"] += 1
            prev_q = q

            if idx == 1:
                audit_by_p[p]["missing_starts"] += 1
                if r["solve_sec"] != "":
                    audit_by_p[p]["nonblank_start_solve_sec"] += 1
            else:
                dt_sec = (t - prev_t).total_seconds()
                if dt_sec == 0:
                    audit_by_p[p]["duplicate_utc"] += 1
                elif dt_sec < 0:
                    audit_by_p[p]["nonmonotonic_utc"] += 1
                else:
                    audit_by_p[p]["positive_gaps"] += 1
                    pos_gaps.append(
                        (
                            p,
                            r["subject"],
                            r["decision"],
                            int(r["confidence_pct"]),
                            dt_sec,
                            int(r["result"] == "Correct"),
                        )
                    )
                    if dt_sec <= 1200.0:
                        audit_by_p[p]["gaps_le_1200"] += 1
                        if r["solve_sec"] == "" or abs(float(r["solve_sec"]) - dt_sec) > 0.11:
                            audit_by_p[p]["solve_sec_mismatch"] += 1
                    else:
                        audit_by_p[p]["gaps_gt_1200"] += 1
                        if r["solve_sec"] != "":
                            audit_by_p[p]["solve_sec_nonblank_gt_1200"] += 1
            prev_t = t

    audit_rows = []
    tot_c = Counter()
    for p in sorted(audit_by_p):
        c = audit_by_p[p]
        tot_c.update(c)
        audit_rows.append({"participant_id": p, **{k: c[k] for k in sorted(c)}})
    keys_all = sorted(set(tot_c) | {"nonblank_start_solve_sec","duplicate_utc","nonmonotonic_utc","solve_sec_mismatch","solve_sec_nonblank_gt_1200","q_step_down","q_not_seq_idx"})
    for row in audit_rows:
        for k in keys_all:
            row.setdefault(k, 0)
    audit_rows.append({"participant_id": "ALL", **{k: tot_c[k] for k in keys_all}})

    # Cutoff table by subject & decision
    cutoff_rows = []
    tot_pos = len(pos_gaps)
    for cname, limit in CUTOFFS:
        for subj in ["Maths", "Physics", "Chemistry", "ALL"]:
            for dec in ["Attempt", "Skip", "ALL"]:
                base_n = sum(
                    1
                    for _, s, dc, _, _, _ in pos_gaps
                    if (subj == "ALL" or s == subj) and (dec == "ALL" or dc == dec)
                )
                xs = sorted(
                    g
                    for _, s, dc, _, g, _ in pos_gaps
                    if (subj == "ALL" or s == subj)
                    and (dec == "ALL" or dc == dec)
                    and g <= limit
                )
                cutoff_rows.append(
                    {
                        "cutoff": cname,
                        "cutoff_sec": "inf" if math.isinf(limit) else int(limit),
                        "subject": subj,
                        "decision": dec,
                        "n_retained": len(xs),
                        "pct_of_pos_gaps": round(100.0 * len(xs) / base_n, 2) if base_n else 0.0,
                        "pct_of_all_76550_rows": round(100.0 * len(xs) / total_rows, 2) if (subj == "ALL" and dec == "ALL") else "",
                        "median_sec": round(median(xs), 1),
                        "p25_sec": round(quantile(xs, 0.25), 1),
                        "p75_sec": round(quantile(xs, 0.75), 1),
                        "p90_sec": round(quantile(xs, 0.90), 1),
                        "mean_sec": round(mean(xs), 1),
                        "max_sec": round(xs[-1], 1),
                    }
                )

    # Regression sensitivity across cutoffs on Attempt rows
    reg_rows = []
    for cname, limit in CUTOFFS:
        sub = [
            (p, c, s, g, y)
            for p, s, dc, c, g, y in pos_gaps
            if dc == "Attempt" and g <= limit
        ]
        beta_t, se_t = fit_logit_slope(sub)
        acc = 100.0 * sum(r[4] for r in sub) / len(sub)
        reg_rows.append(
            {
                "cutoff": cname,
                "n_attempts_retained": len(sub),
                "accuracy_pct": round(acc, 2),
                "beta_log_gap_adj": round(beta_t, 4),
                "se_log_gap": round(se_t, 4),
                "wald_lo":round(beta_t-1.96*se_t,4), "wald_hi":round(beta_t+1.96*se_t,4),
                "z_stat": round(beta_t / se_t, 2) if se_t else 0.0,
            }
        )

    def save_csv(fname: str, data: list[dict]) -> None:
        with (out_dir / fname).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()), lineterminator="\n")
            w.writeheader()
            w.writerows(data)

    save_csv("timing_gap_audit.csv", audit_rows)
    save_csv("timing_cutoff_sensitivity.csv", cutoff_rows)
    save_csv("timing_regression_sensitivity.csv", reg_rows)

    return {"total_rows": total_rows, "pos_gaps": tot_pos, "audit_all": dict(tot_c), "reg": reg_rows}


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 timing_sensitivity.py <logs_dir>")
    root_path = Path(sys.argv[1])
    out_path = Path(__file__).resolve().parent / "tables"
    res = run_timing_sensitivity(root_path, out_path)
    print("Audit ALL:", res["audit_all"])
    print("Reg sensitivity:", res["reg"])
