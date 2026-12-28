"""Closed-loop metrics from the arrays saved by run_demo.py (needs only numpy and shapely).

Usage: python docker/metrics.py OUT_DIR/demo_*_run*.npz
"""
import sys

import numpy as np
from shapely.geometry import Polygon

# demo -> (scenario of Table III, avgSpd, maxAbsAcc, rmsAcc) of MIND; mapping: criterion.txt and criterion_amendment.txt
PAPER = {
    "demo_2": ("I", 4.25, 0.89, 0.59),
    "demo_4": ("II", 4.14, 0.99, 0.76),
    "demo_1": ("III", 2.63, 1.04, 0.66),
}
TOLERANCE = (0.10, 0.20, 0.20)


def box(x, y, yaw, length, width):
    c, s = np.cos(yaw), np.sin(yaw)
    corners = [(length / 2, width / 2), (length / 2, -width / 2), (-length / 2, -width / 2), (-length / 2, width / 2)]
    return Polygon([(x + c * u - s * v, y + s * u + c * v) for u, v in corners])


def compute(path):
    d = np.load(path)
    ego, ctrl, start, dt = d["ego"], d["ctrl"], int(d["start"]), float(d["dt"])
    on = slice(start, len(ego))
    acc = ctrl[on, 0]
    acc_diff = np.diff(ego[start:, 2]) / dt
    res = {
        "steps": len(ego),
        "start_s": start * dt,
        "scores": (ego[on, 2].mean(), np.abs(acc).max(), np.sqrt((acc ** 2).mean())),
        "diff_acc": (np.abs(acc_diff).max(), np.sqrt((acc_diff ** 2).mean())),
        "whole_avg_spd": ego[:, 2].mean(),
        "plans": len(d["plan_s"]),
        "plan_s": d["plan_s"].mean() if len(d["plan_s"]) else np.nan,
        "leaves": d["leaves"],
    }
    # others: rows of step, agent index, x, y, speed, yaw, length, width
    length, width = d["ego_box"]
    best, overlaps = (np.inf, -1, -1), {}
    for row in d["others"]:
        k = int(row[0])
        if k < start or np.hypot(row[2] - ego[k, 0], row[3] - ego[k, 1]) > 25.0:
            continue
        gap = box(*ego[k, [0, 1, 3]], length, width).distance(box(row[2], row[3], row[5], row[6], row[7]))
        if gap < best[0]:
            best = (gap, k, int(row[1]))
        if gap <= 0.0:
            overlaps.setdefault(str(d["ids"][int(row[1])]), []).append(k)
    res["min_gap"] = best[0]
    res["min_gap_at"] = (best[1] * dt, str(d["ids"][best[2]]) if best[2] >= 0 else "-")
    res["overlaps"] = {a: (min(k) * dt, max(k) * dt, len(k)) for a, k in overlaps.items()}
    return res


def report(name, res):
    s = res["scores"]
    print(f"[metrics] {name}: steps {res['steps']}, planner on from {res['start_s']:.2f} s, {res['plans']} plans "
          f"({res['plan_s']:.2f} s each)")
    print(f"[metrics]   avgSpd {s[0]:.3f}  maxAbsAcc {s[1]:.3f}  rmsAcc {s[2]:.3f}   (from differentiated speed: "
          f"max {res['diff_acc'][0]:.3f} rms {res['diff_acc'][1]:.3f}; avgSpd over 0-10 s {res['whole_avg_spd']:.3f})")
    if len(res["leaves"]):
        print(f"[metrics]   scenarios per plan: mean {res['leaves'].mean():.1f}, max {res['leaves'].max()}")
    print(f"[metrics]   smallest box gap {res['min_gap']:.2f} m at {res['min_gap_at'][0]:.2f} s with agent "
          f"{res['min_gap_at'][1]}; overlaps: {res['overlaps'] or 'none'}")
    demo = name.split("_run")[0]
    if demo in PAPER:
        scen, *ref = PAPER[demo]
        cells = [f"{v:.2f} vs {p:.2f} {'ok' if abs(v - p) <= t * p else 'OUT'}" for v, p, t in zip(s, ref, TOLERANCE)]
        print(f"[metrics]   Table III Scen. {scen}: " + " | ".join(cells))


if __name__ == "__main__":
    for file_name in sys.argv[1:]:
        report(file_name.split("/")[-1].replace(".npz", ""), compute(file_name))
