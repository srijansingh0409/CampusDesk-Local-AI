# CampusDesk

**A local, evidence-grounded curriculum assistant for university computing labs**

CampusDesk turns a long academic PDF into a searchable question-answering interface. It retrieves relevant text, generates concise responses with a compact language model, and lets the reader verify the original page. Once the document and model have been downloaded, the application runs locally without a hosted inference service.

| Reference document | Model | Retrieval | Evaluation |
|---|---|---|---|
| 214-page AICTE CSE curriculum | Qwen2.5-0.5B-Instruct | Page-aware BM25 | 25 questions × 2 prompts |

## 1. Problem statement

University students and faculty frequently need to find specific information in lengthy curricula, such as credit requirements, mandatory courses, eligibility conditions, assessment rules and minimum passing marks. Reading the entire document to resolve a small query is inefficient. Ordinary keyword search helps locate terms, but it does not synthesize information across passages. A general-purpose chatbot can provide fluent answers without grounding them in the correct university document.

A second concern is deployment practicality. University computing labs may use comparatively modest devices; relying on a large hosted model introduces a network dependency and makes sensitive private-document workflows harder to govern.

**Design question:** Can a small, locally executed language model retrieve and answer questions over an authoritative curriculum document, show where its answer came from, and decline questions when the relevant information is unavailable?

## 2. Aim and objectives

The aim is to investigate a practical document-assistance workflow that can run on-device and support academic information lookup, while measuring the trade-offs between correctness, response time, and memory consumption.

The project has five objectives:

1. Load a public academic document of at least 40 pages and preserve its page-level provenance.
2. Build a retrieval-augmented question-answering assistant using an open model below four billion parameters.
3. Provide a usable interface displaying the answer, reference pages and retrieved evidence.
4. Evaluate the same 25 questions under two controlled prompting strategies and examine failure cases.
5. Identify 25 privately managed Indian universities as potential candidates for a future campus pilot, based on a transparent, evidence-backed scoring method.

The intended deployment is a faculty-reviewed, read-only curriculum assistant, not an autonomous academic decision-maker or a replacement for official university policies.

## 3. What was built

CampusDesk comprises three connected parts:

| Component | Function |
|---|---|
| **Document question answering** | A Python retrieval and inference pipeline, with a browser interface and command-line mode. |
| **Model evaluation** | A paired benchmark measuring correctness, refusal behavior, unsupported claims, citation match, latency and sampled memory. |
| **Campus-fit analysis** | A weighted ranking of 25 university prospects, with sources, programme/lab evidence and potential pilot proposals. |

### User-facing application

- Enter a natural-language question about the curriculum.
- Receive a concise response generated from retrieved passages.
- Review source passages, page references, and retrieval scores.
- Open the original PDF at the relevant page to verify an answer.
- See invalid page references distinguished from valid retrieved pages.
- Use the application offline after its one-time setup.

The application includes both a browser-based interface and a terminal interface. It does not upload questions or documents to a remote inference endpoint.

## 4. Quick start

### Requirements

- Python 3.10–3.12
- [Ollama](https://ollama.com/download)
- Approximately 1 GB free storage for the model and dependencies
- A laptop with at least 4 GB RAM (8 GB recommended)

Allow additional time for the first model download depending on your network connection.

### Install and run

Clone this repository:

```bash
git clone https://github.com/srijansingh0409/CampusDesk-Local-AI.git
cd CampusDesk-Local-AI
python -m venv .venv
```

Activate the virtual environment:

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
source .venv/bin/activate
```

Install dependencies, fetch the compact model and download the source document:

```bash
python -m pip install -r requirements.txt
ollama pull qwen2.5:0.5b
python setup_data.py
```

Start CampusDesk:

```bash
python app.py --backend ollama
```

Open **http://127.0.0.1:8765** in a browser. If Ollama is not running, start it first with `ollama serve` or open the Ollama desktop application. On Windows, substitute `py` for `python` if necessary. If activation is blocked by PowerShell, use `.venv\Scripts\python.exe` directly.

### Example questions

| Type | Example |
|---|---|
| Fact lookup | How many credits are proposed for the four-year CSE degree? |
| Multi-part | Compare the theory and practical assessment weightings. |
| Out of scope | What is the exact annual hostel fee for the 2027 batch? |

The out-of-scope example tests whether the model declines to invent institution-specific information. Compare any generated response against its displayed evidence.

### Command-line mode

```bash
python assistant.py --backend ollama "How long is the mandatory induction program?"
```

## 5. System architecture

```mermaid
flowchart TD
    A[AICTE curriculum PDF] --> B[Extract page-level text]
    B --> C[100-word passages with 25-word overlap]
    C --> D[In-memory BM25 index]
    Q[User question] --> E[Rank matching passages]
    D --> E
    E --> F[Top 3 passages with PDF-page markers]
    F --> G[Local Qwen language model]
    G --> H[Validate returned page markers]
    E --> I[Retrieved evidence]
    H --> J[Answer and source links]
    I --> J
```

### 5.1 Data ingestion and document preparation

The reference corpus is the public AICTE *Revised Model Curriculum for UG Degree Course in Computer Science and Engineering (2022)*. The downloaded file contains **214 PDF pages**. PyMuPDF extracts text page by page, and recurring headers and standalone printed page numbers are filtered to reduce retrieval noise.

Text is divided into 100-word passages with 25-word overlap, retaining the original one-based PDF page index. Chunks never cross page boundaries. The overlap preserves surrounding context when an answer happens to fall at a passage boundary. PDF viewer page indices, not printed page numbers, are used for links; the two differ by three over much of the source.

The index contains **655 searchable passages** for the evaluated document.

### 5.2 Retrieval: BM25

BM25 provides a lightweight ranking mechanism suitable for exact course codes, credit numbers and curriculum terminology. The implementation uses normalized tokens, removes common words and accounts for passage length, term frequency and document frequency.

For query terms \(t\), passage \(d\), and average passage length \(avgdl\), the scoring rule is:

```
BM25(d, q) = sum over query terms t:
    IDF(t) × f(t,d) × (k1 + 1)
    ─────────────────────────
    f(t,d) + k1 × (1 - b + b × |d|/avgdl)

IDF(t) = ln(1 + (N - df(t) + 0.5)/(df(t) + 0.5))
k1 = 1.5; b = 0.75
```

The retriever selects up to three positive-scoring passages, allowing at most two from any one page. A dense embedding model or vector database is not required, reducing storage, dependencies and compute overhead.

### 5.3 Local generation

**Qwen2.5-0.5B-Instruct** was selected because its nominal 0.5 billion parameters meet the sub-4B requirement and its quantized GGUF variant is practical for CPU-only inference. The implementation supports:

- Ollama for straightforward local setup.
- llama-cpp-python with the official Q4_K_M GGUF weights for replicating the measured experiment.

The retrieved text and associated page markers are included in the model's prompt. Generation uses a 2,048-token context window, a maximum of 64 output tokens, temperature zero and seed 42. No fine-tuning is performed.

### 5.4 Answer grounding and citations

The deployed interface uses the stricter evidence-only prompt. It asks the model to preserve factual numbers and qualifiers, include a page marker such as `[P15]`, and return `NOT FOUND IN DOCUMENT` when the supplied evidence is insufficient.

Page markers are parsed and compared with the retrieved page set. If the model supplies a page that was not retrieved, the citation is flagged rather than linked as verified. The UI also exposes the actual retrieved passages so that the user can inspect the evidence independently.

This distinction is important: a valid page reference confirms that the page was retrieved; it does **not** prove that every sentence in the generated answer is correct.

### 5.5 Application layer

The application serves a small HTTP interface on the local loopback address.

| Endpoint | Purpose |
|---|---|
| `GET /` | Local browser interface |
| `GET /api/info` | Loaded model, passage count and backend |
| `POST /api/ask` | Retrieve passages and generate a response |
| `GET /curriculum.pdf` | View the downloaded source PDF |

The frontend uses HTML, CSS and JavaScript without external browser assets. The backend is built using Python's standard HTTP server. Inference stays local; Ollama requests are restricted to its loopback endpoint.

## 6. Evaluation methodology

A controlled paired experiment was used to understand whether a stricter prompt improves retrieval-grounded answers without changing the underlying model or retrieval system.

### Test design

| Category | Questions | What is tested |
|---|---:|---|
| Easy | 10 | Direct fact lookup |
| Hard | 10 | Multi-part questions, comparisons and reasoning |
| Unanswerable | 5 | Correctly declining information absent from the source |
| **Total** | **25** | **50 model calls across two variants** |

Reference answers and gold PDF pages are stored in [data/questions.json](data/questions.json).

### Experimental intervention

| Baseline prompt | Grounded prompt |
|---|---|
| Answer concisely using the retrieved document passages and provide a reference page. | Use the evidence only, preserve numbers and qualifiers, cite a retrieved page, and explicitly abstain when the answer is unsupported. |

The questions, model weights, retrieval index, chunk selection, context limit, seed, and decoding strategy remain the same. Prompt order alternates between questions. All generated outputs, including incorrect and incomplete answers, are retained.

### Metrics

- **Semantic accuracy:** all requested facts must be correct, or an absent question must be explicitly declined.
- **Abstention accuracy:** correct refusals among the five deliberately absent questions.
- **Hallucination rate:** factual claims contradicted by or unsupported by the source.
- **Gold-page citation match:** at least one valid model-cited PDF page matches a reference page for an answerable question.
- **Response time:** retrieval plus generation, excluding warm-up.
- **Memory:** maximum sampled process resident set size (RSS), sampled every 50 ms.
- **Retrieval recall:** whether the top retrieved passages contain at least one gold page, measured separately from generation quality.

The automated keyword score is a screening proxy, not a semantic-correctness metric. A complete semantic evaluation requires matching all requested facts, units, qualifiers, and evidence.

## 7. Benchmark results

**Observed run — 27 December 2026, CPU-only Linux execution workspace**

| Metric | Baseline | Grounded |
|---|---:|---:|
| Overall semantic accuracy | 5/25 (20%) | 9/25 (36%) |
| Easy accuracy | 2/10 (20%) | 3/10 (30%) |
| Hard accuracy | 2/10 (20%) | 3/10 (30%) |
| Correct explicit abstention | 1/5 (20%) | 3/5 (60%) |
| Unsupported or contradicted claims | 2/25 (8%) | 3/25 (12%) |
| Mean response time | 27.78 s | 28.18 s |
| Peak sampled RSS / worker | 637.04 MiB | 637.04 MiB |
| Gold-page citation match | 9/20 (45%) | 6/20 (30%) |

The retrieval test located at least one reference page for **20 of 20 answerable queries**. However, the small model sometimes misread table cells, failed to combine facts or produced an incomplete answer despite relevant retrieval.

### Interpretation

The grounded prompt increased overall accuracy by 16 percentage points and correct abstention by 40 percentage points with comparable mean latency. It did not improve all dimensions: unsupported factual claims increased by one response, while citation match decreased by 15 percentage points.

The experiment therefore identifies a useful direction, but not a production-ready assistant. Better table extraction, evidence checking and a stronger compact model are important next steps. Accurate retrieval is necessary but insufficient for reliable generation.

### Failure analysis

| Case | Observed failure | Proposed correction |
|---|---|---|
| E07 | Wrong semester VI credit count despite table evidence. | Preserve table rows and verify numeric answers against source values. |
| H01 | Internal assessment weights returned, but end-semester weights omitted. | Require evidence for each requested attribute before finalizing. |
| E02 | Output copied induction guidance but omitted the three-week duration. | Prioritize answer-bearing sentences and test an extractive fallback. |

### Run conditions and reproducibility

The experiment used five concurrent CPU-only workers, each pinned to a separate logical CPU with one inference thread, on Linux reporting nine logical CPUs and 9,967 MiB RAM. The longest worker completed its test workload in 308.5 seconds excluding warm-up. The shared hardware workload and context-prefix reuse affect latency, and RSS is reported per worker, not aggregate machine memory.

These measurements are from the execution workspace, not an applicant laptop. The primary Ollama install path has not been independently tested here. Reproduce the benchmark on the target laptop before making device-specific performance claims.

For the exact GGUF backend:

```bash
python -m pip install -r requirements-llamacpp.txt --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
python setup_data.py --model
python app.py --backend llamacpp
python evaluate.py --backend llamacpp --threads 1 --out results/laptop
```

A compatible prebuilt wheel is preferable; compiling llama-cpp-python from source may require a C/C++ compiler and extra time. For Ollama, run:

```bash
python evaluate.py --backend ollama --out results/laptop
```

Ollama uses the same nominal model family, but its distribution and runtime can differ. Regenerate measurements rather than assuming the same values. The full benchmark performs 50 calls and may take several minutes.

**Complete evidence:** [Evaluation.xlsx](Evaluation.xlsx) · [raw model outputs](results/raw_runs.jsonl) · [semantic review](results/manual_review.json) · [metrics](results/metrics.json) · [experiment summary](results/evaluation_summary.md)

## 8. University campus-fit analysis

The second deliverable addresses the business question: which privately managed universities have a comparatively strong foundation for a small academic assistant pilot?

The analysis covers 25 selected private and private-deemed Indian institutions. It combines NIRF Engineering 2025 component scores with verified public programme and laboratory evidence. Each score is calculated on a 0–100 scale using transparent, editable weights.

| Feature | Weight | Rationale |
|---|---:|---|
| Teaching, learning and resources (TLR) | 25% | Faculty, infrastructure and capacity to run a pilot |
| Research and professional practice (RPC) | 20% | Technical capability and research ecosystem |
| Graduation outcomes (GO) | 15% | Relevance to learning outcomes and career preparation |
| Outreach and inclusivity (OI) | 10% | Reach and accessibility |
| AI curriculum evidence | 15% | Existing curricular demand and learners |
| AI lab or centre evidence | 15% | Relevant facilities and technical champions |

### Highest-scoring prospects

| Rank | Institution | Campus-fit score |
|---:|---|---:|
| 1 | SRM Institute of Science and Technology | 79.98 |
| 2 | Siksha 'O' Anusandhan | 78.00 |
| 3 | Vellore Institute of Technology | 77.15 |
| 4 | Amrita Vishwa Vidyapeetham | 77.12 |
| 5 | BITS Pilani | 77.00 |

The workbook contains institution-level scores, source links, programme and lab evidence, prioritization rationale, and suggested pilot approaches. The results indicate relative readiness among the selected institutions, not purchasing intent or an exhaustive university league table. No institutional affiliation or procurement commitment is implied.

**Deliverable:** [University_Campus_Fit.xlsx](University_Campus_Fit.xlsx) · [CSV dataset](data/universities.csv) · [JSON dataset](data/universities.json)

## 9. Product relevance and next steps

For a university computing lab, a narrowly scoped curriculum assistant could help students locate official academic information and reduce routine document-navigation work. Coding Pro's campus and practical-learning offering provides an appropriate setting for a supervised academic FAQ pilot. Planto's on-device direction makes local inference relevant to future, carefully governed campus workflows.

The current implementation is standalone and does not integrate with either product. The corpus is public; it should not be used with private campus records until access controls, governance, and reliability have been established.

| Priority | Next step |
|---|---|
| Document quality | Preserve table structure and add OCR for scanned documents. |
| Retrieval | Compare BM25 against hybrid retrieval on independently authored questions. |
| Generation | Test a stronger sub-4B model and validate numeric claims. |
| Deployment | Benchmark on representative 4 GB and 8 GB lab laptops with network disconnected. |
| Governance | Implement document/version access permissions, encryption and audit logging before onboarding non-public documents. |

A pilot should begin in one department with a faculty-reviewed holdout of at least 100 questions. Measure answer correctness, verification time, device resource usage, and user resolution time before expanding beyond read-only FAQ use.

## 10. Repository structure

```text
CampusDesk-Local-AI/
├── app.py                       # Local HTTP application
├── app.html                     # Browser interface
├── assistant.py                 # PDF indexing, BM25, local model, citations
├── setup_data.py                # One-time document/model download
├── evaluate.py                  # Paired experiment and measurements
├── merge_results.py             # Combine disjoint benchmark batches
├── test_retrieval.py            # Page-retrieval tests
├── requirements.txt
├── requirements-llamacpp.txt
├── data/
│   ├── questions.json           # Test queries, answers, gold pages
│   ├── universities.csv
│   └── universities.json
├── results/
│   ├── evaluation.csv
│   ├── evaluation_summary.md
│   ├── manual_review.json
│   ├── metrics.json
│   ├── raw_runs.jsonl
│   └── shard_metadata.json
├── Evaluation.xlsx
├── University_Campus_Fit.xlsx
├── Tools_Time_Week_One.pdf
└── Tools_Time_Week_One.md
```

The original curriculum PDF and model weights are fetched by the setup script rather than committed to the repository. The files needed for the reproducibility and business-analysis deliverables are included.

[Technical note: tools, time, development disclosure and first-week plan](Tools_Time_Week_One.pdf) ([editable version](Tools_Time_Week_One.md)).

## 11. Sources

- [AICTE Revised Model Curriculum for UG CSE (2022)](https://www.aicte.gov.in/sites/default/files/Updated-AICTE%20-%20UG%20CSE.pdf) — public curriculum reference; download from the publisher.
- [Qwen2.5-0.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) — Apache 2.0 licensed model.
- [Ollama Qwen2.5 model library](https://ollama.com/library/qwen2.5:0.5b) — local runtime model tag.
- [NIRF Engineering rankings (2025)](https://www.nirfindia.org/Rankings/2025/EngineeringRanking.html) — institutional component scores. Individual programme and laboratory sources are in the prospect dataset.
- [Reducate university offerings](https://www.reducate.ai/for-university/), [B.Tech offerings](https://reducate.ai/btech/), [Planto Centre of Excellence](https://planto.ai/centre-of-excellence/) and [Planto OS](https://planto.ai/) — product context.
