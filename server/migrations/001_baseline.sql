-- ============================================================
-- 001_baseline.sql
-- pgvector, users, company_vault, tender_cache
-- Q1: zk_proof_hash stored — raw financials never hit server
-- Q9: tender_cache uses destructive upsert (free-tier optimized)
-- Q11: Supabase Auth handles users — this table extends the profile
-- ============================================================

-- Enable vector extension (idempotent)
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ── Users profile (extends Supabase auth.users) ──────────────────────────
CREATE TABLE IF NOT EXISTS public.users (
    id              UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email           TEXT NOT NULL UNIQUE,
    phone           TEXT,
    company_name    TEXT,
    role            TEXT NOT NULL DEFAULT 'contractor'
                        CHECK (role IN ('contractor', 'admin')),
    onboarded       BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_users_email ON public.users(email);

-- ── Company Vault ─────────────────────────────────────────────────────────
-- Q1: zk_proof_hash holds SHA-256 of snarkjs Groth16 proof JSON.
--     Raw financial figures are NEVER stored here.
DO $$ BEGIN
    CREATE TYPE verification_status_enum AS ENUM (
        'pending', 'gov_check_passed', 'gov_check_failed', 'zk_verified', 'fully_verified'
    );
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS public.company_vault (
    id                   UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id              UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    -- JSONB blob for GST, PAN, Udyam, bank details — flexible doc store
    credentials          JSONB NOT NULL DEFAULT '{}',
    verification_status  verification_status_enum NOT NULL DEFAULT 'pending',
    -- Q1: Only the proof hash lands here — never raw turnover/balance
    zk_proof_hash        TEXT,
    financial_verified   BOOLEAN NOT NULL DEFAULT FALSE,
    gov_verified         BOOLEAN NOT NULL DEFAULT FALSE,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_vault_user UNIQUE (user_id)
);

CREATE INDEX IF NOT EXISTS idx_vault_user_id   ON public.company_vault(user_id);
CREATE INDEX IF NOT EXISTS idx_vault_status     ON public.company_vault(verification_status);

-- ── Tender Cache ──────────────────────────────────────────────────────────
-- Q9: Destructive upsert — ON CONFLICT DO UPDATE rewrites the full row.
--     No soft-deletes, no version history. Optimizes Supabase free-tier row limits.
CREATE TABLE IF NOT EXISTS public.tender_cache (
    tender_id           TEXT PRIMARY KEY,
    title               TEXT NOT NULL,
    department          TEXT,
    category            TEXT,
    region              TEXT,
    estimated_value     NUMERIC,
    deadline            TIMESTAMPTZ,
    eligibility_rules   JSONB NOT NULL DEFAULT '{}',
    source_url          TEXT,
    raw_pdf_path        TEXT,    -- Supabase Storage path
    scraped_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
    -- expires_at is NOT stored — filter stale tenders with:
    -- WHERE scraped_at > NOW() - INTERVAL '72 hours'
    -- TIMESTAMPTZ + INTERVAL is non-immutable in PG; cannot use GENERATED ALWAYS AS
);

CREATE INDEX IF NOT EXISTS idx_tender_cache_deadline  ON public.tender_cache(deadline);
CREATE INDEX IF NOT EXISTS idx_tender_cache_category  ON public.tender_cache(category);
CREATE INDEX IF NOT EXISTS idx_tender_cache_region    ON public.tender_cache(region);

-- ── Auto-update trigger for updated_at ───────────────────────────────────
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON public.users
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TRIGGER trg_vault_updated_at
    BEFORE UPDATE ON public.company_vault
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- ── Row Level Security ────────────────────────────────────────────────────
-- IMPORTANT: RLS must be enabled + policies defined together.
-- Without policies, enabling RLS locks out ALL rows from anon/authenticated clients.

-- users: each user can only read/write their own profile row
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;

CREATE POLICY "users: own row select"
    ON public.users FOR SELECT
    USING (auth.uid() = id);

CREATE POLICY "users: own row insert"
    ON public.users FOR INSERT
    WITH CHECK (auth.uid() = id);

CREATE POLICY "users: own row update"
    ON public.users FOR UPDATE
    USING (auth.uid() = id)
    WITH CHECK (auth.uid() = id);

-- company_vault: strictly private — only the owning user can touch their vault
ALTER TABLE public.company_vault ENABLE ROW LEVEL SECURITY;

CREATE POLICY "vault: own vault select"
    ON public.company_vault FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "vault: own vault insert"
    ON public.company_vault FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "vault: own vault update"
    ON public.company_vault FOR UPDATE
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- tender_cache: any authenticated user can read; only service role can write
-- (the browser-use scraper runs with the service key)
ALTER TABLE public.tender_cache ENABLE ROW LEVEL SECURITY;

CREATE POLICY "tender_cache: authenticated read"
    ON public.tender_cache FOR SELECT
    USING (auth.role() = 'authenticated');

CREATE POLICY "tender_cache: service role write"
    ON public.tender_cache FOR ALL
    USING (auth.role() = 'service_role');
