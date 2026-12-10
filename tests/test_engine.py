from __future__ import annotations

import unittest

from traceweaver.data.scenarios import SCENARIOS
from traceweaver.domain.models import EvidenceDoc, Verdict
from traceweaver.engine.pipeline import run_audit_pipeline


class TestTraceWeaverEngine(unittest.TestCase):
    def test_clinical_trial_scenario_verdicts(self) -> None:
        sc = SCENARIOS["clinical_trial"]
        evidence: list[EvidenceDoc] = list(sc["evidence"])  # type: ignore[arg-type]
        report = run_audit_pipeline(str(sc["generated_text"]), evidence, "clinical_trial")
        self.assertEqual(report.supported_count, 1)
        self.assertEqual(report.contradicted_count, 1)
        self.assertEqual(report.unsupported_count, 1)
        self.assertEqual(report.results[0].verdict, Verdict.SUPPORTED)
        self.assertEqual(report.results[1].verdict, Verdict.CONTRADICTED)
        self.assertEqual(report.results[2].verdict, Verdict.UNSUPPORTED)

    def test_financial_negation_contradiction(self) -> None:
        sc = SCENARIOS["financial_audit"]
        evidence: list[EvidenceDoc] = list(sc["evidence"])  # type: ignore[arg-type]
        report = run_audit_pipeline(str(sc["generated_text"]), evidence, "financial_audit")
        self.assertEqual(report.results[1].verdict, Verdict.CONTRADICTED)
        self.assertGreaterEqual(report.results[1].conformal_upper, report.results[1].conformal_lower)

    def test_empty_evidence_corpus_fallback(self) -> None:
        report = run_audit_pipeline("System latency remained under 12 ms.", [], "empty")
        self.assertEqual(report.unsupported_count, 1)
        self.assertEqual(report.results[0].verdict, Verdict.UNSUPPORTED)


if __name__ == "__main__":
    unittest.main()