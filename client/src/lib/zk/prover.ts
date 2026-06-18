/**
 * Q1: Hybrid Local-Vault ZK Proof Pipeline
 *
 * Flow:
 * 1. Fetch encrypted balance sheet PDF from Supabase Storage (user-scoped token)
 * 2. Parse turnover figure client-side using PDF.js (no server involvement)
 * 3. Generate snarkjs Groth16 proof: proves turnover >= threshold without revealing turnover
 * 4. Submit ONLY {proof, publicSignals} to /api/v1/vault/submit-zk-proof
 *
 * Raw financial figures NEVER leave the browser.
 */
import * as snarkjs from "snarkjs";
import { supabase } from "@/lib/auth/supabase";

// Circuit files — compiled with circom + snarkjs (placeholder paths for Phase 4)
const CIRCUIT_WASM = "/circuits/eligibility/eligibility.wasm";
const CIRCUIT_ZKEY = "/circuits/eligibility/eligibility_final.zkey";

// ── Step 1: Fetch encrypted PDF from Supabase Storage ────────────────────

export async function downloadBalanceSheet(storagePath: string): Promise<Blob> {
  const { data, error } = await supabase.storage
    .from("company-vault")
    .download(storagePath);

  if (error || !data) {
    throw new Error(`Failed to fetch balance sheet: ${error?.message}`);
  }

  return data;
}

// ── Step 2: Extract turnover from PDF client-side ─────────────────────────

export async function extractTurnover(pdfBlob: Blob): Promise<number> {
  /**
   * Uses PDF.js to parse the PDF entirely in-browser.
   * Looks for turnover figure using a simple regex on text content.
   * In production, a more robust extractor (coordinate-based) should be used.
   */
  const pdfjsLib = await import("pdfjs-dist");
  pdfjsLib.GlobalWorkerOptions.workerSrc = "/pdf.worker.min.js";

  const arrayBuffer = await pdfBlob.arrayBuffer();
  const pdf = await pdfjsLib.getDocument({ data: arrayBuffer }).promise;

  let fullText = "";
  for (let i = 1; i <= pdf.numPages; i++) {
    const page = await pdf.getPage(i);
    const content = await page.getTextContent();
    fullText += content.items.map((item: any) => item.str).join(" ");
  }

  // Pattern: "Total Turnover: ₹ 2,45,00,000" or "Turnover: 2.45 Crore"
  const match = fullText.match(/(?:total\s+)?turnover[:\s₹]+([0-9,. ]+(?:crore|lakh|cr|L)?)/i);
  if (!match) throw new Error("Could not extract turnover from balance sheet.");

  const raw = match[1].replace(/,/g, "").trim();
  return parseFloat(raw);
}

// ── Step 3: Generate ZK Proof ─────────────────────────────────────────────

export interface ZKProofResult {
  proof: object;
  publicSignals: string[];
}

/**
 * Generates a Groth16 zero-knowledge proof that `turnover >= thresholdLakh`.
 *
 * Circuit inputs (private):  { turnover }
 * Circuit inputs (public):   { threshold }
 * Public signal output:      1 (eligible) or 0 (not eligible)
 *
 * The proof mathematically guarantees the claim without revealing turnover.
 */
export async function generateEligibilityProof(
  turnover: number,
  thresholdLakh: number
): Promise<ZKProofResult> {
  const input = {
    turnover: Math.floor(turnover),       // Private witness
    threshold: Math.floor(thresholdLakh), // Public input
  };

  const { proof, publicSignals } = await snarkjs.groth16.fullProve(
    input,
    CIRCUIT_WASM,
    CIRCUIT_ZKEY
  );

  return { proof, publicSignals };
}

// ── Step 4: Submit proof hash to server ───────────────────────────────────

export async function submitProofToServer(
  proof: object,
  publicSignals: string[],
  thresholdLakh: number
): Promise<{ zk_proof_hash: string; financial_verified: boolean }> {
  const session = await supabase.auth.getSession();
  const token = session.data.session?.access_token;
  if (!token) throw new Error("Not authenticated.");

  const response = await fetch("/api/v1/vault/submit-zk-proof", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ proof, public_signals: publicSignals, eligibility_threshold_lakh: thresholdLakh }),
  });

  if (!response.ok) {
    const err = await response.json();
    throw new Error(err.detail || "Proof submission failed.");
  }

  return response.json();
}

// ── Full Pipeline ─────────────────────────────────────────────────────────

export async function runFullZKPipeline(
  storagePath: string,
  thresholdLakh: number
): Promise<{ zk_proof_hash: string; financial_verified: boolean }> {
  const blob = await downloadBalanceSheet(storagePath);
  const turnover = await extractTurnover(blob);
  const { proof, publicSignals } = await generateEligibilityProof(turnover, thresholdLakh);
  return submitProofToServer(proof, publicSignals, thresholdLakh);
}
