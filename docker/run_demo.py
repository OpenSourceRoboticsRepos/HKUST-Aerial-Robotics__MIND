"""Run the authors' closed-loop simulator headless and record the ego car. No upstream file is changed.

The simulator, planner, network, weights, scenes and configs are the authors'. This script only logs the state
and command of the ego per step, and the size of the scenario tree; metrics.py computes the numbers.
"""
import argparse
import json
import os
import sys
import tempfile
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import metrics  # noqa: E402
from simulator import Simulator  # noqa: E402


class RecordingSimulator(Simulator):
    """The authors' Simulator with observers around three calls of the ego agent."""

    def init_sim(self):
        super().init_sim()
        self.ctrl_log, self.enabled_log, self.plan_log, self.leaf_log = [], [], [], []
        ego = next(a for a in self.agents if a.id == "AV")
        update_state, plan = ego.update_state, ego.plan
        generator = ego.planner.scen_tree_gen
        branch = generator.branch_aime

        def logged_update(dt):
            self.ctrl_log.append(np.array(ego.ctrl, dtype=float))
            self.enabled_log.append(ego.is_enable)
            update_state(dt)

        def logged_plan():
            t0 = time.time()
            result = plan()
            self.plan_log.append(time.time() - t0)
            return result

        def logged_branch(*args):
            trees = branch(*args)
            self.leaf_log.append(sum(len(t.get_leaf_nodes()) for t in trees))
            return trees

        ego.update_state, ego.plan, generator.branch_aime = logged_update, logged_plan, logged_branch

    def save(self, path):
        ids, ego, others, ego_box = [], [], [], None
        for k, frame in enumerate(self.frames[:len(self.ctrl_log)]):
            for a in frame["agents"]:
                if a.id == "AV":
                    ego.append(a.state)
                    ego_box = (a.bbox.l, a.bbox.w)
                    continue
                if a.id not in ids:
                    ids.append(a.id)
                others.append([k, ids.index(a.id), *a.state, a.bbox.l, a.bbox.w])
        start = self.enabled_log.index(True) if True in self.enabled_log else len(ego)
        np.savez_compressed(path, ego=np.array(ego, dtype=float), ctrl=np.array(self.ctrl_log), start=start,
                            dt=self.sim_step, others=np.array(others, dtype=float), ids=np.array(ids, dtype=str),
                            ego_box=ego_box, plan_s=np.array(self.plan_log), leaves=np.array(self.leaf_log))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demos", nargs="+", default=["1"], choices=["1", "2", "3", "4"])
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--out", default=None, help="output folder (default: a temporary one)")
    parser.add_argument("--render-frames", nargs="*", type=int, default=[],
                        help="also draw these simulation steps with the authors' renderer (first run only)")
    args = parser.parse_args()
    out = args.out or tempfile.mkdtemp(prefix="mind_")
    ok = True
    for demo in args.demos:
        for run in range(1, args.runs + 1):
            name = f"demo_{demo}_run{run}"
            sim = RecordingSimulator(f"configs/demo_{demo}.json")
            t0 = time.time()
            error = None
            try:
                sim.init_sim()
                sim.run_sim()
            except (AssertionError, RuntimeError, TypeError, ValueError, IndexError, KeyError) as exc:
                error = f"{type(exc).__name__}: {exc}"
            print(f"[demo] {name}: {time.time() - t0:.0f} s, planning error: {error}")
            path = os.path.join(out, name + ".npz")
            sim.save(path)
            res = metrics.compute(path)
            metrics.report(name, res)
            ok = ok and error is None and res["steps"] == sim.sim_horizon and not res["overlaps"]
            if run == 1:
                for k in args.render_frames:
                    img_dir = os.path.join(out, f"demo_{demo}_frames")
                    os.makedirs(img_dir, exist_ok=True)
                    sim.render_png(k, img_dir)
    print("[demo] outputs in " + out + " " + json.dumps(sorted(os.listdir(out))))
    print("[demo] RESULT: " + ("PASS" if ok else "FAIL")
          + " (all steps simulated, every planning call returned, no box overlap of the ego)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
