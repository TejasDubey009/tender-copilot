-- ============================================================
-- 004_matchmaking.sql
-- Q7: Absolute complementarity rules (score >= 0.85 enforced)
-- Q8: Partial-blind — name/company hidden, metrics exposed in view
-- ============================================================

DO $$ BEGIN
    CREATE TYPE turnover_band_enum AS ENUM (
        'under_40L', '40L_to_1Cr', '1Cr_to_5Cr', '5Cr_to_25Cr', 'above_25Cr'
    );
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE match_status_enum AS ENUM (
        'proposed', 'awaiting_confirmation', 'locked', 'rejected', 'expired'
    );
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- ── Consortium Profiles ───────────────────────────────────────────────────
-- Q8: company_id is the sensitive field hidden from discovery view
CREATE TABLE IF NOT EXISTS public.consortium_profiles (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id          UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    -- Exposed in partial-blind view (Q8)
    turnover_band       turnover_band_enum NOT NULL,
    region              TEXT NOT NULL,        -- e.g. "Maharashtra", "All India"
    -- Tags arrays for gap/capability matching (Q7 complementarity engine input)
    asset_gap_tags      TEXT[] NOT NULL DEFAULT '{}',   -- what they LACK
    capability_tags     TEXT[] NOT NULL DEFAULT '{}',   -- what they OFFER
    -- Hidden from view until post-lock (Q8)
    identity_revealed   BOOLEAN NOT NULL DEFAULT FALSE,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_consortium_profile_company UNIQUE (company_id)
);

CREATE INDEX IF NOT EXISTS idx_consortium_active   ON public.consortium_profiles(is_active);
CREATE INDEX IF NOT EXISTS idx_consortium_region   ON public.consortium_profiles(region);
CREATE INDEX IF NOT EXISTS idx_consortium_tags_gin ON public.consortium_profiles USING GIN (capability_tags);

-- ── Consortium Matches ────────────────────────────────────────────────────
-- Q7: complementarity_score >= 0.85 CHECK enforces absolute rule at DB level
CREATE TABLE IF NOT EXISTS public.consortium_matches (
    id                    UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    profile_a_id          UUID NOT NULL REFERENCES public.consortium_profiles(id) ON DELETE CASCADE,
    profile_b_id          UUID NOT NULL REFERENCES public.consortium_profiles(id) ON DELETE CASCADE,
    -- Q7: Score enforced at constraint level — no soft rules
    complementarity_score NUMERIC NOT NULL
                            CHECK (complementarity_score >= 0.85 AND complementarity_score <= 1.0),
    match_status          match_status_enum NOT NULL DEFAULT 'proposed',
    proposed_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    locked_at             TIMESTAMPTZ,
    -- Q7: Absolute no self-match rule
    CONSTRAINT no_self_match    CHECK (profile_a_id <> profile_b_id)
);

-- Prevent duplicate match pairs (must be an index because expressions aren't allowed in UNIQUE constraints)
CREATE UNIQUE INDEX IF NOT EXISTS uq_match_pair_idx ON public.consortium_matches (
    LEAST(profile_a_id::TEXT, profile_b_id::TEXT),
    GREATEST(profile_a_id::TEXT, profile_b_id::TEXT)
);

CREATE INDEX IF NOT EXISTS idx_match_profile_a  ON public.consortium_matches(profile_a_id);
CREATE INDEX IF NOT EXISTS idx_match_profile_b  ON public.consortium_matches(profile_b_id);
CREATE INDEX IF NOT EXISTS idx_match_status     ON public.consortium_matches(match_status);

-- ── Partial-Blind Discovery View (Q8) ─────────────────────────────────────
-- Exposes: turnover_band, region, asset_gap_tags, capability_tags
-- Hides:   company_id, company_name (never in this view)
-- company_id is revealed only after match_status = 'locked' via application logic
CREATE OR REPLACE VIEW public.v_consortium_public AS
SELECT
    cp.id,
    cp.turnover_band,
    cp.region,
    cp.asset_gap_tags,
    cp.capability_tags,
    cp.is_active,
    cp.created_at
FROM public.consortium_profiles cp
WHERE cp.is_active = TRUE;

-- Lock trigger: set locked_at timestamp when status changes to 'locked'
CREATE OR REPLACE FUNCTION public.set_match_locked_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.match_status = 'locked' AND OLD.match_status <> 'locked' THEN
        NEW.locked_at = NOW();
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_match_locked_at
    BEFORE UPDATE ON public.consortium_matches
    FOR EACH ROW EXECUTE FUNCTION public.set_match_locked_at();

CREATE TRIGGER trg_consortium_updated_at
    BEFORE UPDATE ON public.consortium_profiles
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- ── Row Level Security ────────────────────────────────────────────────────
ALTER TABLE public.consortium_profiles ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "profiles: own profile select" ON public.consortium_profiles;
CREATE POLICY "profiles: own profile select"
    ON public.consortium_profiles FOR SELECT
    USING (auth.uid() = company_id);

DROP POLICY IF EXISTS "profiles: own profile insert" ON public.consortium_profiles;
CREATE POLICY "profiles: own profile insert"
    ON public.consortium_profiles FOR INSERT
    WITH CHECK (auth.uid() = company_id);

DROP POLICY IF EXISTS "profiles: own profile update" ON public.consortium_profiles;
CREATE POLICY "profiles: own profile update"
    ON public.consortium_profiles FOR UPDATE
    USING (auth.uid() = company_id)
    WITH CHECK (auth.uid() = company_id);

-- Also allow service_role to read all profiles (used by matchmaking view)
DROP POLICY IF EXISTS "profiles: service role select" ON public.consortium_profiles;
CREATE POLICY "profiles: service role select"
    ON public.consortium_profiles FOR SELECT
    USING (auth.role() = 'service_role');


ALTER TABLE public.consortium_matches ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "matches: participants select" ON public.consortium_matches;
CREATE POLICY "matches: participants select"
    ON public.consortium_matches FOR SELECT
    USING (
        auth.uid() IN (
            SELECT company_id FROM public.consortium_profiles WHERE id = profile_a_id OR id = profile_b_id
        )
    );

DROP POLICY IF EXISTS "matches: participants update" ON public.consortium_matches;
CREATE POLICY "matches: participants update"
    ON public.consortium_matches FOR UPDATE
    USING (
        auth.uid() IN (
            SELECT company_id FROM public.consortium_profiles WHERE id = profile_a_id OR id = profile_b_id
        )
    );

DROP POLICY IF EXISTS "matches: service role write" ON public.consortium_matches;
CREATE POLICY "matches: service role write"
    ON public.consortium_matches FOR ALL
    USING (auth.role() = 'service_role');
