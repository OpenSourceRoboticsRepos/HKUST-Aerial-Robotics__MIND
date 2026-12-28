# MIND (HKUST-Aerial-Robotics/MIND, IROS 2025): closed-loop Argoverse 2 demos with the released network.
#
# Build:  docker build -t osrr/hkust-aerial-robotics__mind:demo .
# Demo (demo_2 = Scen. I of Table III; no video; prints metrics and a RESULT line; about 9 min on a Quadro P3000):
#   docker run --rm --init --gpus all osrr/hkust-aerial-robotics__mind:demo
# Other scenes / options (arguments of docker/run_demo.py):
#   docker run --rm --init --gpus all -v "$PWD/out:/out" osrr/hkust-aerial-robotics__mind:demo \
#       python docker/run_demo.py --demos 1 2 3 4 --out /out
# demo_1 ends with RESULT: FAIL: two pedestrians touch the ego box from behind, as in the recorded data.
# The mounted output folder must be writable by uid 1001.
FROM python:3.10-slim-bookworm

# g++ compiles the Theano graphs of the iLQR; make, pkg-config, freetype and png build matplotlib 3.4.3, which has
# no wheel for Python 3.10; ffmpeg writes the authors' video; libGL/glib for opencv
RUN apt-get update \
 && apt-get install -y --no-install-recommends g++ make pkg-config libfreetype-dev libpng-dev \
      ffmpeg libgl1 libglib2.0-0 \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/mind
COPY requirements.txt ./
RUN pip install --no-cache-dir "pip<25" "setuptools<66" wheel \
 && pip install --no-cache-dir numpy==1.21.5 torch==2.1.1
# system_freetype: the matplotlib build would otherwise download and compile an old freetype
RUN printf '[libs]\nsystem_freetype = True\n' > /tmp/mpl.cfg \
 && MPLSETUPCFG=/tmp/mpl.cfg pip install --no-cache-dir -r requirements.txt \
 && rm /tmp/mpl.cfg

COPY run_sim.py simulator.py agent.py loader.py LICENSE README.md ./
COPY common ./common
COPY configs ./configs
COPY planners ./planners
COPY data ./data
COPY docker ./docker

RUN useradd --uid 1001 --create-home mind && mkdir -p /out && chown mind /out /opt/mind
ENV PYTHONPATH=/opt/mind PYTHONUNBUFFERED=1 OMP_NUM_THREADS=2
USER mind
CMD ["python", "docker/run_demo.py", "--demos", "2"]
