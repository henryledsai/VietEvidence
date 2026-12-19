# VietEvidence

**Project owner · [Henry Le](https://github.com/henryledsai)**

Vietnamese NLP · ONNX · Retrieval evaluation
[Open the dashboard](https://henryledsai.github.io/VietEvidence/) · [Metrics](reports/metrics.json) · [Analysis](python/analysis.py) · [Mobile view](reports/390.png)

Which retrieval method can cite the right policy and decline a question the store cannot answer?

Tra cứu 20 chính sách đang hiệu lực bằng tiếng Việt. So sánh tìm kiếm từ khóa và ngữ nghĩa, kiểm tra nguồn và các trường hợp cần từ chối.

[![VietEvidence dashboard](docs/cover.png)](https://henryledsai.github.io/VietEvidence/)

## Research notebook

[Explore the executed notebook](notebooks/study.ipynb) · [SQL](sql/) · [Dashboard source](frontend/)

![Evaluation and error analysis](reports/figures/evaluation.png)

Open the notebook on GitHub to inspect the outputs. To reproduce it locally, use the Python environment below, install `pip install -r notebooks/requirements.txt`, then run `jupyter lab notebooks/study.ipynb` from the repository root.

The Python modules live in `python/`. The pipeline assembles the HTML in `docs/` from the editable frontend and analysis results. Only the generated HTML is excluded from language counts.

## Findings

BM25 retrieved the right policy in the first five for 28 of 30 answerable test questions. It cited the correct passage for 27 after thresholding, but declined only 4 of 10 unsupported questions. E5 declined 9 of 10 while correctly citing 15 of 30. Fusion reached 20 of 30.

The [draft audit](reports/review.csv) includes 12 unreviewed local Qwen outputs. An incorrect fee of 500,000 VND passed citation validation because P02 was real. That figure was the free-shipping threshold. Another unaccented shipping question retrieved the gift-wrap policy. The dashboard prioritizes verbatim evidence. Citation syntax alone cannot establish correctness. The corpus and reference labels are synthetic and need independent review.

## How it works

~~~mermaid
flowchart LR
  Policies --> Versions --> BM25
  Versions --> E5
  BM25 --> Fusion
  E5 --> Fusion
  Fusion --> Threshold --> Evidence
  Evidence --> Review
~~~

Select the latest version on 1 June 2025 from 24 synthetic documents. A checksum locks 80 Vietnamese questions. Each split has 10 distinct topic families with 30 single-source questions and 10 unanswerable ones. Only the policies enter the index. Accent-normalized BM25 competes with normalized multilingual E5 embeddings and reciprocal rank fusion with constant 60. The per-method development threshold maximizes correct top-one answers plus correct refusals, breaking ties on refusal recall.

Recall@5 and MRR@10 use answerable questions. Citation accuracy counts the correct top result after thresholding against all 30 answerable questions. Refusal recall counts true abstentions among 10 unsupported cases. Latency covers all three retrieval methods after warm-up on 80 prompts. Peak process memory and timings depend on the host.

## Run locally

Open `docs/index.html` in a browser for the interactive snapshot. The EN/VI switch changes the interface language. The public site runs locally in the browser without a server or analytics.

To reproduce the study, use Python 3.12 in a clean environment, from the repository root.

~~~sh
python -m venv .venv
# Linux or macOS
source .venv/bin/activate
# On Windows PowerShell, use .venv\Scripts\Activate.ps1 instead
python pipeline.py setup
python pipeline.py all
python pipeline.py demo
~~~

Open http://127.0.0.1:8044 and stop with Ctrl+C. The all command verifies source checksums, runs the analysis, writes reports and the standalone page, then runs pytest. For separate steps, use `python pipeline.py data`, `python pipeline.py build` or `python pipeline.py test`. Timing varies with hardware. The checked-in snapshot was built on a Linux CPU.

The site filters saved queries. For arbitrary Vietnamese input, run `python -m python.analysis` from the repository after setup and data download, then type one query per line. The first data step can download about 600 MB. If neural files are unavailable, lexical retrieval still works. The optional local generation audit uses `python -m pip install llama-cpp-python==0.3.38` before running all. A C++ toolchain may be required. Use the checked-in audit to review the original drafts if rebuilding without generation. Avoid opening untrusted outputs as spreadsheet formulas.

For optional browser tests, install Node.js 20+, run `npm install --no-save playwright`, `npx playwright install chromium` and `node tests/ui.cjs`. The test serves docs on a loopback port and refreshes the screenshots. GitHub Pages serves the docs folder on main. The lightweight CI template is in [ci/check.yml](ci/check.yml).

## Sources and scope

Fictional store, original synthetic examples and labels. Models are downloaded separately under their upstream terms. [Multilingual E5 small](https://huggingface.co/intfloat/multilingual-e5-small) and [Qwen2.5 0.5B Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF). No real store policy or personal data.

Versions, input hashes and sources are in [requirements.txt](requirements.txt) and [project.json](project.json). Typography uses [Manrope](frontend/manrope.txt).
