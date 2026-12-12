-- Apply after init.sql and add_session_tracking.sql. Stop the old application first.
BEGIN;
ALTER TABLE users
    ADD COLUMN IF NOT EXISTS face_template_expires_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS backup_code_expires_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS backup_code_attempts INTEGER NOT NULL DEFAULT 0;

-- Legacy representations and recoverable codes are deliberately retired.
UPDATE users
SET face_encoding = NULL, face_registered = FALSE, active_session_token = NULL
WHERE face_encoding IS NOT NULL AND face_template_expires_at IS NULL;
UPDATE users
SET backup_code_hash = NULL, backup_code_encrypted = NULL, backup_code_attempts = 0
WHERE backup_code_encrypted IS NOT NULL
    OR (backup_code_hash IS NOT NULL AND backup_code_expires_at IS NULL);
COMMIT;
