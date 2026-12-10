from __future__ import annotations

import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from traceweaver.api.auth import AuthManager
from traceweaver.api.security import SECURITY_HEADERS, SlidingWindowRateLimiter
from traceweaver.api.state_store import AuditStateStore
from traceweaver.data.scenarios import SCENARIOS
from traceweaver.domain.models import AuditState, EvidenceDoc
from traceweaver.engine.pipeline import run_audit_pipeline
from traceweaver.web.dashboard import DASHBOARD_HTML


class TraceWeaverApp:
    def __init__(self) -> None:
        self.auth = AuthManager()
        self.store = AuditStateStore()
        self.limiter = SlidingWindowRateLimiter()

    def handle_request(
        self,
        method: str,
        raw_path: str,
        body: bytes = b"",
        headers: dict[str, str] | None = None,
        client_ip: str = "127.0.0.1",
    ) -> tuple[int, str, bytes]:
        if not self.limiter.allow(client_ip):
            return 429, "application/json", json.dumps({"error": "Rate limit exceeded"}).encode()
        if len(body) > 1_048_576:
            return 413, "application/json", json.dumps({"error": "Payload exceeds 1 MiB"}).encode()

        parsed = urlparse(raw_path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        hdrs = {k.lower(): v for k, v in (headers or {}).items()}

        if method == "GET" and path == "/":
            return 200, "text/html; charset=utf-8", DASHBOARD_HTML.encode("utf-8")

        if method == "GET" and path == "/api/health":
            return 200, "application/json", json.dumps({"status": "ok"}).encode()

        if method == "GET" and path == "/api/audit-log":
            return 200, "application/json", json.dumps(self.store.get_audit_log()).encode()

        if method == "GET" and path == "/api/analyze":
            sc_id = qs.get("scenario", ["clinical_trial"])[0]
            sc = SCENARIOS.get(sc_id, SCENARIOS["clinical_trial"])
            evidence: list[EvidenceDoc] = list(sc["evidence"])  # type: ignore[call-overload]
            report = run_audit_pipeline(str(sc["generated_text"]), evidence, scenario_id=sc_id)
            state = self.store.register(report)
            payload: dict[str, Any] = asdict(report)
            payload["state"] = state.value
            return 200, "application/json", json.dumps(payload).encode()

        if method == "POST" and path == "/api/auth":
            data = json.loads(body.decode("utf-8") or "{}")
            auth_res = self.auth.authenticate(
                str(data.get("username", "")), str(data.get("password", ""))
            )
            if auth_res is None:
                return 401, "application/json", json.dumps({"error": "Invalid credentials"}).encode()
            token, role = auth_res
            return (
                200,
                "application/json",
                json.dumps({"token": token, "role": role.value}).encode(),
            )

        if method == "POST" and path == "/api/transition":
            auth_hdr = hdrs.get("authorization", "")
            token = auth_hdr.removeprefix("Bearer ").strip()
            verified = self.auth.verify_token(token)
            if verified is None:
                return 401, "application/json", json.dumps({"error": "Unauthorized"}).encode()
            actor, role = verified
            data = json.loads(body.decode("utf-8") or "{}")
            try:
                target = AuditState(str(data.get("state", "")))
            except ValueError:
                return (
                    400,
                    "application/json",
                    json.dumps({"error": "Invalid target state"}).encode(),
                )
            code, msg = self.store.transition(str(data.get("report_id", "")), target, actor, role)
            return code, "application/json", json.dumps({"message": msg}).encode()

        return 404, "application/json", json.dumps({"error": "Not found"}).encode()


def serve(port: int = 8000) -> None:
    app = TraceWeaverApp()
    print("TraceWeaver Demo Operator Credentials:")
    for user, pwd in app.auth.demo_passwords.items():
        print(f"  {user}: {pwd}")
    print(f"Dashboard running at http://localhost:{port}")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            self._dispatch("GET", b"")

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            self._dispatch("POST", self.rfile.read(length))

        def _dispatch(self, method: str, body: bytes) -> None:
            status, ctype, out = app.handle_request(
                method, self.path, body, dict(self.headers), self.client_address[0]
            )
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            for k, v in SECURITY_HEADERS.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, format: str, *args: object) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.serve_forever()