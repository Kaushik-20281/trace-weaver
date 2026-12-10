from __future__ import annotations

import threading
import time

from traceweaver.domain.models import AuditReport, AuditState, Role

_ALLOWED_TRANSITIONS: dict[AuditState, set[AuditState]] = {
    AuditState.FLAGGED: {AuditState.UNDER_REVIEW},
    AuditState.UNDER_REVIEW: {AuditState.APPROVED, AuditState.REJECTED},
    AuditState.APPROVED: set(),
    AuditState.REJECTED: set(),
}


class AuditStateStore:
    """Thread-safe FSM enforcing RBAC and valid audit sign-off transitions."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._states: dict[str, AuditState] = {}
        self._reports: dict[str, AuditReport] = {}
        self._audit_log: list[dict[str, object]] = []

    def register(self, report: AuditReport) -> AuditState:
        initial = (
            AuditState.APPROVED
            if (report.contradicted_count == 0 and report.unsupported_count == 0)
            else AuditState.FLAGGED
        )
        with self._lock:
            self._reports[report.report_id] = report
            self._states[report.report_id] = initial
            self._audit_log.append(
                {
                    "ts": round(time.time(), 2),
                    "report_id": report.report_id,
                    "actor": "system",
                    "state": initial.value,
                }
            )
        return initial

    def transition(
        self, report_id: str, target: AuditState, actor: str, role: Role
    ) -> tuple[int, str]:
        if role is Role.VIEWER:
            return 403, "Viewer role is read-only."
        if target in {AuditState.APPROVED, AuditState.REJECTED} and role is not Role.LEAD_REVIEWER:
            return 403, "Only lead_reviewer may approve or reject reports."

        with self._lock:
            current = self._states.get(report_id)
            if current is None:
                return 404, f"Report {report_id} not found."
            if target not in _ALLOWED_TRANSITIONS[current]:
                return 409, f"Invalid transition: {current.value} -> {target.value}"
            self._states[report_id] = target
            self._audit_log.append(
                {
                    "ts": round(time.time(), 2),
                    "report_id": report_id,
                    "actor": actor,
                    "state": target.value,
                }
            )
        return 200, target.value

    def get_state(self, report_id: str) -> AuditState | None:
        with self._lock:
            return self._states.get(report_id)

    def get_audit_log(self) -> list[dict[str, object]]:
        with self._lock:
            return list(self._audit_log[-100:])