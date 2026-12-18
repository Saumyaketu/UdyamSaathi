"use client";

import React, { useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Copy,
  FileDown,
  FileText,
  IndianRupee,
  RotateCcw,
  ShieldCheck,
  ShoppingBag,
  TrendingUp,
} from "lucide-react";
import { mediaUrl } from "@/lib/api";
import type {
  ActiveFlow,
  CatalogProduct,
  Flow1VoiceResponse,
  Flow2DocResponse,
  LedgerEntry,
  LedgerSummary,
} from "@/lib/types";

interface WorkspacePanelProps {
  activeTab: ActiveFlow;
  onSelectTab: (tab: ActiveFlow) => void;
  flow1Data: Flow1VoiceResponse | null;
  flow2Data: Flow2DocResponse | null;
  ledgerEntries: LedgerEntry[];
  ledgerSummary: LedgerSummary;
  catalogProducts: CatalogProduct[];
  onResetLedger: () => void;
}

export default function WorkspacePanel({
  activeTab,
  onSelectTab,
  flow1Data,
  flow2Data,
  ledgerEntries,
  ledgerSummary,
  catalogProducts,
  onResetLedger,
}: WorkspacePanelProps) {
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const copyText = async (text: string, id: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch {
      // Ignore clipboard permission errors
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm flex flex-col h-full overflow-hidden">
      {/* Workspace Tabs */}
      <div className="border-b border-slate-200 bg-slate-50 px-4 pt-3 flex items-center justify-between gap-2 flex-wrap">
        <div className="flex gap-1.5">
          <button
            onClick={() => onSelectTab("flow1")}
            className={`px-3 py-2 text-xs sm:text-sm font-semibold rounded-t-lg border-b-2 transition flex items-center gap-1.5 ${
              activeTab === "flow1"
                ? "border-emerald-600 text-emerald-700 bg-white"
                : "border-transparent text-slate-600 hover:text-slate-900"
            }`}
          >
            <TrendingUp className="w-4 h-4" />
            <span>Unit Economics</span>
          </button>
          <button
            onClick={() => onSelectTab("flow2")}
            className={`px-3 py-2 text-xs sm:text-sm font-semibold rounded-t-lg border-b-2 transition flex items-center gap-1.5 ${
              activeTab === "flow2"
                ? "border-emerald-600 text-emerald-700 bg-white"
                : "border-transparent text-slate-600 hover:text-slate-900"
            }`}
          >
            <FileText className="w-4 h-4" />
            <span>Mudra &amp; Udyam</span>
          </button>
          <button
            onClick={() => onSelectTab("flow3")}
            className={`px-3 py-2 text-xs sm:text-sm font-semibold rounded-t-lg border-b-2 transition flex items-center gap-1.5 ${
              activeTab === "flow3"
                ? "border-emerald-600 text-emerald-700 bg-white"
                : "border-transparent text-slate-600 hover:text-slate-900"
            }`}
          >
            <BookOpen className="w-4 h-4" />
            <span>Khata &amp; Catalog</span>
          </button>
        </div>
        <span className="text-[11px] font-medium text-slate-500 pb-2">
          Live Founder Workspace
        </span>
      </div>

      {/* Panel Body */}
      <div className="p-4 sm:p-5 overflow-y-auto flex-1 space-y-4">
        {activeTab === "flow1" && (
          <>
            {!flow1Data ? (
              <EmptyState
                title="Voice Idea Validation & Unit Economics"
                description="Record a regional voice note or try the sample Jaipur Pickle preset in the WhatsApp chat to generate live break-even math, local cost breakdown, and risk alerts."
              />
            ) : (
              <div className="space-y-4">
                <div className="flex items-start justify-between gap-3 bg-emerald-50 border border-emerald-200 rounded-xl p-3.5">
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
                      {flow1Data.unit_economics.city_or_region}
                    </div>
                    <h3 className="text-lg font-bold text-slate-900">
                      {flow1Data.unit_economics.business_type}
                    </h3>
                    <p className="text-xs text-slate-600 mt-0.5">
                      {flow1Data.english_summary}
                    </p>
                  </div>
                  <span className="text-xs font-semibold bg-white border border-emerald-200 text-emerald-800 px-2.5 py-1 rounded-full shrink-0">
                    Capital: ₹{flow1Data.unit_economics.capital_inr.toLocaleString("en-IN")}
                  </span>
                </div>

                {/* KPI Grid */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                  <KpiCard
                    label={`Selling / ${flow1Data.unit_economics.unit_name}`}
                    value={`₹${flow1Data.unit_economics.selling_price_inr}`}
                    accent="emerald"
                  />
                  <KpiCard
                    label="Direct Cost / Unit"
                    value={`₹${flow1Data.unit_economics.variable_cost_inr}`}
                    accent="slate"
                  />
                  <KpiCard
                    label="Break-Even / Mo"
                    value={
                      flow1Data.unit_economics.break_even_units !== null
                        ? `${flow1Data.unit_economics.break_even_units} units`
                        : "N/A"
                    }
                    accent="amber"
                  />
                  <KpiCard
                    label="Est. Monthly Profit"
                    value={`₹${flow1Data.unit_economics.projected_monthly_profit_inr.toLocaleString("en-IN")}`}
                    accent="emerald"
                  />
                </div>

                {/* Cost Breakdown */}
                <div className="border border-slate-200 rounded-xl p-3.5">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2.5">
                    Per-Unit Cost Breakdown ({flow1Data.unit_economics.unit_name})
                  </h4>
                  <div className="space-y-2">
                    {flow1Data.unit_economics.cost_breakdown.map((c, idx) => (
                      <div key={idx} className="flex items-center justify-between text-sm">
                        <span className="text-slate-700">{c.item}</span>
                        <span className="font-semibold text-slate-900">₹{c.cost_inr}</span>
                      </div>
                    ))}
                    <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-sm font-bold text-emerald-700">
                      <span>Contribution Margin / Unit</span>
                      <span>₹{flow1Data.unit_economics.contribution_margin_inr}</span>
                    </div>
                  </div>
                </div>

                {/* Mudra Fit & Risks */}
                <div className="grid sm:grid-cols-2 gap-3">
                  <div className="border border-amber-200 bg-amber-50/70 rounded-xl p-3.5">
                    <div className="flex items-center gap-1.5 text-amber-800 font-bold text-xs uppercase mb-2">
                      <AlertTriangle className="w-4 h-4" />
                      <span>Local Risk Watchlist</span>
                    </div>
                    <ul className="space-y-1.5 text-xs text-slate-700 list-disc pl-4">
                      {flow1Data.unit_economics.risks.map((r, i) => (
                        <li key={i}>{r}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="border border-blue-200 bg-blue-50/70 rounded-xl p-3.5">
                    <div className="flex items-center gap-1.5 text-blue-800 font-bold text-xs uppercase mb-2">
                      <IndianRupee className="w-4 h-4" />
                      <span>Recommended Credit Fit</span>
                    </div>
                    <div className="text-sm font-bold text-slate-900">
                      {flow1Data.unit_economics.recommended_mudra_tier}
                    </div>
                    <div className="text-xs text-slate-700 mt-1">
                      Limit: {flow1Data.unit_economics.mudra_limit_label} (Zero collateral)
                    </div>
                    <p className="text-[11px] text-slate-500 mt-2">
                      {flow1Data.unit_economics.assumptions_note}
                    </p>
                  </div>
                </div>
              </div>
            )}
          </>
        )}

        {activeTab === "flow2" && (
          <>
            {!flow2Data ? (
              <EmptyState
                title="PII-Masked OCR → Udyam & PM Mudra Pre-Fill"
                description="Upload a synthetic ID card or click the Flow 2 preset in the chat to see live Aadhaar/PAN masking, grounded MSME/GST eligibility, and a downloadable bilingual PDF."
              />
            ) : (
              <div className="space-y-4">
                {/* Privacy Banner */}
                <div className="bg-emerald-900 text-white rounded-xl p-3.5 flex items-center justify-between gap-3">
                  <div className="flex items-center gap-2.5">
                    <ShieldCheck className="w-6 h-6 text-emerald-300 shrink-0" />
                    <div>
                      <div className="text-sm font-bold">
                        PII Protection Active • {flow2Data.extracted_fields.masked_id_number}
                      </div>
                      <div className="text-xs text-emerald-200">
                        Raw ID upload processed in-memory only; digits masked before display &amp; PDF export.
                      </div>
                    </div>
                  </div>
                </div>

                {/* Redacted Preview + Extracted Fields */}
                <div className="grid sm:grid-cols-2 gap-3">
                  <div className="border border-slate-200 rounded-xl p-3.5 space-y-2 text-sm">
                    <h4 className="text-xs font-bold uppercase text-slate-500">
                      Extracted &amp; Masked Fields
                    </h4>
                    <DetailRow label="Applicant" value={flow2Data.extracted_fields.holder_name} />
                    <DetailRow label="Document" value={flow2Data.extracted_fields.doc_type} />
                    <DetailRow
                      label="Masked ID"
                      value={flow2Data.extracted_fields.masked_id_number}
                      highlight
                    />
                    <DetailRow label="Location" value={flow2Data.extracted_fields.city_or_state} />
                    <DetailRow
                      label="Activity"
                      value={flow2Data.extracted_fields.business_activity}
                    />
                  </div>

                  {flow2Data.redacted_preview_url ? (
                    <div className="border border-slate-200 rounded-xl p-3 flex flex-col items-center justify-center bg-slate-50">
                      <img
                        src={mediaUrl(flow2Data.redacted_preview_url) || ""}
                        alt="PII Masked Preview"
                        className="rounded-lg max-h-44 object-contain border border-slate-200"
                      />
                      <span className="text-[11px] text-slate-500 mt-1.5">
                        Auto-blurred ID number band (ephemeral preview)
                      </span>
                    </div>
                  ) : (
                    <div className="border border-dashed border-slate-300 rounded-xl p-4 flex flex-col items-center justify-center text-center text-xs text-slate-500 bg-slate-50">
                      <ShieldCheck className="w-7 h-7 text-emerald-600 mb-1" />
                      <span>Synthetic mock ID fields extracted cleanly without storing raw documents.</span>
                    </div>
                  )}
                </div>

                {/* Grounded Eligibility */}
                <div className="border border-slate-200 rounded-xl p-3.5 space-y-2.5">
                  <h4 className="text-xs font-bold uppercase text-slate-500">
                    Grounded Scheme Eligibility (Verified Rules)
                  </h4>
                  <div className="grid sm:grid-cols-3 gap-2.5 text-xs">
                    <div className="bg-slate-50 border border-slate-200 rounded-lg p-2.5">
                      <div className="font-bold text-emerald-700">
                        {flow2Data.eligibility.udyam_category}
                      </div>
                      <p className="text-slate-600 mt-1">{flow2Data.eligibility.udyam_rule_summary}</p>
                    </div>
                    <div className="bg-slate-50 border border-slate-200 rounded-lg p-2.5">
                      <div className="font-bold text-blue-700">
                        {flow2Data.eligibility.mudra_category}
                      </div>
                      <p className="text-slate-600 mt-1">
                        {flow2Data.eligibility.mudra_limit_label} • No collateral required.
                      </p>
                    </div>
                    <div className="bg-slate-50 border border-slate-200 rounded-lg p-2.5">
                      <div className="font-bold text-amber-700">GST Threshold Check</div>
                      <p className="text-slate-600 mt-1">{flow2Data.eligibility.gst_status}</p>
                    </div>
                  </div>
                </div>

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
                      <span>Download Bilingual Mudra/Udyam PDF</span>
                    </a>
                  )}
                  <a
                    href={mediaUrl(flow2Data.html_preview_url) || "#"}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-2 bg-slate-100 hover:bg-slate-200 text-slate-800 text-sm font-semibold px-4 py-2.5 rounded-xl border border-slate-300 transition"
                  >
                    <FileText className="w-4 h-4" />
                    <span>Open Printable Bilingual Summary</span>
                  </a>
                </div>

                <div className="text-[11px] text-slate-500 border-t border-slate-100 pt-2">
                  <strong>Grounding Sources:</strong> {flow2Data.eligibility.citations.join(" • ")}
                </div>
              </div>
            )}
          </>
        )}

        {activeTab === "flow3" && (
          <div className="space-y-4">
            {/* Ledger Summary */}
            <div className="flex items-center justify-between gap-2 flex-wrap">
              <div className="grid grid-cols-3 gap-2.5 flex-1 min-w-[260px]">
                <KpiCard
                  label="Total Sales"
                  value={`₹${ledgerSummary.total_sales_inr.toLocaleString("en-IN")}`}
                  accent="emerald"
                />
                <KpiCard
                  label="Total Expenses"
                  value={`₹${ledgerSummary.total_expenses_inr.toLocaleString("en-IN")}`}
                  accent="amber"
                />
                <KpiCard
                  label="Net Cashflow"
                  value={`₹${ledgerSummary.net_cashflow_inr.toLocaleString("en-IN")}`}
                  accent={ledgerSummary.net_cashflow_inr >= 0 ? "emerald" : "slate"}
                />
              </div>
              {ledgerEntries.length > 0 && (
                <button
                  onClick={onResetLedger}
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-rose-600 border border-slate-200 rounded-lg px-2.5 py-2 transition"
                  title="Clear demo ledger"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  <span>Reset</span>
                </button>
              )}
            </div>

            {/* Ledger Table */}
            {ledgerEntries.length === 0 ? (
              <EmptyState
                title="Digital Khata & WhatsApp Catalog"
                description="Snap or upload a handwritten ledger note (or click the Flow 3 preset in chat) to digitize sales, expenses, stock, and auto-generate a shareable product catalog."
              />
            ) : (
              <div className="border border-slate-200 rounded-xl overflow-hidden">
                <table className="w-full text-left text-xs sm:text-sm">
                  <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                    <tr>
                      <th className="py-2 px-3">Item</th>
                      <th className="py-2 px-3">Type</th>
                      <th className="py-2 px-3">Qty</th>
                      <th className="py-2 px-3 text-right">Amount</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {ledgerEntries.map((row, idx) => (
                      <tr key={row.id ?? idx} className="hover:bg-slate-50/70">
                        <td className="py-2 px-3 font-medium text-slate-800">{row.item_name}</td>
                        <td className="py-2 px-3">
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
                        <td className="py-2 px-3 text-slate-600">
                          {row.quantity} {row.unit}
                        </td>
                        <td className="py-2 px-3 text-right font-semibold text-slate-900">
                          ₹{row.amount_inr.toLocaleString("en-IN")}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {/* Catalog Cards */}
            {catalogProducts.length > 0 && (
              <div className="space-y-2.5">
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                  <ShoppingBag className="w-4 h-4 text-emerald-600" />
                  <span>Shareable WhatsApp Catalog Cards</span>
                </h4>
                <div className="grid gap-3">
                  {catalogProducts.map((prod, idx) => {
                    const key = `prod-${prod.id ?? idx}`;
                    return (
                      <div
                        key={key}
                        className="border border-emerald-200 bg-emerald-50/50 rounded-xl p-3.5 space-y-2"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <div className="font-bold text-slate-900 text-sm">
                              {prod.title_vernacular}
                            </div>
                            <div className="text-xs text-slate-600">
                              {prod.title_english} • {prod.unit_label}
                            </div>
                          </div>
                          <span className="bg-emerald-600 text-white font-bold text-xs px-2.5 py-1 rounded-lg">
                            ₹{prod.price_inr}
                          </span>
                        </div>
                        <p className="text-xs text-slate-700">{prod.description_vernacular}</p>
                        <pre className="text-[11px] bg-white border border-slate-200 rounded-lg p-2.5 whitespace-pre-wrap font-sans text-slate-700">
                          {prod.whatsapp_share_text}
                        </pre>
                        <button
                          onClick={() => copyText(prod.whatsapp_share_text, key)}
                          className="inline-flex items-center gap-1.5 text-xs font-semibold bg-emerald-700 hover:bg-emerald-800 text-white px-3 py-1.5 rounded-lg transition"
                        >
                          {copiedId === key ? (
                            <>
                              <CheckCircle2 className="w-3.5 h-3.5" />
                              <span>Copied for WhatsApp!</span>
                            </>
                          ) : (
                            <>
                              <Copy className="w-3.5 h-3.5" />
                              <span>Copy Forwardable WhatsApp Message</span>
                            </>
                          )}
                        </button>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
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
  accent: "emerald" | "amber" | "slate";
}) {
  const styles =
    accent === "emerald"
      ? "bg-emerald-50 border-emerald-200 text-emerald-900"
      : accent === "amber"
      ? "bg-amber-50 border-amber-200 text-amber-900"
      : "bg-slate-50 border-slate-200 text-slate-900";

  return (
    <div className={`border rounded-xl p-3 ${styles}`}>
      <div className="text-[11px] font-medium opacity-75 truncate">{label}</div>
      <div className="text-base sm:text-lg font-extrabold mt-0.5">{value}</div>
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
    <div className="flex justify-between gap-2 border-b border-slate-100 pb-1.5 last:border-none last:pb-0">
      <span className="text-slate-500 text-xs">{label}</span>
      <span
        className={`text-xs text-right ${
          highlight ? "font-bold text-emerald-700" : "font-medium text-slate-800"
        }`}
      >
        {value}
      </span>
    </div>
  );
}
