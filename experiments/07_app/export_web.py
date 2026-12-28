"""Write the JSON files and CT slices that the web app reads. Uses saved runs only: no training, prediction or generation.

`python experiments/07_app/export_web.py`         real patients -> runs/web (ignored by git, never publish)
`python experiments/07_app/export_web.py --demo`  made-up patients and group totals -> web/demo (public)
"""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from demo_cases import CASES, LIT, THRESHOLD

from tmai.config import ROOT, DataConfig, ImageConfig
from tmai.data.cohort import LABEL_NAMES
from tmai.evaluation.metrics import risk_coverage
from tmai.explainability.provenance import resolve
from tmai.reasoning.explain import verify_all
from tmai.reasoning.policy import decide
from tmai.reasoning.prompt import Prompt
from tmai.reasoning.verifier import Verifier
from tmai.retrieval.corpus import sha
from tmai.types import Claim, ClaimType, Evidence, EvidenceKind, SourceRef

SIGNALS = ("confidence", "disagreement", "case_agreement", "literature_margin", "supported_fraction")
HOSPITAL = {"lung1": "Lung1", "radiogenomics": "Radiogenomics", "lung3": "Lung3"}
CORPUS = DataConfig(task="histology").external_dir / "pubmed.jsonl"
COVERAGE = 0.8
SLICES = 28


def num(x, digits=4):
    return None if x is None or x != x else round(float(x), digits)


def put(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False))


@lru_cache(maxsize=None)
def source_ok(kind, content, origin, locator, digest) -> bool:
    return resolve(Evidence(EvidenceKind(kind), content, SourceRef(origin, locator, digest)), CORPUS)


def evidence_rows(alias: dict[str, dict], check=source_ok) -> list[dict]:
    out = []
    for a, x in alias.items():
        row = {"alias": a, "kind": x["kind"], "content": x["content"], "source_ok": check(x["kind"], x["content"], x["origin"], x["locator"], x["sha256"])}
        if x["kind"] == "literature":
            row |= {"pmid": x["origin"].removeprefix("PMID:"), "title": x["title"], "year": x["year"]}
        else:
            field, _, value = x["content"].partition(": ")
            row |= {"field": field, "value": value, "source": x["origin"]}
        out.append(row)
    return out


def summary(case: dict) -> dict:
    return {k: case[k] for k in ("id", "n", "hospital", "action", "pred", "confidence", "risk", "modalities")}


def build_case(*, id, n, task, hospital, modalities, pred, confidence, risk, threshold, classes, signals, evidence, explanation, truth, ct) -> dict:
    """`explanation`: {"kept", "removed", "parse_failed"} with citations already turned into aliases, or None."""
    d = decide(risk, threshold, frozenset(classes), pred, signals["literature_margin"] if signals["literature_margin"] is not None else float("nan"),
               signals["supported_fraction"], explanation is None or explanation["parse_failed"])
    return {"id": id, "n": n, "task": task, "hospital": hospital, "modalities": modalities, "action": d.action, "reasons": list(d.reasons), "pred": pred,
            "confidence": num(confidence), "risk": num(risk), "threshold": num(threshold), "set": sorted(classes), "signals": signals, "truth": truth, "ct": ct,
            "evidence": evidence, "claims": explanation["kept"] if explanation else [], "removed": explanation["removed"] if explanation else [],
            "no_explanation": explanation is None or explanation["parse_failed"]}


# ---------- real patients ----------
def slices(job) -> tuple[str, int]:
    """Axial slices from top to bottom in the usual radiology view (patient's right on the left), lung window as in `ct_montage`."""
    from PIL import Image
    src, dst, key = job
    if len(list(dst.glob("*.jpg"))) != SLICES:
        x = np.load(src, mmap_mode="r")[0]
        dst.mkdir(parents=True, exist_ok=True)
        for i, z in enumerate(np.linspace(x.shape[0] - 1, 0, SLICES).round().astype(int)):
            hu = x[z].astype(np.float32) * 3072 - 1024
            Image.fromarray((((hu + 1000) / 1400).clip(0, 1) * 255).astype(np.uint8)).save(dst / f"{i:02d}.jpg", quality=86)
    return key, SLICES


def export_real(out: Path) -> None:
    index, jobs, cases = {"demo": False, "tasks": {}}, {}, []
    folder = ROOT / "cache" / f"ct_{ImageConfig().sha256()[:10]}"
    for task, names in LABEL_NAMES.items():
        base = ROOT / "runs" / task
        df = pd.read_parquet(base / "selective" / "scores.parquet").set_index("key").sort_index()
        ex = {r["id"]: r for r in map(json.loads, (base / "evidence" / "explanations.jsonl").read_text().splitlines())}
        threshold = float(df["risk:joint"].quantile(COVERAGE))
        rows = []
        for n, (key, r) in enumerate(df.iterrows(), 1):
            pred, mods = int(r.pred), r.pattern.split("+")
            e = ex.get(f"{key}:{pred}:{round(float(r.confidence), 2):.2f}")
            back = {v: k for k, v in e["evidence_ids"].items()} if e else {}
            ct = None
            if "image" in mods and (folder / f"{key}.npy").exists():
                ct = {"kind": "scan", "slices": SLICES, "path": f"ct/{key}"}
                jobs[key] = (folder / f"{key}.npy", out / "ct" / key, key)
            c = build_case(id=f"{task}-{n:03d}", n=n, task=task, hospital=HOSPITAL[r.cohort], modalities=mods, pred=pred, confidence=r.confidence, risk=r["risk:joint"],
                           threshold=threshold, classes=[c for c in (0, 1) if r[f"set{c}"]], signals={s: num(r[s]) for s in SIGNALS}, truth=int(r.label), ct=ct,
                           evidence=evidence_rows({a: e["evidence"][i] for a, i in e["evidence_ids"].items()}) if e else [],
                           explanation={"parse_failed": e["parse_failed"], "kept": [{"text": k["text"], "type": k["type"], "cites": [back.get(i, "MODEL") for i in k["cites"]]} for k in e["kept"]],
                                        "removed": [{"text": k["claim"]["text"], "reason": k["verdict"]["reason"]} for k in e["removed"]]} if e else None)
            cases.append(c)
            rows.append(summary(c))
        index["tasks"][task] = {"classes": [names[0], names[1]], "threshold": num(threshold), "typical": {s: num(df[s].median()) for s in SIGNALS}, "cases": rows}
    for c in cases:
        put(out / "cases" / f"{c['id']}.json", c)
    with ProcessPoolExecutor(4) as pool:
        done = sum(1 for _ in pool.map(slices, jobs.values(), chunksize=8))
    put(out / "study.json", study())
    put(out / "index.json", index)
    print("EXPORTED", len(cases), "cases,", done, "scans")


# ---------- group totals: safe to publish ----------
def study() -> dict:
    """Group totals only. Curves are given at 5% steps, never per patient."""
    out = {"curves": {}, "main": [], "auroc": [], "abstention": [], "conformal": [], "fusion": [], "uncertainty": [], "encoders": [], "passages": [], "steps": []}
    for task, label in (("histology", "Cancer type, development"), ("egfr", "EGFR mutation, exploratory")):
        base = ROOT / "runs" / task
        df, m = pd.read_parquet(base / "selective" / "scores.parquet"), json.loads((base / "selective" / "metrics.json").read_text())
        points = []
        for q in range(20, 101, 5):
            k = max(1, round(q / 100 * len(df)))
            row = {"coverage": q, "answered": k}
            for s in ("confidence", "joint"):
                row[s] = round(float(risk_coverage(df.error, df[f"risk:{s}"])[1][k - 1]) * k)  # wrong answers among the answered
            points.append(row)
        out["curves"][task] = {"n": len(df), "points": points}
        out["main"].append({"label": label, **{k: num(v) for k, v in m["primary"]["AURC"].items()}})
        later = {n: json.loads((base / n / "metrics.json").read_text()) for n in ("comparison", "uncertainty", "encoders", "passages", "ladder")}  # exploratory
        for r in later["comparison"]["fusion"]:
            if r["model"] in ("early", "gated", "cross-attention", "contrastive"):
                out["fusion"].append({"task": task, "method": r["model"], "n": len(df), "estimate": num(r["difference"]), "low": num(r["diff low"]), "high": num(r["diff high"])})
        for r in later["uncertainty"]["differences"]:
            if r["comparison"] == "M4 minus M2" and r["measure"].startswith("error AUROC"):
                out["uncertainty"].append({"task": task, "group": r["group"], **{k: num(r[k]) for k in ("n", "estimate", "low", "high")}})
        for r in later["encoders"]["image_fusion"] + later["encoders"]["text_fusion"]:
            if "registered" not in r["encoder"]:
                out["encoders"].append({"task": task, "method": r["encoder"], "n": r["patients"], "estimate": num(r["difference"]), "low": num(r["diff low"]), "high": num(r["diff high"])})
        for r in later["passages"]["settings"][1:]:
            name = f"{r['passages']}, best {r['number']}" + (", reranked" if r["reranker"] == "yes" else "")
            out["passages"].append({"task": task, "method": name, "n": len(df), "estimate": num(r["difference"]), "low": num(r["diff low"]), "high": num(r["diff high"])})
        for r in later["ladder"]["steps"]:
            if "comparator" not in r["step"]:
                out["steps"].append({"task": task, "step": r["step"], "auroc": num(r["AUROC within hospitals"]), "low": num(r["low"]), "high": num(r["high"]), "error": num(r["error, 80% answered"])})
        f = json.loads((base / "fusion" / "metrics.json").read_text())["attention fusion"]
        for r in f:
            if r["group"].startswith("cohort="):
                out["auroc"].append({"task": task, "hospital": HOSPITAL[r["group"][7:]], "n": r["n"], "estimate": num(r["auroc"]), "low": num(r["auroc_low"]), "high": num(r["auroc_high"])})
    x = json.loads((ROOT / "runs" / "histology" / "external" / "metrics.json").read_text())
    out["main"].insert(1, {"label": "Cancer type, external (Lung3)", **{k: num(v) for k, v in x["difference"]["AURC"].items()}})
    r = x["discrimination"][0]
    out["auroc"].insert(2, {"task": "histology", "hospital": "Lung3 (external)", "n": r["n"], "estimate": num(r["auroc"]), "low": num(r["auroc_low"]), "high": num(r["auroc_high"])})
    out["abstention"] = {k: num(v) for k, v in next(r for r in x["abstention"] if r["selector"] == "joint").items() if k != "selector"}
    p = pd.read_parquet(ROOT / "runs" / "histology" / "fusion" / "primary.parquet").query("set == 'test'")
    for (c, y), g in p.groupby(["cohort", "label"]):
        out["conformal"].append({"hospital": HOSPITAL[c], "class": LABEL_NAMES["histology"][int(y)], "coverage": num(g[f"set{int(y)}"].mean())})
    for r in x["conformal"]:
        out["conformal"].append({"hospital": "Lung3 (external)", "class": LABEL_NAMES["histology"][int(r["true class"])], "coverage": num(r["coverage"])})
    return out


# ---------- made-up patients ----------
def literature(papers: dict[str, dict]) -> dict[str, dict]:
    """Every demo quote must be an exact sentence of the stored abstract."""
    out = {}
    for name, (pmid, quote) in LIT.items():
        a = papers[pmid]["abstract"]
        at = a.index(quote)
        out[name] = {"kind": "literature", "content": quote, "origin": f"PMID:{pmid}", "locator": f"abstract:{at}-{at + len(quote)}", "sha256": sha(a),
                     "title": papers[pmid]["title"], "year": papers[pmid]["year"]}
    return out


def demo_cases(lit: dict[str, dict], nli, check=source_ok) -> list[dict]:
    out = []
    for n, c in enumerate(CASES, 1):
        name, prob = LABEL_NAMES[c["task"]][c["pred"]], c["confidence"]
        alias, short = {}, {}
        for i, (origin, field, value) in enumerate(c["facts"], 1):
            text = f"{field}: {value}"
            alias[f"P{i}"] = {"kind": "patient_fact", "content": text, "origin": origin, "locator": f"demo-{n}/{field}", "sha256": sha(text), "field": field, "value": value}
            short[field] = f"P{i}"
        for i, x in enumerate(c["lit"], 1):
            alias[f"L{i}"], short[x] = lit[x], f"L{i}"
        ev = {a: Evidence(EvidenceKind(x["kind"]), x["content"], SourceRef(x["origin"], x["locator"], x["sha256"]), {k: x[k] for k in ("field", "value") if k in x}) for a, x in alias.items()}
        back = {e.id: a for a, e in ev.items()}
        claims = [Claim(t or f"The model predicts {name} with a probability of {prob:.2f}.", ClaimType(k), tuple(ev[short[s]].id for s in cites) or ("MODEL",)) for k, t, cites in c["claims"]]
        x = verify_all(claims, Prompt("", ev, (name, prob), "MODEL"), Verifier(nli), "")
        signals = {"confidence": prob, **c["signals"], "supported_fraction": num(x.supported_fraction)}
        out.append(build_case(
            id=f"demo-{n}", n=n, task=c["task"], hospital=c["hospital"], modalities=c["modalities"], pred=c["pred"], confidence=prob, risk=c["risk"], threshold=THRESHOLD,
            classes=c["set"], signals=signals, truth=c["truth"], ct={"kind": "drawing", "slices": SLICES, "nodule": c["nodule"], "seed": n} if c["nodule"] else None,
            evidence=evidence_rows(alias, check),
            explanation=None if c.get("no_explanation") else {"parse_failed": False, "kept": [{"text": k.text, "type": str(k.type), "cites": [back.get(i, "MODEL") for i in k.cites]} for k in x.kept],
                                                              "removed": [{"text": k.text, "reason": v.reason} for k, v in x.removed]}))
    return out


def export_demo(out: Path) -> None:
    from tmai.reasoning.models import Entailment
    papers = {r["pmid"]: r for r in map(json.loads, CORPUS.read_text().splitlines())}
    cases = demo_cases(literature(papers), Entailment())
    index = {"demo": True, "tasks": {}}
    for task, names in LABEL_NAMES.items():
        mine = [c for c in cases if c["task"] == task]
        index["tasks"][task] = {"classes": [names[0], names[1]], "threshold": THRESHOLD, "typical": None, "cases": [summary(c) for c in mine]}
    for c in cases:
        put(out / "cases" / f"{c['id']}.json", c)
        print(c["id"], c["action"], c["reasons"], "| kept", len(c["claims"]), "| removed", [(r["text"], r["reason"]) for r in c["removed"]])
    put(out / "study.json", study())
    put(out / "index.json", index)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--demo", action="store_true")
    export_demo(ROOT / "web" / "demo") if a.parse_args().demo else export_real(ROOT / "runs" / "web")
