import os

# These models are tiny: more threads only wait for each other on a busy machine. Set before torch or numpy load.
os.environ.setdefault("OMP_NUM_THREADS", "1")
