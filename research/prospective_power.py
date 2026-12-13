"""Monte Carlo power analysis and falsification thresholds for the proposed
controlled prospective fixed-budget pilot (Requirement 5).

Tests TWO complementary designs:
1. Item-level concealed checkpoint trial (30% Immediate-Submit vs 70% Extra-60s on same clock):
   - Evaluates within-trial pairing (Delta Y = Y1 - Y0) vs between-arm comparison
   - Computes statistical power across sample sizes N = 120..800 for detecting:
     (a) Next-step interaction (delta_Yes - delta_No)
   - Does not simulate an adjusted forecast test, clustering or a session-level trial.
2. Fixed-budget session-crossover simulation:
   - Compares policies on matched 3,600s sessions charging 60s continuation + UI entry tax + missed end-of-block items.
"""
from __future__ import annotations

import csv
import math
import random
from pathlib import Path
from statistics import mean


def simulate_checkpoint_power(
    n_total: int,
    p_extra: float,
    diff_interaction: float,
    n_sims: int = 3000,
    seed: int = 20261213,
) -> dict:
    """Simulate concealed checkpoint randomization after locking A_0, C_now, next_step, P_60.

    Model:
    - 2/3 of items are non-ceiling borderline items (split 50/50 between next_step=Yes and next_step=No)
    - Base immediate accuracy at t0: p0 = 0.35 (matched across next_step=Yes and No to isolate progress signal)
    - Extra 60s effect: +0.25 if next_step=Yes, +(0.25 - diff_interaction) if next_step=No
    - Slip (right-to-wrong): 0.04 on Extra-60s trials
    """
    rng = random.Random(seed)
    z_between_hits = 0
    z_within_hits = 0
    for _ in range(n_sims):
        # Accumulate cells
        y0_imm_yes, n_imm_yes = 0, 0
        y0_imm_no, n_imm_no = 0, 0
        y1_ext_yes, n_ext_yes = 0, 0
        y1_ext_no, n_ext_no = 0, 0
        dy_yes = []
        dy_no = []

        for _ in range(n_total):
            non_ceil = rng.random() < (2 / 3)
            if not non_ceil:
                # Ceiling item (already solved, p0=0.92, no extra gain)
                is_extra = rng.random() < p_extra
                y0 = 1 if rng.random() < 0.92 else 0
                if is_extra:
                    y1 = y0 if rng.random() > 0.01 else 0
                continue

            has_next = rng.random() < 0.5
            is_extra = rng.random() < p_extra
            y0 = 1 if rng.random() < 0.35 else 0
            gain_p = 0.25 if has_next else (0.25 - diff_interaction)

            if is_extra:
                if y0 == 1:
                    y1 = 0 if rng.random() < 0.04 else 1
                else:
                    # Probability of rescuing a wrong/unsolved item so net lift equals gain_p
                    p_rescue = min(0.95, max(0.0, (gain_p + 0.35 * 0.04) / 0.65))
                    y1 = 1 if rng.random() < p_rescue else 0
                if has_next:
                    n_ext_yes += 1
                    y1_ext_yes += y1
                    dy_yes.append(y1 - y0)
                else:
                    n_ext_no += 1
                    y1_ext_no += y1
                    dy_no.append(y1 - y0)
            else:
                if has_next:
                    n_imm_yes += 1
                    y0_imm_yes += y0
                else:
                    n_imm_no += 1
                    y0_imm_no += y0

        # Between-arm difference-in-differences test
        if min(n_imm_yes, n_imm_no, n_ext_yes, n_ext_no) > 5:
            p_ey = y1_ext_yes / n_ext_yes
            p_iy = y0_imm_yes / n_imm_yes
            p_en = y1_ext_no / n_ext_no
            p_in = y0_imm_no / n_imm_no
            se_b = math.sqrt(
                p_ey * (1 - p_ey) / n_ext_yes
                + p_iy * (1 - p_iy) / n_imm_yes
                + p_en * (1 - p_en) / n_ext_no
                + p_in * (1 - p_in) / n_imm_no
            )
            if se_b > 0 and abs((p_ey - p_iy) - (p_en - p_in)) / se_b >= 1.96:
                z_between_hits += 1

        # Within-trial Delta Y = Y1 - Y0 comparison on Extra-60s arm
        if len(dy_yes) > 5 and len(dy_no) > 5:
            my, mn = mean(dy_yes), mean(dy_no)
            vy = sum((v - my) ** 2 for v in dy_yes) / (len(dy_yes) - 1)
            vn = sum((v - mn) ** 2 for v in dy_no) / (len(dy_no) - 1)
            se_w = math.sqrt(vy / len(dy_yes) + vn / len(dy_no))
            if se_w > 0 and abs(my - mn) / se_w >= 1.96:
                z_within_hits += 1

    return {
        "n_total": n_total,
        "p_extra": p_extra,
        "true_interaction_pp": round(diff_interaction * 100, 1),
        "power_between_arm_pct": round(100.0 * z_between_hits / n_sims, 1),
        "power_within_trial_dy_pct": round(100.0 * z_within_hits / n_sims, 1),
    }


def simulate_budget_crossover(n_sessions: int = 2000, seed: int = 20261213) -> list[dict]:
    """Compare fixed 3,600s session policies accounting for UI prediction tax and missed end items.

    Uses a 70-item bank (exceeding 3,600s capacity at 75s initial pass) so saved time
    cleanly buys unseen questions rather than stopping early due to bank exhaustion.
    """
    rng = random.Random(seed)
    policy_specs = [
        ("uniform_stop_at_75s", 0.0),
        ("always_extra_60s", 0.0),
        ("conf_band_20_65_no_forecast", 0.0),
        ("next_step_c20_65_2s_tax", 2.0),
        ("forecast_selective_c_lt_75_5s_tax", 5.0),
        ("forecast_selective_c_lt_75_10s_tax", 10.0),
        ("forecast_all_items_10s_tax", 10.0),
        ("greedy_true_gain", 0.0),
    ]
    acc = {
        name: {"marks": 0.0, "items": 0.0, "extra": 0.0, "tax": tax}
        for name, tax in policy_specs
    }
    init_sec = 75.0
    extra_sec = 60.0
    opp_cost_60s = 1.48  # Approximate marks/min of average fresh 75s item (~1.85 / 1.25 min)

    for _ in range(n_sessions):
        items = []
        for _ in range(70):
            c_now = rng.choice([0.15, 0.30, 0.45, 0.65, 0.85, 0.95])
            has_next = rng.random() < (0.60 if 0.20 <= c_now <= 0.70 else 0.40)
            p0 = max(0.05, min(0.95, c_now + rng.gauss(0.0, 0.05)))
            true_gain = (0.36 if has_next else 0.04) if 0.20 <= c_now <= 0.70 else (0.10 if c_now < 0.20 and has_next else 0.02)
            p1 = min(0.98, p0 + true_gain)
            f_gain = true_gain + rng.gauss(0.0, 0.14)
            items.append((c_now, has_next, p0, p1, true_gain, f_gain))

        def expected_mark(p: float) -> float:
            return (5.0 * p - 1.0) if p > 0.20 else 0.0

        def run_sess(mode: str, ui_tax: float) -> tuple[float, int, int]:
            t_left = 3600.0
            score = 0.0
            reached = 0
            extra = 0
            for c_now, has_next, p0, p1, tg, fg in items:
                if t_left < init_sec:
                    break
                t_left -= init_sec
                reached += 1
                if mode == "uniform_stop_at_75s":
                    p_use = p0
                elif mode == "always_extra_60s":
                    if t_left >= extra_sec:
                        t_left -= extra_sec
                        extra += 1
                        p_use = p1
                    else:
                        p_use = p0
                elif mode == "conf_band_20_65_no_forecast":
                    if 0.20 <= c_now <= 0.65 and t_left >= extra_sec:
                        t_left -= extra_sec
                        extra += 1
                        p_use = p1
                    else:
                        p_use = p0
                elif mode == "next_step_c20_65_2s_tax":
                    if 0.20 <= c_now <= 0.65:
                        if t_left < ui_tax:
                            score += expected_mark(p0)
                            break
                        t_left -= ui_tax
                        if has_next and t_left >= extra_sec:
                            t_left -= extra_sec
                            extra += 1
                            p_use = p1
                        else:
                            p_use = p0
                    else:
                        p_use = p0
                elif mode == "forecast_all_items_10s_tax":
                    if t_left < ui_tax:
                        score += expected_mark(p0)
                        break
                    t_left -= ui_tax
                    est_lift = expected_mark(min(0.98, p0 + fg)) - expected_mark(p0)
                    if est_lift > opp_cost_60s and t_left >= extra_sec:
                        t_left -= extra_sec
                        extra += 1
                        p_use = p1
                    else:
                        p_use = p0
                elif mode in {"forecast_selective_c_lt_75_5s_tax", "forecast_selective_c_lt_75_10s_tax"}:
                    if c_now < 0.75:
                        if t_left < ui_tax:
                            score += expected_mark(p0)
                            break
                        t_left -= ui_tax
                        est_lift = expected_mark(min(0.98, p0 + fg)) - expected_mark(p0)
                        if est_lift > opp_cost_60s and t_left >= extra_sec:
                            t_left -= extra_sec
                            extra += 1
                            p_use = p1
                        else:
                            p_use = p0
                    else:
                        p_use = p0
                else:  # greedy_true_gain: exact net mark gain > session opportunity cost
                    true_lift = expected_mark(p1) - expected_mark(p0)
                    if true_lift > opp_cost_60s and t_left >= extra_sec:
                        t_left -= extra_sec
                        extra += 1
                        p_use = p1
                    else:
                        p_use = p0
                score += expected_mark(p_use)
            return score, reached, extra

        for pol, tax in policy_specs:
            sc, n_i, n_e = run_sess(pol, tax)
            acc[pol]["marks"] += sc
            acc[pol]["items"] += n_i
            acc[pol]["extra"] += n_e

    return [
        {
            "policy": pol,
            "ui_tax_sec": acc[pol]["tax"],
            "mean_items_reached": round(acc[pol]["items"] / n_sessions, 2),
            "mean_extra_60s_used": round(acc[pol]["extra"] / n_sessions, 2),
            "mean_3600s_expected_marks": round(acc[pol]["marks"] / n_sessions, 2),
        }
        for pol, _ in policy_specs
    ]


def run_prospective_power(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    power_rows = []
    for n in [120, 200, 350, 500, 800]:
        for diff in [0.15, 0.20]:
            power_rows.append(simulate_checkpoint_power(n, 0.70, diff))
    budget_rows = simulate_budget_crossover()

    def save_csv(fname: str, data: list[dict]) -> None:
        with (out_dir / fname).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()), lineterminator="\n")
            w.writeheader()
            w.writerows(data)

    save_csv("prospective_power_curve.csv", power_rows)
    save_csv("prospective_budget_sim.csv", budget_rows)
    return {"power": power_rows, "budget": budget_rows}


if __name__ == "__main__":
    out_path = Path(__file__).resolve().parent / "tables"
    res = run_prospective_power(out_path)
    for r in res["power"]:
        print("Power:", r)
    for r in res["budget"]:
        print("Budget:", r)
