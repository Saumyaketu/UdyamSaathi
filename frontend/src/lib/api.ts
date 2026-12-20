import type {
  Flow1VoiceResponse,
  Flow2DocResponse,
  Flow3KhataResponse,
  HealthResponse,
  LedgerStateResponse,
} from "./types";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export function mediaUrl(path: string | null | undefined): string | null {
  if (!path) return null;
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${API_BASE_URL}${path}`;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE_URL}/api/health`, { cache: "no-store" });
  if (!res.ok) throw new Error("Backend API unreachable");
  return res.json();
}

export async function fetchLedgerState(): Promise<LedgerStateResponse> {
  const res = await fetch(`${API_BASE_URL}/api/ledger`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to load ledger");
  return res.json();
}

export async function resetLedgerState(): Promise<void> {
  const res = await fetch(`${API_BASE_URL}/api/ledger`, { method: "DELETE" });
  if (!res.ok) throw new Error("Failed to reset ledger");
}

export async function submitFlow1Voice(params: {
  language: string;
  text?: string;
  audioBlob?: Blob | null;
  history?: { sender: "user" | "assistant"; text: string }[];
  currentContext?: Record<string, unknown> | null;
}): Promise<Flow1VoiceResponse> {
  const formData = new FormData();
  formData.append("language", params.language);
  if (params.text) formData.append("text", params.text);
  if (params.audioBlob) {
    formData.append("audio", params.audioBlob, "voice_note.webm");
  }
  if (params.history?.length) {
    formData.append("history", JSON.stringify(params.history));
  }
  if (params.currentContext) {
    formData.append("current_context", JSON.stringify(params.currentContext));
  }
  const res = await fetch(`${API_BASE_URL}/api/flow1/voice-onboard`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Voice onboarding failed");
  }
  return res.json();
}

export async function submitFlow2Doc(params: {
  language: string;
  annualTurnoverInr: number;
  loanAmountInr: number;
  state: string;
  businessName?: string;
  notes?: string;
  documentFile?: File | null;
}): Promise<Flow2DocResponse> {
  const formData = new FormData();
  formData.append("language", params.language);
  formData.append("annual_turnover_inr", String(params.annualTurnoverInr));
  formData.append("loan_amount_inr", String(params.loanAmountInr));
  formData.append("state", params.state);
  if (params.businessName) formData.append("business_name", params.businessName);
  if (params.notes) formData.append("notes", params.notes);
  if (params.documentFile) formData.append("document", params.documentFile);

  const res = await fetch(`${API_BASE_URL}/api/flow2/doc-to-form`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Document analysis failed");
  }
  return res.json();
}

export async function submitFlow3Khata(params: {
  language: string;
  notes?: string;
  imageFile?: File | null;
}): Promise<Flow3KhataResponse> {
  const formData = new FormData();
  formData.append("language", params.language);
  if (params.notes) formData.append("notes", params.notes);
  if (params.imageFile) formData.append("image", params.imageFile);

  const res = await fetch(`${API_BASE_URL}/api/flow3/khata-catalog`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Khata extraction failed");
  }
  return res.json();
}
