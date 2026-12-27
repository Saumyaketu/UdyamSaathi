import type {
  CatalogProduct,
  DraftType,
  Flow1VoiceResponse,
  Flow2DocResponse,
  Flow3KhataResponse,
  HealthResponse,
  LedgerEntry,
  LedgerMutationResponse,
  LedgerStateResponse,
  MessageDraftResponse,
} from "./types";

function audioFilenameFromMime(mimeType: string | undefined): string {
  const base = (mimeType || "audio/webm").split(";")[0].trim().toLowerCase();
  if (base === "audio/mp4" || base === "audio/x-m4a" || base === "video/mp4") {
    return "voice_note.m4a";
  }
  if (base === "audio/ogg" || base === "audio/opus") {
    return "voice_note.ogg";
  }
  if (base === "audio/wav" || base === "audio/x-wav") {
    return "voice_note.wav";
  }
  return "voice_note.webm";
}

export function ledgerCsvExportUrl(): string {
  return `${API_BASE_URL}/api/ledger/export.csv`;
}

export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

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

export async function updateLedgerEntry(
  entryId: number,
  updates: Partial<Pick<LedgerEntry, "item_name" | "category" | "quantity" | "unit" | "amount_inr" | "entry_date">>
): Promise<LedgerMutationResponse> {
  const res = await fetch(`${API_BASE_URL}/api/ledger/${entryId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(updates),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to update ledger row");
  }
  return res.json();
}

export async function deleteLedgerEntry(entryId: number): Promise<LedgerMutationResponse> {
  const res = await fetch(`${API_BASE_URL}/api/ledger/${entryId}`, {
    method: "DELETE",
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to delete ledger row");
  }
  return res.json();
}

export async function regenerateCatalogCard(
  productId: number,
  language: string
): Promise<{ product: CatalogProduct | null; image_url: string }> {
  const formData = new FormData();
  formData.append("language", language);
  const res = await fetch(`${API_BASE_URL}/api/catalog/${productId}/card`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to generate catalog image");
  }
  return res.json();
}

export async function submitFlow3MessageDraft(params: {
  language: string;
  draftType: DraftType;
  contextText?: string;
  productTitle?: string;
  priceInr?: number;
  audioBlob?: Blob | null;
}): Promise<MessageDraftResponse> {
  const formData = new FormData();
  formData.append("language", params.language);
  formData.append("draft_type", params.draftType);
  if (params.contextText) formData.append("context_text", params.contextText);
  if (params.productTitle) formData.append("product_title", params.productTitle);
  if (params.priceInr !== undefined) formData.append("price_inr", String(params.priceInr));
  if (params.audioBlob) {
    formData.append("audio", params.audioBlob, audioFilenameFromMime(params.audioBlob.type));
  }
  const res = await fetch(`${API_BASE_URL}/api/flow3/message-draft`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Could not generate message draft");
  }
  return res.json();
}

export async function submitFlow1Voice(params: {
  language: string;
  text?: string;
  audioBlob?: Blob | null;
  audioDurationSec?: number;
  history?: { sender: "user" | "assistant"; text: string }[];
  currentContext?: Record<string, unknown> | null;
}): Promise<Flow1VoiceResponse> {
  const formData = new FormData();
  formData.append("language", params.language);
  if (params.text) formData.append("text", params.text);
  if (params.audioBlob) {
    formData.append("audio", params.audioBlob, audioFilenameFromMime(params.audioBlob.type));
    if (params.audioDurationSec !== undefined) {
      formData.append("audio_duration_sec", String(params.audioDurationSec));
    }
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
  supplyType: "goods" | "services";
  businessName?: string;
  notes?: string;
  documentFile?: File | null;
}): Promise<Flow2DocResponse> {
  const formData = new FormData();
  formData.append("language", params.language);
  formData.append("annual_turnover_inr", String(params.annualTurnoverInr));
  formData.append("loan_amount_inr", String(params.loanAmountInr));
  formData.append("state", params.state);
  formData.append("supply_type", params.supplyType);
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
