from __future__ import annotations

from traceweaver.domain.models import EvidenceDoc

SCENARIOS: dict[str, dict[str, object]] = {
    "clinical_trial": {
        "title": "Phase-III Oncology Trial Summary Audit",
        "generated_text": (
            "CardioGuard reduced major adverse cardiac events by 34.5% across 1200 patients. "
            "Severe hepatotoxicity occurred in 18.2% of the treatment cohort. "
            "NeuroPulse completely eliminated renal complications in pediatric subjects."
        ),
        "evidence": [
            EvidenceDoc(
                doc_id="DOC-CT01",
                title="NEJM Phase-III Primary Endpoint Table",
                text=(
                    "In a randomized trial of 1200 patients, CardioGuard reduced major adverse "
                    "cardiac events by 34.5% compared with placebo (p < 0.001)."
                ),
                trust_weight=1.0,
            ),
            EvidenceDoc(
                doc_id="DOC-CT02",
                title="FDA Safety & Adverse Events Addendum",
                text=(
                    "Severe hepatotoxicity occurred in 2.1% of the CardioGuard treatment cohort, "
                    "while mild transient fatigue was reported in 11.0%."
                ),
                trust_weight=0.95,
            ),
        ],
    },
    "financial_audit": {
        "title": "Q3 Fintech Liquidity & Risk Compliance Audit",
        "generated_text": (
            "ApexPay achieved $48.6 million in Q3 net revenue with 99.94% ledger uptime. "
            "ApexPay did not hold any short-term warehouse debt facilities at quarter end. "
            "ApexPay completed the acquisition of NovaClear Bank in Singapore."
        ),
        "evidence": [
            EvidenceDoc(
                doc_id="DOC-FIN01",
                title="Q3 Form 10-Q Consolidated Income Statement",
                text=(
                    "ApexPay reported $48.6 million in Q3 net revenue and maintained 99.94% "
                    "core settlement ledger uptime across all clearing corridors."
                ),
                trust_weight=1.0,
            ),
            EvidenceDoc(
                doc_id="DOC-FIN02",
                title="Note 7 — Credit & Warehouse Debt Schedule",
                text=(
                    "At quarter end, ApexPay held $14.0 million in short-term warehouse debt "
                    "facilities maturing within 90 days."
                ),
                trust_weight=0.95,
            ),
        ],
    },
}