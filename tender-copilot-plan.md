# Architectural Master Plan: Tender Intelligence Co-Pilot (Elite Edition)

## 1. System Overview & Directives
You are operating as a Principal AI Architect and Lead Full-Stack Engineer. We are building an enterprise-grade, autonomous B2B SaaS platform for Indian MSME contractors. 

**Environmental Context:**
* **MCP Access:** You have verified access to `github` (repo management), `filesystem` (local SSD I/O), and `supabase` (live PostgreSQL database in ap-south-1).
* **Ponytail Rule is ACTIVE:** You must enforce standard libraries first, shortest working diffs, and zero unrequested abstractions. Do not write boilerplate if a library handles it.

**The Tech Stack:**
* **Frontend:** Next.js (App Router), TailwindCSS, shadcn/ui.
* **Backend:** FastAPI (Python 3.12).
* **Database & Auth:** Supabase (PostgreSQL, pgvector, Edge Functions, Supabase Storage).
* **AI Engine:** Google Gemini 2.5 Flash via official SDK.
* **Advanced Engine Modules (Pre-requisites):** 1. `browser-use` (Vision-Driven Scraper Control)
    2. `microsoft/graphrag` (Knowledge Graph Pipeline)
    3. `crewai` (Multi-Agent Swarm Framework)
    4. `snarkjs` (Client-side Cryptographic ZK-Proofs)

---

## 2. Execution Sequence: Phase-by-Phase

### Phase 1: Dependency Locking, Repo Setup & Foundations (Step 1)
**Objective:** Establish source control, install the 4 core AI/Crypto libraries, configure the database, and bind the webhooks.
1. **GitHub Setup:** Use the GitHub MCP to create a private remote repository named `tender-copilot` and link it to this local directory.
2. **Scaffold Directory Structures:** Create `/client` (Next.js) and `/server` (FastAPI) roots.
3. **Frontend Library Insertion:** Initialize `/client/package.json` and explicitly add `snarkjs` to the dependencies. Run `npm install` to lock it in.
4. **Backend Library Insertion:** Initialize `/server/requirements.txt`. Explicitly list and pin:
    * `browser-use`
    * `graphrag`
    * `crewai`
    * `fastapi`
    * `uvicorn`
    Run the terminal environment manager to create a virtual environment (`python -m venv venv`) and execute `pip install -r requirements.txt`.
5. **Database Baseline:** Connect to the Supabase MCP and run migrations to build the tables:
    * Tables: `users`, `company_vault` (JSONB for licenses), `tender_cache`.
    * Tables for GraphRAG: `legal_corpus_documents`, `graph_nodes`, `graph_edges`.
    * Enable `pgvector` extension.
6. **Webhook Entry:** Build the `/webhook/whatsapp` endpoint in FastAPI to handle handshake challenge tokens from Meta.
7. Commit and push: `chore: phase 1 baseline with core advanced engines locked`.

### Phase 2: The Web App & "Company Vault" (Step 2)
**Objective:** Build the UI for contractors to manage their digital assets.
1. Implement Supabase Auth (OTP/Magic Link via WhatsApp number, or standard email) in the Next.js `/client`.
2. Build the `Company Vault` dashboard using shadcn/ui forms, allowing users to upload GST, PAN, Udyam, and machinery details.
3. Build the "Zero-Type" Annexure generator: A Python service that takes a blank PDF, maps the `company_vault` JSON fields to the PDF fields, and returns a filled document.
4. Commit and push.

### Phase 3: Legal Corpus Ingestion, Vision Scraping & GraphRAG (Step 3)
**Objective:** Ingest the raw legal landscape of Indian procurement, scrape live tenders, and map their relationships.
1. **Legal Corpus Ingestion Pipeline:** * Create a storage bucket in Supabase called `compliance_reference_vault`.
    * Build an admin script/endpoint (`/api/v1/admin/ingest-law`) to upload and store Indian procurement manuals (General Financial Rules [GFR], GeM MSME exemption manuals, Central Public Works Department [CPWD] guidelines, and State amendment circulars).
    * Use Python to chunk these dense legal PDFs, feed them through `microsoft/graphrag` to extract legal entities (e.g., "Exemption Clause 173"), and store the interconnected nodes/edges natively inside your database.
2. **Vision Scraping:** Integrate `browser-use` in the FastAPI backend to visually navigate `eprocure.gov.in` and `gem.gov.in`. Write an agent script to extract tender PDFs autonomously.
3. **The Eligibility X-Ray Engine:** Build an endpoint that takes a scraped tender, compares its rules against the user's `company_vault`, and queries the GraphRAG Legal Corpus to discover legal loopholes, waivers, or workarounds the contractor qualifies for.
4. Commit and push.

### Phase 4: ZK-Matchmaker & Agent Swarms (Step 4)
**Objective:** Secure B2B pooling and automated bid drafting.
1. Implement `snarkjs` in the Next.js frontend to allow users to generate a Zero-Knowledge proof of their financial turnover without sending raw numbers to the backend.
2. Build the Complementary Gap Matchmaker logic using double-blind anonymity.
3. Implement `crewAI` in the backend. Create the `AuditorAgent`, `FinancialAgent`, and `WriterAgent`. When a user approves a bid, trigger the swarm to analyze historical L1 pricing, draft the technical cover letters, and assemble the final packet.
4. Run a final `/ponytail-review` audit across the entire codebase to strip out any bloated logic before final deployment.