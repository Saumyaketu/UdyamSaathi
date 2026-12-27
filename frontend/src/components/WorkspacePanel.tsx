"use client";

import React, { useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Check,
  CheckCircle2,
  ClipboardList,
  Copy,
  Download,
  FileDown,
  FileSpreadsheet,
  FileText,
  Image as ImageIcon,
  IndianRupee,
  Loader2,
  MessageSquarePlus,
  Pencil,
  RotateCcw,
  ShieldCheck,
  ShoppingBag,
  SlidersHorizontal,
  Trash2,
  TrendingUp,
  Volume2,
  X,
} from "lucide-react";
import { ledgerCsvExportUrl, mediaUrl, submitFlow3MessageDraft } from "@/lib/api";
import { getUiStrings } from "@/lib/i18n";
import type {
  ActiveFlow,
  CatalogProduct,
  DraftType,
  Flow1VoiceResponse,
  Flow2DocResponse,
  LedgerEntry,
  LedgerSummary,
  MessageDraftResponse,
  UnitEconomicsResult,
} from "@/lib/types";

interface WorkspacePanelProps {
  activeTab: ActiveFlow;
  onSelectTab: (tab: ActiveFlow) => void;
  onNavigateFlow?: (flow: ActiveFlow) => void;
  language: string;
  flow1Data: Flow1VoiceResponse | null;
  flow1Baseline: UnitEconomicsResult | null;
  onUpdateUnitEconomics: (updated: UnitEconomicsResult) => void;
  flow2Data: Flow2DocResponse | null;
  ledgerEntries: LedgerEntry[];
  ledgerSummary: LedgerSummary;
  catalogProducts: CatalogProduct[];
  onResetLedger: () => void;
  onEditLedgerEntry: (
    entryId: number,
    updates: Partial<Pick<LedgerEntry, "item_name" | "category" | "quantity" | "unit" | "amount_inr">>
  ) => Promise<void>;
  onDeleteLedgerEntry: (entryId: number) => Promise<void>;
  onRegenerateCatalogCard: (productId: number) => Promise<void>;
}

function recommendMudraLocal(capitalInr: number): { tier: string; limit: string } {
  if (capitalInr <= 50000) return { tier: "PMMY Shishu", limit: "Up to ₹50,000" };
  if (capitalInr <= 500000) return { tier: "PMMY Kishore", limit: "₹50,001 to ₹5 Lakh" };
  if (capitalInr <= 1000000) return { tier: "PMMY Tarun", limit: "₹5,00,001 to ₹10 Lakh" };
  if (capitalInr <= 2000000) return { tier: "PMMY Tarun Plus", limit: "₹10,00,001 to ₹20 Lakh" };
  return { tier: "Stand-Up India / Term Loan", limit: "Above ₹20 Lakh" };
}

function recomputeUnitEconomics(base: UnitEconomicsResult, patch: Partial<UnitEconomicsResult>): UnitEconomicsResult {
  const next = { ...base, ...patch };
  const selling = Math.max(1, Number(next.selling_price_inr) || 1);
  const variable = Math.max(0, Number(next.variable_cost_inr) || 0);
  const fixed = Math.max(0, Number(next.monthly_fixed_overhead_inr) || 0);
  const targetUnits = Math.max(1, Math.round(Number(next.target_monthly_units) || 1));
  const capital = Math.max(0, Number(next.capital_inr) || 0);
  const margin = Number((selling - variable).toFixed(2));
  const breakEven = margin > 0 ? Math.ceil(fixed / margin) : null;
  const projectedProfit = Number((margin * targetUnits - fixed).toFixed(2));
  const mudra = recommendMudraLocal(capital);

  return {
    ...next,
    selling_price_inr: selling,
    variable_cost_inr: variable,
    monthly_fixed_overhead_inr: fixed,
    target_monthly_units: targetUnits,
    capital_inr: capital,
    contribution_margin_inr: margin,
    break_even_units: breakEven,
    projected_monthly_profit_inr: projectedProfit,
    recommended_mudra_tier: mudra.tier,
    mudra_limit_label: mudra.limit,
  };
}

export default function WorkspacePanel({
  activeTab,
  onSelectTab,
  onNavigateFlow,
  language,
  flow1Data,
  flow1Baseline,
  onUpdateUnitEconomics,
  flow2Data,
  ledgerEntries,
  ledgerSummary,
  catalogProducts,
  onResetLedger,
  onEditLedgerEntry,
  onDeleteLedgerEntry,
  onRegenerateCatalogCard,
}: WorkspacePanelProps) {
  const t = getUiStrings(language);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [editingRowId, setEditingRowId] = useState<number | null>(null);
  const [editDraft, setEditDraft] = useState<{
    item_name: string;
    category: "sale" | "expense" | "inventory";
    quantity: string;
    unit: string;
    amount_inr: string;
  }>({
    item_name: "",
    category: "sale",
    quantity: "1",
    unit: "units",
    amount_inr: "0",
  });
  const [savingRow, setSavingRow] = useState(false);
  const [generatingCardId, setGeneratingCardId] = useState<number | null>(null);

  // Flow 3 Message Draft Generator state
  const [draftType, setDraftType] = useState<DraftType>("customer_followup");
  const [draftContext, setDraftContext] = useState("");
  const [draftResult, setDraftResult] = useState<MessageDraftResponse | null>(null);
  const [draftLoading, setDraftLoading] = useState(false);
  const [draftError, setDraftError] = useState<string | null>(null);

  const copyText = async (text: string, id: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch {
      // Ignore clipboard permission errors
    }
  };

  const startEditRow = (row: LedgerEntry) => {
    if (!row.id) return;
    setEditingRowId(row.id);
    setEditDraft({
      item_name: row.item_name,
      category: row.category,
      quantity: String(row.quantity),
      unit: row.unit,
      amount_inr: String(row.amount_inr),
    });
  };

  const saveEditRow = async () => {
    if (!editingRowId) return;
    setSavingRow(true);
    try {
      await onEditLedgerEntry(editingRowId, {
        item_name: editDraft.item_name.trim() || "Item",
        category: editDraft.category,
        quantity: Math.max(0, Number(editDraft.quantity) || 0),
        unit: editDraft.unit.trim() || "units",
        amount_inr: Math.max(0, Number(editDraft.amount_inr) || 0),
      });
      setEditingRowId(null);
    } finally {
      setSavingRow(false);
    }
  };

  const handleGenerateDraft = async () => {
    setDraftLoading(true);
    setDraftError(null);
    try {
      const topProd = catalogProducts[0];
      const res = await submitFlow3MessageDraft({
        language,
        draftType,
        contextText: draftContext.trim() || undefined,
        productTitle: topProd?.title_vernacular || topProd?.title_english,
        priceInr: topProd?.price_inr,
      });
      setDraftResult(res);
    } catch (err) {
      setDraftError(err instanceof Error ? err.message : "Could not generate message draft");
    } finally {
      setDraftLoading(false);
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm flex flex-col h-full overflow-hidden">
      {/* Workspace Tabs */}
      <div className="border-b border-slate-200 bg-slate-50 px-3 sm:px-4 pt-3 flex items-center justify-between gap-2 flex-wrap">
        <div className="flex gap-1 overflow-x-auto max-w-full">
          <button
            onClick={() => onSelectTab("flow1")}
            className={`px-2.5 sm:px-3 py-2 text-xs sm:text-sm font-semibold rounded-t-lg border-b-2 transition flex items-center gap-1.5 shrink-0 ${
              activeTab === "flow1"
                ? "border-emerald-600 text-emerald-700 bg-white"
                : "border-transparent text-slate-600 hover:text-slate-900"
            }`}
          >
            <TrendingUp className="w-4 h-4" />
            <span>{t.wsTabFlow1}</span>
          </button>
          <button
            onClick={() => onSelectTab("flow2")}
            className={`px-2.5 sm:px-3 py-2 text-xs sm:text-sm font-semibold rounded-t-lg border-b-2 transition flex items-center gap-1.5 shrink-0 ${
              activeTab === "flow2"
                ? "border-emerald-600 text-emerald-700 bg-white"
                : "border-transparent text-slate-600 hover:text-slate-900"
            }`}
          >
            <FileText className="w-4 h-4" />
            <span>{t.wsTabFlow2}</span>
          </button>
          <button
            onClick={() => onSelectTab("flow3")}
            className={`px-2.5 sm:px-3 py-2 text-xs sm:text-sm font-semibold rounded-t-lg border-b-2 transition flex items-center gap-1.5 shrink-0 ${
              activeTab === "flow3"
                ? "border-emerald-600 text-emerald-700 bg-white"
                : "border-transparent text-slate-600 hover:text-slate-900"
            }`}
          >
            <BookOpen className="w-4 h-4" />
            <span>{t.wsTabFlow3}</span>
          </button>
        </div>
        <span className="hidden sm:inline text-[11px] font-medium text-slate-500 pb-2">
          {t.wsHeaderLabel}
        </span>
      </div>

      {/* Panel Body */}
      <div className="p-3.5 sm:p-5 overflow-y-auto flex-1 space-y-4">
        {/* ================= FLOW 1 ================= */}
        {activeTab === "flow1" && (
          <>
            {!flow1Data || !flow1Data.unit_economics ? (
              <EmptyState
                title={t.wsFlow1EmptyTitle}
                description={t.wsFlow1EmptyDesc}
              />
            ) : (
              (() => {
                const ue = flow1Data.unit_economics;
                const priceMax = Math.max(500, Math.ceil((ue.selling_price_inr * 2) / 50) * 50);
                const costMax = Math.max(400, Math.ceil((Math.max(ue.variable_cost_inr, ue.selling_price_inr) * 1.6) / 50) * 50);
                const overheadMax = Math.max(20000, Math.ceil((ue.monthly_fixed_overhead_inr * 2.5) / 1000) * 1000);
                const targetMax = Math.max(500, Math.ceil((ue.target_monthly_units * 2.5) / 50) * 50);

                return (
                  <div className="space-y-4">
                    <div className="flex items-start justify-between gap-3 bg-emerald-50 border border-emerald-200 rounded-xl p-3.5 flex-wrap">
                      <div className="min-w-0">
                        <div className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
                          {ue.city_or_region}
                        </div>
                        <h3 className="text-lg font-bold text-slate-900">{ue.business_type}</h3>
                        <p className="text-xs text-slate-600 mt-0.5">{flow1Data.english_summary}</p>
                      </div>
                      <span className="text-xs font-semibold bg-white border border-emerald-200 text-emerald-800 px-2.5 py-1 rounded-full shrink-0">
                        {t.capitalLabel}: ₹{ue.capital_inr.toLocaleString("en-IN")}
                      </span>
                    </div>

                    {/* KPI Grid */}
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                      <KpiCard
                        label={`${t.sellingPerUnitLabel} / ${ue.unit_name}`}
                        value={`₹${ue.selling_price_inr}`}
                        accent="emerald"
                      />
                      <KpiCard
                        label={t.directCostPerUnitLabel}
                        value={`₹${ue.variable_cost_inr}`}
                        accent="slate"
                      />
                      <KpiCard
                        label={t.breakEvenPerMoLabel}
                        value={
                          ue.break_even_units !== null
                            ? `${ue.break_even_units} ${t.unitsSuffix}`
                            : t.noMarginLabel
                        }
                        accent="amber"
                      />
                      <KpiCard
                        label={t.estMonthlyProfitLabel}
                        value={`₹${ue.projected_monthly_profit_inr.toLocaleString("en-IN")}`}
                        accent={ue.projected_monthly_profit_inr >= 0 ? "emerald" : "rose"}
                      />
                    </div>

                    {/* Interactive What-If Sliders */}
                    <div className="border border-emerald-200 bg-emerald-50/40 rounded-xl p-3.5 space-y-3">
                      <div className="flex items-center justify-between gap-2 flex-wrap">
                        <h4 className="text-xs font-bold uppercase tracking-wider text-emerald-800 flex items-center gap-1.5">
                          <SlidersHorizontal className="w-3.5 h-3.5" />
                          <span>{t.whatIfTitle}</span>
                        </h4>
                        {flow1Baseline && (
                          <button
                            type="button"
                            onClick={() => onUpdateUnitEconomics(flow1Baseline)}
                            className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-800 hover:text-emerald-950 bg-white border border-emerald-200 px-2 py-1 rounded-lg"
                          >
                            <RotateCcw className="w-3 h-3" />
                            <span>{t.resetAiValuesBtn}</span>
                          </button>
                        )}
                      </div>

                      <div className="grid sm:grid-cols-2 gap-3 text-xs">
                        <SliderControl
                          label={`${t.sellingPerUnitLabel} / ${ue.unit_name}`}
                          value={ue.selling_price_inr}
                          min={10}
                          max={priceMax}
                          step={5}
                          prefix="₹"
                          onChange={(val) =>
                            onUpdateUnitEconomics(recomputeUnitEconomics(ue, { selling_price_inr: val }))
                          }
                        />
                        <SliderControl
                          label={t.directCostPerUnitLabel}
                          value={ue.variable_cost_inr}
                          min={0}
                          max={costMax}
                          step={1}
                          prefix="₹"
                          onChange={(val) =>
                            onUpdateUnitEconomics(recomputeUnitEconomics(ue, { variable_cost_inr: val }))
                          }
                        />
                        <SliderControl
                          label={t.monthlyFixedOverheadLabel}
                          value={ue.monthly_fixed_overhead_inr}
                          min={0}
                          max={overheadMax}
                          step={100}
                          prefix="₹"
                          onChange={(val) =>
                            onUpdateUnitEconomics(
                              recomputeUnitEconomics(ue, { monthly_fixed_overhead_inr: val })
                            )
                          }
                        />
                        <SliderControl
                          label={t.targetUnitsMoLabel}
                          value={ue.target_monthly_units}
                          min={10}
                          max={targetMax}
                          step={5}
                          onChange={(val) =>
                            onUpdateUnitEconomics(recomputeUnitEconomics(ue, { target_monthly_units: val }))
                          }
                        />
                      </div>

                      <div className="flex items-center justify-between gap-2 pt-2 border-t border-emerald-200/70 text-xs flex-wrap">
                        <label className="flex items-center gap-2 font-medium text-slate-700">
                          <span>{t.startupCapitalLabel}</span>
                          <input
                            type="number"
                            min={0}
                            step={500}
                            value={ue.capital_inr}
                            onChange={(e) =>
                              onUpdateUnitEconomics(
                                recomputeUnitEconomics(ue, { capital_inr: Number(e.target.value) || 0 })
                              )
                            }
                            className="w-28 border border-slate-300 bg-white rounded-md px-2 py-1 font-bold text-slate-900"
                          />
                        </label>
                        <span className="text-[11px] text-emerald-800">{t.whatIfChatTip}</span>
                      </div>
                    </div>

                    {/* Editable Cost Breakdown */}
                    <div className="border border-slate-200 rounded-xl p-3.5">
                      <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2.5">
                        {t.costBreakdownTitle} ({ue.unit_name})
                      </h4>
                      <div className="space-y-2">
                        {ue.cost_breakdown.map((c, idx) => (
                          <div key={idx} className="flex items-center justify-between gap-2 text-sm">
                            <span className="text-slate-700">{c.item}</span>
                            <div className="flex items-center gap-1 shrink-0">
                              <span className="text-slate-400 text-xs">₹</span>
                              <input
                                type="number"
                                min={0}
                                value={c.cost_inr}
                                onChange={(e) => {
                                  const nextVal = Math.max(0, Number(e.target.value) || 0);
                                  const nextBreakdown = ue.cost_breakdown.map((item, i) =>
                                    i === idx ? { ...item, cost_inr: nextVal } : item
                                  );
                                  const sumVar = Number(
                                    nextBreakdown.reduce((acc, item) => acc + item.cost_inr, 0).toFixed(2)
                                  );
                                  onUpdateUnitEconomics(
                                    recomputeUnitEconomics(ue, {
                                      cost_breakdown: nextBreakdown,
                                      variable_cost_inr: sumVar,
                                    })
                                  );
                                }}
                                className="w-20 border border-slate-200 rounded-md px-2 py-0.5 text-right font-semibold text-slate-900"
                              />
                            </div>
                          </div>
                        ))}
                        <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-sm font-bold text-emerald-700">
                          <span>{t.contributionMarginLabel}</span>
                          <span>₹{ue.contribution_margin_inr}</span>
                        </div>
                      </div>
                    </div>

                    {/* Mudra Fit & Risks */}
                    <div className="grid sm:grid-cols-2 gap-3">
                      <div className="border border-amber-200 bg-amber-50/70 rounded-xl p-3.5">
                        <div className="flex items-center gap-1.5 text-amber-800 font-bold text-xs uppercase mb-2">
                          <AlertTriangle className="w-4 h-4" />
                          <span>{t.riskWatchlistTitle}</span>
                        </div>
                        <ul className="space-y-1.5 text-xs text-slate-700 list-disc pl-4">
                          {ue.risks.map((r, i) => (
                            <li key={i}>{r}</li>
                          ))}
                        </ul>
                      </div>

                      <div className="border border-blue-200 bg-blue-50/70 rounded-xl p-3.5">
                        <div className="flex items-center gap-1.5 text-blue-800 font-bold text-xs uppercase mb-2">
                          <IndianRupee className="w-4 h-4" />
                          <span>{t.recommendedCreditTitle}</span>
                        </div>
                        <div className="text-sm font-bold text-slate-900">
                          {ue.recommended_mudra_tier}
                        </div>
                        <div className="text-xs text-slate-700 mt-1">
                          {t.limitLabel}: {ue.mudra_limit_label} ({t.zeroCollateralLabel})
                        </div>
                        <p className="text-[11px] text-slate-500 mt-2">{ue.assumptions_note}</p>
                      </div>
                    </div>

                    {onNavigateFlow && (
                      <button
                        type="button"
                        onClick={() => onNavigateFlow("flow2")}
                        className="w-full py-2.5 px-4 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white text-xs sm:text-sm font-semibold transition flex items-center justify-center gap-2"
                      >
                        <span>{t.nextStepToFlow2}</span>
                      </button>
                    )}
                  </div>
                );
              })()
            )}
          </>
        )}

        {/* ================= FLOW 2 ================= */}
        {activeTab === "flow2" && (
          <>
            {!flow2Data ? (
              <EmptyState
                title={t.wsFlow2EmptyTitle}
                description={t.wsFlow2EmptyDesc}
              />
            ) : (
              <div className="space-y-4">
                {/* Privacy Banner */}
                <div className="bg-emerald-900 text-white rounded-xl p-3.5 flex items-start justify-between gap-3 flex-wrap">
                  <div className="flex items-center gap-2.5">
                    <ShieldCheck className="w-6 h-6 text-emerald-300 shrink-0" />
                    <div>
                      <div className="text-sm font-bold">
                        {t.piiProtectionActive} • {flow2Data.extracted_fields.masked_id_number}
                      </div>
                      <div className="text-xs text-emerald-200">{t.piiProtectionSub}</div>
                    </div>
                  </div>
                  {flow2Data.extracted_fields.redaction_method &&
                    flow2Data.extracted_fields.redaction_method !== "none" && (
                      <span className="text-[10.5px] font-bold bg-emerald-700/80 border border-emerald-500/50 px-2 py-1 rounded-full">
                        {flow2Data.extracted_fields.redaction_method === "ocr_boxes"
                          ? `${t.ocrBoxesBadge} (${flow2Data.extracted_fields.redaction_boxes_count || 1})`
                          : t.autoBandBadge}
                      </span>
                    )}
                </div>

                {/* Redacted Preview + Extracted Fields */}
                <div className="grid sm:grid-cols-2 gap-3 min-w-0">
                  <div className="border border-slate-200 rounded-xl p-3.5 space-y-2 text-sm min-w-0">
                    <h4 className="text-xs font-bold uppercase text-slate-500">
                      {t.extractedMaskedTitle}
                    </h4>
                    <DetailRow label={t.applicantLabel} value={flow2Data.extracted_fields.holder_name} />
                    <DetailRow label={t.documentLabel} value={flow2Data.extracted_fields.doc_type} />
                    <DetailRow
                      label={t.maskedIdLabel}
                      value={flow2Data.extracted_fields.masked_id_number}
                      highlight
                    />
                    <DetailRow label={t.locationLabel} value={flow2Data.extracted_fields.city_or_state} />
                    <DetailRow
                      label={t.activityLabel}
                      value={flow2Data.extracted_fields.business_activity}
                    />
                  </div>

                  {flow2Data.redacted_preview_url ? (
                    <div className="border border-slate-200 rounded-xl p-3 flex flex-col items-center justify-center bg-slate-50 min-w-0 overflow-hidden">
                      <img
                        src={mediaUrl(flow2Data.redacted_preview_url) || ""}
                        alt="PII Masked Preview"
                        className="rounded-lg w-full max-w-full max-h-44 object-contain border border-slate-200"
                      />
                      <span className="text-[11px] text-slate-500 mt-1.5 text-center">
                        {flow2Data.extracted_fields.redaction_method === "ocr_boxes"
                          ? "Detected PII bounding boxes blurred & masked (ephemeral)"
                          : "Fallback ID-number band blur applied (ephemeral)"}
                      </span>
                    </div>
                  ) : (
                    <div className="border border-dashed border-slate-300 rounded-xl p-4 flex flex-col items-center justify-center text-center text-xs text-slate-500 bg-slate-50">
                      <ShieldCheck className="w-7 h-7 text-emerald-600 mb-1" />
                      <span>{t.syntheticIdNotice}</span>
                    </div>
                  )}
                </div>

                {/* Grounded Eligibility */}
                <div className="border border-slate-200 rounded-xl p-3.5 space-y-2.5">
                  <div className="flex items-center justify-between gap-2 flex-wrap">
                    <h4 className="text-xs font-bold uppercase text-slate-500">
                      {t.groundedEligibilityTitle}
                    </h4>
                    <span className="text-[10.5px] font-bold uppercase bg-amber-100 text-amber-800 px-2 py-0.5 rounded-full">
                      {t.gstBasisLabel}: {flow2Data.eligibility.supply_type === "services" ? t.servicesOptionLabel : t.goodsOptionLabel}
                    </span>
                  </div>
                  <div className="grid sm:grid-cols-3 gap-2.5 text-xs">
                    <div className="bg-slate-50 border border-slate-200 rounded-lg p-2.5 min-w-0">
                      <div className="font-bold text-emerald-700 break-words">
                        {flow2Data.eligibility.udyam_category}
                      </div>
                      <p className="text-slate-600 mt-1 break-words">{flow2Data.eligibility.udyam_rule_summary}</p>
                    </div>
                    <div className="bg-slate-50 border border-slate-200 rounded-lg p-2.5 min-w-0">
                      <div className="font-bold text-blue-700 break-words">
                        {flow2Data.eligibility.mudra_category}
                      </div>
                      <p className="text-slate-600 mt-1 break-words">
                        {flow2Data.eligibility.mudra_limit_label} • {t.collateralFreeNote}
                      </p>
                    </div>
                    <div className="bg-slate-50 border border-slate-200 rounded-lg p-2.5 min-w-0">
                      <div className="font-bold text-amber-700 break-words">{t.gstThresholdCheckTitle}</div>
                      <p className="text-slate-600 mt-1 break-words">{flow2Data.eligibility.gst_status}</p>
                    </div>
                  </div>
                </div>

                {/* Localized Mudra / Udyam Checklist */}
                {(flow2Data.eligibility.document_checklist?.length ||
                  flow2Data.eligibility.bank_steps?.length ||
                  flow2Data.eligibility.fssai_note) && (
                  <div className="border border-emerald-200 bg-emerald-50/40 rounded-xl p-3.5 space-y-3">
                    <h4 className="text-xs font-bold uppercase text-emerald-800 flex items-center gap-1.5">
                      <ClipboardList className="w-4 h-4" />
                      <span>{t.localizedChecklistTitle}</span>
                    </h4>
                    <div className="grid sm:grid-cols-2 gap-3 text-xs">
                      {flow2Data.eligibility.document_checklist &&
                        flow2Data.eligibility.document_checklist.length > 0 && (
                          <div className="bg-white border border-slate-200 rounded-lg p-2.5">
                            <div className="font-bold text-slate-800 mb-1.5">{t.docsReadyTitle}</div>
                            <ul className="space-y-1 text-slate-700 list-disc pl-4">
                              {flow2Data.eligibility.document_checklist.map((doc, i) => (
                                <li key={i}>{doc}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                      {flow2Data.eligibility.bank_steps &&
                        flow2Data.eligibility.bank_steps.length > 0 && (
                          <div className="bg-white border border-slate-200 rounded-lg p-2.5">
                            <div className="font-bold text-slate-800 mb-1.5">
                              {t.bankStepsTitle}
                            </div>
                            <ol className="space-y-1 text-slate-700 list-decimal pl-4">
                              {flow2Data.eligibility.bank_steps.map((step, i) => (
                                <li key={i}>{step}</li>
                              ))}
                            </ol>
                          </div>
                        )}
                    </div>
                    {flow2Data.eligibility.fssai_note && (
                      <div className="bg-amber-50 border border-amber-200 rounded-lg p-2.5 text-xs text-amber-900">
                        {flow2Data.eligibility.fssai_note}
                      </div>
                    )}
                  </div>
                )}

                {/* Bilingual PDF / HTML Download Buttons */}
                <div className="flex flex-wrap gap-2.5">
                  {flow2Data.pdf_url && (
                    <a
                      href={mediaUrl(flow2Data.pdf_url) || "#"}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-2 bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold px-4 py-2.5 rounded-xl transition"
                    >
                      <FileDown className="w-4 h-4" />
                      <span>{t.downloadPdfBtn}</span>
                    </a>
                  )}
                  <a
                    href={mediaUrl(flow2Data.html_preview_url) || "#"}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-2 bg-slate-100 hover:bg-slate-200 text-slate-800 text-sm font-semibold px-4 py-2.5 rounded-xl border border-slate-300 transition"
                  >
                    <FileText className="w-4 h-4" />
                    <span>{t.openPrintableBtn}</span>
                  </a>
                </div>

                {!flow2Data.pdf_url && flow2Data.pdf_engine_note && (
                  <div className="text-xs bg-amber-50 border border-amber-200 text-amber-900 rounded-lg px-3 py-2">
                    <strong>Print Fallback Notice:</strong> {flow2Data.pdf_engine_note}
                  </div>
                )}

                {/* Non-Advisory Scheme Disclaimer */}
                <div className="bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-[11px] text-slate-600 flex items-start gap-2">
                  <AlertTriangle className="w-3.5 h-3.5 text-amber-600 shrink-0 mt-0.5" />
                  <span>{t.nonAdvisoryDisclaimer}</span>
                </div>

                <div className="text-[11px] text-slate-500 border-t border-slate-100 pt-2">
                  <strong>{t.groundingSourcesLabel}</strong> {flow2Data.eligibility.citations.join(" • ")}
                </div>

                {onNavigateFlow && (
                  <button
                    type="button"
                    onClick={() => onNavigateFlow("flow3")}
                    className="w-full py-2.5 px-4 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white text-xs sm:text-sm font-semibold transition flex items-center justify-center gap-2"
                  >
                    <span>{t.nextStepToFlow3}</span>
                  </button>
                )}
              </div>
            )}
          </>
        )}

        {/* ================= FLOW 3 ================= */}
        {activeTab === "flow3" && (
          <div className="space-y-4">
            {/* Responsive Ledger Summary (fixes Total Expenses truncation on mobile) */}
            <div className="space-y-2.5">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                <KpiCard
                  label={t.totalSalesLabel}
                  value={`₹${ledgerSummary.total_sales_inr.toLocaleString("en-IN")}`}
                  accent="emerald"
                />
                <KpiCard
                  label={t.totalExpensesLabel}
                  value={`₹${ledgerSummary.total_expenses_inr.toLocaleString("en-IN")}`}
                  accent="amber"
                />
                <KpiCard
                  label={t.netCashflowLabel}
                  value={`₹${ledgerSummary.net_cashflow_inr.toLocaleString("en-IN")}`}
                  accent={ledgerSummary.net_cashflow_inr >= 0 ? "emerald" : "rose"}
                />
              </div>

              {ledgerEntries.length > 0 && (
                <div className="flex items-center justify-end gap-2 flex-wrap">
                  <a
                    href={ledgerCsvExportUrl()}
                    download="udyamsaathi_khata_ledger.csv"
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-800 bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 rounded-lg px-2.5 py-1.5 transition"
                  >
                    <FileSpreadsheet className="w-3.5 h-3.5" />
                    <span>{t.exportCsvBtn}</span>
                  </a>
                  <button
                    onClick={onResetLedger}
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-rose-600 border border-slate-200 rounded-lg px-2.5 py-1.5 transition"
                    title={t.resetAllBtn}
                  >
                    <RotateCcw className="w-3.5 h-3.5" />
                    <span>{t.resetAllBtn}</span>
                  </button>
                </div>
              )}
            </div>

            {/* Ledger Table with Inline Edit & Delete */}
            {ledgerEntries.length === 0 ? (
              <EmptyState
                title={t.wsFlow3EmptyTitle}
                description={t.wsFlow3EmptyDesc}
              />
            ) : (
              <div className="border border-slate-200 rounded-xl overflow-x-auto">
                <table className="w-full text-left text-xs sm:text-sm min-w-[520px]">
                  <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                    <tr>
                      <th className="py-2 px-2.5">{t.colItem}</th>
                      <th className="py-2 px-2.5">{t.colType}</th>
                      <th className="py-2 px-2.5">{t.colQty}</th>
                      <th className="py-2 px-2.5 text-right">{t.colAmount}</th>
                      <th className="py-2 px-2.5 text-right w-20">{t.colEdit}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {ledgerEntries.map((row, idx) => {
                      const isEditing = row.id !== undefined && editingRowId === row.id;
                      return (
                        <tr key={row.id ?? idx} className="hover:bg-slate-50/70">
                          {isEditing ? (
                            <>
                              <td className="py-1.5 px-2">
                                <input
                                  type="text"
                                  value={editDraft.item_name}
                                  onChange={(e) =>
                                    setEditDraft((d) => ({ ...d, item_name: e.target.value }))
                                  }
                                  className="w-full border border-emerald-300 rounded px-1.5 py-1 text-xs"
                                />
                              </td>
                              <td className="py-1.5 px-2">
                                <select
                                  value={editDraft.category}
                                  onChange={(e) =>
                                    setEditDraft((d) => ({
                                      ...d,
                                      category: e.target.value as "sale" | "expense" | "inventory",
                                    }))
                                  }
                                  className="border border-emerald-300 rounded px-1 py-1 text-xs"
                                >
                                  <option value="sale">sale</option>
                                  <option value="expense">expense</option>
                                  <option value="inventory">inventory</option>
                                </select>
                              </td>
                              <td className="py-1.5 px-2">
                                <div className="flex gap-1">
                                  <input
                                    type="number"
                                    value={editDraft.quantity}
                                    onChange={(e) =>
                                      setEditDraft((d) => ({ ...d, quantity: e.target.value }))
                                    }
                                    className="w-12 border border-emerald-300 rounded px-1 py-1 text-xs"
                                  />
                                  <input
                                    type="text"
                                    value={editDraft.unit}
                                    onChange={(e) =>
                                      setEditDraft((d) => ({ ...d, unit: e.target.value }))
                                    }
                                    className="w-14 border border-emerald-300 rounded px-1 py-1 text-xs"
                                  />
                                </div>
                              </td>
                              <td className="py-1.5 px-2 text-right">
                                <input
                                  type="number"
                                  value={editDraft.amount_inr}
                                  onChange={(e) =>
                                    setEditDraft((d) => ({ ...d, amount_inr: e.target.value }))
                                  }
                                  className="w-20 border border-emerald-300 rounded px-1.5 py-1 text-xs text-right"
                                />
                              </td>
                              <td className="py-1.5 px-2 text-right">
                                <div className="inline-flex gap-1">
                                  <button
                                    type="button"
                                    disabled={savingRow}
                                    onClick={saveEditRow}
                                    className="p-1 rounded bg-emerald-600 text-white hover:bg-emerald-700"
                                    title="Save row"
                                  >
                                    <Check className="w-3.5 h-3.5" />
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => setEditingRowId(null)}
                                    className="p-1 rounded bg-slate-200 text-slate-700 hover:bg-slate-300"
                                    title="Cancel"
                                  >
                                    <X className="w-3.5 h-3.5" />
                                  </button>
                                </div>
                              </td>
                            </>
                          ) : (
                            <>
                              <td className="py-2 px-2.5 font-medium text-slate-800">
                                {row.item_name}
                              </td>
                              <td className="py-2 px-2.5">
                                <span
                                  className={`px-2 py-0.5 rounded-full text-[11px] font-semibold capitalize ${
                                    row.category === "sale"
                                      ? "bg-emerald-100 text-emerald-800"
                                      : row.category === "expense"
                                      ? "bg-rose-100 text-rose-800"
                                      : "bg-blue-100 text-blue-800"
                                  }`}
                                >
                                  {row.category}
                                </span>
                              </td>
                              <td className="py-2 px-2.5 text-slate-600 whitespace-nowrap">
                                {row.quantity} {row.unit}
                              </td>
                              <td className="py-2 px-2.5 text-right font-semibold text-slate-900 whitespace-nowrap">
                                ₹{row.amount_inr.toLocaleString("en-IN")}
                              </td>
                              <td className="py-2 px-2.5 text-right">
                                {row.id && (
                                  <div className="inline-flex gap-1">
                                    <button
                                      type="button"
                                      onClick={() => startEditRow(row)}
                                      className="p-1 rounded text-slate-500 hover:text-emerald-700 hover:bg-emerald-50"
                                      title="Edit OCR entry"
                                    >
                                      <Pencil className="w-3.5 h-3.5" />
                                    </button>
                                    <button
                                      type="button"
                                      onClick={() => onDeleteLedgerEntry(row.id as number)}
                                      className="p-1 rounded text-slate-500 hover:text-rose-600 hover:bg-rose-50"
                                      title="Delete entry"
                                    >
                                      <Trash2 className="w-3.5 h-3.5" />
                                    </button>
                                  </div>
                                )}
                              </td>
                            </>
                          )}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}

            {/* Catalog Cards + Downloadable PNG */}
            {catalogProducts.length > 0 && (
              <div className="space-y-2.5">
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                  <ShoppingBag className="w-4 h-4 text-emerald-600" />
                  <span>{t.catalogCardsTitle}</span>
                </h4>
                <div className="grid gap-3">
                  {catalogProducts.map((prod, idx) => {
                    const key = `prod-${prod.id ?? idx}`;
                    const cardUrl = mediaUrl(prod.image_url);
                    return (
                      <div
                        key={key}
                        className="border border-emerald-200 bg-emerald-50/50 rounded-xl p-3.5 space-y-2.5"
                      >
                        <div className="grid sm:grid-cols-12 gap-3 items-start">
                          {cardUrl && (
                            <div className="sm:col-span-4">
                              <img
                                src={cardUrl}
                                alt={prod.title_english}
                                className="w-full rounded-xl border border-emerald-200 shadow-sm"
                              />
                            </div>
                          )}
                          <div className={`${cardUrl ? "sm:col-span-8" : "sm:col-span-12"} space-y-2`}>
                            <div className="flex items-start justify-between gap-2">
                              <div>
                                <div className="font-bold text-slate-900 text-sm">
                                  {prod.title_vernacular}
                                </div>
                                <div className="text-xs text-slate-600">
                                  {prod.title_english} • {prod.unit_label}
                                </div>
                              </div>
                              <span className="bg-emerald-600 text-white font-bold text-xs px-2.5 py-1 rounded-lg shrink-0">
                                ₹{prod.price_inr}
                              </span>
                            </div>
                            <p className="text-xs text-slate-700">{prod.description_vernacular}</p>
                            <pre className="text-[11px] bg-white border border-slate-200 rounded-lg p-2.5 whitespace-pre-wrap font-sans text-slate-700">
                              {prod.whatsapp_share_text}
                            </pre>
                            <div className="flex flex-wrap gap-2">
                              <button
                                onClick={() => copyText(prod.whatsapp_share_text, key)}
                                className="inline-flex items-center gap-1.5 text-xs font-semibold bg-emerald-700 hover:bg-emerald-800 text-white px-3 py-1.5 rounded-lg transition"
                              >
                                {copiedId === key ? (
                                  <>
                                    <CheckCircle2 className="w-3.5 h-3.5" />
                                    <span>{t.copiedLabel}</span>
                                  </>
                                ) : (
                                  <>
                                    <Copy className="w-3.5 h-3.5" />
                                    <span>{t.copyWhatsappBtn}</span>
                                  </>
                                )}
                              </button>
                              {cardUrl ? (
                                <a
                                  href={cardUrl}
                                  download={`catalog_${prod.id ?? idx}.png`}
                                  className="inline-flex items-center gap-1.5 text-xs font-semibold bg-white hover:bg-emerald-50 text-emerald-800 border border-emerald-300 px-3 py-1.5 rounded-lg transition"
                                >
                                  <Download className="w-3.5 h-3.5" />
                                  <span>{t.downloadCardPngBtn}</span>
                                </a>
                              ) : prod.id ? (
                                <button
                                  type="button"
                                  disabled={generatingCardId === prod.id}
                                  onClick={async () => {
                                    setGeneratingCardId(prod.id as number);
                                    try {
                                      await onRegenerateCatalogCard(prod.id as number);
                                    } finally {
                                      setGeneratingCardId(null);
                                    }
                                  }}
                                  className="inline-flex items-center gap-1.5 text-xs font-semibold bg-white hover:bg-emerald-50 text-emerald-800 border border-emerald-300 px-3 py-1.5 rounded-lg transition"
                                >
                                  {generatingCardId === prod.id ? (
                                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                                  ) : (
                                    <ImageIcon className="w-3.5 h-3.5" />
                                  )}
                                  <span>{t.generateCardPngBtn}</span>
                                </button>
                              ) : null}
                            </div>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Polite Customer Follow-Up / Supplier Negotiation Draft Generator */}
            <div className="border border-slate-200 bg-slate-50/70 rounded-xl p-3.5 space-y-2.5">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700 flex items-center gap-1.5">
                <MessageSquarePlus className="w-4 h-4 text-emerald-600" />
                <span>{t.messageDraftsTitle}</span>
              </h4>
              <div className="flex flex-wrap gap-1.5">
                {(
                  [
                    { id: "customer_followup", label: t.draftCustomerFollowup },
                    { id: "supplier_negotiation", label: t.draftSupplierNegotiation },
                    { id: "payment_reminder", label: t.draftPaymentReminder },
                  ] as const
                ).map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setDraftType(opt.id)}
                    className={`text-[11px] font-semibold px-2.5 py-1 rounded-full border transition ${
                      draftType === opt.id
                        ? "bg-emerald-700 text-white border-emerald-700"
                        : "bg-white text-slate-700 border-slate-200 hover:bg-emerald-50"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={draftContext}
                  onChange={(e) => setDraftContext(e.target.value)}
                  placeholder={t.draftPlaceholder}
                  className="flex-1 bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-emerald-500 min-w-0"
                />
                <button
                  type="button"
                  disabled={draftLoading}
                  onClick={handleGenerateDraft}
                  className="shrink-0 inline-flex items-center gap-1.5 bg-emerald-700 hover:bg-emerald-800 disabled:opacity-60 text-white text-xs font-semibold px-3 py-1.5 rounded-lg transition"
                >
                  {draftLoading && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                  <span>{t.draftBtn}</span>
                </button>
              </div>
              {draftError && (
                <div className="flex items-center justify-between gap-2 text-xs text-rose-700 bg-rose-50 border border-rose-200 rounded-lg px-2.5 py-1.5">
                  <span>{draftError}</span>
                  <button
                    type="button"
                    onClick={handleGenerateDraft}
                    className="shrink-0 font-bold underline hover:text-rose-900"
                  >
                    {t.retryBtn}
                  </button>
                </div>
              )}
              {draftResult && (
                <div className="bg-white border border-emerald-200 rounded-lg p-3 space-y-2">
                  {draftResult.mode === "demo_fallback" && draftResult.fallback_reason && (
                    <div className="flex items-center justify-between gap-2 bg-amber-50 border border-amber-200 text-amber-900 rounded-md px-2 py-1 text-[11px]">
                      <span className="truncate">
                        <strong>{t.fallbackBadgeTitle}:</strong> {draftResult.fallback_reason}
                      </span>
                      <button
                        type="button"
                        disabled={draftLoading}
                        onClick={handleGenerateDraft}
                        className="shrink-0 font-bold text-amber-900 underline hover:text-amber-950"
                      >
                        {t.retryBtn}
                      </button>
                    </div>
                  )}
                  <p className="text-xs sm:text-sm text-slate-800 whitespace-pre-wrap leading-relaxed">
                    {draftResult.draft_vernacular}
                  </p>
                  {draftResult.audio_url && (
                    <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-1.5 flex items-center gap-2">
                      <Volume2 className="w-3.5 h-3.5 text-emerald-700 shrink-0" />
                      <audio
                        controls
                        src={mediaUrl(draftResult.audio_url) || ""}
                        className="w-full h-7"
                      />
                    </div>
                  )}
                  <details className="text-[11px] text-slate-600">
                    <summary className="cursor-pointer font-semibold text-emerald-700">
                      {t.englishTranslationLabel}
                    </summary>
                    <p className="mt-1">{draftResult.draft_english}</p>
                  </details>
                  <button
                    type="button"
                    onClick={() => copyText(draftResult.draft_vernacular, "wa-draft")}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 hover:text-emerald-900"
                  >
                    {copiedId === "wa-draft" ? (
                      <>
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        <span>{t.copiedDraftLabel}</span>
                      </>
                    ) : (
                      <>
                        <Copy className="w-3.5 h-3.5" />
                        <span>{t.copyDraftBtn}</span>
                      </>
                    )}
                  </button>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function SliderControl({
  label,
  value,
  min,
  max,
  step,
  prefix = "",
  onChange,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  prefix?: string;
  onChange: (val: number) => void;
}) {
  return (
    <div className="bg-white border border-slate-200 rounded-lg p-2.5 space-y-1.5">
      <div className="flex items-center justify-between gap-2">
        <span className="font-medium text-slate-600">{label}</span>
        <div className="flex items-center gap-0.5">
          {prefix && <span className="text-slate-400">{prefix}</span>}
          <input
            type="number"
            min={min}
            step={step}
            value={value}
            onChange={(e) => onChange(Math.max(min, Number(e.target.value) || 0))}
            className="w-20 text-right font-bold text-slate-900 border border-slate-200 rounded px-1.5 py-0.5"
          />
        </div>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={Math.min(max, Math.max(min, value))}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full accent-emerald-600 cursor-pointer"
      />
    </div>
  );
}

function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="border border-dashed border-slate-300 rounded-2xl p-8 text-center bg-slate-50/70">
      <h3 className="text-base font-bold text-slate-800">{title}</h3>
      <p className="text-xs sm:text-sm text-slate-600 max-w-md mx-auto mt-2 leading-relaxed">
        {description}
      </p>
    </div>
  );
}

function KpiCard({
  label,
  value,
  accent,
}: {
  label: string;
  value: string;
  accent: "emerald" | "amber" | "slate" | "rose";
}) {
  const styles =
    accent === "emerald"
      ? "bg-emerald-50 border-emerald-200 text-emerald-900"
      : accent === "amber"
      ? "bg-amber-50 border-amber-200 text-amber-900"
      : accent === "rose"
      ? "bg-rose-50 border-rose-200 text-rose-900"
      : "bg-slate-50 border-slate-200 text-slate-900";

  return (
    <div className={`border rounded-xl p-3 min-w-0 ${styles}`}>
      <div className="text-[11px] font-medium opacity-80 leading-snug break-words">{label}</div>
      <div className="text-base sm:text-lg font-extrabold mt-0.5 break-words">{value}</div>
    </div>
  );
}

function DetailRow({
  label,
  value,
  highlight = false,
}: {
  label: string;
  value: string;
  highlight?: boolean;
}) {
  return (
    <div className="flex justify-between gap-2 border-b border-slate-100 pb-1.5 last:border-none last:pb-0 min-w-0">
      <span className="text-slate-500 text-xs shrink-0">{label}</span>
      <span
        className={`text-xs text-right break-words min-w-0 ${
          highlight ? "font-bold text-emerald-700" : "font-medium text-slate-800"
        }`}
      >
        {value}
      </span>
    </div>
  );
}
