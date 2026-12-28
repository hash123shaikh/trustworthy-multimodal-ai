# 07_app: files for the case explorer

One job: write what the app shows. Real patients and made-up patients go to separate folders.

## Inputs
- `runs/<task>/` from stages 03 to 06
- `experiments/07_app/demo_cases.py`: the made-up patients

## Run
```bash
python experiments/07_app/export_web.py          # real patients, private
python experiments/07_app/export_web.py --demo   # made-up patients, public
```

## Outputs
- `runs/web/`: private, ignored by git
- `web/demo/`: public

## Check
`python -m pytest tests/app` passes. It fails if a real case code or a scan reaches `web/`.

Up: [experiments](../README.md) | Previous: [06_external_test](../06_external_test/README.md) | Next: [the app](../../web/README.md)
