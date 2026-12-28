# CLAUDE.md

MIND (IROS 2025): integrated prediction and decision-making for driving. A scenario-prediction network is expanded
into a scenario tree (AIME branching); a contingency trajectory tree is optimised on it with iLQR. The repository
has a closed-loop simulator with four Argoverse 2 scenes, and two released checkpoints. No training or evaluation code.

## Run

- Upstream: `python run_sim.py --config configs/demo_{1,2,3,4}.json` (500 steps of 0.02 s, then a video in `outputs/`;
  16 render processes with 48x48 inch figures, so it needs a lot of memory).
- Docker: `docker build -t osrr/hkust-aerial-robotics__mind:demo .`, then
  `docker run --rm --init --gpus all osrr/hkust-aerial-robotics__mind:demo`. See the header of `Dockerfile` for options.

## Architecture

- `simulator.py`: main loop and rendering. `loader.py`: Argoverse 2 parquet to agents, resampled to 50 Hz.
- `agent.py`: replayed agents, and `MINDAgent` (id `AV`), which takes over at 4 s and replans every 0.1 s.
- `planners/mind/scenario_tree.py`: `branch_aime`, pruning, merging, branch times. `networks/`: the network.
- `planners/mind/trajectory_tree.py` + `planners/ilqr/`: cost tree and iLQR (Theano, compiled with g++).
- `planners/mind/configs/planning/demo_N.py`: weights; no switch for the paper's single-shot or brute-force variants.
- `common/`: map, geometry, kinematic model, box sizes per class.

## Docker files (added by the replication)

- `docker/run_demo.py`: subclass of `Simulator` that records ego state, command, tree size and planning time.
- `docker/metrics.py`: speed, acceleration and box-gap metrics, compared with Table III.
- `docker/criterion.txt`, `docker/criterion_amendment.txt`: pass criterion, and a correction of the scene mapping.

Scenes: demo_2 = Scen. I, demo_4 = Scen. II, demo_1 = Scen. III. `misc/av2_sim_1.gif` shows demo_4 and `av2_sim_4.gif` demo_1.
