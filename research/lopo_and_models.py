"""Leave-one-participant-out (LOPO) cold-start and online personal/hierarchical
calibration & decision validation on attempts only.

Strict rules:
- Uses Decision == 'Attempt' only; original skips remain outside primary fitting.
- Strict temporal separation: training and tuning occur strictly earlier than testing.
- Models compared:
    1. base_rate      : Constant training accuracy from the 7 non-target profiles (Apr-Aug)
    2. raw            : Self-reported confidence / 100
    3. lopo_shared    : Cold-start PAVA on the 7 non-target profiles (Apr-Aug)
    4. personal_pava  : Unregularized per-profile PAVA on target's earlier history (fallback: lopo_shared)
    5. hier_eb_shift  : Empirical-Bayes 1-parameter logit offset toward LOPO prior (tau^2 from 7 training profiles)
    6. hier_eb_platt  : Empirical-Bayes 2-parameter intercept + slope toward LOPO prior
"""
from __future__ import annotations

import csv
import math
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

CONF_LEVELS = [0, 20, 25, 40, 60, 80, 100]
PENALTIES = [(4, 1), (3, 1), (4, 2)]


def logit(p: float) -> float:
    p = max(1e-4, min(1.0 - 1e-4, p))
    return math.log(p / (1.0 - p))


def sig(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-25.0, min(25.0, x))))


def fit_pava_pairs(xy_pairs: list[tuple[int, int]]) -> dict[int, float]:
    """Weighted pool-adjacent-violators on (confidence_pct, y)."""
    counts: dict[int, list[int]] = defaultdict(list)
    for x, y in xy_pairs:
        counts[x].append(y)
    blocks = []
    for x, ys in sorted(counts.items()):
        blocks.append(([x], sum(ys), len(ys)))
        while len(blocks) > 1:
            a, b = blocks[-2:]
            if a[1] * b[2] <= b[1] * a[2]:
                break
            blocks[-2:] = [(a[0] + b[0], a[1] + b[1], a[2] + b[2])]
    return {x: k / n for xs, k, n in blocks for x in xs}


def fit_eb_shift(
    xy_pairs: list[tuple[int, int]], prior_map: dict[int, float], tau2: float
) -> tuple[dict[int, float], float]:
    """MAP estimate of individual log-odds offset delta ~ N(0, tau2)."""
    if not xy_pairs:
        return dict(prior_map), 0.0
    delta = 0.0
    inv_t2 = 1.0 / max(1e-6, tau2)
    for _ in range(30):
        g = -delta * inv_t2
        h = -inv_t2
        for c, y in xy_pairs:
            p = sig(logit(prior_map.get(c, c / 100.0)) + delta)
            g += y - p
            h -= p * (1.0 - p)
        step = -g / h
        delta += step
        if abs(step) < 1e-8:
            break
    return {c: sig(logit(prior_map.get(c, c / 100.0)) + delta) for c in CONF_LEVELS}, delta


def fit_eb_platt(
    xy_pairs: list[tuple[int, int]],
    prior_map: dict[int, float],
    tau_a2: float,
    tau_b2: float = 0.15,
) -> tuple[dict[int, float], tuple[float, float]]:
    """MAP estimate of individual log-odds intercept a ~ N(0, tau_a2) and slope b ~ N(1, tau_b2)."""
    if not xy_pairs:
        return dict(prior_map), (0.0, 1.0)
    a, b = 0.0, 1.0
    inv_a2 = 1.0 / max(1e-6, tau_a2)
    inv_b2 = 1.0 / max(1e-6, tau_b2)
    for _ in range(35):
        g0 = -a * inv_a2
        g1 = -(b - 1.0) * inv_b2
        h00, h01, h11 = -inv_a2, 0.0, -inv_b2
        for c, y in xy_pairs:
            e = logit(prior_map.get(c, c / 100.0))
            p = sig(a + b * e)
            w = p * (1.0 - p)
            g0 += y - p
            g1 += (y - p) * e
            h00 -= w
            h01 -= w * e
            h11 -= w * e * e
        det = h00 * h11 - h01 * h01
        if abs(det) < 1e-12:
            break
        da = -(h11 * g0 - h01 * g1) / det
        db = -(-h01 * g0 + h00 * g1) / det
        a += da
        b += db
        if max(abs(da), abs(db)) < 1e-8:
            break
    return {c: sig(a + b * logit(prior_map.get(c, c / 100.0))) for c in CONF_LEVELS}, (a, b)


def load_attempts(root: Path) -> list[tuple[str, str, int, int]]:
    rows = []
    for path in sorted(root.glob("p[0-9][0-9]/*_combined.csv")):
        with path.open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                if r["decision"] == "Attempt":
                    rows.append(
                        (
                            r["participant_id"],
                            r["practice_date"],
                            int(r["confidence_pct"]),
                            int(r["result"] == "Correct"),
                        )
                    )
    return rows


def day_bootstrap_ci(
    daily_vals: dict[tuple[str, str], list[float]],
    ids: list[str],
    is_mean: bool = True,
    n_boot: int = 2000,
    seed: int = 20261213,
) -> tuple[float, float]:
    groups = {
        p: [(sum(v), len(v)) for (q, d), v in daily_vals.items() if q == p]
        for p in ids
    }
    rng = random.Random(seed)
    draws = []
    for _ in range(n_boot):
        chosen = [pair for p in ids if groups[p] for pair in rng.choices(groups[p], k=len(groups[p]))]
        tot_sum = sum(a for a, _ in chosen)
        if is_mean:
            tot_n = sum(b for _, b in chosen)
            draws.append(tot_sum / tot_n if tot_n else 0.0)
        else:
            draws.append(tot_sum)
    draws.sort()
    return draws[int(0.025 * n_boot)], draws[int(0.975 * n_boot) - 1]


def eval_models(
    test_rows: list[tuple[str, str, int, int]],
    prob_maps: dict[str, dict[str, dict[int, float]]],
    ids: list[str],
    win: int,
    loss: int,
    tie_submit: bool = False,
) -> tuple[list[dict], list[dict]]:
    thresh = loss / (win + loss)

    def decide(prob: float) -> int:
        return 1 if (prob >= thresh if tie_submit else prob > thresh) else 0

    models = list(prob_maps.keys())
    summary_rows = []
    for scope in ids + ["ALL"]:
        sub = test_rows if scope == "ALL" else [r for r in test_rows if r[0] == scope]
        for m in models:
            briers = []
            marks = 0
            withheld = 0
            marks_all = 0
            for p, d, x, y in sub:
                prob = prob_maps[m][p][x]
                briers.append((prob - y) ** 2)
                act = decide(prob)
                if not act:
                    withheld += 1
                item_mark = win * y - loss * (1 - y)
                marks_all += item_mark
                marks += item_mark * act
            summary_rows.append(
                {
                    "scope": scope,
                    "win": win,
                    "loss": loss,
                    "model": m,
                    "test_n": len(sub),
                    "brier": round(mean(briers), 6),
                    "withheld": withheld,
                    "marks": marks,
                    "delta_vs_all": marks - marks_all,
                }
            )

    contrast_rows = []
    pairs_to_check = [
        ("lopo_shared", "raw"),
        ("lopo_shared", "base_rate"),
        ("personal_pava", "raw"),
        ("personal_pava", "lopo_shared"),
        ("hier_eb_shift", "raw"),
        ("hier_eb_shift", "lopo_shared"),
        ("hier_eb_shift", "personal_pava"),
        ("hier_eb_platt", "raw"),
        ("hier_eb_platt", "lopo_shared"),
        ("hier_eb_platt", "personal_pava"),
    ]
    for model_a, model_b in pairs_to_check:
        for scope in ids + ["ALL"]:
            sub = test_rows if scope == "ALL" else [r for r in test_rows if r[0] == scope]
            scope_ids = ids if scope == "ALL" else [scope]
            daily_brier_diff = defaultdict(list)
            daily_mark_diff = defaultdict(list)
            a_only = a_corr = b_only = b_corr = 0
            for p, d, x, y in sub:
                pa = prob_maps[model_a][p][x]
                pb = prob_maps[model_b][p][x]
                daily_brier_diff[(p, d)].append((pb - y) ** 2 - (pa - y) ** 2)
                da, db = decide(pa), decide(pb)
                item_mark = win * y - loss * (1 - y)
                daily_mark_diff[(p, d)].append((da - db) * item_mark)
                if da and not db:
                    a_only += 1
                    a_corr += y
                elif db and not da:
                    b_only += 1
                    b_corr += y
            b_imp = mean(v for vals in daily_brier_diff.values() for v in vals)
            m_diff = sum(v for vals in daily_mark_diff.values() for v in vals)
            b_lo, b_hi = day_bootstrap_ci(daily_brier_diff, scope_ids, is_mean=True)
            m_lo, m_hi = day_bootstrap_ci(daily_mark_diff, scope_ids, is_mean=False)
            contrast_rows.append(
                {
                    "scope": scope,
                    "win": win,
                    "loss": loss,
                    "model_a": model_a,
                    "model_b": model_b,
                    "test_n": len(sub),
                    "brier_reduction_a_over_b": round(b_imp, 6),
                    "brier_ci_lo": round(b_lo, 6),
                    "brier_ci_hi": round(b_hi, 6),
                    "a_only_submits": a_only,
                    "a_only_correct": a_corr,
                    "b_only_submits": b_only,
                    "b_only_correct": b_corr,
                    "disagreements": a_only + b_only,
                    "marks_a_minus_b": m_diff,
                    "marks_ci_lo": m_lo,
                    "marks_ci_hi": m_hi,
                }
            )
    return summary_rows, contrast_rows


def run_lopo_and_adaptation(root: Path, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = load_attempts(root)
    ids = sorted({r[0] for r in rows})
    train = [r for r in rows if r[1] < "2026-09-01"]
    test = [r for r in rows if r[1] >= "2026-09-01"]

    if any(d < "2026-04-01" or d >= "2027-01-01" for _,d,_,_ in rows):
        raise ValueError("Expected April through December 2026")
    # Transparent replacement for the previously orphaned sensitivity table.
    cv_train = [r for r in train if r[1] < "2026-07-01"]
    val = [r for r in train if r[1] >= "2026-07-01"]
    cells = defaultdict(list)
    for p,_,c,y in cv_train:
        cells[p,c].append(y)
    priors = {p:fit_pava_pairs([(x,y) for q,_,x,y in cv_train if q!=p]) for p in ids}
    cv_rows = []
    for m in (0,5,10,20,35,50,75,100,150,250):
        pred = {}
        for p in ids:
            for c in CONF_LEVELS:
                z = cells[p,c]
                mu = priors[p].get(c,c/100)
                pred[p,c] = (sum(z)+m*mu)/(len(z)+m) if z else mu
        cv_rows.append(dict(m_prior=m,val_n=len(val),val_brier_jul_aug=round(mean((pred[p,c]-y)**2 for p,_,c,y in val),6)))

    base_rate_maps = {}
    raw_maps = {}
    lopo_shared_maps = {}
    personal_pava_maps = {}
    hier_shift_maps = {}
    hier_platt_maps = {}
    tau2_by_p = {}
    param_rows = []

    for p in ids:
        others = [(x, y) for q, _, x, y in train if q != p]
        own = [(x, y) for q, _, x, y in train if q == p]
        mean_other = sum(y for _, y in others) / len(others)
        base_rate_maps[p] = {c: mean_other for c in CONF_LEVELS}
        raw_maps[p] = {c: c / 100.0 for c in CONF_LEVELS}

        shared_p = fit_pava_pairs(others)
        lopo_shared_maps[p] = {c: shared_p.get(c, c / 100.0) for c in CONF_LEVELS}

        pers_p = fit_pava_pairs(own)
        personal_pava_maps[p] = {c: pers_p.get(c, lopo_shared_maps[p][c]) for c in CONF_LEVELS}

        # Estimate empirical Bayes variance tau2 strictly from the 7 non-target profiles in train
        deltas_other = [
            fit_eb_shift([(x, y) for q, _, x, y in train if q == j], lopo_shared_maps[p], tau2=10.0)[1]
            for j in ids
            if j != p
        ]
        tau2 = sum(d * d for d in deltas_other) / len(deltas_other)
        tau2_by_p[p] = tau2

        hier_shift_maps[p], delta_k = fit_eb_shift(own, lopo_shared_maps[p], tau2=tau2)
        hier_platt_maps[p], (a_k, b_k) = fit_eb_platt(own, lopo_shared_maps[p], tau_a2=tau2, tau_b2=0.15)
        param_rows.append(
            {
                "profile": p,
                "train_n": len(own),
                "prior_tau2": round(tau2, 4),
                "eb_shift_delta": round(delta_k, 4),
                "eb_platt_a": round(a_k, 4),
                "eb_platt_b": round(b_k, 4),
                "shift_p_20pct": round(hier_shift_maps[p][20], 4),
                "pava_p_20pct": round(personal_pava_maps[p][20], 4),
                "lopo_p_20pct": round(lopo_shared_maps[p][20], 4),
            }
        )

    prob_maps = {
        "base_rate": base_rate_maps,
        "raw": raw_maps,
        "lopo_shared": lopo_shared_maps,
        "personal_pava": personal_pava_maps,
        "hier_eb_shift": hier_shift_maps,
        "hier_eb_platt": hier_platt_maps,
    }

    all_summary = []
    all_contrasts = []
    for win, loss in PENALTIES:
        s_rows, c_rows = eval_models(test, prob_maps, ids, win, loss, tie_submit=False)
        all_summary.extend(s_rows)
        all_contrasts.extend(c_rows)

    # Prefix adaptation curves (0d cold-start, 14d, 30d, 60d, full Apr-Aug)
    horizons = [
        ("0d_cold_start", "2026-04-01"),
        ("14d_history", "2026-04-15"),
        ("30d_history", "2026-05-01"),
        ("60d_history", "2026-05-31"),
        ("153d_full_apr_aug", "2026-09-01"),
    ]
    prefix_rows = []
    for h_label, h_cut in horizons:
        h_pers = {}
        h_shift = {}
        h_platt = {}
        for p in ids:
            own_h = [(x, y) for q, d, x, y in train if q == p and d < h_cut]
            fp = fit_pava_pairs(own_h)
            h_pers[p] = {c: fp.get(c, lopo_shared_maps[p][c]) for c in CONF_LEVELS}
            h_shift[p], _ = fit_eb_shift(own_h, lopo_shared_maps[p], tau2=tau2_by_p[p])
            h_platt[p], _ = fit_eb_platt(own_h, lopo_shared_maps[p], tau_a2=tau2_by_p[p], tau_b2=0.15)
        n_own = sum(1 for q, d, _, _ in train if d < h_cut)
        for mname, mmap in [
            ("lopo_shared", lopo_shared_maps),
            ("personal_pava", h_pers),
            ("hier_eb_shift", h_shift),
            ("hier_eb_platt", h_platt),
        ]:
            bs = mean((mmap[p][x] - y) ** 2 for p, _, x, y in test)
            m41 = sum((4 * y - 1 * (1 - y)) * (mmap[p][x] > 0.2) for p, _, x, y in test)
            m31 = sum((3 * y - 1 * (1 - y)) * (mmap[p][x] > 0.25) for p, _, x, y in test)
            m42 = sum((4 * y - 2 * (1 - y)) * (mmap[p][x] > (1 / 3)) for p, _, x, y in test)
            day_marks = defaultdict(list)
            for p,d,x,y in test:
                day_marks[p,d].append(((mmap[p][x]>.2)-(lopo_shared_maps[p][x]>.2))*(5*y-1))
            lo,hi = day_bootstrap_ci(day_marks,ids,False)
            prefix_rows.append(
                {
                    "horizon": h_label,
                    "target_train_attempts": n_own if mname!="lopo_shared" else 0,
                    "delta_41_vs_lopo": sum(map(sum,day_marks.values())),
                    "delta_41_lo":lo, "delta_41_hi":hi,
                    "model": mname,
                    "test_brier": round(bs, 6),
                    "test_marks_4_1": m41,
                    "test_marks_3_1": m31,
                    "test_marks_4_2": m42,
                }
            )

    # Monthly rolling refit comparison (+4/-1)
    monthly_rows = []
    for mname_pair in [("hier_eb_shift", "lopo_shared"), ("personal_pava", "lopo_shared"), ("hier_eb_shift", "personal_pava")]:
        a_name, b_name = mname_pair
        daily_m = defaultdict(list)
        a_only = a_c = b_only = b_c = 0
        b_diffs = []
        daily_b = defaultdict(list)
        for mo in range(9, 13):
            cut = f"2026-{mo:02}"
            end = f"2026-{mo+1:02}"
            tr_m = [r for r in rows if r[1] < cut]
            te_m = [r for r in rows if cut <= r[1] < end]
            ls_m = {p: {c: fit_pava_pairs([(x, y) for q, _, x, y in tr_m if q != p]).get(c, c / 100) for c in CONF_LEVELS} for p in ids}
            pers_m = {p: {c: fit_pava_pairs([(x, y) for q, _, x, y in tr_m if q == p]).get(c, ls_m[p][c]) for c in CONF_LEVELS} for p in ids}
            sh_m = {}
            for p in ids:
                ds = [fit_eb_shift([(x, y) for q, _, x, y in tr_m if q == j], ls_m[p], 10.0)[1] for j in ids if j != p]
                t2 = sum(d * d for d in ds) / len(ds)
                sh_m[p], _ = fit_eb_shift([(x, y) for q, _, x, y in tr_m if q == p], ls_m[p], t2)
            lookup = {"lopo_shared": ls_m, "personal_pava": pers_m, "hier_eb_shift": sh_m}
            for p, d, x, y in te_m:
                pa, pb = lookup[a_name][p][x], lookup[b_name][p][x]
                b_diffs.append((pb - y) ** 2 - (pa - y) ** 2)
                daily_b[p,d].append(b_diffs[-1])
                da, db = int(pa > 0.2), int(pb > 0.2)
                daily_m[(p, d)].append((da - db) * (4 * y - 1 * (1 - y)))
                if da and not db:
                    a_only += 1
                    a_c += y
                elif db and not da:
                    b_only += 1
                    b_c += y
        mlo, mhi = day_bootstrap_ci(daily_m, ids, is_mean=False)
        blo,bhi = day_bootstrap_ci(daily_b,ids)
        monthly_rows.append(
            {
                "schedule": "monthly_refit_4_1", "brier_lo":round(blo,6), "brier_hi":round(bhi,6),
                "model_a": a_name,
                "model_b": b_name,
                "brier_reduction_a_over_b": round(mean(b_diffs), 6),
                "a_only": a_only,
                "a_correct": a_c,
                "b_only": b_only,
                "b_correct": b_c,
                "marks_a_minus_b": sum(v for vs in daily_m.values() for v in vs),
                "marks_ci_lo": mlo,
                "marks_ci_hi": mhi,
            }
        )

    def save_csv(fname: str, data: list[dict]) -> None:
        with (out_dir / fname).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()), lineterminator="\n")
            w.writeheader()
            w.writerows(data)

    save_csv("partial_pool_m_cv.csv",cv_rows)
    save_csv("lopo_model_summary.csv", all_summary)
    save_csv("lopo_model_contrasts.csv", all_contrasts)
    save_csv("hierarchical_params.csv", param_rows)
    save_csv("adaptation_learning_curve.csv", prefix_rows)
    save_csv("monthly_refit_contrasts.csv", monthly_rows)

    return {
        "train_n": len(train),
        "test_n": len(test),
        "params": param_rows,
        "prefix": prefix_rows,
        "monthly": monthly_rows,
    }


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 lopo_and_models.py <logs_dir>")
    root_path = Path(sys.argv[1])
    out_path = Path(__file__).resolve().parent / "tables"
    res = run_lopo_and_adaptation(root_path, out_path)
    print(f"Train={res['train_n']}, Test={res['test_n']}")
    for row in res["monthly"]:
        print("Monthly:", row)
