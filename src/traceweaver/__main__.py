from __future__ import annotations

import argparse
import time
import tracemalloc

from traceweaver.api.server import serve
from traceweaver.data.scenarios import SCENARIOS
from traceweaver.domain.models import EvidenceDoc
from traceweaver.engine.pipeline import run_audit_pipeline


def run_benchmarks() -> None:
    print("Scale (Claims x Docs) | Latency (ms) | Peak Memory (MiB)")
    print("-" * 58)
    for num_claims, num_docs in ((50, 20), (250, 50), (1000, 100)):
        docs = [
            EvidenceDoc(
                doc_id=f"DOC-{i}",
                title=f"Policy {i}",
                text=f"System node {i} processed {i * 12} transactions with 99.9% reliability.",
            )
            for i in range(num_docs)
        ]
        text = " ".join(
            f"System node {i % num_docs} processed {(i % num_docs) * 12} "
            "transactions with 99.9% reliability."
            for i in range(num_claims)
        )
        tracemalloc.start()
        t0 = time.perf_counter()
        run_audit_pipeline(text, docs, scenario_id="bench")
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(
            f"{num_claims:>6} x {num_docs:<11} | "
            f"{elapsed_ms:>10.2f} | {peak_bytes / 1048576:>15.2f}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="TraceWeaver CLI & Server")
    parser.add_argument("--cli", action="store_true", help="Run CLI audit walkthrough")
    parser.add_argument("--scenario", default="clinical_trial", help="Scenario ID")
    parser.add_argument("--benchmark", action="store_true", help="Run latency & memory benchmarks")
    parser.add_argument("--port", type=int, default=8000, help="HTTP server port")
    args = parser.parse_args()

    if args.benchmark:
        run_benchmarks()
        return

    if args.cli:
        sc = SCENARIOS.get(args.scenario, SCENARIOS["clinical_trial"])
        evidence: list[EvidenceDoc] = list(sc["evidence"])  # type: ignore[call-overload]
        report = run_audit_pipeline(str(sc["generated_text"]), evidence, scenario_id=args.scenario)
        print(
            f"Report {report.report_id} | Trust Score: {report.trust_score}% | "
            f"Latency: {report.latency_ms} ms"
        )
        for r in report.results:
            print(f"  [{r.verdict.value}] {r.claim.claim_id}: {r.claim.text}")
            print(f"     -> {r.remediation}")
        return

    serve(port=args.port)


if __name__ == "__main__":
    main()