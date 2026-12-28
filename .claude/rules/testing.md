# Testing

- `python -m pytest` must pass before a commit. Methods are tested on synthetic data; the app is tested on its public files.
- Each new method needs a test on data where the right answer is known, and a test that it cannot see what it should not see.
- Tests that need real patients are marked `realdata`. Never print patient rows.
