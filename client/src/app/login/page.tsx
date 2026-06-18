"use client";
/**
 * Q11: Magic Link login page — free-tier Supabase Email OTP.
 * No password, no SMS. User enters email → receives magic link → lands on /dashboard.
 */
import { useState } from "react";
import { signInWithMagicLink } from "@/lib/auth/supabase";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await signInWithMagicLink(email);
      setSent(true);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center",
                   background: "linear-gradient(135deg, #0f172a 0%, #1e293b 100%)" }}>
      <div style={{ background: "rgba(255,255,255,0.05)", backdropFilter: "blur(12px)",
                    border: "1px solid rgba(255,255,255,0.1)", borderRadius: 16,
                    padding: "2.5rem", width: 420, color: "#f8fafc" }}>
        <h1 style={{ fontSize: "1.75rem", fontWeight: 700, marginBottom: "0.5rem" }}>
          Tender Co-Pilot
        </h1>
        <p style={{ color: "#94a3b8", marginBottom: "2rem", fontSize: "0.95rem" }}>
          Enter your email to receive a secure sign-in link.
        </p>

        {sent ? (
          <div style={{ background: "rgba(34,197,94,0.1)", border: "1px solid rgba(34,197,94,0.3)",
                        borderRadius: 8, padding: "1rem", color: "#86efac" }}>
            ✅ Magic link sent! Check your inbox for <strong>{email}</strong>
          </div>
        ) : (
          <form onSubmit={handleSubmit}>
            <input
              id="email-input"
              type="email"
              required
              placeholder="you@company.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              style={{ width: "100%", padding: "0.75rem 1rem", background: "rgba(255,255,255,0.08)",
                       border: "1px solid rgba(255,255,255,0.15)", borderRadius: 8, color: "#f8fafc",
                       fontSize: "1rem", marginBottom: "1rem", boxSizing: "border-box" }}
            />
            {error && (
              <p style={{ color: "#f87171", marginBottom: "1rem", fontSize: "0.875rem" }}>{error}</p>
            )}
            <button
              id="magic-link-submit"
              type="submit"
              disabled={loading}
              style={{ width: "100%", padding: "0.75rem", background: "linear-gradient(135deg, #6366f1, #8b5cf6)",
                       border: "none", borderRadius: 8, color: "#fff", fontWeight: 600,
                       fontSize: "1rem", cursor: loading ? "not-allowed" : "pointer", opacity: loading ? 0.7 : 1 }}>
              {loading ? "Sending…" : "Send Magic Link →"}
            </button>
          </form>
        )}
      </div>
    </main>
  );
}
