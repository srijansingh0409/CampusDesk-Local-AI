# Paired prompt experiment

All 25 questions were evaluated in both conditions without excluding any generated output. The only experimental intervention was the instruction appended to the same document passages and question. See README for methodology and exact environment. Review judgements were assisted by ChatGPT, and need applicant verification.

| Metric | Baseline | Grounded |
|---|---:|---:|
| Semantic accuracy | 5/25 (20%) | 9/25 (36%) |
| Easy | 2/10 | 3/10 |
| Hard | 2/10 | 3/10 |
| Absent correct refusal | 1/5 | 3/5 |
| Hallucinated factual answer | 2/25 | 3/25 |
| Mean latency (s) | 27.78 | 28.18 |
| Peak RSS per worker (MiB) | 637.04 | 637.04 |
| At least one correct cited PDF page | 9/20 | 6/20 |

The strict prompt helped refusal and semantic completeness, but reduced citation match and added one numerical error. Low hallucination frequency is not high utility: refusals, irrelevant excerpts and incomplete answers are counted as inaccurate, even if they do not assert an invented fact. The keyword rubric in metrics.json is a screening proxy, not the semantic score.

Three failures:
- E07: 20/12 instead of 23 semester VI credits. Parse table rows as structured data, then verify numbers.
- H01: the grounded model returned two internal weights but omitted both end-semester weights. Require evidence for each requested attribute.
- E02: both prompts copied guidance text and omitted the three-week duration. Retrieve answer-bearing sentences and test an extractive fallback.

This prototype is not suitable for unsupervised use. Before production, evaluate on independently authored campus questions, compare a larger sub-4B model, improve table handling, measure on representative laptops and add document access controls.
