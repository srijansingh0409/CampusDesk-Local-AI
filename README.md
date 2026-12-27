# CampusDesk
### Page-grounded, on-device curriculum question answering

CampusDesk answers questions over the public **AICTE Revised Model Curriculum for UG Computer Science and Engineering (2022)**. The file contains 214 PDF pages (the printed page labels differ from the PDF's one-based page indices by three for most of the document). The interface displays the model's valid page citations separately from the passages returned by retrieval and links straight to the corresponding PDF page. A student can verify the answer instead of relying on the chatbot alone.

This prototype is aimed at a university computing lab: start with a single authoritative public document, then test faculty-approved academic FAQs. It is relevant to Coding Pro's AI campus and practical learning ecosystem and to Planto's on-device approach. It is a standalone prototype; it does not integrate with either product.

## Run in under 10 minutes

**Requirements:** Python 3.10–3.12, Ollama installed, approximately 1 GB free storage for dependencies and the model, and a laptop with at least 4 GB RAM (8 GB recommended). The one-time model download depends on connection speed. After setup, disconnect the network; inference runs on the laptop.

1. Install Ollama from <https://ollama.com/download>; open it. In a terminal:
   ```bash
   ollama pull qwen2.5:0.5b
   ```
2. From the repository folder:
   ```bash
   python -m venv .venv
   ```
   Activate it:
   - Windows PowerShell: ` .\.venv\Scripts\Activate.ps1 `
   - macOS/Linux: `source .venv/bin/activate`
   ```bash
   python -m pip install -r requirements.txt
   python setup_data.py
   python app.py --backend ollama
   ```
3. Open <http://127.0.0.1:8765>. Try:
   - How many credits are proposed for the four-year CSE degree?
   - Compare the theory and practical assessment weightings.
   - What is the exact annual hostel fee for the 2027 batch?

The interface is served only on the local loopback address. It uses no paid APIs, web search, hosted model or external browser assets. Ollama should already be running; if it is not, open Ollama or run `ollama serve` before launching CampusDesk. On Windows, use `py` instead of `python` if necessary. If PowerShell blocks activation, use `.venv\Scripts\python.exe` in place of `python`.

### Alternative: exact GGUF benchmark backend

The evaluation workspace uses the open-source Qwen2.5-0.5B-Instruct model (<4B parameters, Apache 2.0) with the official Q4_K_M GGUF file and llama-cpp-python. Use this route to reproduce the exact quantized weights. The Ollama tag is also the same nominal 0.5B model family but its packaged quantization/runtime differ, so benchmark values should be regenerated.

```bash
python -m pip install -r requirements-llamacpp.txt --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
python setup_data.py --model
python app.py --backend llamacpp
```

A compatible prebuilt wheel is preferable. If pip builds from source, a C/C++ compiler and additional time are required. On a laptop, the Ollama route is the primary quick-start.

### Command-line mode

```bash
python assistant.py --backend ollama "How long is the mandatory induction program?"
```

### Benchmark

```bash
python evaluate.py --backend ollama --out results/laptop
```

For exact GGUF weights, use `--backend llamacpp --threads 1`. The test performs 50 model calls (25 per prompt) and may take several minutes, particularly on older CPUs. It writes raw outputs with evidence, a detailed CSV and summary JSON. It never hides failures. The same test questions, retrieval, model, chunking, context budget, seed and greedy decoding are held fixed. Only the prompt changes.

## Architecture

```
AICTE PDF -> page text -> 100-word chunks / 25-word overlap
                                  |
                       BM25 index in RAM
                                  |
User question -> lexical retrieval -> top 3 chunks (max 2 per page)
                                  |
                        local Qwen 0.5B
                                  |
      answer + validated model page markers + retrieved evidence
```

Why BM25 rather than dense embeddings? Course codes, numbers and exact syllabus terminology matter; a small lexical index requires neither an embedding model nor a vector database. This keeps memory and installation cost low. BM25 balances term frequency, inverse document frequency and length normalization. Chunks never cross page boundaries. Recurring page headers and standalone printed page numbers are filtered. There are no training or fine-tuning claims.

The baseline prompt asks for a concise, sourced answer. The grounded prompt asks the same model to use only the evidence, preserve exact numbers/qualifiers and return `NOT FOUND IN DOCUMENT` when the passages do not support an answer. Page markers are parsed after generation; fabricated citations are flagged instead of linked as valid. A valid page marker does not prove every claim is supported, so the original passage remains visible.

## Evaluation protocol

- 25 newly drafted queries: 10 fact lookup, 10 multi-part/comparison/reasoning, 5 absent from the public curriculum.
- Gold answers and expected PDF pages in `data/questions.json`. Unanswerable queries deliberately ask for institution-specific fees, admission numbers or personal details not published in this curriculum.
- Measured response time: retrieval plus generation, in seconds; warm-up excluded.
- Memory: maximum sampled process RSS in MiB per response (50 ms sampling). In llama-cpp, includes Python, index and model runtime. For Ollama, includes Python and visible Ollama/runner processes; OS memory accounting is not exactly equivalent.
- Keyword rubric: preliminary screening only. Manual answer review should check semantic accuracy, all requested facts, correct qualifiers and that claimed answer is supported by an actual cited passage. Correct abstention is a pass on absent questions. Hallucination means an unsupported or contradicted factual claim, including guessing an absent answer. A bad or missing citation is separately tracked.
- Gold-page retrieval recall is checked independently from text generation; retrieving a page is not the same as answering correctly.

See the evaluation sheet and results directory for the run environment, observed output, scoring and limitations. The paired order alternates, and the runtime may reuse the same context prefix on the second variant. Latencies therefore describe this paired evaluation workload, not independent cold requests. A reproducible result is more valuable than an inflated accuracy number.

## Observed experiment (workspace run, 27 Dec 2026)

| Manual semantic metric | Baseline prompt | Grounded prompt |
|---|---:|---:|
| All 25 questions | 5/25 (20%) | 9/25 (36%) |
| Easy (10) | 2/10 | 3/10 |
| Hard (10) | 2/10 | 3/10 |
| Correct explicit abstention (5) | 1/5 | 3/5 |
| Unsupported/contradicted factual claims | 2/25 (8%) | 3/25 (12%) |
| Mean latency | 27.78 s | 28.18 s |
| Peak sampled RSS per worker | 637.04 MiB | 637.04 MiB |
| At least one gold-page citation (20) | 9/20 | 6/20 |

The page-level retrieval test hit at least one reference page for all 20 answerable questions. The generator nevertheless struggled with table values, incomplete answers and citation format. The stricter prompt improved total accuracy and explicit abstention, but worsened factual hallucination and citation match. Thus this is an experiment, not evidence of production readiness. The next priorities are row-aware table extraction, post-generation numeric checking and a larger sub-4B model tested on fresh faculty questions.

Exact run: five concurrent CPU-only workers, each pinned to a separate logical CPU with one inference thread, on a Linux workspace reporting 9 logical CPUs and 9,967 MiB RAM. Test wall time of longest worker: 308.5 seconds excluding warm-up. Shared-resource contention and same-context prefix caching affect latency. Memory is per process, not total machine memory. This was not the applicant's laptop; the primary Ollama installation path has not been independently run here. The repository includes original raw outputs, manual scoring and metadata. The metrics.json file uses an automated keyword proxy, distinct from the manually reviewed semantic accuracy above.

## Files

- `assistant.py` — PDF indexing, BM25, local inference and citation validation.
- `app.py` / `app.html` — local browser UI, no external scripts or services.
- `setup_data.py` — one-time download of the public source PDF and optional model.
- `evaluate.py` — paired evaluation with raw records and resource usage.
- `data/questions.json` — test set and reference answers.
- `data/universities.csv` / `data/universities.json` — prospect evidence and scores.
- `results/` — benchmark outputs.

## Sources and licences

- AICTE, *Revised Model Curriculum for UG Degree Course in Computer Science and Engineering*, 2022: <https://www.aicte.gov.in/sites/default/files/Updated-AICTE%20-%20UG%20CSE.pdf>. Download a copy from the publisher; the repository does not redistribute the original PDF unless separately permitted.
- Qwen2.5-0.5B-Instruct-GGUF: <https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF> (Apache 2.0). Ollama model tag: <https://ollama.com/library/qwen2.5:0.5b>.
- NIRF India engineering rankings 2025: <https://www.nirfindia.org/Rankings/2025/EngineeringRanking.html>. Individual AI programme and lab evidence appears per university in the prospect dataset.
- Reducate university product: <https://www.reducate.ai/for-university/>; B.Tech offering: <https://reducate.ai/btech/>.
- Planto Centre of Excellence: <https://planto.ai/centre-of-excellence/>; OS: <https://planto.ai/>.

## Limitations and next steps

The small model can misread tightly packed tables, miss qualifiers or cite a relevant page without quoting the right line. Scanned/image-only pages need OCR. A lexical retriever is weaker on paraphrases, acronyms and multi-hop questions. All users of the prototype see the same public corpus; private-document ingestion, access control, encryption, audit logging and exam-safe role controls are future work, not this prototype's features.

A campus pilot would first validate a 100-question faculty-authored holdout, test on actual 4/8 GB machines offline, measure user resolution time, and implement document/version access controls before any student records enter the system. Keep the first release read-only and source-grounded; no autonomous actions.

## AI assistance disclosure

ChatGPT assisted with drafting the implementation, test set, public-source prospect research, evaluation rubric and submission materials. The local Qwen model generates answers. No cloud model is called by the runtime. Benchmark measurements are obtained by executing the local backend, not estimated by ChatGPT. The applicant should independently review the code, questions, scoring and sources and reproduce the run on their own machine before representing it as their work.
