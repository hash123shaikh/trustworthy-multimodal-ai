"""Research interface. Reads saved runs only: it never trains, predicts or generates."""
import json

import pandas as pd
import streamlit as st

from tmai.config import ROOT, DataConfig
from tmai.data.cohort import LABEL_NAMES
from tmai.explainability.provenance import resolve
from tmai.reasoning.policy import decide
from tmai.types import Evidence, EvidenceKind, SourceRef

st.set_page_config(page_title="Evidence-grounded prediction (research)", layout="wide")


@st.cache_data
def load(task: str):
    base = ROOT / "runs" / task
    scores = pd.read_parquet(base / "selective" / "scores.parquet").set_index("key")
    ex = {}
    for line in (base / "evidence" / "explanations.jsonl").read_text().splitlines():
        r = json.loads(line)
        ex[r["id"]] = r
    return scores, ex


@st.cache_data
def source_ok(kind: str, content: str, origin: str, locator: str, sha256: str) -> bool:
    return resolve(Evidence(EvidenceKind(kind), content, SourceRef(origin, locator, sha256)), DataConfig(task="histology").external_dir / "pubmed.jsonl")


tasks = [t for t in LABEL_NAMES if (ROOT / "runs" / t / "selective" / "scores.parquet").exists()]
st.title("Evidence-grounded prediction")
st.caption("Research software. Not for clinical use. Development patients, out-of-fold predictions.")
if not tasks:
    st.info("No finished run found. Run the stages in experiments/CONTEXT.md first.")
    st.stop()

with st.sidebar:
    task = st.selectbox("Task", tasks)
    df, explanations = load(task)
    coverage = st.slider("Share of cases passing the risk threshold", 0.3, 1.0, 0.8, 0.05,
                         help="Fewer are answered: the system also abstains when both classes stay plausible.")
    cohort = st.selectbox("Cohort", ["All", *sorted(df.cohort.unique())])
    pattern = st.selectbox("Available data", ["All", *sorted(df.pattern.unique())])
    threshold = float(df["risk:joint"].quantile(coverage))
    view = df[(cohort == "All") | (df.cohort == cohort)]
    view = view[(pattern == "All") | (view.pattern == pattern)]
    if view.empty:
        st.warning("No case matches these filters.")
        st.stop()
    actions = {k: decide(r["risk:joint"], threshold, frozenset(c for c in (0, 1) if r[f"set{c}"]), int(r.pred), r.literature_margin,
                         r.supported_fraction, bool(r.parse_failed)) for k, r in view.iterrows()}
    wanted = st.selectbox("Decision", ["All", "answer", "partial", "abstain"])
    keys = [k for k in view.index if wanted in ("All", actions[k].action)]
    if not keys:
        st.warning("No case matches these filters.")
        st.stop()
    key = st.selectbox(f"Case ({len(keys)})", keys)
    show_truth = st.toggle("Show true label", False)

r, d = df.loc[key], actions[key]
name = LABEL_NAMES[task][int(r.pred)]
e = explanations.get(f"{key}:{int(r.pred)}:{round(float(r.confidence), 2):.2f}")

left, mid, right = st.columns([1, 1.25, 1.25], gap="large")
with left:
    st.subheader("Prediction")
    {"answer": st.success, "partial": st.warning, "abstain": st.error}[d.action](
        {"answer": f"Answer: {name}", "partial": f"Answer with caution: {name}", "abstain": "The system abstains"}[d.action])
    for why in d.reasons:
        st.write("- " + why[0].upper() + why[1:])
    if d.action == "abstain":
        st.write(f"The model leaned towards {name}.")
    st.metric("Calibrated model probability", f"{r.confidence:.0%}")
    st.caption("Model confidence is not evidence of correctness.")
    st.metric("Estimated risk of error (joint selector)", f"{r['risk:joint']:.0%}", help=f"Abstains above {threshold:.0%}")
    st.write("Conformal set (90% target): " + (", ".join(LABEL_NAMES[task][c] for c in (0, 1) if r[f"set{c}"]) or "empty"))
    st.write(f"Ensemble disagreement: {r.disagreement:.3f}")
    st.write(f"Similar training cases with the same label: {r.case_agreement:.0%}")
    st.write(f"Data used: {r.pattern.replace('+', ', ')}")
    if show_truth:
        st.write(f"True label: **{LABEL_NAMES[task][int(r.label)]}**")
with mid:
    st.subheader("Evidence")
    st.caption("Quoted from sources. Nothing here was written by the model.")
    alias = {v: k for k, v in e["evidence_ids"].items()} if e else {}
    for kind, title in (("patient_fact", "Patient facts"), ("literature", "Literature")):
        st.markdown(f"**{title}**")
        items = [(i, x) for i, x in (e["evidence"].items() if e else ()) if x["kind"] == kind]
        if not items:
            st.write("None available.")
        for i, x in items:
            if kind == "patient_fact":
                st.text(f"[{alias[i]}] {x['content']}   ({x['origin']})")
            else:
                pmid = x["origin"].removeprefix("PMID:")
                with st.expander(f"[{alias[i]}] {x['title']} ({x['year']})"):
                    st.text(x["content"])
                    st.markdown(f"[PubMed {pmid}](https://pubmed.ncbi.nlm.nih.gov/{pmid}/), {x['locator']}")
                    ok = source_ok(x["kind"], x["content"], x["origin"], x["locator"], x["sha256"])
                    st.caption("Matches the stored abstract." if ok else "WARNING: does not match the stored abstract.")
with right:
    st.subheader("Generated explanation")
    st.caption("Written by a language model. The automatic check asks only whether the cited source says this. "
               "The source can be unusual or wrong, and the check can make mistakes.")
    if not e or e["parse_failed"]:
        st.write("No usable explanation was produced.")
    else:
        for c in e["kept"]:
            st.text(f"{c['text']}  [{', '.join(alias.get(i, 'MODEL') for i in c['cites'])}]")
        if not e["kept"]:
            st.write("No claim passed the source check.")
        with st.expander(f"Removed claims ({len(e['removed'])})"):
            for x in e["removed"]:
                st.text(f"{x['claim']['text']}\n  Removed: {x['verdict']['reason']}")
