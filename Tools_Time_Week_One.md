# CampusDesk — Technical note

**What was built.** Local curriculum QA over the public 214-page AICTE CSE model curriculum. It retrieves page-aware text with BM25, generates responses using Qwen2.5-0.5B and lets the reader verify the original page.

**Tools.** Python, PyMuPDF, BM25, Qwen2.5-0.5B, llama.cpp, psutil, Excel. ChatGPT assisted implementation, research, test-question drafting, review and submission materials. No hosted model is called at inference time.

**Time.** AI-assisted workspace build and research: approximately 30 minutes elapsed. Longest concurrent evaluation worker: 5.1 minutes, excluding warm-up. Applicant's actual laptop run and personal review time: [record actual time before submission].

**Experiment.** The baseline achieved 5/25 semantic accuracy; the grounded prompt achieved 9/25. Hallucinations 2/25 vs 3/25, mean latency 27.78s vs 28.18s. Model behavior requires improvement before unsupervised campus use. These are results from the execution workspace, not the applicant laptop.

**Week one.** Day 1: scope one department's approved public data and agree metrics with faculty. Day 2: version ingestion and validate OCR/table quality. Day 3: compare a larger sub-4B model and retrievers using 100 faculty-authored questions across representative 4/8 GB laptops. Day 4: design access controls, source validation, abstention and audit logs. Day 5: supervised pilot, measure accuracy, latency, time saved and failures. The prototype is standalone, not integrated with existing products.
