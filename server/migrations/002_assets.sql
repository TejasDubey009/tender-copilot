-- ============================================================
-- 002_assets.sql
-- Q2: Relational core fields + JSONB params for dynamic machinery data
-- ============================================================

DO $$ BEGIN
    CREATE TYPE asset_status_enum AS ENUM (
        'active', 'idle', 'under_maintenance', 'decommissioned'
    );
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE asset_category_enum AS ENUM (
        'excavator', 'crane', 'concrete_mixer', 'compactor',
        'generator', 'dumper', 'grader', 'drilling_rig',
        'piling_machine', 'other'
    );
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS public.asset_inventory (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id       UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,

    -- ── Strict relational core (Q2-A) ───────────────────────────────────
    category         asset_category_enum NOT NULL,
    make             TEXT NOT NULL,
    model            TEXT,
    year_of_mfg      SMALLINT CHECK (year_of_mfg >= 1950 AND year_of_mfg <= 2100),

    -- Capacity as value + unit (e.g. 5 + 'ton', 10 + 'cum/hr')
    capacity_value   NUMERIC NOT NULL,
    capacity_unit    TEXT NOT NULL,

    -- Location: state + optional district (maps to Indian administrative divisions)
    location_state   TEXT NOT NULL,
    location_district TEXT,

    status           asset_status_enum NOT NULL DEFAULT 'active',

    -- ── Flexible JSONB extension (Q2-B) ──────────────────────────────────
    -- For hyper-specific dynamic fields:
    -- Excavators: {"bucket_size_cum": 1.2, "reach_m": 9.5, "engine_hp": 200}
    -- Cranes:     {"boom_length_m": 30, "lift_capacity_ton": 50, "type": "lattice"}
    -- Generators: {"kva": 500, "fuel_type": "diesel", "phase": 3}
    params           JSONB NOT NULL DEFAULT '{}',

    registered_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for common filter patterns
CREATE INDEX IF NOT EXISTS idx_asset_company     ON public.asset_inventory(company_id);
CREATE INDEX IF NOT EXISTS idx_asset_status      ON public.asset_inventory(status);
CREATE INDEX IF NOT EXISTS idx_asset_category    ON public.asset_inventory(category);
CREATE INDEX IF NOT EXISTS idx_asset_state       ON public.asset_inventory(location_state);

-- GIN index for JSONB parameter search
CREATE INDEX IF NOT EXISTS idx_asset_params_gin  ON public.asset_inventory USING GIN (params);

CREATE TRIGGER trg_asset_updated_at
    BEFORE UPDATE ON public.asset_inventory
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- ── Row Level Security ────────────────────────────────────────────────────
ALTER TABLE public.asset_inventory ENABLE ROW LEVEL SECURITY;

CREATE POLICY "asset_inventory: own assets select"
    ON public.asset_inventory FOR SELECT
    USING (auth.uid() = company_id);

CREATE POLICY "asset_inventory: own assets insert"
    ON public.asset_inventory FOR INSERT
    WITH CHECK (auth.uid() = company_id);

CREATE POLICY "asset_inventory: own assets update"
    ON public.asset_inventory FOR UPDATE
    USING (auth.uid() = company_id)
    WITH CHECK (auth.uid() = company_id);

CREATE POLICY "asset_inventory: own assets delete"
    ON public.asset_inventory FOR DELETE
    USING (auth.uid() = company_id);
