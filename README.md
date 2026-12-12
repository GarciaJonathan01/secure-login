# Secure Login

## Project Overview

Secure Login is an academic web application for credential-based sign-in, facial verification and administrative audit.

## Academic Context

The application was developed as a team project at Universidad de las Fuerzas Armadas ESPE. See the [original Secure Login project](https://github.com/Bryan-Quispe/Login_Seguro) and its contributors.

## Features and Technology Stack

- Next.js and React interface with camera capture, backed by FastAPI and PostgreSQL.
- Password sign-in, facial enrollment and verification, backup codes, separate administrator and auditor roles, and audit logs.
- OpenCV facial processing with optional checksum-verified YuNet and SFace ONNX models.

## Architecture and Security Controls

The browser calls the API over HTTP for local development. The API stores the user's password hash and facial representation in PostgreSQL. Sensitive administrative and recovery-code endpoints require a signed session that completed a second factor. Passwords are hashed with bcrypt and the JWT signing key must be supplied per environment. Audit recording uses the local database and does no IP geolocation lookups.

## Installation and Configuration

1. Use Python 3.11, PostgreSQL and Node.js 22. Create a fresh local database and apply back/database/init.sql followed by back/database/add_session_tracking.sql.
2. In back, copy .env.example to .env, configure your local database password and generate a random 32-byte hexadecimal JWT signing key. Install requirements.txt inside a virtual environment.
3. Explicitly provision privileged accounts from back with python -m app.provision admin USER EMAIL or python -m app.provision auditor USER EMAIL. Enter the password at the hidden prompt.
4. From back run python -m uvicorn app.main:app --host 127.0.0.1 --port 3000. From front run npm ci and npm run dev -- --port 3001.
5. Model setup, test boundaries and risk details are in the [Security Assessment](docs/security/ASSESSMENT.md).

## Testing

Use synthetic data and a dedicated local database. Run python -m pytest tests/unit in back with requirements-test.txt installed. Run npx jest --runInBand and npm run build in front.

## My Contributions

Jonathan García coordinated the team, offered technical guidance, helped make implementation decisions and defined activities. These are declared responsibilities. The original technical implementation is credited to the team. The subsequent portfolio hardening work was prepared with Codex assistance.

## Original Development Team

The original history records contributions by Bryan Roberto Quispe Romero (Bryan-Quispe) and Axel Herrera (AxelHerrera4). The portfolio also credits Jonathan García's declared coordination role. The original project and Git history are the sources for contributor attribution.

## Known Limitations

Facial matching and presentation-attack detection are experimental. Redistributing the code or model files requires authorization. Use only synthetic or separately authorized biometric samples. Do not use the academic demo with live identities or production systems.
