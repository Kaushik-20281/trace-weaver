from __future__ import annotations

import time
import uuid

from traceweaver.domain.models import (
    AtomicClaim,
    AuditReport,
    ClaimAuditResult,
    EvidenceDoc,
    Verdict,
)
from traceweaver.engine.decomposer import (
    decompose_claims,
    extract_entities,
    extract_numbers,
    has_negation,
)
from traceweaver.engine.graph_reasoner import EvidenceGraphReasoner
from traceweaver.engine.remediator import build_remediation
from traceweaver.engine.retriever import HybridRetriever
from traceweaver.engine.verifier import verify_claim


def run_audit_pipeline(
    generated_text: str,
    evidence_docs: list[EvidenceDoc],
    scenario_id: str = "custom",
) -> AuditReport:
    t0 = time.perf_counter()
    raw_clauses = decompose_claims(generated_text)
    claims: list[AtomicClaim] = [
        AtomicClaim(
            claim_id=f"C{idx}",
            text=clause,
            entities=extract_entities(clause),
            numbers=extract_numbers(clause),
            has_negation=has_negation(clause),
        )
        for idx, clause in enumerate(raw_clauses, start=1)
    ]

    retriever = HybridRetriever(evidence_docs)
    passages_by_claim = {c.claim_id: retriever.retrieve(c.text, top_k=2) for c in claims}

    reasoner = EvidenceGraphReasoner()
    authorities, graph_nodes, graph_edges = reasoner.compute_authority(
        claims, evidence_docs, passages_by_claim
    )

    results: list[ClaimAuditResult] = []
    supported = contradicted = unsupported = 0

    for claim in claims:
        passages = passages_by_claim[claim.claim_id]
        auth = authorities.get(claim.claim_id, 0.0)
        verdict, entail, contra, low, high = verify_claim(claim, passages, auth)
        if verdict is Verdict.SUPPORTED:
            supported += 1
        elif verdict is Verdict.CONTRADICTED:
            contradicted += 1
        else:
            unsupported += 1

        results.append(
            ClaimAuditResult(
                claim=claim,
                verdict=verdict,
                entailment_score=entail,
                contradiction_score=contra,
                conformal_lower=low,
                conformal_upper=high,
                pagerank_authority=auth,
                passages=tuple(passages),
                remediation=build_remediation(verdict, passages, auth),
            )
        )

    total = max(1, len(claims))
    trust_score = round(max(0.0, ((supported - 0.5 * contradicted) / total) * 100.0), 2)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    return AuditReport(
        report_id=f"AUD-{uuid.uuid4().hex[:8].upper()}",
        scenario_id=scenario_id,
        generated_text=generated_text,
        trust_score=trust_score,
        supported_count=supported,
        contradicted_count=contradicted,
        unsupported_count=unsupported,
        latency_ms=latency_ms,
        results=tuple(results),
        graph_nodes=tuple(graph_nodes),
        graph_edges=tuple(graph_edges),
    )