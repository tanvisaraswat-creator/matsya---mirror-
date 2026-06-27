-- Matsya Mirror Database Schema
-- Version: 001 - Initial Schema

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Users table
CREATE TABLE users (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email               VARCHAR(255) UNIQUE NOT NULL,
    full_name           VARCHAR(255),
    phone               VARCHAR(20),
    hashed_password     TEXT NOT NULL,
    profile_photo_url   TEXT,
    body_measurements   JSONB DEFAULT '{}',
    size_preferences    JSONB DEFAULT '{}',
    is_active           BOOLEAN DEFAULT TRUE,
    is_verified         BOOLEAN DEFAULT FALSE,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

-- Brands table
CREATE TABLE brands (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    brand_name      VARCHAR(255) NOT NULL,
    api_key_hash    TEXT UNIQUE,
    tier            VARCHAR(50) DEFAULT 'starter' CHECK (tier IN ('starter','growth','enterprise')),
    webhook_url     TEXT,
    monthly_quota   INTEGER DEFAULT 1000,
    used_quota      INTEGER DEFAULT 0,
    active          BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Garments table
CREATE TABLE garments (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    brand_id            UUID REFERENCES brands(id) ON DELETE CASCADE,
    name                VARCHAR(255) NOT NULL,
    description         TEXT,
    category            VARCHAR(100) CHECK (category IN (
                            'saree','lehenga','kurti','anarkali','sharara',
                            'gown','salwar_kameez','kurta_set','sherwani','other'
                        )),
    garment_image_url   TEXT NOT NULL,
    mask_image_url      TEXT,
    thumbnail_url       TEXT,
    fabric_metadata     JSONB DEFAULT '{}',
    available_sizes     TEXT[] DEFAULT '{}',
    price               DECIMAL(10,2),
    currency            VARCHAR(3) DEFAULT 'INR',
    in_stock            BOOLEAN DEFAULT TRUE,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- Try-on sessions table
CREATE TABLE tryon_sessions (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id             UUID REFERENCES users(id) ON DELETE CASCADE,
    user_image_url      TEXT NOT NULL,
    quality_score       DECIMAL(3,2),
    quality_details     JSONB DEFAULT '{}',
    status              VARCHAR(50) DEFAULT 'active' CHECK (status IN ('active','expired','deleted')),
    expires_at          TIMESTAMPTZ DEFAULT (NOW() + INTERVAL '24 hours'),
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- AI jobs table
CREATE TABLE ai_jobs (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id          UUID REFERENCES tryon_sessions(id) ON DELETE CASCADE,
    garment_id          UUID REFERENCES garments(id),
    user_id             UUID REFERENCES users(id),
    job_type            VARCHAR(50) DEFAULT 'tryon' CHECK (job_type IN ('tryon','animation','enhancement')),
    status              VARCHAR(50) DEFAULT 'queued' CHECK (status IN ('queued','processing','completed','failed')),
    priority            INTEGER DEFAULT 5,
    result_image_url    TEXT,
    animation_url       TEXT,
    gpu_instance        VARCHAR(100),
    inference_time_ms   INTEGER,
    pipeline_config     JSONB DEFAULT '{}',
    performance_metrics JSONB DEFAULT '{}',
    error_log           TEXT,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    completed_at        TIMESTAMPTZ
);

-- Wardrobes table
CREATE TABLE wardrobes (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID REFERENCES users(id) ON DELETE CASCADE,
    session_id      UUID REFERENCES tryon_sessions(id),
    job_id          UUID REFERENCES ai_jobs(id),
    collection_name VARCHAR(255) DEFAULT 'My Wardrobe',
    notes           TEXT,
    is_favourite    BOOLEAN DEFAULT FALSE,
    occasion_tags   TEXT[] DEFAULT '{}',
    shared          BOOLEAN DEFAULT FALSE,
    saved_at        TIMESTAMPTZ DEFAULT NOW()
);

-- Recommendations table
CREATE TABLE recommendations (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id             UUID REFERENCES users(id) ON DELETE CASCADE,
    garment_id          UUID REFERENCES garments(id),
    score               DECIMAL(4,3),
    reasoning           JSONB DEFAULT '{}',
    occasion            VARCHAR(100),
    algorithm_version   VARCHAR(20),
    shown               BOOLEAN DEFAULT FALSE,
    clicked             BOOLEAN DEFAULT FALSE,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- ── INDEXES ──
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_sessions_user ON tryon_sessions(user_id, created_at DESC);
CREATE INDEX idx_jobs_status ON ai_jobs(status, created_at) WHERE status IN ('queued','processing');
CREATE INDEX idx_jobs_user ON ai_jobs(user_id, created_at DESC);
CREATE INDEX idx_garments_category ON garments(category, brand_id);
CREATE INDEX idx_wardrobe_user ON wardrobes(user_id, saved_at DESC);
CREATE INDEX idx_recommendations_user ON recommendations(user_id, score DESC);

-- ── AUTO-UPDATE updated_at ──
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$ BEGIN NEW.updated_at = NOW(); RETURN NEW; END; $$ LANGUAGE plpgsql;
CREATE TRIGGER users_updated_at BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ── COMMENTS ──
COMMENT ON TABLE tryon_sessions IS 'Virtual try-on sessions. User images auto-purged after 24h unless saved.';
COMMENT ON TABLE ai_jobs IS 'AI inference jobs tracking. Monitor inference_time_ms for GPU performance.';
COMMENT ON COLUMN users.body_measurements IS 'JSON: {height_cm, weight_kg, chest_cm, waist_cm, hip_cm, inseam_cm}';
