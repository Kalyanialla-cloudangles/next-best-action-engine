-- ============================================================
-- NBA Banking Workspace — Authentication Tables Migration
-- Run this ONCE against PostgreSQL to create auth tables.
-- The users table is already created by SQLAlchemy models.
-- This script adds auth-specific tables and ensures users has
-- all required columns.
-- ============================================================

-- Ensure users table has all required columns (additive only)
ALTER TABLE users ADD COLUMN IF NOT EXISTS employee_id VARCHAR(50);
ALTER TABLE users ADD COLUMN IF NOT EXISTS department  VARCHAR(100);
ALTER TABLE users ADD COLUMN IF NOT EXISTS status      VARCHAR(20) DEFAULT 'active';
ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login  TIMESTAMP WITH TIME ZONE;

-- refresh_tokens table
CREATE TABLE IF NOT EXISTS refresh_tokens (
    id          BIGSERIAL PRIMARY KEY,
    user_id     BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token       TEXT   NOT NULL UNIQUE,
    expires_at  TIMESTAMP WITH TIME ZONE NOT NULL,
    revoked     BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_user_id ON refresh_tokens(user_id);
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_token   ON refresh_tokens(token);

-- login_history table
CREATE TABLE IF NOT EXISTS login_history (
    id           BIGSERIAL PRIMARY KEY,
    user_id      BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    login_time   TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    logout_time  TIMESTAMP WITH TIME ZONE,
    ip_address   VARCHAR(64),
    browser      VARCHAR(255),
    device       VARCHAR(255),
    status       VARCHAR(30) DEFAULT 'success'
);
CREATE INDEX IF NOT EXISTS idx_login_history_user_id ON login_history(user_id);

-- Default admin user (safe — only inserts if email not taken)
-- Password: Admin@123 (bcrypt hash generated at application start via seed)
INSERT INTO users (full_name, email, password_hash, role, status)
SELECT 'Admin User', 'admin@nbabanking.com', '$2b$12$placeholder_run_seed_script', 'ADMIN', 'active'
WHERE NOT EXISTS (SELECT 1 FROM users WHERE email = 'admin@nbabanking.com');
