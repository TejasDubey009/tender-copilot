-- ============================================================
-- 003_legal_corpus.sql
-- Q4: Hybrid graph-vector-relational schema
-- Q5: Dynamic 768/1024-dim — stored as vector(1024), 768-dim padded
-- Q6: Document-level processing — raw_text holds entire document
-- ============================================================

DO $$ BEGIN
    CREATE TYPE legal_entity_type_enum AS ENUM (
        'clause', 'act', 'entity', 'definition', 'exemption', 'penalty', 'procedure'
    );
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE corpus_source_enum AS ENUM (
        'GFR', 'GeM_MSME_Manual', 'CPWD_Guidelines', 'State_Circular',
        'CVC_Guidelines', 'Finance_Ministry_Order', 'Other'
    );
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- ── Legal Documents ────────────────────────────────────────────────────────
-- Q6: raw_text stores the entire document — no pre-chunking.
--     Gemini's context window digests it whole at ingestion time.
CREATE TABLE IF NOT EXISTS public.legal_corpus_documents (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title          TEXT NOT NULL,
    source_type    corpus_source_enum NOT NULL,
    year           SMALLINT,
    -- Full document text — document-level processing, not chunked (Q6)
    raw_text       TEXT NOT NULL,
    storage_path   TEXT,   -- Supabase Storage path for the original PDF
    ingested_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_legal_doc_title_source UNIQUE (title, source_type)
);

CREATE INDEX IF NOT EXISTS idx_legal_doc_source ON public.legal_corpus_documents(source_type);

-- ── Graph Nodes ───────────────────────────────────────────────────────────
-- Q4: Exact legal triplet nodes — each is a named legal entity
CREATE TABLE IF NOT EXISTS public.graph_nodes (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    doc_id       UUID NOT NULL REFERENCES public.legal_corpus_documents(id) ON DELETE CASCADE,
    label        TEXT NOT NULL,            -- e.g. "Exemption Clause 173", "Rule 204(2)"
    entity_type  legal_entity_type_enum NOT NULL,
    -- Flexible properties: {"section": "7.3", "act_year": 2017, "applies_to": ["MSME"]}
    properties   JSONB NOT NULL DEFAULT '{}'
);

-- Composite index for fast graph traversal by document + type
CREATE INDEX IF NOT EXISTS idx_node_doc_type ON public.graph_nodes(doc_id, entity_type);
CREATE INDEX IF NOT EXISTS idx_node_label    ON public.graph_nodes USING GIN (to_tsvector('english', label));

-- ── Graph Edges ───────────────────────────────────────────────────────────
-- Q4: Directed relations between legal nodes — builds the knowledge graph
CREATE TABLE IF NOT EXISTS public.graph_edges (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_node_id  UUID NOT NULL REFERENCES public.graph_nodes(id) ON DELETE CASCADE,
    target_node_id  UUID NOT NULL REFERENCES public.graph_nodes(id) ON DELETE CASCADE,
    -- Relation types: 'overrides', 'exempts', 'references', 'amends', 'applies_to', 'requires'
    relation_type   TEXT NOT NULL,
    weight          NUMERIC NOT NULL DEFAULT 1.0 CHECK (weight > 0),
    CONSTRAINT no_self_loop CHECK (source_node_id <> target_node_id)
);

CREATE INDEX IF NOT EXISTS idx_edge_source ON public.graph_edges(source_node_id);
CREATE INDEX IF NOT EXISTS idx_edge_target ON public.graph_edges(target_node_id);
CREATE INDEX IF NOT EXISTS idx_edge_relation ON public.graph_edges(relation_type);

-- ── Legal Embeddings ──────────────────────────────────────────────────────
-- Q5: Single vector(1024) column handles both:
--     - 1024-dim models: stored directly
--     - 768-dim models (Gemini text-embedding-004): zero-padded to 1024
--     This avoids schema duplication while supporting model switching.
CREATE TABLE IF NOT EXISTS public.legal_embeddings (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    doc_id      UUID NOT NULL REFERENCES public.legal_corpus_documents(id) ON DELETE CASCADE,
    -- node_id is nullable — embeddings can be doc-level or node-level
    node_id     UUID REFERENCES public.graph_nodes(id) ON DELETE CASCADE,
    model_name  TEXT NOT NULL DEFAULT 'gemini/text-embedding-004',
    -- 1024-dim unified column; 768-dim vectors are zero-padded at ingestion
    embedding   vector(1024) NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_embedding_doc_node UNIQUE (doc_id, node_id)
);

-- IVFFlat index for ANN search — cosine distance
-- Q5: Works for both 768-dim (padded) and 1024-dim embeddings
CREATE INDEX IF NOT EXISTS idx_legal_embedding_ivfflat
    ON public.legal_embeddings
    USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

CREATE INDEX IF NOT EXISTS idx_embedding_doc_id  ON public.legal_embeddings(doc_id);
CREATE INDEX IF NOT EXISTS idx_embedding_node_id ON public.legal_embeddings(node_id);

-- ── Row Level Security ────────────────────────────────────────────────────
-- Legal Corpus is read-only for users, written by backend services
ALTER TABLE public.legal_corpus_documents ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "legal_docs: authenticated read" ON public.legal_corpus_documents;
CREATE POLICY "legal_docs: authenticated read" ON public.legal_corpus_documents FOR SELECT USING (auth.role() = 'authenticated');
DROP POLICY IF EXISTS "legal_docs: service role write" ON public.legal_corpus_documents;
CREATE POLICY "legal_docs: service role write" ON public.legal_corpus_documents FOR ALL USING (auth.role() = 'service_role');

ALTER TABLE public.graph_nodes ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "graph_nodes: authenticated read" ON public.graph_nodes;
CREATE POLICY "graph_nodes: authenticated read" ON public.graph_nodes FOR SELECT USING (auth.role() = 'authenticated');
DROP POLICY IF EXISTS "graph_nodes: service role write" ON public.graph_nodes;
CREATE POLICY "graph_nodes: service role write" ON public.graph_nodes FOR ALL USING (auth.role() = 'service_role');

ALTER TABLE public.graph_edges ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "graph_edges: authenticated read" ON public.graph_edges;
CREATE POLICY "graph_edges: authenticated read" ON public.graph_edges FOR SELECT USING (auth.role() = 'authenticated');
DROP POLICY IF EXISTS "graph_edges: service role write" ON public.graph_edges;
CREATE POLICY "graph_edges: service role write" ON public.graph_edges FOR ALL USING (auth.role() = 'service_role');

ALTER TABLE public.legal_embeddings ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "legal_embeddings: authenticated read" ON public.legal_embeddings;
CREATE POLICY "legal_embeddings: authenticated read" ON public.legal_embeddings FOR SELECT USING (auth.role() = 'authenticated');
DROP POLICY IF EXISTS "legal_embeddings: service role write" ON public.legal_embeddings;
CREATE POLICY "legal_embeddings: service role write" ON public.legal_embeddings FOR ALL USING (auth.role() = 'service_role');
