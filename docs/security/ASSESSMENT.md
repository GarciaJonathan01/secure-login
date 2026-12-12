# Secure Login security assessment

## Security Assessment

The original team implemented the academic authentication, facial verification and audit features. Jonathan García's declared role was coordination and technical guidance. The remediation and validation below were completed later for the portfolio with Codex assistance.

## Security Findings

| ID | Category and severity | Original risk | Remediation, files and validation |
| --- | --- | --- | --- |
| SECRET-01 | Secret management, high | Historical configuration, an opaque token file and client-side device constants exposed credential-like data. | Removed the files and values from the candidate history. back/app/config/settings.py requires separate environment keys. The owner must identify and rotate any real historical credential still in use. |
| AUTH-03 | Initial provisioning, high | Known privileged credentials could be created at startup. | back/app/provision.py prompts for a password and persists bcrypt hashes. Application startup does not create privileged accounts. Synthetic provisioning and duplicate rejection have tests. |
| AUTH-04 | Session security and CSRF, high | Credentials were accessible from JavaScript, a password-stage session could reach privileged routes, and logout needed server revocation. | session_cookie.py controls cookie attributes. main.py checks exact Origin for mutating API calls and disables caching on API responses. auth_middleware.py checks expiry and server-side binding. The frontend consumes public session metadata only. PostgreSQL route tests check pending and completed stages, expiry and revocation. |
| AUTH-05 | Recovery-code replay, high | Two requests could accept the same code, and the code could be recovered from reversible storage. | backup_code_service.py generates a random code and stores only its bcrypt hash through a dedicated repository operation. Consumption is a single conditional update with deadline, maximum attempts and generation checks. PostgreSQL tests cover races, rotation, expiry, revocation and attempts. |
| PRIVACY-01 | Biometric storage, high | Stored vectors were readable from the database and lacked an enforced retention window. | biometric_cipher.py encrypts and authenticates account-bound templates using a separate key. The phase 3 SQL migration retires legacy values. A verified account can delete its template, codes and session, and the operator can purge expired templates. Synthetic PostgreSQL tests check ciphertext, account binding, expiry, purge and delete. |
| MODEL-01 | Model provenance, high | The old auxiliary demo included a pickle with unverified origin. | The pickle and bundled model files were excluded. The optional YuNet and SFace ONNX files were matched against the upstream hashes. The backend checks those digests before loading. No pickle was loaded. |
| DEP-01 | Dependency supply chain, medium to high | Application dependencies and the Jest/Glob development chain were covered by advisories. | The npm lockfile records Jest and jsdom 30.5.2, Glob 14.0.8 and a scoped Minimatch 11.0.10 override for test-exclude. Reproduce with npm ci and audit production and development trees separately. Python packages were installed in a fresh environment and checked as an installed tree. |

## Remediation Summary

Use an independent per-environment signing key and biometric encryption key. A completed second factor upgrades the cookie without extending its deadline. Backups are shown once and a new code replaces the previous generation. The default recovery code validity is 30 days and the default maximum is five failed attempts. This count persists in PostgreSQL.

The default biometric retention is 30 days. Queries reject expired records during normal authentication. Run python -m app.purge_biometrics from back under an operator-controlled schedule to physically clear expired values. Self-service deletion is available to a verified account and revokes its session and backup code. For an existing installation, schedule maintenance for the phase 3 SQL migration and the required re-enrollment. Keeping, rotating or retiring biometric keys requires an operational plan.

Audit recording uses only local metadata. Camera payloads and vectors are excluded from the audit records exercised by the tests. No IP geolocation or other outbound enrichment service is configured.

Optional model files must come from the upstream sources and match the hardcoded digests. Add them locally under back/models as face_detection_yunet.onnx and face_recognition_sface.onnx after reviewing the upstream terms. The bundled candidate history excludes these files. [YuNet, MIT](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) · [SFace, Apache-2.0](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface)

## Security Testing

From back, use Python 3.11 and run python -m pytest tests/unit after installing requirements.txt and requirements-test.txt. To run the PostgreSQL regressions, connect to a disposable loopback database named login_portfolio_test, apply all three SQL files listed in the README, set LOGIN_PORTFOLIO_INTEGRATION=1 and run python -m pytest tests/integration/test_portfolio_sessions.py tests/integration/test_api_routes.py. Use only synthetic identities and fresh keys for these runs.

From front, use Node.js 22, npm ci, npx jest --runInBand, and npm run build. Verify both npm audit and npm audit --omit=dev. Review audit matches before disclosing evidence.

### Validation recorded for this edition

- A fresh Python 3.11.9 environment passed pip check and **213 unit tests**. The two warnings concern intentionally short signing values in older unit fixtures.
- **30 API and security integration tests passed** on disposable PostgreSQL 18, including concurrent code redemption, expiry and revocation, cookie stages, and synthetic biometric lifecycle checks.
- A Git-exported frontend installed with npm ci under Node.js 22.24.0. **31 Jest tests passed** and the Next.js build completed. A real loopback HTTP smoke test through Next.js confirmed first-party cookie relay, rejection before the second factor, Origin checks and logout.
- npm audit returned no advisories in the examined development or production tree. The installed Python package audit reported no matching known advisories. No remote workflow ran.

## Known Limitations

Identity proofing at first enrollment, liveness and real camera behavior require separate validation. There is no independent biometric evaluation. At-rest encryption does not protect a running service after key compromise. TTL limits database lookups but does not erase data from backups. Operator backup, deletion, retention, consent and key-rotation procedures must be validated independently. Account rate limiting across multiple workers needs shared state. Any production deployment needs TLS, trusted proxy configuration, and operational security review.

A license for Next.js, OpenCV or individual assets does not authorize redistribution of the shared academic project. Obtain written project authorization before publication.
