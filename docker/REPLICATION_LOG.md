---
venue: IROS
year: 2025
repo: HKUST-Aerial-Robotics__MIND
url: https://github.com/HKUST-Aerial-Robotics/MIND
commit: 1882eb6
paper: "Multimodal Integrated Prediction and Decision-making with Adaptive Interaction Modality Explorations (MIND)"
languages: Python
ros: none
upstream_docker: none
replication_files: CLAUDE.md, Dockerfile, docker/run_demo.py, docker/metrics.py, docker/criterion.txt, docker/criterion_amendment.txt
base_image: python:3.10-slim-bookworm
gpu_required: optional (only the GPU path was run)
data: bundled (four Argoverse 2 scenes and two checkpoints)
demo: the authors' closed-loop simulator with the released network on Argoverse 2 scenes, with speed, acceleration and collision metrics compared with Table III
run_command: docker build -t osrr/hkust-aerial-robotics__mind:demo . && docker run --rm --init --gpus all osrr/hkust-aerial-robotics__mind:demo
result: partial
result_detail: "All 4 closed-loop demos finish with every planning call returned, twice with identical trajectories; 6 of 9 MIND cells of Table III within tolerance (7 needed; 4 of 9 with the scene mapping first written); in demo_1 the ego box overlaps two pedestrians, as it also does in the recorded data"
fixes: "matplotlib 3.4.3 has no wheel for Python 3.10 (built from source with make and the system freetype); own recording and metric scripts, since the repository only renders a video"
image_size: 6.9 GB
build_minutes: 9
work_minutes: 95
date: "2026-12-28"
---

## Summary

MIND expands a scenario-prediction network into a scenario tree and optimises a contingency trajectory tree on it.
The repository contains the closed-loop simulator, four Argoverse 2 scenes and trained weights, but no code that
computes any table. The four demos run unmodified in Docker, and I computed the metrics of Table III from the recorded
ego states. Accelerations are mostly close to the paper; average speed matches in two of three scenes and is
29 % lower in the left-turn scene. The pass criterion, written before the first run, is not met, so the result is `partial`.

## Repository

- `run_sim.py`, `simulator.py`: 500 steps of 0.02 s. Other agents replay the recording; the planner takes over at 4 s and replans every 0.1 s.
- `planners/mind`: network, scenario tree (AIME), trajectory tree. `planners/ilqr`: Theano-based iLQR.
- Not included: the baselines MB+CP and NN+CP, the single-shot and brute-force variants, evaluation code. No planning config switches branching off, so no NN+CP comparison was made.

## Steps

1. Wrote the criterion (`docker/criterion.txt`): 9 cells, tolerance 10 % on speed and 20 % on accelerations, at least 7 cells, all plans returned, no box overlap after take-over. Period: 4 s to 10 s (the paper does not state one).
2. First build failed: `GNU make (>= 3.80) or makepp (>= 1.19) is required to build FreeType2` while building matplotlib 3.4.3. Fixed with make and the system freetype. All other pins of `requirements.txt` installed as written.
3. Ran each demo twice (Quadro P3000, 2 CPU cores, load about 2). Recorded states, commands and scenario counts are identical between runs.
4. **Correction after the runs** (`docker/criterion_amendment.txt`): I had assumed that `misc/av2_sim_N.gif` shows demo_N. The agent ids in the GIFs show that GIF 1 is demo_4 and GIF 4 is demo_1, and the ego turns left by 60 deg in demo_1. So Scen. II is demo_4 and Scen. III is demo_1. The criterion file is unchanged; both scorings are given, and both lead to `partial`.
5. Compared the ego speed with the labels in the authors' GIFs (read by eye). Before take-over the labels follow the recorded data, which gives the time alignment.
6. Drew two frames of demo_1 with the authors' `render_png`. The full video (500 frames, 16 processes) was not rendered.

## Result

| Scene | avgSpd (paper) | maxAbsAcc (paper) | rmsAcc (paper) | cells |
|---|---|---|---|---|
| Scen. I = demo_2 | 4.47 (4.25) | 1.12 (0.89) out | 0.71 (0.59) out | 1 of 3 |
| Scen. II = demo_4 | 4.04 (4.14) | 1.05 (0.99) | 0.77 (0.76) | 3 of 3 |
| Scen. III = demo_1 | 1.88 (2.63) out | 1.05 (1.04) | 0.60 (0.66) | 2 of 3 |
| demo_3, not in the paper's table | 6.15 | 0.76 | 0.47 | - |

6 of 9 cells. With the mapping first written (II = demo_1, III = demo_4): 4 of 9.

**Safety.** All 500 steps and 60 planning calls finish in every run. Smallest box gap after take-over: 0.39 m (demo_2),
1.13 m (demo_3), 0.35 m (demo_4). In demo_1 the ego box overlaps two pedestrians walking close behind the car (4.0-5.5 s and
5.5-5.9 s). The first overlap starts at 3.3 s, before the planner acts, and the recorded human-driven trajectory overlaps
the same two pedestrians. The simulator uses one generic 4.5 x 2.0 m box per car, so this does not
look like a planner error, but it breaks the criterion as written.

**The authors' GIFs differ from the released code's behaviour.** Same scenes and replayed agents, different ego speed:

| GIF | period | mean speed in GIF | this run |
|---|---|---|---|
| av2_sim_1 (demo_4) | 4.2-9.0 s | 4.17 | 3.74 |
| av2_sim_2 (demo_2) | 4.1-7.5 s | 3.31 | 3.55 |
| av2_sim_3 (demo_3) | 4.1-8.2 s | 5.60 | 5.79 |
| av2_sim_4 (demo_1) | 4.1-8.2 s | 2.04 | 1.47 |

In demo_1 at 5.34 s the other cars show the same speeds as in the GIF (4.52 and 2.76 m/s), while the ego has 0.82 m/s
against 1.57 m/s. The GIFs were therefore probably made with other settings or another code version. The cause was not found.

Default demo:

```
[metrics] demo_2_run1: steps 500, planner on from 4.00 s, 60 plans (8.94 s each)
[metrics]   avgSpd 4.466  maxAbsAcc 1.124  rmsAcc 0.709
[metrics]   smallest box gap 0.39 m at 9.98 s with agent 199559; overlaps: none
[demo] RESULT: PASS (all steps simulated, every planning call returned, no box overlap of the ego)
```

This PASS covers completion and safety of one scene, not the match with the paper.

## How to reproduce

```
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/HKUST-Aerial-Robotics__MIND.git
cd HKUST-Aerial-Robotics__MIND
docker build -t osrr/hkust-aerial-robotics__mind:demo .
docker run --rm --init --gpus all osrr/hkust-aerial-robotics__mind:demo
mkdir -p out && chmod 777 out
docker run --rm --init --gpus all -v "$PWD/out:/out" osrr/hkust-aerial-robotics__mind:demo \
    python docker/run_demo.py --demos 1 2 3 4 --out /out
```

About 5 to 9 minutes per demo on this machine. The last command ends with `RESULT: FAIL` because of the pedestrians in demo_1.

## Limitations / notes

- The metric definitions are mine: `a` is the acceleration command applied in the kinematic model (differentiated speed gives the same values), over 4-10 s.
- Planning took 5 to 9 s per call here (2 CPU cores), against a replanning period of 0.1 s. The simulator waits for the planner, so this does not change the trajectories.
- AIME gives 6 to 9 scenarios per plan on average (at most 21) in these scenes. Table II reports 197 for intersections; other sequences, and possibly another way of counting, so this is not a comparison.
- Tables I and II were not evaluated: no evaluation code, test labels are not public, and the 150 sequences are not listed.
- Review (main session): the nine cells, demo_3, the turn of demo_1, the smallest box gaps and the overlaps with the two pedestrians were recomputed from the recorded arrays with separate code (speed also from displacement, boxes with shapely) and match; the two runs of each demo are identical. The scene mapping was corrected after the results were known; it rests on agent ids and on the turn, not on the scores. The speeds read from the GIFs were not checked.
