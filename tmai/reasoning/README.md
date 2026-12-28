# Reasoning: write, check and decide

<img src="../../docs/images/strip-4-5.svg" width="100%" alt="The patient's journey in seven stops. This folder: evidence, and answer or not.">

*A fluent explanation is easy to write and easy to believe. So here, nothing the writer says is taken on trust.*

The language model writes claims from the evidence it is given. Separate code checks every claim, and a fixed rule turns the signals into answer, caution or abstain.

> **[Case 119](https://hash123shaikh.github.io/trustworthy-multimodal-ai/#/case/histology-119):** the writer said "Airway abnormality and bronchiectasis are present in the lung parenchyma." That is more than the source says, so the sentence was removed.

- **In:** a finished prediction and the retrieved evidence
- **Out:** kept and removed claims, and a decision with its reasons
- **Used by:** stages [04](../../experiments/04_evidence/README.md) and [05](../../experiments/05_abstention/README.md)

## Files

| File | What it does |
|---|---|
| [`explain.py`](explain.py) | Generate, parse (one retry), verify, and keep only supported claims |
| [`models.py`](models.py) | Local language models: the explainer (vision-language) and the entailment checker |
| [`policy.py`](policy.py) | Turn signals into answer / partial / abstain, always with reasons |
| [`prompt.py`](prompt.py) | Prompt building and strict parsing. Evidence gets short aliases (E1, E2, ...) that map back to real IDs |
| [`verifier.py`](verifier.py) | Check every claim against its citations, outside the generator |

## Models used

`Qwen/Qwen3-VL-4B-Instruct` writes the claims and `MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli` checks them. Neither can change the prediction.

---

← [retrieval](../retrieval/README.md) · Up: [tmai](../README.md) · [explainability](../explainability/README.md) →
