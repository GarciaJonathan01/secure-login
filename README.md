# Secure Login

## Project Overview

Secure Login is an academic web application for password sign-in, facial verification, single-use backup codes, and administrative audit.

## Academic Context

The team developed the [original project](https://github.com/Bryan-Quispe/Login_Seguro) at Universidad de las Fuerzas Armadas ESPE. The application demonstrates authentication and privacy controls with synthetic data.

## Features

- Two-stage sign-in, account lockout, and session revocation.
- Facial enrollment and matching, template deletion, and expiring backup codes.
- Separate administrator and auditor roles with local audit records.

## Technology Stack

Next.js, React, and TypeScript provide the browser interface. FastAPI, PostgreSQL, bcrypt, PyJWT, and OpenCV provide the backend. The application encrypts retained biometric representations using Fernet.

## Architecture

Next.js routes /api requests to FastAPI on the server side so the browser uses one origin. FastAPI issues and revokes session cookies. PostgreSQL stores the session binding, password and backup code hashes, authenticated ciphertext for active templates, and audit metadata.

## Security Controls

Session cookies are HttpOnly, host-only, and SameSite=Strict. HTTPS uses a Secure cookie with the __Host- prefix. Mutating API requests must provide the configured Origin. Completing a second factor upgrades the session without extending its lifetime. Backup codes are delivered once, expire, and are consumed by an atomic database update. Facial templates are encrypted with a separate account-bound key and become unreadable by application lookups after expiry. Audit messages omit facial representations and camera images.

## Getting Started

Use Python 3.11, Node.js 22, and PostgreSQL 18. Create an empty local PostgreSQL database. Apply the following files in order with psql connected to that database:

1. back/database/init.sql
2. back/database/add_session_tracking.sql
3. back/database/phase3_security.sql

The phase 3 migration deliberately removes legacy plaintext templates and recoverable codes from an existing installation. Affected users need to enroll again. For an existing database, stop the old application and plan the migration before execution.

From back, create and activate a Python virtual environment. Install requirements.txt and copy .env.example to .env. Fill in your local database password. Run python -c "import secrets; print(secrets.token_hex(32))" twice and assign independent values to JWT_SECRET_KEY and BIOMETRIC_KEY. Leave FRONTEND_ORIGIN set to http://localhost:3001 for the loopback example. Local HTTP is limited to loopback. Use a configured HTTPS origin for TLS termination.

    python -m pip install -r requirements.txt
    python -m app.provision admin local-admin local-admin@example.invalid
    python -m uvicorn app.main:app --host 127.0.0.1 --port 3000

Provision the auditor separately with the auditor role if needed. Use synthetic profile details. In a separate terminal from front:

    npm ci
    npm run dev -- --port 3001

Open http://localhost:3001. For a different backend address, set SECURE_LOGIN_BACKEND_URL for Next.js. The browser still uses first-party paths. Optional verified models and their terms are documented in the security assessment.

## Testing

Run python -m pytest tests/unit from back with requirements-test.txt installed. Run npx jest --runInBand and npm run build from front. The PostgreSQL cookie, recovery, and template regressions require the dedicated database and configuration described in the [Security Assessment](docs/security/ASSESSMENT.md).

## Security Assessment

The [Security Assessment](docs/security/ASSESSMENT.md) explains the historical findings, local corrections, regression tests, data retention, and publication constraints.

## My Contributions

I coordinated the team, provided technical guidance, helped make implementation decisions, and defined project activities. These are my declared responsibilities. The team owns the attribution for the original technical implementation. The later security changes and validation were prepared with Codex assistance.

## Original Development Team

The original Git history records technical contributions by Bryan Roberto Quispe Romero (Bryan-Quispe) and AxelHerrera4. This portfolio edition also credits Jonathan García's coordination role. The original project is linked above.

## Known Limitations

Enrollment is an academic demonstration. Facial matching and anti-spoofing heuristics have no independent validation. The tests use synthetic inputs or a camera stub. Production deployment would require review of identity proofing, key management, TLS and trusted proxies, distributed rate limits, encrypted backups, and biometric lifecycle policies. Redistribution permission for the academic code remains pending. See [third-party notices](THIRD_PARTY_NOTICES.md).
