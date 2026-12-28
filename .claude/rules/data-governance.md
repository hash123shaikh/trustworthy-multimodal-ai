# Data governance

- `cache/`, `runs/`, `external/` and `labelling/` never enter git. They hold patient-level or downloaded data.
- Raw data are read only. Never change or delete them.
- Never send patient data, case codes or scans to an outside service.
- Record the source, licence, date and checksum of each new file.
- Split by patient. Test patients never enter training, calibration or a search index.
