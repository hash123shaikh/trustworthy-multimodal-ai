# Data governance

- `cache/`, `runs/`, `external/` and `labelling/` never enter git. They hold patient-level or downloaded data. The one public exception is `web/data/`: finished cases from public, de-identified collections, without their patient codes, credited in `web/data/README.md`.
- Raw data are read only. Never change or delete them.
- Never send patient data, case codes or scans to an outside service.
- Record the source, licence, date and checksum of each new file.
- Split by patient. Test patients never enter training, calibration or a search index.
