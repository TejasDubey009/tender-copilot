"use client";
import { useEffect, useState } from "react";
import { getSession, signOut } from "@/lib/auth/supabase";
import { useRouter } from "next/navigation";

export default function DashboardPage() {
  const router = useRouter();
  const [userEmail, setUserEmail] = useState<string | null>(null);

  useEffect(() => {
    getSession().then((session) => {
      if (!session) { router.replace("/login"); return; }
      setUserEmail(session.user.email ?? null);
    });
  }, [router]);

  if (!userEmail) return null;

  return (
    <main style={{ minHeight: "100vh", background: "#0f172a", color: "#f8fafc", padding: "2rem" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center",
                       borderBottom: "1px solid rgba(255,255,255,0.1)", paddingBottom: "1rem", marginBottom: "2rem" }}>
        <h1 style={{ fontSize: "1.5rem", fontWeight: 700 }}>Tender Co-Pilot</h1>
        <div style={{ display: "flex", alignItems: "center", gap: "1rem" }}>
          <span style={{ color: "#94a3b8", fontSize: "0.9rem" }}>{userEmail}</span>
          <button id="sign-out-btn" onClick={() => signOut().then(() => router.replace("/login"))}
                  style={{ padding: "0.4rem 1rem", background: "rgba(239,68,68,0.1)",
                           border: "1px solid rgba(239,68,68,0.3)", borderRadius: 6, color: "#f87171",
                           cursor: "pointer", fontSize: "0.875rem" }}>
            Sign Out
          </button>
        </div>
      </header>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: "1.5rem" }}>
        {[
          { title: "Company Vault", desc: "Upload GST, PAN, Udyam & generate ZK proof", href: "/vault", icon: "🔐" },
          { title: "Asset Inventory", desc: "Track machinery with capacity & location data", href: "/assets", icon: "🏗️" },
          { title: "Tender Search", desc: "Discover and analyse government tenders", href: "/tenders", icon: "📋" },
          { title: "Consortium Match", desc: "Find complementary MSME partners", href: "/matchmaking", icon: "🤝" },
        ].map((card) => (
          <a key={card.href} href={card.href}
             style={{ background: "rgba(255,255,255,0.04)", border: "1px solid rgba(255,255,255,0.08)",
                      borderRadius: 12, padding: "1.5rem", textDecoration: "none", color: "inherit",
                      transition: "border-color 0.2s", display: "block" }}
             onMouseEnter={(e) => (e.currentTarget.style.borderColor = "rgba(99,102,241,0.5)")}
             onMouseLeave={(e) => (e.currentTarget.style.borderColor = "rgba(255,255,255,0.08)")}>
            <div style={{ fontSize: "2rem", marginBottom: "0.75rem" }}>{card.icon}</div>
            <h2 style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: "0.4rem" }}>{card.title}</h2>
            <p style={{ color: "#94a3b8", fontSize: "0.875rem", lineHeight: 1.5 }}>{card.desc}</p>
          </a>
        ))}
      </div>
    </main>
  );
}
