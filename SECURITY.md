# Security Policy

## Cryptographic & Access Controls
- **Authentication:** Credentials hashed via `PBKDF2-HMAC-SHA256` (100,000 iterations) with per-user 16-byte random salts; bearer tokens signed via `HMAC-SHA256` and verified with constant-time `hmac.compare_digest`.
- **RBAC & Audit FSM:** Enforces least-privilege transitions (`viewer` read-only, `auditor` can open review, `lead_reviewer` can approve/reject). Invalid state transitions return `409 Conflict`.
- **Abuse & XSS Protection:** Sliding-window per-IP rate limiting (`429`), `1 MiB` JSON payload cap (`413`), strict `Content-Security-Policy`, and `textContent`-only DOM rendering.

## Reporting a Vulnerability
Do not open public issues for security vulnerabilities. Report privately via GitHub Security Advisories.