# The patients in the app: credits and licences

<img src="../../docs/images/strip-7.svg" width="100%" alt="The patient's journey in seven stops. This folder: app.">

*Every patient here is real. They cannot be asked, so we thank them here, and ask you to respect their privacy.*

606 people with lung cancer, from three public collections that were de-identified before release. The files show finished results of the study; nothing here was predicted again.

| File | What it holds |
|---|---|
| [`index.json`](index.json) | the list of cases: 603 for cancer type and 172 for EGFR mutation; 169 people are in both |
| `cases/` | one file per case: decision, recorded facts, claims with sources, diagnosis |
| `scans/` | one picture per patient: 28 slices from top to bottom. `-tumour` files hold the slice where the tumour is largest |
| [`study.json`](study.json) | group results |

## Where they come from

| Collection in the app | Licence | Please cite |
|---|---|---|
| Radiogenomics | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) | Bakr, S., Gevaert, O., Echegaray, S., et al. (2017). Data for NSCLC Radiogenomics (Version 4) [Data set]. The Cancer Imaging Archive. https://doi.org/10.7937/K9/TCIA.2017.7hs46erv |
| Lung1 | [CC BY-NC 3.0](https://creativecommons.org/licenses/by-nc/3.0/) | Aerts, H. J. W. L., Wee, L., Rios Velazquez, E., et al. Data From NSCLC-Radiomics (Version 4) [Data set]. The Cancer Imaging Archive. https://doi.org/10.7937/K9/TCIA.2015.PF0M9REI |
| Lung3 | [CC BY-NC 3.0](https://creativecommons.org/licenses/by-nc/3.0/) | Aerts, H. J. W. L., Rios Velazquez, E., Leijenaar, R. T. H., et al. (2015). Data From NSCLC-Radiomics-Genomics [Data set]. The Cancer Imaging Archive. https://doi.org/10.7937/K9/TCIA.2015.L4FRET6Z |

The hospital shown on each case names its collection. The MIT licence of the code does not cover this folder.

**Tumour outlines** are the ones published with Lung1 and Radiogenomics. Lung3 has none. They are shown for the reader only: the model never used them.

**What we changed:** scans were cropped to the lungs, resized, set to a lung window, reduced to 28 slices and saved as WebP. Tumour outlines were resized with the scans and turned into lines. The codes of the collections were replaced by plain case numbers. Predictions, claims and decisions were added by this study.

## If you use these files

- Lung1 and Lung3 are for non-commercial use only.
- Do not try to identify anyone, alone or by linking these files with other data.
- Follow the [data usage policy](https://www.cancerimagingarchive.net/data-usage-policies-and-restrictions/) of The Cancer Imaging Archive.
- Quoted passages belong to the authors and publishers of the papers. Each one links to its PubMed page.

---

Up: [web](../README.md) · Written by: [07_app](../../experiments/07_app/README.md)
