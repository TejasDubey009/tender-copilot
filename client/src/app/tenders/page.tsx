"use client";
import { useState } from "react";

export default function TendersPage() {
  const [keyword, setKeyword] = useState("");
  const [loading, setLoading] = useState(false);
  const [tenders, setTenders] = useState<any[]>([]);
  const [analyzing, setAnalyzing] = useState<string | null>(null);

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await fetch("http://localhost:8000/api/v1/tenders/scrape", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ keyword }),
      });
      const data = await res.json();
      setTenders(data.tenders || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }

  async function handleAnalyze(tenderId: string) {
    setAnalyzing(tenderId);
    try {
      const res = await fetch("http://localhost:8000/api/v1/tenders/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tender_id: tenderId }),
      });
      const data = await res.json();
      alert(`Analysis Result:\nEligible: ${data.analysis.is_eligible}\nExemptions: ${data.analysis.applicable_exemptions}`);
    } catch (err) {
      console.error(err);
    } finally {
      setAnalyzing(null);
    }
  }

  return (
    <main style={{ minHeight: "100vh", background: "#0f172a", color: "#f8fafc", padding: "2rem" }}>
      <header style={{ marginBottom: "2rem", borderBottom: "1px solid rgba(255,255,255,0.1)", paddingBottom: "1rem" }}>
        <h1 style={{ fontSize: "1.5rem", fontWeight: 700 }}>Tender Search</h1>
        <p style={{ color: "#94a3b8", fontSize: "0.9rem" }}>Vision-driven autonomous scraping of eprocure.gov.in</p>
      </header>

      <div style={{ maxWidth: 800 }}>
        <form onSubmit={handleSearch} style={{ display: "flex", gap: "1rem", marginBottom: "2rem" }}>
          <input
            type="text"
            required
            placeholder="e.g., Construction, IT, Transport..."
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
            style={{ flex: 1, padding: "0.75rem 1rem", background: "rgba(255,255,255,0.08)",
                     border: "1px solid rgba(255,255,255,0.15)", borderRadius: 8, color: "#f8fafc", fontSize: "1rem" }}
          />
          <button
            type="submit"
            disabled={loading}
            style={{ padding: "0.75rem 2rem", background: "linear-gradient(135deg, #6366f1, #8b5cf6)",
                     border: "none", borderRadius: 8, color: "#fff", fontWeight: 600,
                     cursor: loading ? "not-allowed" : "pointer", opacity: loading ? 0.7 : 1 }}>
            {loading ? "Scraping..." : "Search"}
          </button>
        </form>

        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          {tenders.map((tender, i) => (
            <div key={i} style={{ background: "rgba(255,255,255,0.04)", border: "1px solid rgba(255,255,255,0.08)",
                                  borderRadius: 12, padding: "1.5rem" }}>
              <h3 style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: "0.5rem" }}>{tender.title}</h3>
              <p style={{ color: "#94a3b8", fontSize: "0.85rem", marginBottom: "1rem" }}>ID: {tender.tender_id} • Est. Value: {tender.value_estimate}</p>
              
              <div style={{ display: "flex", gap: "1rem" }}>
                <button
                  onClick={() => handleAnalyze(tender.tender_id)}
                  disabled={analyzing === tender.tender_id}
                  style={{ padding: "0.5rem 1rem", background: "rgba(34,197,94,0.1)", border: "1px solid rgba(34,197,94,0.3)",
                           borderRadius: 6, color: "#86efac", fontSize: "0.875rem", cursor: "pointer" }}>
                  {analyzing === tender.tender_id ? "Analyzing..." : "X-Ray Eligibility"}
                </button>
                {tender.pdf_url && (
                  <a href={tender.pdf_url} target="_blank" rel="noreferrer"
                     style={{ padding: "0.5rem 1rem", background: "rgba(255,255,255,0.1)", border: "1px solid rgba(255,255,255,0.2)",
                              borderRadius: 6, color: "#e2e8f0", fontSize: "0.875rem", textDecoration: "none" }}>
                    View PDF
                  </a>
                )}
              </div>
            </div>
          ))}
          {tenders.length === 0 && !loading && (
            <div style={{ padding: "2rem", textAlign: "center", color: "#64748b", border: "1px dashed rgba(255,255,255,0.1)", borderRadius: 12 }}>
              No tenders found. Enter a keyword to start scraping.
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
