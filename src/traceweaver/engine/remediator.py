from __future__ import annotations

from traceweaver.domain.models import RetrievedPassage, Verdict


def build_remediation(
    verdict: Verdict,
    passages: list[RetrievedPassage],
    authority: float,
) -> str:
    if verdict is Verdict.SUPPORTED:
        src = passages[0].doc_id if passages else "N/A"
        return f"Verified against authoritative node {src}."
    if verdict is Verdict.CONTRADICTED and passages:
        top = passages[0]
        return f'[DIFF] Conflict with {top.doc_id}: replace with grounded fact -> "{top.snippet}"'
    return (
        f"[FLAG] Insufficient graph support (authority={authority:.2f}). "
        "Remove claim or attach verified source document."
    )