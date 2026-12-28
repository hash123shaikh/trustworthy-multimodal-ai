# Python

- Run from the project root with `PYTHONNOUSERSITE=1 PYTHONPATH=.`.
- Library code goes in `tmai/`, scripts in the numbered stage that uses them. Declare any import between stages.
- Settings live in `experiments/configs/`. Every run writes a manifest through `tmai/runs.py`.
- Seeds are explicit. Keep functions short, and explain why, not what.
