import numpy as np
import pandas as pd
import pytest

import tmai  # noqa: F401  (sets thread limits before torch loads)

COLS = ["patient_id", "dataset", "site", "age", "sex", "histology", "t_stage", "n_stage", "stage_type", "treatment",
        "egfr", "kras", "smoking_status", "pack_years", "has_ct", "ct_path", "os_days", "recurrence"]


def make_clinical(n=60, seed=0):
    rng, rows = np.random.default_rng(seed), []
    for ds, p in (("lung1", .25), ("radiogenomics", .8), ("lung3", .5)):
        for i in range(n):
            rows.append(dict(patient_id=f"{ds}-{i}", dataset=ds, site="X", age=60 + rng.normal() * 8,
                             sex=rng.choice(["male", "female"]),
                             histology="adenocarcinoma" if i < p * n else "squamous",
                             t_stage=rng.choice(["T1", "T2", "T2a", "T3"]), n_stage="N0", stage_type="clinical",
                             treatment="surgery", kras="Wildtype", smoking_status="former", pack_years=20,
                             egfr=("Mutant" if i % 4 == 0 else "Wildtype") if ds == "radiogenomics" else np.nan,
                             has_ct="True", ct_path=f"{i}.nii.gz", os_days=100, recurrence="no"))
    return pd.DataFrame(rows, columns=COLS)


@pytest.fixture
def clinical():
    return make_clinical()
