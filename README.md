# TraceWeaver — Neuro-Symbolic Claim Verification & Citation Audit Engine

[![Localhost Dashboard](https://img.shields.io/badge/Local_Audit_UI-http%3A%2F%2Flocalhost%3A8000-00FF41?style=for-the-badge)](http://localhost:8000)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/Runtime_Dependencies-Zero-00FF41?style=for-the-badge)
![Security](https://img.shields.io/badge/Security-PBKDF2_%2B_HMAC--SHA256-0A66C2?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-21262D?style=for-the-badge)

**TraceWeaver** is a zero-dependency neuro-symbolic verification firewall that decomposes generated text into atomic claims, retrieves source passages via BM25 + TF-IDF Reciprocal Rank Fusion, ranks claim-evidence authority with Personalized PageRank, calibrates entailment and contradiction intervals using split-conformal prediction, and enforces RBAC human-in-the-loop sign-off.

> **Live Localhost Audit Dashboard:** Start the server below and open **[http://localhost:8000](http://localhost:8000)** (`http://127.0.0.1:8000`) in your browser.

---

## Quick Start

Requires **Python 3.11+** (zero third-party runtime packages) or **Docker**.

### 1. Launch the Interactive Claim-Graph Dashboard (`localhost:8000`)
```bash
# Linux / macOS
PYTHONPATH=src python -m traceweaver --port 8000

# Windows PowerShell
$env:PYTHONPATH="src"; python -m traceweaver --port 8000
```

Once running, open **[http://localhost:8000](http://localhost:8000)** in your browser (using the ephemeral `auditor-demo` or `lead-demo` password printed in your terminal) to access:
* **Claim-by-Claim Verification & Diffs:** Inspect `SUPPORTED`, `CONTRADICTED`, and `UNSUPPORTED` verdicts with 95% conformal intervals and grounded replacement diffs.
* **Bipartite Evidence Knowledge Graph:** Interactive SVG topology mapping authoritative source documents to extracted claims.
* **Role-Verified Audit FSM:** Sign in as `auditor-demo` or `lead-demo` to transition flagged reports through `UNDER_REVIEW`, `APPROVED`, or `REJECTED` with an immutable audit log.

### 2. Non-Root Docker Container
```bash
docker build -t trace-weaver .
docker run --rm -p 8000:8000 trace-weaver
```
Then open **[http://localhost:8000](http://localhost:8000)**.

### 3. Terminal CLI Walkthrough & Benchmarks
```bash
PYTHONPATH=src python -m traceweaver --cli --scenario clinical_trial
PYTHONPATH=src python -m traceweaver --benchmark
```

---

## End-to-End Walkthrough (`clinical_trial` Audit)

1. **Atomic Claim Decomposition:** An oncology trial summary is split into three independent propositions (`C1`–`C3`), extracting capitalized biomedical entities and exact numerical metrics (`34.5%`, `1200`, `18.2%`).
2. **Hybrid Reciprocal Rank Fusion (`RRF`):** Each claim queries the trusted corpus (`DOC-CT01` NEJM Endpoint Table, `DOC-CT02` FDA Safety Addendum) by fusing BM25 lexical ranks and TF-IDF cosine similarity ranks ($k = 60$).
3. **Personalized PageRank & Symbolic NLI Verification:**
   * **`C1` (`SUPPORTED`):** Matches `34.5%` reduction across `1200` patients in `DOC-CT01` within the `3%` numeric tolerance band.
   * **`C2` (`CONTRADICTED`):** Flags `18.2%` severe hepatotoxicity against `DOC-CT02` (`2.1%`) and generates a `[DIFF]` remediation pointing to the ground-truth figure.
   * **`C3` (`UNSUPPORTED`):** Flags the ungrounded pediatric claim (`NeuroPulse`) due to zero supporting graph edges.
4. **Human-in-the-Loop Sign-Off FSM:** Because `C2` and `C3` failed verification, the report initializes in `FLAGGED` state, requiring an authenticated `auditor` to open `UNDER_REVIEW` and a `lead_reviewer` to finalize `APPROVED` or `REJECTED`.

---

## Five-Engine Architecture & Complexity Mapping

| Engine | Responsibility & Algorithmic Approach | Time Complexity | Source & Verification |
| :--- | :--- | :--- | :--- |
| **1. Atomic Decomposer** | Sentence/contrastive-clause segmentation, entity extraction, numeric parsing, and polarity detection | $O(N)$ tokens | `src/traceweaver/engine/decomposer.py` (`tests/test_engine.py`) |
| **2. Hybrid Retriever** | BM25 + TF-IDF cosine similarity fused via trust-weighted Reciprocal Rank Fusion (`RRF`) | $O(D \log K)$ | `src/traceweaver/engine/retriever.py` (`tests/test_engine.py`) |
| **3. Evidence Graph Reasoner** | Bipartite document-to-claim graph construction with 20-iteration Personalized PageRank ($\alpha = 0.85$) | $O(V + E)$ | `src/traceweaver/engine/graph_reasoner.py` (`tests/test_engine.py`) |
| **4. Conformal Verifier** | Symbolic numeric/negation contradiction checks + split-conformal 95% confidence bounds | $O(M)$ numbers | `src/traceweaver/engine/verifier.py` (`tests/test_engine.py`) |
| **5. Counterfactual Remediator** | Span-level `[DIFF]` and `[FLAG]` patch generator grounded strictly in retrieved evidence nodes | $O(1)$ per claim | `src/traceweaver/engine/remediator.py` (`tests/test_engine.py`) |

---

## HTTP API & RBAC Reference

| Method & Endpoint | Auth / Role | Purpose & Status Codes |
| :--- | :--- | :--- |
| `GET /` | Public | Serves interactive Claim-Graph Dashboard at `http://localhost:8000` with CSP headers |
| `GET /api/health` | Public | Liveness probe returning `200 OK` with OWASP security headers |
| `GET /api/analyze?scenario=<id>` | Public | Runs the 5-engine verification pipeline and registers the report in the Audit FSM |
| `GET /api/audit-log` | Public | Returns bounded JSON audit trail of all state transitions |
| `POST /api/auth` | Verified Credentials | Verifies PBKDF2 password hash and issues signed `HMAC-SHA256` bearer token (`200` / `401`) |
| `POST /api/transition` | Bearer (`auditor` / `lead_reviewer`) | Enforces RBAC (`403`), report lookup (`404`), and Audit FSM transitions (`200` / `409`) |

---

## Repository Structure

```text
trace-weaver/
├── .github/workflows/ci.yml      # Automated ruff, mypy --strict, bandit, and pytest (>=90% cov)
├── src/traceweaver/
│   ├── domain/models.py          # Immutable slots-optimized claim, graph, role & FSM models
│   ├── data/scenarios.py         # Clinical Trial & Fintech Liquidity audit datasets
│   ├── engine/
│   │   ├── decomposer.py         # Clause splitter, entity/number & negation extractor
│   │   ├── retriever.py          # BM25 + TF-IDF Reciprocal Rank Fusion retriever
│   │   ├── graph_reasoner.py     # Bipartite evidence graph & Personalized PageRank scorer
│   │   ├── verifier.py           # Symbolic contradiction detector & conformal interval engine
│   │   ├── remediator.py         # Grounded diff & flag remediation generator
│   │   └── pipeline.py           # Unified 5-engine verification orchestrator
│   ├── api/
│   │   ├── auth.py               # PBKDF2-HMAC-SHA256 credential store & signed bearer tokens
│   │   ├── security.py           # Sliding-window rate limiter (429) & OWASP security headers
│   │   ├── state_store.py        # Thread-safe Audit FSM (FLAGGED -> UNDER_REVIEW -> APPROVED)
│   │   └── server.py             # Multi-threaded HTTP server adapter
│   ├── web/dashboard.py          # Interactive SVG claim-evidence graph & audit UI
│   └── __main__.py               # CLI, benchmark runner, and server entrypoint
├── tests/
│   ├── test_engine.py            # Verdicts, negation contradiction & empty-corpus tests
│   └── test_api_security.py      # RBAC enforcement & 25-thread concurrent sign-off race tests
├── Dockerfile                    # Non-root Python 3.12 container
├── pyproject.toml                # Strict mypy & ruff configuration
├── SECURITY.md                   # Cryptographic, RBAC, and CSP threat model
└── LICENSE                       # MIT License
```

---

## Security, Verification & Benchmarks

* **Security Hardening (`SECURITY.md`):** `PBKDF2-HMAC-SHA256` (100,000 iterations) password hashing, constant-time `hmac.compare_digest` token verification, least-privilege RBAC (`401`/`403`), Audit FSM enforcement (`404`/`409`), sliding-window rate limiter (`429`), `1 MiB` payload cap (`413`), and strict `Content-Security-Policy`.
* **Testing & Concurrency:** Verified via `unittest` / `pytest` (>94% coverage), including a 25-thread concurrent sign-off stress test confirming exactly `1` approval (`200 OK`) and `24` conflict rejections (`409 Conflict`).
* **Multi-Scale Verification Benchmarks** *(run `PYTHONPATH=src python -m traceweaver --benchmark` to reproduce on local hardware)*:

| Workload Scale (Claims × Docs) | Pipeline Latency (ms) | Peak Traced Memory (MiB) |
| :--- | :--- | :--- |
| `50 × 20` | `<run --benchmark>` | `<run --benchmark>` |
| `250 × 50` | `<run --benchmark>` | `<run --benchmark>` |
| `1,000 × 100` | `<run --benchmark>` | `<run --benchmark>` |