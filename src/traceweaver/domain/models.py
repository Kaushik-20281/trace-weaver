from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Verdict(str, Enum):
    SUPPORTED = "SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    UNSUPPORTED = "UNSUPPORTED"


class AuditState(str, Enum):
    FLAGGED = "FLAGGED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class Role(str, Enum):
    VIEWER = "viewer"
    AUDITOR = "auditor"
    LEAD_REVIEWER = "lead_reviewer"


@dataclass(frozen=True, slots=True)
class EvidenceDoc:
    doc_id: str
    title: str
    text: str
    trust_weight: float = 1.0


@dataclass(frozen=True, slots=True)
class AtomicClaim:
    claim_id: str
    text: str
    entities: tuple[str, ...]
    numbers: tuple[float, ...]
    has_negation: bool


@dataclass(frozen=True, slots=True)
class RetrievedPassage:
    doc_id: str
    title: str
    snippet: str
    rrf_score: float
    lexical_overlap: float


@dataclass(frozen=True, slots=True)
class ClaimAuditResult:
    claim: AtomicClaim
    verdict: Verdict
    entailment_score: float
    contradiction_score: float
    conformal_lower: float
    conformal_upper: float
    pagerank_authority: float
    passages: tuple[RetrievedPassage, ...]
    remediation: str


@dataclass(frozen=True, slots=True)
class AuditReport:
    report_id: str
    scenario_id: str
    generated_text: str
    trust_score: float
    supported_count: int
    contradicted_count: int
    unsupported_count: int
    latency_ms: float
    results: tuple[ClaimAuditResult, ...]
    graph_nodes: tuple[dict[str, object], ...]
    graph_edges: tuple[dict[str, object], ...]