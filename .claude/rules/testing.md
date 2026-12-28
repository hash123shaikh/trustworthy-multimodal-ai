# Testing

- `python -m pytest` must pass before a commit. It uses synthetic data only.
- Each new method needs a test on data where the right answer is known, and a test that it cannot see what it should not see.
- Tests that need real patients are marked `realdata`. Never print patient rows.
