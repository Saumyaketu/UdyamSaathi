"""Pydantic schemas for UdyamSaathi API requests and responses."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class CostBreakdownItem(BaseModel):
    item: str
    cost_inr: float = Field(ge=0)


class UnitEconomicsResult(BaseModel):
    business_type: str
    city_or_region: str
    capital_inr: float = Field(ge=0)
    unit_name: str
    selling_price_inr: float = Field(ge=0)
    variable_cost_inr: float = Field(ge=0)
    contribution_margin_inr: float
    monthly_fixed_overhead_inr: float = Field(ge=0)
    break_even_units: Optional[int] = None
    target_monthly_units: int = Field(ge=1)
    projected_monthly_profit_inr: float
    cost_breakdown: list[CostBreakdownItem] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    recommended_mudra_tier: str
    mudra_limit_label: str
    assumptions_note: str


class Flow1VoiceResponse(BaseModel):
    mode: Literal["gemini_live", "demo_fallback"]
    fallback_reason: Optional[str] = None
    intent: Literal["idea_analysis", "follow_up"] = "idea_analysis"
    language: str
    transcript: str
    english_summary: str
    reply_vernacular: str
    reply_english: str
    audio_url: Optional[str] = None
    cached: bool = False
    unit_economics: Optional[UnitEconomicsResult] = None
    citations: list[str] = Field(default_factory=list)
    cached: bool = False


class ExtractedDocFields(BaseModel):
    holder_name: str
    doc_type: str
    masked_id_number: str
    city_or_state: str
    business_activity: str
    pii_redacted: bool = True
    masked_tokens_count: int = 0
    redaction_method: Literal["ocr_boxes", "fallback_band", "none"] = "none"
    redaction_boxes_count: int = 0


class EligibilityAssessment(BaseModel):
    udyam_category: str
    udyam_rule_summary: str
    mudra_category: str
    mudra_limit_label: str
    mudra_collateral_required: bool = False
    supply_type: Literal["goods", "services"] = "goods"
    gst_status: str
    gst_threshold_label: str
    fssai_note: Optional[str] = None
    document_checklist: list[str] = Field(default_factory=list)
    bank_steps: list[str] = Field(default_factory=list)
    recommended_next_steps: list[str] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)
    disclaimer: str = (
        "Guidance only — not official financial, legal, or tax advice. "
        "Verify final eligibility on udyamregistration.gov.in, jansamarth.in, and gst.gov.in."
    )


class Flow2DocResponse(BaseModel):
    mode: Literal["gemini_live", "demo_fallback"]
    fallback_reason: Optional[str] = None
    language: str
    extracted_fields: ExtractedDocFields
    eligibility: EligibilityAssessment
    redacted_preview_url: Optional[str] = None
    pdf_url: Optional[str] = None
    pdf_engine_note: Optional[str] = None
    html_preview_url: str
    reply_vernacular: str
    reply_english: str
    audio_url: Optional[str] = None
    cached: bool = False


class LedgerEntryOut(BaseModel):
    id: Optional[int] = None
    item_name: str
    category: Literal["sale", "expense", "inventory"]
    quantity: float = Field(ge=0)
    unit: str
    amount_inr: float = Field(ge=0)
    entry_date: str
    created_at: Optional[str] = None


class LedgerEntryUpdate(BaseModel):
    item_name: Optional[str] = None
    category: Optional[Literal["sale", "expense", "inventory"]] = None
    quantity: Optional[float] = Field(default=None, ge=0)
    unit: Optional[str] = None
    amount_inr: Optional[float] = Field(default=None, ge=0)
    entry_date: Optional[str] = None


class CatalogProductOut(BaseModel):
    id: Optional[int] = None
    title_vernacular: str
    title_english: str
    price_inr: float = Field(ge=0)
    unit_label: str
    description_vernacular: str
    whatsapp_share_text: str
    image_url: Optional[str] = None


class LedgerSummary(BaseModel):
    total_sales_inr: float
    total_expenses_inr: float
    net_cashflow_inr: float
    total_items_count: int


class LedgerMutationResponse(BaseModel):
    entry: Optional[LedgerEntryOut] = None
    deleted_id: Optional[int] = None
    summary: LedgerSummary


class MessageDraftResponse(BaseModel):
    mode: Literal["gemini_live", "demo_fallback"]
    fallback_reason: Optional[str] = None
    language: str
    draft_type: Literal["customer_followup", "supplier_negotiation", "payment_reminder"]
    draft_vernacular: str
    draft_english: str
    audio_url: Optional[str] = None
    cached: bool = False


class Flow3KhataResponse(BaseModel):
    mode: Literal["gemini_live", "demo_fallback"]
    fallback_reason: Optional[str] = None
    language: str
    extracted_entries: list[LedgerEntryOut]
    catalog_products: list[CatalogProductOut]
    ledger_summary: LedgerSummary
    reply_vernacular: str
    reply_english: str
    audio_url: Optional[str] = None
    cached: bool = False
