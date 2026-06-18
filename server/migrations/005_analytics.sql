-- ============================================================
-- 005_analytics.sql
-- Q12: Fully structured relational competitor analytics
--      Row-per-bid design for precise aggregation queries
-- ============================================================

CREATE TABLE IF NOT EXISTS public.bid_analytics (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tender_id       TEXT NOT NULL REFERENCES public.tender_cache(tender_id) ON DELETE CASCADE,

    -- ── Competitor bid data (structured — Q12) ───────────────────────────
    vendor_name     TEXT NOT NULL,
    l1_price        NUMERIC NOT NULL,     -- Lowest bid (winner)
    l2_price        NUMERIC,              -- Second lowest
    our_price       NUMERIC,              -- Our submitted bid (NULL if not bid)

    -- Computed column: how far our bid was from L1, in percent
    bid_delta_pct   NUMERIC GENERATED ALWAYS AS (
                        CASE
                            WHEN our_price IS NOT NULL AND l1_price > 0
                            THEN ROUND(((our_price - l1_price) / l1_price) * 100, 2)
                            ELSE NULL
                        END
                    ) STORED,

    -- ── Dimensional columns for aggregation queries ───────────────────────
    category        TEXT NOT NULL,
    department      TEXT NOT NULL,
    region          TEXT NOT NULL,
    award_date      DATE NOT NULL,

    -- Source of this data (scraped portal, manual entry, etc.)
    data_source     TEXT NOT NULL DEFAULT 'scraper',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for common aggregation patterns (Q12)
CREATE INDEX IF NOT EXISTS idx_analytics_tender_id   ON public.bid_analytics(tender_id);
CREATE INDEX IF NOT EXISTS idx_analytics_category    ON public.bid_analytics(category);
CREATE INDEX IF NOT EXISTS idx_analytics_award_date  ON public.bid_analytics(award_date);
CREATE INDEX IF NOT EXISTS idx_analytics_region      ON public.bid_analytics(region);
CREATE INDEX IF NOT EXISTS idx_analytics_department  ON public.bid_analytics(department);

-- Composite for L1 price trend queries by category+region over time
CREATE INDEX IF NOT EXISTS idx_analytics_trend
    ON public.bid_analytics(category, region, award_date);

-- ── Row Level Security ────────────────────────────────────────────────────
ALTER TABLE public.bid_analytics ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "bid_analytics: authenticated read" ON public.bid_analytics;
CREATE POLICY "bid_analytics: authenticated read"
    ON public.bid_analytics FOR SELECT
    USING (auth.role() = 'authenticated');

DROP POLICY IF EXISTS "bid_analytics: service role write" ON public.bid_analytics;
CREATE POLICY "bid_analytics: service role write"
    ON public.bid_analytics FOR ALL
    USING (auth.role() = 'service_role');
