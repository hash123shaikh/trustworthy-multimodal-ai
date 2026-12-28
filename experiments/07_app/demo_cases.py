"""Made-up patients for the public demo. Written by hand: none is a copy, or an altered copy, of a real patient.

The quotes are real sentences from PubMed abstracts. Probabilities, risks and signals are invented to show how the system behaves.
`truth` is invented too. Decisions and claim checks are NOT written here: the real code computes them.
"""
THRESHOLD = 0.30

LIT = {  # name: (PMID, exact sentence)
    "location": ("1364209", "The majority of small cell carcinoma and squamous cell carcinoma appeared to be of the central type in location while most adenocarcinoma appeared to be of the peripheral type."),
    "central": ("2158119", "Squamous cell carcinoma is most often a central lesion that locally invades the hilus and mediastinum."),
    "bronchogram": ("23926233", "RESULTS: Air bronchogram (P < 0.01) was the only significant factor for predicting lung adenocarcinoma."),
    "bronchogram_all": ("8933803", "The air bronchogram sign was seen in all histologic types of lung cancer (squamous cell 10, adenocarcinoma 9, bronchioloalveolar cell 12, small cell 1, non-small cell 1)."),
    "peripheral": ("11845930", "Adenocarcinoma presented as a peripheral mass in 37 (61%) cases and in 23 (38.3%) as a central lesion."),
    "egfr": ("25956936", "EGFR mutation was associated with air bronchogram, pleural retraction, females, non-smokers, small lesion size, and absence of fibrosis."),
}
O, K, P = "observation", "knowledge", "prediction"
READ, TAB = "Radiologist reading", "Clinical table"

CASES = [
    dict(task="histology", hospital="Demo hospital A", modalities=["image", "clinical", "text", "genomic"], pred=1, confidence=0.94, risk=0.06, set=[1], truth=1,
         signals=dict(disagreement=0.02, case_agreement=0.9, literature_margin=0.31), nodule=dict(x=0.80, y=0.42, r=0.045, level=0.35, edge="spiky"),
         facts=[(TAB, "Age", "58 years"), (TAB, "Sex", "female"), (TAB, "T stage", "T1"), (TAB, "N stage", "N0"), (READ, "Axial location", "peripheral"),
                (READ, "Location", "upper lobe of left lung"), (READ, "Internal features", "internal air bronchogram sign"), (READ, "Emphysema", "absent")],
         lit=["bronchogram", "location"],
         claims=[(O, "The lesion is located in the peripheral region.", ["Axial location"]), (O, "The nodule shows an internal air bronchogram sign.", ["Internal features"]),
                 (K, "Air bronchogram predicts lung adenocarcinoma.", ["bronchogram"]), (K, "Most adenocarcinomas are of the peripheral type.", ["location"]), (P, None, [])]),
    dict(task="histology", hospital="Demo hospital B", modalities=["image", "clinical", "text"], pred=0, confidence=0.86, risk=0.14, set=[0], truth=0,
         signals=dict(disagreement=0.06, case_agreement=0.8, literature_margin=0.22), nodule=dict(x=0.40, y=0.50, r=0.085, level=0.5, edge="lobed"),
         facts=[(TAB, "Age", "71 years"), (TAB, "Sex", "male"), (TAB, "T stage", "T3"), (TAB, "N stage", "N1"), (READ, "Axial location", "central"),
                (READ, "Location", "upper lobe of right lung"), (READ, "Emphysema", "present")],
         lit=["central", "location"],
         claims=[(O, "The lesion is located in the central region.", ["Axial location"]), (O, "Emphysema is present.", ["Emphysema"]),
                 (K, "Squamous cell carcinoma is most often a central lesion.", ["central"]), (O, "Cavitation is present.", ["Emphysema"]), (P, None, [])]),
    dict(task="histology", hospital="Demo hospital A", modalities=["image", "clinical"], pred=1, confidence=0.57, risk=0.44, set=[0, 1], truth=0,
         signals=dict(disagreement=0.19, case_agreement=0.5, literature_margin=0.03), nodule=dict(x=0.27, y=0.60, r=0.06, level=0.65, edge="smooth"),
         facts=[(TAB, "Age", "66 years"), (TAB, "Sex", "male"), (TAB, "T stage", "T2"), (TAB, "N stage", "N2")], lit=["peripheral"],
         claims=[(O, "The T stage is T2 and the N stage is N2.", ["T stage", "N stage"]),
                 (K, "The patient has a peripheral mass typical of adenocarcinoma.", ["peripheral"]), (P, None, [])]),
    dict(task="histology", hospital="Demo hospital B", modalities=["image", "clinical", "text"], pred=0, confidence=0.79, risk=0.26, set=[0], truth=1,
         signals=dict(disagreement=0.11, case_agreement=0.6, literature_margin=-0.18), nodule=dict(x=0.21, y=0.50, r=0.05, level=0.68, edge="spiky"),
         facts=[(TAB, "Age", "63 years"), (TAB, "Sex", "female"), (TAB, "T stage", "T2"), (TAB, "N stage", "N0"), (READ, "Axial location", "peripheral"),
                (READ, "Location", "lower lobe of right lung"), (READ, "Internal features", "internal air bronchogram sign")],
         lit=["bronchogram", "bronchogram_all"],
         claims=[(O, "The nodule shows an internal air bronchogram sign.", ["Internal features"]),
                 (K, "The air bronchogram sign is seen in all histologic types of lung cancer.", ["bronchogram_all"]),
                 (K, "Air bronchogram predicts squamous cell carcinoma.", ["bronchogram"]), (P, None, [])]),
    dict(task="histology", hospital="Demo hospital B", modalities=["clinical", "text"], pred=1, confidence=0.63, risk=0.38, set=[0, 1], truth=1,
         signals=dict(disagreement=0.15, case_agreement=0.4, literature_margin=0.05), nodule=None, no_explanation=True,
         facts=[(TAB, "Age", "74 years"), (TAB, "Sex", "male"), (READ, "Axial location", "central"), (READ, "Emphysema", "present")], lit=["peripheral"], claims=[]),
    dict(task="egfr", hospital="Demo hospital B", modalities=["image", "clinical", "text", "genomic"], pred=1, confidence=0.81, risk=0.21, set=[1], truth=1,
         signals=dict(disagreement=0.08, case_agreement=0.7, literature_margin=0.27), nodule=dict(x=0.74, y=0.62, r=0.04, level=0.6, edge="spiky"),
         facts=[(TAB, "Age", "55 years"), (TAB, "Sex", "female"), (TAB, "Smoking", "never smoked"), (READ, "Internal features", "internal air bronchogram sign"),
                (READ, "Fibrosis", "absent")], lit=["egfr"],
         claims=[(O, "The nodule shows an internal air bronchogram sign.", ["Internal features"]), (O, "Fibrosis is absent.", ["Fibrosis"]),
                 (K, "EGFR mutation is associated with non-smokers.", ["egfr"]), (P, None, [])]),
]
