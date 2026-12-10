from __future__ import annotations

import json
import sys
import threading
import unittest
from unittest.mock import patch

from traceweaver.__main__ import main
from traceweaver.api.server import TraceWeaverApp


class TestTraceWeaverSecurityAndConcurrency(unittest.TestCase):
    def test_public_endpoints_and_guards(self) -> None:
        app = TraceWeaverApp()
        st_ui, ctype, _ = app.handle_request("GET", "/")
        self.assertEqual(st_ui, 200)
        self.assertIn("text/html", ctype)

        st_hp, _, _ = app.handle_request("GET", "/api/health")
        self.assertEqual(st_hp, 200)

        st_404, _, _ = app.handle_request("GET", "/api/unknown")
        self.assertEqual(st_404, 404)

        st_413, _, _ = app.handle_request("POST", "/api/auth", b"x" * 1_100_000)
        self.assertEqual(st_413, 413)

        st_401, _, _ = app.handle_request(
            "POST",
            "/api/auth",
            json.dumps({"username": "lead-demo", "password": "wrong"}).encode(),
        )
        self.assertEqual(st_401, 401)
        with patch.object(sys, "argv", ["tw", "--cli"]):
            main()
        with patch.object(sys, "argv", ["tw", "--benchmark"]):
            main()

    def test_rbac_fsm_and_25_thread_concurrency(self) -> None:
        app = TraceWeaverApp()
        status, _, body = app.handle_request("GET", "/api/analyze?scenario=clinical_trial")
        self.assertEqual(status, 200)
        report_id = json.loads(body)["report_id"]

        aud_creds = json.dumps(
            {"username": "auditor-demo", "password": app.auth.demo_passwords["auditor-demo"]}
        ).encode()
        _, _, aud_body = app.handle_request("POST", "/api/auth", aud_creds)
        aud_token = json.loads(aud_body)["token"]

        lead_creds = json.dumps(
            {"username": "lead-demo", "password": app.auth.demo_passwords["lead-demo"]}
        ).encode()
        _, _, lead_body = app.handle_request("POST", "/api/auth", lead_creds)
        lead_token = json.loads(lead_body)["token"]

        st, _, _ = app.handle_request(
            "POST",
            "/api/transition",
            json.dumps({"report_id": report_id, "state": "UNDER_REVIEW"}).encode(),
            {"Authorization": f"Bearer {aud_token}"},
        )
        self.assertEqual(st, 200)

        st_forbidden, _, _ = app.handle_request(
            "POST",
            "/api/transition",
            json.dumps({"report_id": report_id, "state": "APPROVED"}).encode(),
            {"Authorization": f"Bearer {aud_token}"},
        )
        self.assertEqual(st_forbidden, 403)

        results: list[int] = []
        lock = threading.Lock()

        def worker() -> None:
            code, _, _ = app.handle_request(
                "POST",
                "/api/transition",
                json.dumps({"report_id": report_id, "state": "APPROVED"}).encode(),
                {"Authorization": f"Bearer {lead_token}"},
            )
            with lock:
                results.append(code)

        threads = [threading.Thread(target=worker) for _ in range(25)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(results.count(200), 1)
        self.assertEqual(results.count(409), 24)

        st_log, _, log_body = app.handle_request("GET", "/api/audit-log")
        self.assertEqual(st_log, 200)
        self.assertGreaterEqual(len(json.loads(log_body)), 3)


if __name__ == "__main__":
    unittest.main()