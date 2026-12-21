"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  CheckCircle2,
  FileDown,
  FileText,
  Languages,
  Loader2,
  Mic,
  Paperclip,
  Send,
  Sparkles,
  Square,
  Volume2,
  X,
} from "lucide-react";
import WorkspacePanel from "@/components/WorkspacePanel";
import {
  deleteLedgerEntry,
  fetchHealth,
  fetchLedgerState,
  mediaUrl,
  regenerateCatalogCard,
  resetLedgerState,
  submitFlow1Voice,
  submitFlow2Doc,
  submitFlow3Khata,
  updateLedgerEntry,
} from "@/lib/api";
import type {
  ActiveFlow,
  CatalogProduct,
  Flow1VoiceResponse,
  Flow2DocResponse,
  HealthResponse,
  LanguageOption,
  LedgerEntry,
  LedgerSummary,
  UnitEconomicsResult,
} from "@/lib/types";

interface ChatMessage {
  id: string;
  sender: "user" | "assistant";
  flow: ActiveFlow;
  text: string;
  englishTranslation?: string;
  transcript?: string;
  audioUrl?: string | null;
  imagePreviewUrl?: string | null;
  pdfUrl?: string | null;
  htmlPreviewUrl?: string | null;
  mode?: "gemini_live" | "demo_fallback";
  fallbackReason?: string | null;
  timestamp: string;
}

const DEFAULT_LANGUAGES: LanguageOption[] = [
  { code: "hi", name: "Hindi", native_name: "हिन्दी" },
  { code: "ta", name: "Tamil", native_name: "தமிழ்" },
  { code: "mr", name: "Marathi", native_name: "मराठी" },
  { code: "bn", name: "Bengali", native_name: "বাংলা" },
  { code: "te", name: "Telugu", native_name: "తెలుగు" },
  { code: "en", name: "English", native_name: "English (India)" },
];

const INITIAL_SUMMARY: LedgerSummary = {
  total_sales_inr: 0,
  total_expenses_inr: 0,
  net_cashflow_inr: 0,
  total_items_count: 0,
};

function pickSupportedAudioMime(): string {
  if (typeof MediaRecorder === "undefined" || !MediaRecorder.isTypeSupported) {
    return "";
  }
  const candidates = [
    "audio/webm;codecs=opus",
    "audio/webm",
    "audio/mp4;codecs=mp4a.40.2",
    "audio/mp4",
    "audio/ogg;codecs=opus",
    "audio/ogg",
  ];
  return candidates.find((mime) => MediaRecorder.isTypeSupported(mime)) || "";
}

function nowTime(): string {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export default function HomePage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [languages, setLanguages] = useState<LanguageOption[]>(DEFAULT_LANGUAGES);
  const [language, setLanguage] = useState<string>("hi");
  const [activeFlow, setActiveFlow] = useState<ActiveFlow>("flow1");
  const [workspaceTab, setWorkspaceTab] = useState<ActiveFlow>("flow1");
  const [mobileView, setMobileView] = useState<"chat" | "workspace">("chat");

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      sender: "assistant",
      flow: "flow1",
      text: "नमस्ते! मैं उद्यमसाथी हूँ — आपका वॉयस-फर्स्ट AI सह-संस्थापक। अपना बिज़नेस आइडिया बोलकर या लिखकर बताएं, ID से मुद्रा/उद्यम फॉर्म बनवाएं, या खाते की फोटो भेजें।",
      englishTranslation:
        "Namaste! I am UdyamSaathi — your voice-first AI co-founder. Tell me your business idea by voice/text, upload a sample ID for Mudra/Udyam forms, or snap a khata page.",
      timestamp: "Now",
    },
  ]);

  const [inputText, setInputText] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [filePreview, setFilePreview] = useState<string | null>(null);
  const [recordedAudio, setRecordedAudio] = useState<Blob | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);

  // Flow 2 parameters
  const [annualTurnover, setAnnualTurnover] = useState<number>(600000);
  const [loanAmount, setLoanAmount] = useState<number>(50000);
  const [stateName, setStateName] = useState<string>("Rajasthan");
  const [supplyType, setSupplyType] = useState<"goods" | "services">("goods");
  const [idConsentChecked, setIdConsentChecked] = useState<boolean>(false);

  // Workspace state
  const [flow1Data, setFlow1Data] = useState<Flow1VoiceResponse | null>(null);
  const [flow1Baseline, setFlow1Baseline] = useState<UnitEconomicsResult | null>(null);
  const [flow2Data, setFlow2Data] = useState<Flow2DocResponse | null>(null);
  const [ledgerEntries, setLedgerEntries] = useState<LedgerEntry[]>([]);
  const [ledgerSummary, setLedgerSummary] = useState<LedgerSummary>(INITIAL_SUMMARY);
  const [catalogProducts, setCatalogProducts] = useState<CatalogProduct[]>([]);

  const chatEndRef = useRef<HTMLDivElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const createdObjectUrlsRef = useRef<Set<string>>(new Set());
  const sentObjectUrlsRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    fetchHealth()
      .then((h) => {
        setHealth(h);
        if (h.supported_languages?.length) {
          setLanguages(h.supported_languages);
        }
      })
      .catch(() => {
        setHealth(null);
      });

    fetchLedgerState()
      .then((data) => {
        setLedgerEntries(data.entries);
        setLedgerSummary(data.summary);
        setCatalogProducts(data.catalog);
      })
      .catch(() => {
        // Backend might not be running yet
      });
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  useEffect(() => {
    const urls = createdObjectUrlsRef.current;
    return () => {
      urls.forEach((url) => URL.revokeObjectURL(url));
      urls.clear();
    };
  }, []);

  const clearAttachment = (revokeIfUnused = true) => {
    if (
      revokeIfUnused &&
      filePreview &&
      !sentObjectUrlsRef.current.has(filePreview)
    ) {
      URL.revokeObjectURL(filePreview);
      createdObjectUrlsRef.current.delete(filePreview);
    }
    setSelectedFile(null);
    setFilePreview(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    clearAttachment(true);
    const previewUrl = URL.createObjectURL(file);
    createdObjectUrlsRef.current.add(previewUrl);
    setSelectedFile(file);
    setFilePreview(previewUrl);
    if (activeFlow === "flow1") {
      setActiveFlow("flow3");
    }
  };

  const toggleRecording = async () => {
    setErrorBanner(null);
    if (isRecording && mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const preferredMime = pickSupportedAudioMime();
      const recorder = preferredMime
        ? new MediaRecorder(stream, { mimeType: preferredMime })
        : new MediaRecorder(stream);
      audioChunksRef.current = [];

      recorder.ondataavailable = (ev) => {
        if (ev.data.size > 0) audioChunksRef.current.push(ev.data);
      };
      recorder.onstop = () => {
        const finalMime = recorder.mimeType || preferredMime || "audio/webm";
        const blob = new Blob(audioChunksRef.current, { type: finalMime });
        setRecordedAudio(blob);
        setActiveFlow("flow1");
        stream.getTracks().forEach((t) => t.stop());
      };
      mediaRecorderRef.current = recorder;
      recorder.start();
      setIsRecording(true);
    } catch {
      setErrorBanner(
        "Microphone access unavailable. You can type your idea or use the 1-click sample presets below."
      );
    }
  };

  const appendUserMessage = (text: string, flow: ActiveFlow, preview?: string | null) => {
    setMessages((prev) => [
      ...prev,
      {
        id: `u-${Date.now()}`,
        sender: "user",
        flow,
        text,
        imagePreviewUrl: preview || null,
        timestamp: nowTime(),
      },
    ]);
  };

  const runFlow1 = async (overrideText?: string, overrideAudio?: Blob | null) => {
    const ideaText = (overrideText ?? inputText).trim();
    const audioToSend = overrideAudio === undefined ? recordedAudio : overrideAudio;
    if (!ideaText && !audioToSend) {
      setErrorBanner("Speak a voice note or type your micro-business idea first.");
      return;
    }

    setErrorBanner(null);
    appendUserMessage(
      audioToSend
        ? `🎙️ Voice note sent${ideaText ? `: "${ideaText}"` : ""}`
        : ideaText,
      "flow1"
    );
    if (!overrideText) setInputText("");
    setRecordedAudio(null);
    setIsLoading(true);

    try {
      const flow1Msgs = messages.filter((m) => m.id !== "welcome" && m.flow === "flow1");
      const flow1History = flow1Msgs
        .flatMap((m, idx): { sender: "user" | "assistant"; text: string }[] => {
          if (m.sender === "user" && m.text.startsWith("🎙️ Voice note sent")) {
            return [];
          }
          if (
            m.sender === "assistant" &&
            m.transcript &&
            m.transcript !== "Voice note processed" &&
            flow1Msgs[idx - 1]?.text.startsWith("🎙️ Voice note sent")
          ) {
            return [
              { sender: "user", text: m.transcript },
              { sender: "assistant", text: m.text },
            ];
          }
          return [{ sender: m.sender, text: m.text }];
        })
        .slice(-8);
      const res = await submitFlow1Voice({
        language,
        text: ideaText || undefined,
        audioBlob: audioToSend,
        history: flow1History,
        currentContext: flow1Data?.unit_economics
          ? (flow1Data.unit_economics as unknown as Record<string, unknown>)
          : null,
      });
      if (res.unit_economics) {
        setFlow1Data(res);
        setFlow1Baseline(res.unit_economics);
        setWorkspaceTab("flow1");
      }
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          sender: "assistant",
          flow: "flow1",
          text: res.reply_vernacular,
          englishTranslation: res.reply_english,
          transcript: res.transcript,
          audioUrl: mediaUrl(res.audio_url),
          mode: res.mode,
          fallbackReason: res.fallback_reason,
          timestamp: nowTime(),
        },
      ]);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Could not reach backend API");
    } finally {
      setIsLoading(false);
    }
  };

  const runFlow2 = async (isSamplePreset = false) => {
    setErrorBanner(null);
    const fileToSend = isSamplePreset ? null : selectedFile;
    if (fileToSend && !idConsentChecked) {
      setErrorBanner(
        "Please check the privacy consent box before uploading an ID image (use a synthetic mock ID for demos)."
      );
      return;
    }

    const previewToKeep = isSamplePreset ? null : filePreview;
    if (previewToKeep) {
      sentObjectUrlsRef.current.add(previewToKeep);
    }

    const labelText = fileToSend
      ? `🪪 Uploaded ID/Note: ${fileToSend.name} (${supplyType === "services" ? "Services" : "Goods"}, Turnover ₹${annualTurnover.toLocaleString("en-IN")}, Loan ₹${loanAmount.toLocaleString("en-IN")})`
      : `🪪 Check Udyam & PM Mudra eligibility (Sample Mock ID, ${supplyType === "services" ? "Services" : "Goods"}, ${stateName}, Loan ₹${loanAmount.toLocaleString("en-IN")})`;

    appendUserMessage(labelText, "flow2", previewToKeep);
    if (!isSamplePreset) clearAttachment(false);
    setIsLoading(true);

    try {
      const res = await submitFlow2Doc({
        language,
        annualTurnoverInr: annualTurnover,
        loanAmountInr: loanAmount,
        state: stateName,
        supplyType,
        businessName: flow1Data?.unit_economics?.business_type || "Homemade Pickles & Masala",
        notes: inputText.trim() || undefined,
        documentFile: fileToSend,
      });
      setFlow2Data(res);
      setWorkspaceTab("flow2");
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          sender: "assistant",
          flow: "flow2",
          text: res.reply_vernacular,
          englishTranslation: res.reply_english,
          audioUrl: mediaUrl(res.audio_url),
          pdfUrl: mediaUrl(res.pdf_url),
          htmlPreviewUrl: mediaUrl(res.html_preview_url),
          mode: res.mode,
          fallbackReason: res.fallback_reason,
          timestamp: nowTime(),
        },
      ]);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Document check failed");
    } finally {
      setIsLoading(false);
    }
  };

  const runFlow3 = async (isSamplePreset = false) => {
    setErrorBanner(null);
    const noteText = isSamplePreset
      ? "14 mango pickle jars sold ₹1960, mustard oil & spices ₹760, 40 glass jars stock"
      : inputText.trim();

    const fileToSend = isSamplePreset ? null : selectedFile;
    const previewToKeep = isSamplePreset ? null : filePreview;
    if (previewToKeep) {
      sentObjectUrlsRef.current.add(previewToKeep);
    }

    const labelText = fileToSend
      ? `📒 Snapped Khata / Product Photo: ${fileToSend.name}${noteText ? ` — ${noteText}` : ""}`
      : `📒 Update Khata & Catalog: ${noteText || "Sample handwritten khata"}`;

    appendUserMessage(labelText, "flow3", previewToKeep);
    if (!isSamplePreset) {
      clearAttachment(false);
      setInputText("");
    }
    setIsLoading(true);

    try {
      const res = await submitFlow3Khata({
        language,
        notes: noteText || undefined,
        imageFile: fileToSend,
      });
      const latest = await fetchLedgerState();
      setLedgerEntries(latest.entries);
      setLedgerSummary(latest.summary);
      setCatalogProducts(latest.catalog);
      setWorkspaceTab("flow3");
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          sender: "assistant",
          flow: "flow3",
          text: res.reply_vernacular,
          englishTranslation: res.reply_english,
          audioUrl: mediaUrl(res.audio_url),
          mode: res.mode,
          fallbackReason: res.fallback_reason,
          timestamp: nowTime(),
        },
      ]);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Khata extraction failed");
    } finally {
      setIsLoading(false);
    }
  };

  const handleSend = () => {
    if (activeFlow === "flow1") {
      runFlow1();
    } else if (activeFlow === "flow2") {
      runFlow2(false);
    } else {
      runFlow3(false);
    }
  };

  const handleResetLedger = async () => {
    await resetLedgerState();
    setLedgerEntries([]);
    setLedgerSummary(INITIAL_SUMMARY);
    setCatalogProducts([]);
  };

  const handleUpdateUnitEconomics = (updated: UnitEconomicsResult) => {
    setFlow1Data((prev) => (prev ? { ...prev, unit_economics: updated } : prev));
  };

  const handleEditLedgerEntry = async (
    entryId: number,
    updates: Partial<Pick<LedgerEntry, "item_name" | "category" | "quantity" | "unit" | "amount_inr">>
  ) => {
    try {
      const res = await updateLedgerEntry(entryId, updates);
      if (res.entry) {
        setLedgerEntries((prev) =>
          prev.map((row) => (row.id === entryId ? (res.entry as LedgerEntry) : row))
        );
      }
      setLedgerSummary(res.summary);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to update row");
    }
  };

  const handleDeleteLedgerEntry = async (entryId: number) => {
    try {
      const res = await deleteLedgerEntry(entryId);
      setLedgerEntries((prev) => prev.filter((row) => row.id !== entryId));
      setLedgerSummary(res.summary);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to delete row");
    }
  };

  const handleRegenerateCatalogCard = async (productId: number) => {
    try {
      const res = await regenerateCatalogCard(productId, language);
      setCatalogProducts((prev) =>
        prev.map((p) => (p.id === productId ? { ...p, image_url: res.image_url } : p))
      );
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to generate card PNG");
    }
  };

  return (
    <div className="min-h-[100dvh] flex flex-col bg-slate-100">
      {/* Top Navbar */}
      <header className="bg-white border-b border-slate-200 px-4 py-2.5 sticky top-0 z-20">
        <div className="max-w-7xl mx-auto flex items-center justify-between gap-3 flex-wrap">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-emerald-700 text-white flex items-center justify-center font-extrabold text-base shadow-sm">
              उ
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="font-extrabold text-slate-900 text-base sm:text-lg leading-none">
                  UdyamSaathi
                </h1>
                <span className="text-[10px] font-bold uppercase tracking-wider bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full">
                  GHCI 27 • PS1
                </span>
              </div>
              <p className="text-[11px] text-slate-500 mt-0.5">
                Voice-First Vernacular AI Co-Founder for Micro-Entrepreneurs
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 flex-wrap">
            {/* Backend Status Badge */}
            <div
              className={`text-[11px] font-semibold px-2.5 py-1 rounded-full border flex items-center gap-1.5 ${
                health
                  ? health.live_gemini_enabled
                    ? "bg-emerald-50 border-emerald-200 text-emerald-800"
                    : "bg-amber-50 border-amber-200 text-amber-800"
                  : "bg-rose-50 border-rose-200 text-rose-700"
              }`}
            >
              <span
                className={`w-2 h-2 rounded-full ${
                  health
                    ? health.live_gemini_enabled
                      ? "bg-emerald-500"
                      : "bg-amber-500"
                    : "bg-rose-500"
                }`}
              />
              <span>
                {!health
                  ? "Backend Offline (Start FastAPI :8000)"
                  : health.live_gemini_enabled
                  ? `Gemini Live + Edge TTS`
                  : "Grounded Demo Mode + Edge TTS"}
              </span>
            </div>

            {/* Language Selector */}
            <div className="flex items-center gap-1.5 bg-slate-100 border border-slate-200 rounded-xl px-2.5 py-1">
              <Languages className="w-4 h-4 text-emerald-700" />
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                aria-label="Select regional language"
                className="bg-transparent text-xs sm:text-sm font-semibold text-slate-800 focus:outline-none"
              >
                {languages.map((lang) => (
                  <option key={lang.code} value={lang.code}>
                    {lang.native_name} ({lang.name})
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>
      </header>

      {/* Mobile View Switcher */}
      <div className="lg:hidden px-4 pt-3 flex gap-2">
        <button
          onClick={() => setMobileView("chat")}
          className={`flex-1 py-2 text-xs font-bold rounded-xl border ${
            mobileView === "chat"
              ? "bg-emerald-700 text-white border-emerald-700"
              : "bg-white text-slate-700 border-slate-200"
          }`}
        >
          WhatsApp Voice Chat
        </button>
        <button
          onClick={() => setMobileView("workspace")}
          className={`flex-1 py-2 text-xs font-bold rounded-xl border ${
            mobileView === "workspace"
              ? "bg-emerald-700 text-white border-emerald-700"
              : "bg-white text-slate-700 border-slate-200"
          }`}
        >
          Founder Workspace
        </button>
      </div>

      {/* Main Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto p-3 sm:p-4 grid lg:grid-cols-12 gap-4 items-stretch">
        {/* Left: WhatsApp-Style Mobile Simulator */}
        <section
          className={`lg:col-span-5 flex flex-col h-[72dvh] min-h-[480px] lg:h-[calc(100dvh-100px)] bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden ${
            mobileView === "workspace" ? "hidden lg:flex" : "flex"
          }`}
        >
          {/* WhatsApp Header */}
          <div className="bg-[#075e54] text-white px-4 py-3 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-full bg-emerald-400/20 border border-emerald-300/40 flex items-center justify-center font-bold">
                US
              </div>
              <div>
                <div className="font-bold text-sm flex items-center gap-1.5">
                  <span>UdyamSaathi AI</span>
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-300" />
                </div>
                <div className="text-[11px] text-emerald-100">
                  {isRecording
                    ? "Recording voice note..."
                    : isLoading
                    ? "Typing & generating regional voice..."
                    : "WhatsApp Voice Simulator • Online"}
                </div>
              </div>
            </div>
            <span className="text-[10px] bg-white/15 px-2 py-1 rounded-full font-medium">
              Zero-UI Mode
            </span>
          </div>

          {/* Chat Feed */}
          <div className="flex-1 wa-wallpaper p-3.5 overflow-y-auto space-y-3">
            {messages.map((msg) => {
              const isUser = msg.sender === "user";
              return (
                <div
                  key={msg.id}
                  className={`flex ${isUser ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[88%] rounded-2xl px-3.5 py-2.5 shadow-sm text-sm space-y-2 ${
                      isUser
                        ? "bg-[#d9fdd3] text-slate-900 rounded-tr-sm"
                        : "bg-white text-slate-900 rounded-tl-sm border border-slate-200/70"
                    }`}
                  >
                    {msg.imagePreviewUrl && (
                      <img
                        src={msg.imagePreviewUrl}
                        alt="Uploaded attachment"
                        className="rounded-lg max-h-40 object-cover border border-slate-200"
                      />
                    )}

                    {msg.transcript && (
                      <div className="text-[11px] bg-slate-100 rounded-lg px-2.5 py-1.5 text-slate-600 border border-slate-200">
                        <span className="font-semibold">Heard:</span> &ldquo;{msg.transcript}&rdquo;
                      </div>
                    )}

                    <p className="whitespace-pre-wrap leading-relaxed">{msg.text}</p>

                    {msg.audioUrl && (
                      <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-2 flex flex-col gap-1">
                        <div className="flex items-center gap-1.5 text-[11px] font-semibold text-emerald-800">
                          <Volume2 className="w-3.5 h-3.5" />
                          <span>Regional Voice Reply (Edge Neural TTS)</span>
                        </div>
                        <audio controls src={msg.audioUrl} className="w-full h-8" />
                      </div>
                    )}

                    {(msg.pdfUrl || msg.htmlPreviewUrl) && (
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {msg.pdfUrl && (
                          <a
                            href={msg.pdfUrl}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 text-xs font-semibold bg-emerald-600 text-white px-2.5 py-1.5 rounded-lg hover:bg-emerald-700"
                          >
                            <FileDown className="w-3.5 h-3.5" />
                            <span>Mudra/Udyam PDF</span>
                          </a>
                        )}
                        {msg.htmlPreviewUrl && (
                          <a
                            href={msg.htmlPreviewUrl}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 text-xs font-semibold bg-slate-100 text-slate-800 px-2.5 py-1.5 rounded-lg border border-slate-300 hover:bg-slate-200"
                          >
                            <FileText className="w-3.5 h-3.5" />
                            <span>Bilingual Form</span>
                          </a>
                        )}
                      </div>
                    )}

                    {msg.englishTranslation && (
                      <details className="text-[11px] text-slate-600 border-t border-slate-100 pt-1.5">
                        <summary className="cursor-pointer font-semibold text-emerald-700 hover:underline">
                          English Summary (For Judges / Mentors)
                        </summary>
                        <p className="mt-1 leading-relaxed">{msg.englishTranslation}</p>
                      </details>
                    )}

                    <div className="flex items-center justify-between gap-2 text-[10px] text-slate-400">
                      <span>
                        {msg.mode
                          ? msg.mode === "gemini_live"
                            ? "Gemini Live"
                            : "Grounded Demo"
                          : ""}
                      </span>
                      <span>{msg.timestamp}</span>
                    </div>
                  </div>
                </div>
              );
            })}

            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-white rounded-2xl px-3.5 py-2.5 shadow-sm border border-slate-200 flex items-center gap-2 text-xs text-slate-600">
                  <Loader2 className="w-4 h-4 animate-spin text-emerald-600" />
                  <span>Analyzing &amp; synthesizing regional voice note...</span>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          {/* Error Banner */}
          {errorBanner && (
            <div className="bg-rose-50 border-t border-rose-200 px-3 py-2 text-xs text-rose-700 flex items-center justify-between">
              <span>{errorBanner}</span>
              <button onClick={() => setErrorBanner(null)}>
                <X className="w-4 h-4" />
              </button>
            </div>
          )}

          {/* Quick Demo Presets */}
          <div className="bg-slate-50 border-t border-slate-200 px-3 py-2 flex items-center gap-1.5 overflow-x-auto">
            <span className="text-[10px] font-bold uppercase text-slate-400 shrink-0 flex items-center gap-1">
              <Sparkles className="w-3 h-3 text-emerald-600" /> Try:
            </span>
            <button
              disabled={isLoading}
              onClick={() => {
                setActiveFlow("flow1");
                runFlow1(
                  "मैं जयपुर में ₹15,000 से घर का बना अचार का बिज़नेस शुरू करना चाहती हूँ।",
                  null
                );
              }}
              className="shrink-0 text-[11px] font-semibold bg-white hover:bg-emerald-50 border border-slate-200 text-slate-700 px-2.5 py-1 rounded-full transition"
            >
              🎙️ Pickle ₹15k (Jaipur)
            </button>
            <button
              disabled={isLoading}
              onClick={() => {
                setActiveFlow("flow2");
                runFlow2(true);
              }}
              className="shrink-0 text-[11px] font-semibold bg-white hover:bg-emerald-50 border border-slate-200 text-slate-700 px-2.5 py-1 rounded-full transition"
            >
              🪪 Mock ID → Mudra PDF
            </button>
            <button
              disabled={isLoading}
              onClick={() => {
                setActiveFlow("flow3");
                runFlow3(true);
              }}
              className="shrink-0 text-[11px] font-semibold bg-white hover:bg-emerald-50 border border-slate-200 text-slate-700 px-2.5 py-1 rounded-full transition"
            >
              📒 Khata Snap → Catalog
            </button>
          </div>

          {/* Flow Selector & Optional Flow 2 Params */}
          <div className="bg-white border-t border-slate-200 px-3 pt-2 space-y-2">
            <div className="flex gap-1">
              {(
                [
                  { id: "flow1", label: "1. Voice Idea" },
                  { id: "flow2", label: "2. ID → Mudra PDF" },
                  { id: "flow3", label: "3. Khata → Catalog" },
                ] as const
              ).map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => {
                    setActiveFlow(tab.id);
                    setWorkspaceTab(tab.id);
                  }}
                  className={`flex-1 py-1 text-[11px] font-bold rounded-lg transition ${
                    activeFlow === tab.id
                      ? "bg-emerald-100 text-emerald-800"
                      : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {activeFlow === "flow2" && (
              <div className="space-y-2 text-[11px]">
                {/* Goods vs Services GST Toggle */}
                <div className="flex items-center justify-between gap-2 bg-slate-50 border border-slate-200 rounded-lg px-2 py-1.5">
                  <span className="font-semibold text-slate-600">Business Type (GST):</span>
                  <div className="inline-flex rounded-md bg-white border border-slate-200 p-0.5">
                    <button
                      type="button"
                      onClick={() => setSupplyType("goods")}
                      className={`px-2 py-0.5 rounded font-bold transition ${
                        supplyType === "goods"
                          ? "bg-emerald-700 text-white"
                          : "text-slate-600 hover:bg-slate-100"
                      }`}
                    >
                      Goods (₹40L)
                    </button>
                    <button
                      type="button"
                      onClick={() => setSupplyType("services")}
                      className={`px-2 py-0.5 rounded font-bold transition ${
                        supplyType === "services"
                          ? "bg-emerald-700 text-white"
                          : "text-slate-600 hover:bg-slate-100"
                      }`}
                    >
                      Services (₹20L)
                    </button>
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-1.5">
                  <label className="flex flex-col text-slate-500">
                    <span>Turnover (₹/yr)</span>
                    <input
                      type="number"
                      value={annualTurnover}
                      onChange={(e) => setAnnualTurnover(Number(e.target.value) || 0)}
                      className="border border-slate-200 rounded-md px-2 py-1 text-slate-800 font-semibold min-w-0"
                    />
                  </label>
                  <label className="flex flex-col text-slate-500">
                    <span>Mudra Loan (₹)</span>
                    <input
                      type="number"
                      value={loanAmount}
                      onChange={(e) => setLoanAmount(Number(e.target.value) || 0)}
                      className="border border-slate-200 rounded-md px-2 py-1 text-slate-800 font-semibold min-w-0"
                    />
                  </label>
                  <label className="flex flex-col text-slate-500">
                    <span>State</span>
                    <input
                      type="text"
                      value={stateName}
                      onChange={(e) => setStateName(e.target.value)}
                      className="border border-slate-200 rounded-md px-2 py-1 text-slate-800 font-semibold min-w-0"
                    />
                  </label>
                </div>

                <label className="flex items-start gap-2 bg-amber-50 border border-amber-200 rounded-lg px-2.5 py-1.5 text-[10.5px] text-amber-900 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={idConsentChecked}
                    onChange={(e) => setIdConsentChecked(e.target.checked)}
                    className="mt-0.5 accent-emerald-700"
                  />
                  <span>
                    I consent to in-memory OCR &amp; automatic PII masking before display/PDF.
                    Raw ID images are <strong>never stored</strong> (use synthetic mock IDs for demos).
                  </span>
                </label>
              </div>
            )}

            {/* Attachment / Voice Ready Chip */}
            {(selectedFile || recordedAudio) && (
              <div className="flex items-center justify-between bg-emerald-50 border border-emerald-200 rounded-lg px-2.5 py-1.5 text-xs text-emerald-800">
                <span className="truncate">
                  {recordedAudio
                    ? "🎙️ Voice note recorded — click Send to analyze"
                    : `📎 ${selectedFile?.name}`}
                </span>
                <button
                  onClick={() => {
                    clearAttachment();
                    setRecordedAudio(null);
                  }}
                  className="text-emerald-700 hover:text-rose-600"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            )}
          </div>

          {/* Bottom Composer */}
          <div className="bg-white p-2.5 flex items-center gap-2">
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              onChange={handleFileChange}
              className="hidden"
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="p-2.5 rounded-full bg-slate-100 hover:bg-slate-200 text-slate-700 transition"
              title="Attach ID card or handwritten khata image"
            >
              <Paperclip className="w-4 h-4" />
            </button>

            <button
              type="button"
              onClick={toggleRecording}
              className={`p-2.5 rounded-full transition ${
                isRecording
                  ? "bg-rose-600 text-white animate-pulse"
                  : "bg-slate-100 hover:bg-emerald-100 text-emerald-700"
              }`}
              title={isRecording ? "Stop recording" : "Record regional voice note"}
            >
              {isRecording ? <Square className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
            </button>

            <input
              type="text"
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  handleSend();
                }
              }}
              placeholder={
                activeFlow === "flow1"
                  ? "Speak or type idea in Hindi/Tamil/English..."
                  : activeFlow === "flow2"
                  ? "Optional note + click Send to pre-fill form..."
                  : "Optional khata note or attach ledger photo..."
              }
              className="flex-1 bg-slate-100 border border-slate-200 rounded-full px-3.5 py-2 text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
            />

            <button
              type="button"
              disabled={isLoading}
              onClick={handleSend}
              className="p-2.5 rounded-full bg-[#075e54] hover:bg-[#064e46] disabled:opacity-50 text-white transition"
              title="Send"
            >
              <Send className="w-4 h-4" />
            </button>
          </div>
        </section>

        {/* Right: Live Founder Workspace */}
        <section
          className={`lg:col-span-7 min-h-[520px] lg:h-[calc(100dvh-100px)] ${
            mobileView === "chat" ? "hidden lg:block" : "block"
          }`}
        >
          <WorkspacePanel
            activeTab={workspaceTab}
            onSelectTab={setWorkspaceTab}
            language={language}
            flow1Data={flow1Data}
            flow1Baseline={flow1Baseline}
            onUpdateUnitEconomics={handleUpdateUnitEconomics}
            flow2Data={flow2Data}
            ledgerEntries={ledgerEntries}
            ledgerSummary={ledgerSummary}
            catalogProducts={catalogProducts}
            onResetLedger={handleResetLedger}
            onEditLedgerEntry={handleEditLedgerEntry}
            onDeleteLedgerEntry={handleDeleteLedgerEntry}
            onRegenerateCatalogCard={handleRegenerateCatalogCard}
          />
        </section>
      </main>
    </div>
  );
}
