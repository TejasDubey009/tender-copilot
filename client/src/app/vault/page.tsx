"use client";
/**
 * Q1: Company Vault — credential upload + client-side ZK proof generation.
 * Raw financials are processed entirely in-browser via prover.ts.
 * Only the SHA-256 proof hash reaches the server.
 */
import { useState, useEffect } from "react";
import { getSession, supabase } from "@/lib/auth/supabase";
import { runFullZKPipeline } from "@/lib/zk/prover";
import { useRouter } from "next/navigation";

export default function VaultPage() {
  const router = useRouter();
  const [token, setToken] = useState<string | null>(null);
  const [gstin, setGstin] = useState("");
  const [pan, setPan] = useState("");
  const [udyam, setUdyam] = useState("");
  const [uploading, setUploading] = useState(false);
  const [zkRunning, setZkRunning] = useState(false);
  const [proofHash, setProofHash] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getSession().then((s) => {
      if (!s) { router.replace("/login"); return; }
      setToken(s.access_token);
    });
  }, [router]);

  async function uploadCredentials() {
    if (!token) return;
    setUploading(true); setError(null);
    try {
      const res = await fetch("/api/v1/vault/upload-credentials", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ gstin, pan, udyam_number: udyam }),
      });
      if (!res.ok) throw new Error((await res.json()).detail);
      setStatus("✅ Credentials submitted. Gov verification in progress.");
    } catch (e: any) { setError(e.message); }
    finally { setUploading(false); }
  }

  async function runZKProof() {
    if (!token) return;
    setZkRunning(true); setError(null);
    try {
      // Q1: Balance sheet fetched from Supabase Storage, parsed locally
      const result = await runFullZKPipeline("balance-sheets/latest.pdf", 40);
      setProofHash(result.zk_proof_hash);
      setStatus("🔐 ZK Proof verified. Financial eligibility confirmed without revealing figures.");
    } catch (e: any) { setError(e.message); }
    finally { setZkRunning(false); }
  }

  return (
    <main style={{ minHeight: "100vh", background: "#0f172a", color: "#f8fafc", padding: "2rem" }}>
      <h1 style={{ fontSize: "1.75rem", fontWeight: 700, marginBottom: "0.5rem" }}>🔐 Company Vault</h1>
      <p style={{ color: "#94a3b8", marginBottom: "2rem" }}>
        Your credentials are stored securely. Financial verification uses Zero-Knowledge proofs — raw figures stay on your device.
      </p>

      <div style={{ maxWidth: 560, display: "flex", flexDirection: "column", gap: "1.5rem" }}>
        {[
          { label: "GSTIN", value: gstin, set: setGstin, id: "gstin-input", placeholder: "22AAAAA0000A1Z5" },
          { label: "PAN", value: pan, set: setPan, id: "pan-input", placeholder: "AAAAA0000A" },
          { label: "Udyam Number", value: udyam, set: setUdyam, id: "udyam-input", placeholder: "UDYAM-MH-00-0000000" },
        ].map((f) => (
          <div key={f.id}>
            <label style={{ display: "block", fontSize: "0.875rem", color: "#94a3b8", marginBottom: "0.4rem" }}>{f.label}</label>
            <input id={f.id} value={f.value} onChange={(e) => f.set(e.target.value)} placeholder={f.placeholder}
                   style={{ width: "100%", padding: "0.7rem 1rem", background: "rgba(255,255,255,0.06)",
                            border: "1px solid rgba(255,255,255,0.12)", borderRadius: 8, color: "#f8fafc",
                            fontSize: "0.95rem", boxSizing: "border-box" }} />
          </div>
        ))}

        <button id="upload-credentials-btn" onClick={uploadCredentials} disabled={uploading}
                style={{ padding: "0.8rem", background: "linear-gradient(135deg,#6366f1,#8b5cf6)",
                         border: "none", borderRadius: 8, color: "#fff", fontWeight: 600, cursor: "pointer" }}>
          {uploading ? "Submitting…" : "Submit Credentials for Gov Verification"}
        </button>

        <div style={{ borderTop: "1px solid rgba(255,255,255,0.1)", paddingTop: "1.5rem" }}>
          <h2 style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: "0.5rem" }}>Zero-Knowledge Financial Proof</h2>
          <p style={{ color: "#94a3b8", fontSize: "0.875rem", marginBottom: "1rem", lineHeight: 1.6 }}>
            Prove your turnover meets the eligibility threshold without sending any financial figures to our servers.
            Your balance sheet is read locally in your browser.
          </p>
          <button id="generate-zk-proof-btn" onClick={runZKProof} disabled={zkRunning}
                  style={{ padding: "0.8rem 1.5rem", background: "rgba(99,102,241,0.15)",
                           border: "1px solid rgba(99,102,241,0.4)", borderRadius: 8, color: "#a5b4fc",
                           fontWeight: 600, cursor: "pointer", fontSize: "0.95rem" }}>
            {zkRunning ? "Generating proof locally…" : "🔒 Generate ZK Eligibility Proof"}
          </button>
          {proofHash && (
            <div style={{ marginTop: "1rem", background: "rgba(34,197,94,0.08)",
                          border: "1px solid rgba(34,197,94,0.2)", borderRadius: 8, padding: "0.875rem",
                          fontSize: "0.8rem", color: "#86efac", wordBreak: "break-all" }}>
              <strong>Proof Hash:</strong> {proofHash}
            </div>
          )}
        </div>

        {status && <p style={{ color: "#86efac", fontSize: "0.875rem" }}>{status}</p>}
        {error && <p style={{ color: "#f87171", fontSize: "0.875rem" }}>⚠️ {error}</p>}
      </div>
    </main>
  );
}
