# Secure Login security assessment

## Security Assessment

Scope covers the team main branch and the local portfolio edition. The original team built the authentication, facial matching and audit features. Jonathan García's declared role was coordination. Changes below were made during the later portfolio preparation with Codex assistance.

## Security Findings

| ID | Category and severity | Cause and impact | Portfolio remediation and files | Status |
| --- | --- | --- | --- | --- |
| SECRET-01 | Secret management, high | Historical configuration, opaque token and client-side device constants contained credential-like values. | Remove token.txt and back/.env from the portfolio tree and history, scrub known literal values, replace reusable defaults and require configuration in back/app/config/settings.py. Keep an audit copy offline. | Owner validation and rotation remain pending |
| AUTH-03 | Provisioning, high | Startup supplied known administrator and auditor passwords. | back/app/main.py omits automatic account creation. back/app/provision.py prompts for a password and stores a bcrypt hash through the existing repository. Unit tests cover provisioning, hashing and duplicate rejection. | Implemented |
| AUTH-04 | Authentication and session management, high | The browser stored the password and client secrets, and a password-stage JWT could be used before facial verification. Logout did not revoke the JWT. | The browser keeps only non-secret routing state in session storage. The API upgrades the existing expiring session after a second factor, checks the stored session digest, and clears only the matching session on logout. Privileged and backup-code endpoints require the completed stage. See back/app/presentation, back/app/application/use_cases/login_user.py and front/src/services/api.ts. Failed password attempts feed the existing lockout. | Browser token storage and enrollment assurance remain pending |
| PRIVACY-01 | Biometrics and audit privacy, high | The database persists facial representations, and audit previously sent IP information to public services. | Remove third-party lookups from back/app/infrastructure/services/audit_service.py. Test with synthetic inputs. Audit uses the peer IP provided by the server. No face templates or face images were identified in the retained repository content. | Database lifecycle and encryption controls remain pending |
| MODEL-01 | Artifact integrity, high | The optional security demo bundled a pickle of unverified provenance. A model loaded from disk needs an integrity check. | Remove the pickle package, caches, bundled models and generated reports from the portfolio history. Verify YuNet and SFace hashes in back/app/infrastructure/services/deepface_service.py before loading. | Implemented for local use of exact model files |
| DEP-01 | Dependencies, high | Affected dependencies included Next.js and multipart parsing. | front/package-lock.json records the updated build. back/requirements.txt includes patched application packages including FastAPI, PyJWT, python-multipart and python-dotenv. | See Security Testing |

## Remediation Summary

The working history is independent of the upstream remote. Track original commit identifiers and preserve contributor names. Secret revocation belongs to the authorized owner. The original repositories and ZIP snapshots were retained.

### Optional ONNX models

Use the upstream OpenCV Zoo YuNet 2023mar and SFace 2021dec model files only after reviewing each model's terms. Store them outside Git in back/models as face_detection_yunet.onnx and face_recognition_sface.onnx. The examined originals matched the OpenCV Zoo LFS SHA-256 pointers. The application checks those exact digests and can use its historical fallback when models are missing. The pickle demonstration is excluded.

- [YuNet upstream](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet)
- [SFace upstream](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface)

## Security Testing

Back-end tests use mock repositories and synthetic facial inputs. Front-end tests use Jest and compile through the normal Next.js build. Configure only a disposable local PostgreSQL database before integration tests. Treat presentation-attack detection, backup code concurrency and a complete browser camera flow as requiring independent validation.

## Known Limitations

Facial enrollment is part of the academic demonstration and is not an identity-proofing ceremony. The camera heuristics are not certified liveness detection. Store biometric templates only in an isolated database until encryption, retention and deletion policies are validated. The bearer cookie remains readable by client JavaScript. A deployment would need a reviewed HttpOnly session and CSRF design, browser and proxy controls, data handling approval, and rate limiting that works across multiple workers. The remaining original artifact rights and code redistribution require written confirmation.
