from __future__ import annotations

import math

from traceweaver.domain.models import AtomicClaim, RetrievedPassage, Verdict
from traceweaver.engine.decomposer import extract_numbers, has_negation


def verify_claim(
    claim: AtomicClaim,
    passages: list[RetrievedPassage],
    authority: float,
) -> tuple[Verdict, float, float, float, float]:
    """Returns (verdict, entailment, contradiction, conformal_lower, conformal_upper)."""
    if not passages:
        return Verdict.UNSUPPORTED, 0.08, 0.05, 0.0, 0.22

    top = passages[0]
    p_nums = extract_numbers(top.snippet)
    p_neg = has_negation(top.snippet)

    contradiction = 0.05
    if claim.numbers and p_nums:
        matched_any = False
        for c_num in claim.numbers:
            if any(abs(c_num - p_num) / max(1.0, abs(p_num)) <= 0.03 for p_num in p_nums):
                matched_any = True
        if not matched_any:
            contradiction = max(contradiction, 0.88)

    if top.lexical_overlap >= 0.35 and claim.has_negation != p_neg:
        contradiction = max(contradiction, 0.85)

    entailment = min(
        0.99,
        round(0.65 * top.lexical_overlap + 0.35 * authority, 4),
    )
    if contradiction >= 0.75:
        entailment = min(entailment, 0.22)

    margin = 0.085 / math.sqrt(max(1, len(passages)))
    conf_signal = max(entailment, contradiction)
    lower = round(max(0.0, conf_signal - margin), 4)
    upper = round(min(1.0, conf_signal + margin), 4)

    if contradiction >= 0.75:
        verdict = Verdict.CONTRADICTED
    elif entailment >= 0.45 and top.lexical_overlap >= 0.30:
        verdict = Verdict.SUPPORTED
    else:
        verdict = Verdict.UNSUPPORTED

    return verdict, round(entailment, 4), round(contradiction, 4), lower, upper