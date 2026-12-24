export interface LanguageOption {
  code: string;
  name: string;
  native_name: string;
}

export interface GuardrailLimits {
  max_image_upload_mb: number;
  max_audio_upload_mb: number;
  max_audio_duration_seconds: number;
  max_text_input_chars: number;
}

export interface HealthResponse {
  status: string;
  live_gemini_enabled: boolean;
  gemini_model: string;
  tts_provider: string;
  limits?: GuardrailLimits;
  supported_languages: LanguageOption[];
}

export interface CostBreakdownItem {
  item: string;
  cost_inr: number;
}

export interface UnitEconomicsResult {
  business_type: string;
  city_or_region: string;
  capital_inr: number;
  unit_name: string;
  selling_price_inr: number;
  variable_cost_inr: number;
  contribution_margin_inr: number;
  monthly_fixed_overhead_inr: number;
  break_even_units: number | null;
  target_monthly_units: number;
  projected_monthly_profit_inr: number;
  cost_breakdown: CostBreakdownItem[];
  risks: string[];
  recommended_mudra_tier: string;
  mudra_limit_label: string;
  assumptions_note: string;
}

export interface Flow1VoiceResponse {
  mode: "gemini_live" | "demo_fallback";
  fallback_reason: string | null;
  intent?: "idea_analysis" | "follow_up";
  language: string;
  transcript: string;
  english_summary: string;
  reply_vernacular: string;
  reply_english: string;
  audio_url: string | null;
  unit_economics: UnitEconomicsResult | null;
  citations: string[];
  cached?: boolean;
}

export interface ExtractedDocFields {
  holder_name: string;
  doc_type: string;
  masked_id_number: string;
  city_or_state: string;
  business_activity: string;
  pii_redacted: boolean;
  masked_tokens_count: number;
  redaction_method?: "ocr_boxes" | "fallback_band" | "none";
  redaction_boxes_count?: number;
}

export interface EligibilityAssessment {
  udyam_category: string;
  udyam_rule_summary: string;
  mudra_category: string;
  mudra_limit_label: string;
  mudra_collateral_required: boolean;
  supply_type?: "goods" | "services";
  gst_status: string;
  gst_threshold_label: string;
  fssai_note?: string | null;
  document_checklist?: string[];
  bank_steps?: string[];
  recommended_next_steps: string[];
  citations: string[];
  disclaimer?: string;
}

export interface Flow2DocResponse {
  mode: "gemini_live" | "demo_fallback";
  fallback_reason: string | null;
  language: string;
  extracted_fields: ExtractedDocFields;
  eligibility: EligibilityAssessment;
  redacted_preview_url: string | null;
  pdf_url: string | null;
  pdf_engine_note?: string | null;
  html_preview_url: string;
  reply_vernacular: string;
  reply_english: string;
  audio_url: string | null;
  cached?: boolean;
}

export interface LedgerEntry {
  id?: number;
  item_name: string;
  category: "sale" | "expense" | "inventory";
  quantity: number;
  unit: string;
  amount_inr: number;
  entry_date: string;
}

export interface CatalogProduct {
  id?: number;
  title_vernacular: string;
  title_english: string;
  price_inr: number;
  unit_label: string;
  description_vernacular: string;
  whatsapp_share_text: string;
  image_url?: string | null;
}

export interface LedgerSummary {
  total_sales_inr: number;
  total_expenses_inr: number;
  net_cashflow_inr: number;
  total_items_count: number;
}

export interface LedgerMutationResponse {
  entry?: LedgerEntry | null;
  deleted_id?: number | null;
  summary: LedgerSummary;
}

export type DraftType = "customer_followup" | "supplier_negotiation" | "payment_reminder";

export interface MessageDraftResponse {
  mode: "gemini_live" | "demo_fallback";
  fallback_reason: string | null;
  language: string;
  draft_type: DraftType;
  draft_vernacular: string;
  draft_english: string;
  audio_url: string | null;
  cached?: boolean;
}

export interface Flow3KhataResponse {
  mode: "gemini_live" | "demo_fallback";
  fallback_reason: string | null;
  language: string;
  extracted_entries: LedgerEntry[];
  catalog_products: CatalogProduct[];
  ledger_summary: LedgerSummary;
  reply_vernacular: string;
  reply_english: string;
  audio_url: string | null;
  cached?: boolean;
}

export interface LedgerStateResponse {
  entries: LedgerEntry[];
  summary: LedgerSummary;
  catalog: CatalogProduct[];
}

export type ActiveFlow = "flow1" | "flow2" | "flow3";
