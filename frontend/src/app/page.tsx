"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  FileDown,
  FileText,
  Languages,
  Loader2,
  Mic,
  Paperclip,
  RefreshCw,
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
import { getUiStrings } from "@/lib/i18n";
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

type RetryPayload =
  | {
      flow: "flow1";
      ideaText?: string;
      audioBlob?: Blob | null;
      audioDurationSec?: number;
      history?: { sender: "user" | "assistant"; text: string }[];
      currentContext?: Record<string, unknown> | null;
    }
  | {
      flow: "flow2";
      isSamplePreset: boolean;
      annualTurnoverInr: number;
      loanAmountInr: number;
      state: string;
      supplyType: "goods" | "services";
      businessName?: string;
      notes?: string;
      documentFile?: File | null;
    }
  | {
      flow: "flow3";
      isSamplePreset: boolean;
      noteText?: string;
      imageFile?: File | null;
    };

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
  cached?: boolean;
  retryPayload?: RetryPayload;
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

function compressImageForUpload(file: File, maxDim = 1600, quality = 0.85): Promise<File> {
  if (file.size <= 1.5 * 1024 * 1024) {
    return Promise.resolve(file);
  }
  return new Promise((resolve) => {
    const img = new Image();
    const objUrl = URL.createObjectURL(file);
    img.onload = () => {
      URL.revokeObjectURL(objUrl);
      const scale = Math.min(1, maxDim / Math.max(img.width, img.height));
      const targetW = Math.max(1, Math.round(img.width * scale));
      const targetH = Math.max(1, Math.round(img.height * scale));
      const canvas = document.createElement("canvas");
      canvas.width = targetW;
      canvas.height = targetH;
      const ctx = canvas.getContext("2d");
      if (!ctx) {
        resolve(file);
        return;
      }
      ctx.drawImage(img, 0, 0, targetW, targetH);
      canvas.toBlob(
        (blob) => {
          if (!blob || blob.size >= file.size) {
            resolve(file);
            return;
          }
          const baseName = file.name.replace(/\.[^.]+$/, "") || "upload";
          resolve(new File([blob], `${baseName}.jpg`, { type: "image/jpeg" }));
        },
        "image/jpeg",
        quality
      );
    };
    img.onerror = () => {
      URL.revokeObjectURL(objUrl);
      resolve(file);
    };
    img.src = objUrl;
  });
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
  const [recordedDurationSec, setRecordedDurationSec] = useState<number>(0);
  const [isRecording, setIsRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState<number>(0);
  const [isLoading, setIsLoading] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [retryableErrorAction, setRetryableErrorAction] = useState<(() => void) | null>(null);
  const [retryingMsgId, setRetryingMsgId] = useState<string | null>(null);

  const t = getUiStrings(language);
  const maxImageMb = health?.limits?.max_image_upload_mb ?? 5;
  const maxAudioMb = health?.limits?.max_audio_upload_mb ?? 4;
  const maxAudioSec = health?.limits?.max_audio_duration_seconds ?? 60;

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
  const recordingTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const recordingStartedAtRef = useRef<number>(0);
  const createdObjectUrlsRef = useRef<Set<string>>(new Set());
  const sentObjectUrlsRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    let cancelled = false;
    let retryTimer: ReturnType<typeof setTimeout> | null = null;

    const loadInitialState = (attempt = 0) => {
      fetchHealth()
        .then((h) => {
          if (cancelled) return;
          setHealth(h);
          if (h.supported_languages?.length) {
            setLanguages(h.supported_languages);
          }
          fetchLedgerState()
            .then((data) => {
              if (cancelled) return;
              setLedgerEntries(data.entries);
              setLedgerSummary(data.summary);
              setCatalogProducts(data.catalog);
            })
            .catch(() => {});
        })
        .catch(() => {
          if (cancelled) return;
          setHealth(null);
          // Retry briefly for Render free-tier cold-start wakeups
          if (attempt < 4) {
            retryTimer = setTimeout(() => loadInitialState(attempt + 1), 4000);
          }
        });
    };

    loadInitialState(0);
    return () => {
      cancelled = true;
      if (retryTimer) clearTimeout(retryTimer);
    };
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  useEffect(() => {
    const urls = createdObjectUrlsRef.current;
    return () => {
      if (recordingTimerRef.current) {
        clearInterval(recordingTimerRef.current);
      }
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

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const rawFile = e.target.files?.[0];
    if (!rawFile) return;
    setErrorBanner(null);
    setRetryableErrorAction(null);

    const isImageMime =
      rawFile.type.startsWith("image/") ||
      /\.(png|jpe?g|webp|bmp|gif)$/i.test(rawFile.name);
    if (!isImageMime) {
      setErrorBanner(t.invalidImageTypeError);
      if (fileInputRef.current) fileInputRef.current.value = "";
      return;
    }

    const file = await compressImageForUpload(rawFile);
    const maxBytes = maxImageMb * 1024 * 1024;
    if (file.size > maxBytes) {
      const actualMb = (file.size / (1024 * 1024)).toFixed(2);
      setErrorBanner(t.imageSizeLimitError(maxImageMb, actualMb));
      if (fileInputRef.current) fileInputRef.current.value = "";
      return;
    }

    clearAttachment(true);
    const previewUrl = URL.createObjectURL(file);
    createdObjectUrlsRef.current.add(previewUrl);
    setSelectedFile(file);
    setFilePreview(previewUrl);
    if (activeFlow === "flow1") {
      setActiveFlow("flow3");
    }
  };

  const stopRecordingTimer = () => {
    if (recordingTimerRef.current) {
      clearInterval(recordingTimerRef.current);
      recordingTimerRef.current = null;
    }
  };

  const toggleRecording = async () => {
    setErrorBanner(null);
    setRetryableErrorAction(null);
    if (isRecording && mediaRecorderRef.current) {
      stopRecordingTimer();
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
      recordingStartedAtRef.current = Date.now();
      setRecordingSeconds(0);

      recorder.ondataavailable = (ev) => {
        if (ev.data.size > 0) audioChunksRef.current.push(ev.data);
      };
      recorder.onstop = () => {
        stopRecordingTimer();
        const elapsedSec = Math.max(
          1,
          Math.round((Date.now() - recordingStartedAtRef.current) / 1000)
        );
        const finalMime = recorder.mimeType || preferredMime || "audio/webm";
        const blob = new Blob(audioChunksRef.current, { type: finalMime });
        stream.getTracks().forEach((track) => track.stop());

        if (blob.size > maxAudioMb * 1024 * 1024) {
          setRecordedAudio(null);
          setRecordedDurationSec(0);
          setErrorBanner(t.audioSizeLimitError(maxAudioMb));
          return;
        }
        setRecordedAudio(blob);
        setRecordedDurationSec(Math.min(elapsedSec, maxAudioSec));
        setActiveFlow("flow1");
      };
      mediaRecorderRef.current = recorder;
      recorder.start();
      setIsRecording(true);
      recordingTimerRef.current = setInterval(() => {
        const secs = Math.floor((Date.now() - recordingStartedAtRef.current) / 1000);
        setRecordingSeconds(secs);
        if (secs >= maxAudioSec && mediaRecorderRef.current?.state === "recording") {
          stopRecordingTimer();
          mediaRecorderRef.current.stop();
          setIsRecording(false);
          setErrorBanner(t.audioDurationLimitError(maxAudioSec));
        }
      }, 500);
    } catch {
      setErrorBanner(t.micUnavailableError);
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

  const buildFlow1History = () => {
    const flow1Msgs = messages.filter((m) => m.id !== "welcome" && m.flow === "flow1");
    return flow1Msgs
      .flatMap((m, idx): { sender: "user" | "assistant"; text: string }[] => {
        if (m.sender === "user" && m.text.startsWith("🎙️")) {
          return [];
        }
        if (
          m.sender === "assistant" &&
          m.transcript &&
          m.transcript !== "Voice note processed" &&
          flow1Msgs[idx - 1]?.text.startsWith("🎙️")
        ) {
          return [
            { sender: "user", text: m.transcript },
            { sender: "assistant", text: m.text },
          ];
        }
        return [{ sender: m.sender, text: m.text }];
      })
      .slice(-8);
  };

  const executeFlow1Request = async (
    payload: Extract<RetryPayload, { flow: "flow1" }>,
    replaceMessageId?: string
  ) => {
    try {
      const res = await submitFlow1Voice({
        language,
        text: payload.ideaText,
        audioBlob: payload.audioBlob,
        audioDurationSec: payload.audioDurationSec,
        history: payload.history,
        currentContext: payload.currentContext,
      });
      if (res.unit_economics) {
        setFlow1Data(res);
        setFlow1Baseline(res.unit_economics);
        setWorkspaceTab("flow1");
      }
      const nextMsg: ChatMessage = {
        id: replaceMessageId || `a-${Date.now()}`,
        sender: "assistant",
        flow: "flow1",
        text: res.reply_vernacular,
        englishTranslation: res.reply_english,
        transcript: res.transcript,
        audioUrl: mediaUrl(res.audio_url),
        mode: res.mode,
        fallbackReason: res.fallback_reason,
        cached: res.cached,
        retryPayload: payload,
        timestamp: nowTime(),
      };
      setMessages((prev) =>
        replaceMessageId
          ? prev.map((m) => (m.id === replaceMessageId ? nextMsg : m))
          : [...prev, nextMsg]
      );
      setRetryableErrorAction(null);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Could not reach backend API");
      setRetryableErrorAction(() => () => {
        setErrorBanner(null);
        setIsLoading(true);
        executeFlow1Request(payload, replaceMessageId).finally(() => setIsLoading(false));
      });
    }
  };

  const runFlow1 = async (overrideText?: string, overrideAudio?: Blob | null) => {
    const ideaText = (overrideText ?? inputText).trim();
    const audioToSend = overrideAudio === undefined ? recordedAudio : overrideAudio;
    const durationToSend = audioToSend ? recordedDurationSec : undefined;
    if (!ideaText && !audioToSend) {
      setRetryableErrorAction(null);
      setErrorBanner(t.emptyIdeaError);
      return;
    }

    setErrorBanner(null);
    setRetryableErrorAction(null);
    appendUserMessage(
      audioToSend
        ? `🎙️ Voice note${ideaText ? `: "${ideaText}"` : ""}`
        : ideaText,
      "flow1"
    );
    if (!overrideText) setInputText("");
    setRecordedAudio(null);
    setRecordedDurationSec(0);
    setIsLoading(true);

    const payload: Extract<RetryPayload, { flow: "flow1" }> = {
      flow: "flow1",
      ideaText: ideaText || undefined,
      audioBlob: audioToSend,
      audioDurationSec: durationToSend,
      history: buildFlow1History(),
      currentContext: flow1Data?.unit_economics
        ? (flow1Data.unit_economics as unknown as Record<string, unknown>)
        : null,
    };

    try {
      await executeFlow1Request(payload);
    } finally {
      setIsLoading(false);
    }
  };

  const executeFlow2Request = async (
    payload: Extract<RetryPayload, { flow: "flow2" }>,
    replaceMessageId?: string
  ) => {
    try {
      const res = await submitFlow2Doc({
        language,
        annualTurnoverInr: payload.annualTurnoverInr,
        loanAmountInr: payload.loanAmountInr,
        state: payload.state,
        supplyType: payload.supplyType,
        businessName: payload.businessName,
        notes: payload.notes,
        documentFile: payload.documentFile,
      });
      setFlow2Data(res);
      setWorkspaceTab("flow2");
      const nextMsg: ChatMessage = {
        id: replaceMessageId || `a-${Date.now()}`,
        sender: "assistant",
        flow: "flow2",
        text: res.reply_vernacular,
        englishTranslation: res.reply_english,
        audioUrl: mediaUrl(res.audio_url),
        pdfUrl: mediaUrl(res.pdf_url),
        htmlPreviewUrl: mediaUrl(res.html_preview_url),
        mode: res.mode,
        fallbackReason: res.fallback_reason,
        cached: res.cached,
        retryPayload: payload,
        timestamp: nowTime(),
      };
      setMessages((prev) =>
        replaceMessageId
          ? prev.map((m) => (m.id === replaceMessageId ? nextMsg : m))
          : [...prev, nextMsg]
      );
      setRetryableErrorAction(null);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Document check failed");
      setRetryableErrorAction(() => () => {
        setErrorBanner(null);
        setIsLoading(true);
        executeFlow2Request(payload, replaceMessageId).finally(() => setIsLoading(false));
      });
    }
  };

  const runFlow2 = async (isSamplePreset = false) => {
    setErrorBanner(null);
    setRetryableErrorAction(null);
    const fileToSend = isSamplePreset ? null : selectedFile;
    if (fileToSend && !idConsentChecked) {
      setErrorBanner(t.consentRequiredError);
      return;
    }

    const previewToKeep = isSamplePreset ? null : filePreview;
    if (previewToKeep) {
      sentObjectUrlsRef.current.add(previewToKeep);
    }

    const labelText = fileToSend
      ? `🪪 ${fileToSend.name} (${supplyType === "services" ? t.servicesOptionLabel : t.goodsOptionLabel}, ₹${annualTurnover.toLocaleString("en-IN")}, ₹${loanAmount.toLocaleString("en-IN")})`
      : `🪪 ${t.preset2Label} (${supplyType === "services" ? t.servicesOptionLabel : t.goodsOptionLabel}, ${stateName}, ₹${loanAmount.toLocaleString("en-IN")})`;

    appendUserMessage(labelText, "flow2", previewToKeep);
    if (!isSamplePreset) clearAttachment(false);
    setIsLoading(true);

    const payload: Extract<RetryPayload, { flow: "flow2" }> = {
      flow: "flow2",
      isSamplePreset,
      annualTurnoverInr: annualTurnover,
      loanAmountInr: loanAmount,
      state: stateName,
      supplyType,
      businessName: flow1Data?.unit_economics?.business_type || "Homemade Pickles & Masala",
      notes: inputText.trim() || undefined,
      documentFile: fileToSend,
    };

    try {
      await executeFlow2Request(payload);
    } finally {
      setIsLoading(false);
    }
  };

  const executeFlow3Request = async (
    payload: Extract<RetryPayload, { flow: "flow3" }>,
    replaceMessageId?: string
  ) => {
    try {
      const res = await submitFlow3Khata({
        language,
        notes: payload.noteText,
        imageFile: payload.imageFile,
      });
      const latest = await fetchLedgerState();
      setLedgerEntries(latest.entries);
      setLedgerSummary(latest.summary);
      setCatalogProducts(latest.catalog);
      setWorkspaceTab("flow3");
      const nextMsg: ChatMessage = {
        id: replaceMessageId || `a-${Date.now()}`,
        sender: "assistant",
        flow: "flow3",
        text: res.reply_vernacular,
        englishTranslation: res.reply_english,
        audioUrl: mediaUrl(res.audio_url),
        mode: res.mode,
        fallbackReason: res.fallback_reason,
        cached: res.cached,
        retryPayload: payload,
        timestamp: nowTime(),
      };
      setMessages((prev) =>
        replaceMessageId
          ? prev.map((m) => (m.id === replaceMessageId ? nextMsg : m))
          : [...prev, nextMsg]
      );
      setRetryableErrorAction(null);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Khata extraction failed");
      setRetryableErrorAction(() => () => {
        setErrorBanner(null);
        setIsLoading(true);
        executeFlow3Request(payload, replaceMessageId).finally(() => setIsLoading(false));
      });
    }
  };

  const runFlow3 = async (isSamplePreset = false) => {
    setErrorBanner(null);
    setRetryableErrorAction(null);
    const noteText = isSamplePreset
      ? t.preset3Note
      : inputText.trim();

    const fileToSend = isSamplePreset ? null : selectedFile;
    const previewToKeep = isSamplePreset ? null : filePreview;
    if (previewToKeep) {
      sentObjectUrlsRef.current.add(previewToKeep);
    }

    const labelText = fileToSend
      ? `📒 ${fileToSend.name}${noteText ? ` — ${noteText}` : ""}`
      : `📒 ${noteText || t.preset3Label}`;

    appendUserMessage(labelText, "flow3", previewToKeep);
    if (!isSamplePreset) {
      clearAttachment(false);
      setInputText("");
    }
    setIsLoading(true);

    const payload: Extract<RetryPayload, { flow: "flow3" }> = {
      flow: "flow3",
      isSamplePreset,
      noteText: noteText || undefined,
      imageFile: fileToSend,
    };

    try {
      await executeFlow3Request(payload);
    } finally {
      setIsLoading(false);
    }
  };

  const handleRetryMessage = async (msg: ChatMessage) => {
    if (!msg.retryPayload || isLoading) return;
    setErrorBanner(null);
    setRetryingMsgId(msg.id);
    setIsLoading(true);
    try {
      if (msg.retryPayload.flow === "flow1") {
        await executeFlow1Request(msg.retryPayload, msg.id);
      } else if (msg.retryPayload.flow === "flow2") {
        await executeFlow2Request(msg.retryPayload, msg.id);
      } else {
        await executeFlow3Request(msg.retryPayload, msg.id);
      }
    } finally {
      setRetryingMsgId(null);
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
              <p className="text-[11px] text-slate-500 mt-0.5">{t.headerSubtitle}</p>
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
                  ? t.backendOffline
                  : health.live_gemini_enabled
                  ? t.geminiLiveBadge
                  : t.demoModeBadge}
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
          {t.mobileChatBtn}
        </button>
        <button
          onClick={() => setMobileView("workspace")}
          className={`flex-1 py-2 text-xs font-bold rounded-xl border ${
            mobileView === "workspace"
              ? "bg-emerald-700 text-white border-emerald-700"
              : "bg-white text-slate-700 border-slate-200"
          }`}
        >
          {t.mobileWorkspaceBtn}
        </button>
      </div>

      {/* Main Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto p-3 sm:p-4 grid lg:grid-cols-12 gap-4 items-stretch min-w-0">
        {/* Left: WhatsApp-Style Mobile Simulator */}
        <section
          className={`lg:col-span-5 min-w-0 flex flex-col h-[72dvh] min-h-[480px] lg:h-[calc(100dvh-100px)] bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden ${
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
                  <span>{t.chatSimulatorTitle}</span>
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-300" />
                </div>
                <div className="text-[11px] text-emerald-100">
                  {isRecording
                    ? `${t.chatRecording} (${recordingSeconds}s / ${maxAudioSec}s)...`
                    : isLoading
                    ? t.chatTyping
                    : t.chatOnline}
                </div>
              </div>
            </div>
            <span className="text-[10px] bg-white/15 px-2 py-1 rounded-full font-medium">
              {t.zeroUiMode}
            </span>
          </div>

          {/* Chat Feed */}
          <div className="flex-1 wa-wallpaper p-3.5 overflow-y-auto space-y-3">
            {messages.map((msg) => {
              const isUser = msg.sender === "user";
              const isWelcome = msg.id === "welcome";
              const displayText = isWelcome ? t.welcomeText : msg.text;
              const displayEnglish = isWelcome ? t.welcomeEnglish : msg.englishTranslation;
              const isRateLimitOrErrorFallback =
                msg.mode === "demo_fallback" &&
                Boolean(msg.fallbackReason) &&
                /(429|503|500|limit|error|unavailable|fallback triggered)/i.test(
                  msg.fallbackReason || ""
                );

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
                        <span className="font-semibold">{t.heardLabel}</span> &ldquo;{msg.transcript}&rdquo;
                      </div>
                    )}

                    <p className="whitespace-pre-wrap leading-relaxed">{displayText}</p>

                    {msg.audioUrl && (
                      <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-2 flex flex-col gap-1">
                        <div className="flex items-center gap-1.5 text-[11px] font-semibold text-emerald-800">
                          <Volume2 className="w-3.5 h-3.5" />
                          <span>{t.voiceReplyLabel}</span>
                        </div>
                        <audio controls src={msg.audioUrl} className="w-full h-8" />
                      </div>
                    )}

                    {(msg.pdfUrl || msg.htmlPreviewUrl) && (
                      <div className="space-y-1.5 pt-1">
                        <div className="flex flex-wrap gap-1.5">
                          {msg.pdfUrl && (
                            <a
                              href={msg.pdfUrl}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 text-xs font-semibold bg-emerald-600 text-white px-2.5 py-1.5 rounded-lg hover:bg-emerald-700"
                            >
                              <FileDown className="w-3.5 h-3.5" />
                              <span>{t.mudraPdfBtn}</span>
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
                              <span>{t.bilingualFormBtn}</span>
                            </a>
                          )}
                        </div>
                        <p className="text-[10.5px] text-slate-500 leading-snug">
                          {t.nonAdvisoryDisclaimer}
                        </p>
                      </div>
                    )}

                    {msg.mode === "demo_fallback" && msg.fallbackReason && (
                      <div
                        className={`rounded-lg px-2.5 py-1.5 text-[11px] border flex items-center justify-between gap-2 flex-wrap ${
                          isRateLimitOrErrorFallback
                            ? "bg-amber-50 border-amber-300 text-amber-900"
                            : "bg-slate-50 border-slate-200 text-slate-600"
                        }`}
                      >
                        <div className="flex items-center gap-1.5 min-w-0">
                          <AlertTriangle
                            className={`w-3.5 h-3.5 shrink-0 ${
                              isRateLimitOrErrorFallback ? "text-amber-600" : "text-slate-500"
                            }`}
                          />
                          <span className="truncate" title={msg.fallbackReason}>
                            <strong>{t.fallbackBadgeTitle}:</strong> {msg.fallbackReason}
                          </span>
                        </div>
                        {msg.retryPayload && (
                          <button
                            type="button"
                            disabled={isLoading}
                            onClick={() => handleRetryMessage(msg)}
                            className="inline-flex items-center gap-1 text-[10.5px] font-bold px-2 py-0.5 rounded bg-white border border-amber-300 text-amber-900 hover:bg-amber-100 disabled:opacity-50 shrink-0"
                          >
                            <RefreshCw
                              className={`w-3 h-3 ${
                                retryingMsgId === msg.id ? "animate-spin" : ""
                              }`}
                            />
                            <span>{t.retryLiveAiBtn}</span>
                          </button>
                        )}
                      </div>
                    )}

                    {displayEnglish && (
                      <details className="text-[11px] text-slate-600 border-t border-slate-100 pt-1.5">
                        <summary className="cursor-pointer font-semibold text-emerald-700 hover:underline">
                          {t.englishSummaryLabel}
                        </summary>
                        <p className="mt-1 leading-relaxed">{displayEnglish}</p>
                      </details>
                    )}

                    <div className="flex items-center justify-between gap-2 text-[10px] text-slate-400">
                      <span className="flex items-center gap-1.5">
                        {msg.mode
                          ? msg.mode === "gemini_live"
                            ? t.modeGeminiLive
                            : t.modeDemoFallback
                          : ""}
                        {msg.cached && (
                          <span className="bg-emerald-50 text-emerald-700 border border-emerald-200 px-1.5 py-0.2 rounded-full font-semibold">
                            ⚡ {t.cachedBadge}
                          </span>
                        )}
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
                  <span>{t.analyzingText}</span>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          {/* Error Banner */}
          {errorBanner && (
            <div className="bg-rose-50 border-t border-rose-200 px-3 py-2 text-xs text-rose-700 flex items-center justify-between gap-2">
              <span className="flex-1">{errorBanner}</span>
              <div className="flex items-center gap-1.5 shrink-0">
                {retryableErrorAction && (
                  <button
                    type="button"
                    disabled={isLoading}
                    onClick={retryableErrorAction}
                    className="inline-flex items-center gap-1 bg-rose-600 hover:bg-rose-700 text-white font-bold px-2 py-1 rounded-md text-[11px]"
                  >
                    <RefreshCw className="w-3 h-3" />
                    <span>{t.retryBtn}</span>
                  </button>
                )}
                <button
                  onClick={() => {
                    setErrorBanner(null);
                    setRetryableErrorAction(null);
                  }}
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>
          )}

          {/* Quick Demo Presets */}
          <div className="bg-slate-50 border-t border-slate-200 px-3 py-2 flex items-center gap-1.5 overflow-x-auto">
            <span className="text-[10px] font-bold uppercase text-slate-400 shrink-0 flex items-center gap-1">
              <Sparkles className="w-3 h-3 text-emerald-600" /> {t.tryLabel}
            </span>
            <button
              disabled={isLoading}
              onClick={() => {
                setActiveFlow("flow1");
                runFlow1(t.preset1Prompt, null);
              }}
              className="shrink-0 text-[11px] font-semibold bg-white hover:bg-emerald-50 border border-slate-200 text-slate-700 px-2.5 py-1 rounded-full transition"
            >
              {t.preset1Label}
            </button>
            <button
              disabled={isLoading}
              onClick={() => {
                setActiveFlow("flow2");
                runFlow2(true);
              }}
              className="shrink-0 text-[11px] font-semibold bg-white hover:bg-emerald-50 border border-slate-200 text-slate-700 px-2.5 py-1 rounded-full transition"
            >
              {t.preset2Label}
            </button>
            <button
              disabled={isLoading}
              onClick={() => {
                setActiveFlow("flow3");
                runFlow3(true);
              }}
              className="shrink-0 text-[11px] font-semibold bg-white hover:bg-emerald-50 border border-slate-200 text-slate-700 px-2.5 py-1 rounded-full transition"
            >
              {t.preset3Label}
            </button>
          </div>

          {/* Flow Selector, Tab Hints & Optional Flow 2 Params */}
          <div className="bg-white border-t border-slate-200 px-3 pt-2 space-y-2">
            <div className="flex gap-1">
              {(
                [
                  { id: "flow1", label: t.flow1Tab },
                  { id: "flow2", label: t.flow2Tab },
                  { id: "flow3", label: t.flow3Tab },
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

            <div className="flex items-center justify-between gap-2 text-[10.5px] text-slate-500 px-0.5 flex-wrap">
              <span>
                {activeFlow === "flow1"
                  ? t.flow1Hint
                  : activeFlow === "flow2"
                  ? t.flow2Hint
                  : t.flow3Hint}
              </span>
              <span className="text-[10px] text-slate-400 shrink-0">{t.limitNote}</span>
            </div>

            {activeFlow === "flow2" && (
              <div className="space-y-2 text-[11px]">
                {/* Goods vs Services GST Toggle */}
                <div className="flex items-center justify-between gap-2 bg-slate-50 border border-slate-200 rounded-lg px-2 py-1.5">
                  <span className="font-semibold text-slate-600">{t.gstBusinessTypeLabel}</span>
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
                      {t.goodsOptionLabel}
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
                      {t.servicesOptionLabel}
                    </button>
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-1.5">
                  <label className="flex flex-col text-slate-500">
                    <span>{t.turnoverLabel}</span>
                    <input
                      type="number"
                      value={annualTurnover}
                      onChange={(e) => setAnnualTurnover(Number(e.target.value) || 0)}
                      className="border border-slate-200 rounded-md px-2 py-1 text-slate-800 font-semibold min-w-0"
                    />
                  </label>
                  <label className="flex flex-col text-slate-500">
                    <span>{t.loanAmountLabel}</span>
                    <input
                      type="number"
                      value={loanAmount}
                      onChange={(e) => setLoanAmount(Number(e.target.value) || 0)}
                      className="border border-slate-200 rounded-md px-2 py-1 text-slate-800 font-semibold min-w-0"
                    />
                  </label>
                  <label className="flex flex-col text-slate-500">
                    <span>{t.stateLabel}</span>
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
                  <span>{t.idConsentText}</span>
                </label>

                <p className="text-[10px] text-slate-500 px-0.5">{t.nonAdvisoryDisclaimer}</p>
              </div>
            )}

            {/* Attachment / Voice Ready Chip */}
            {(selectedFile || recordedAudio) && (
              <div className="flex items-center justify-between bg-emerald-50 border border-emerald-200 rounded-lg px-2.5 py-1.5 text-xs text-emerald-800">
                <span className="truncate">
                  {recordedAudio
                    ? `${t.voiceRecordedChip} (${recordedDurationSec}s)`
                    : `📎 ${selectedFile?.name}`}
                </span>
                <button
                  onClick={() => {
                    clearAttachment();
                    setRecordedAudio(null);
                    setRecordedDurationSec(0);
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
                  ? t.flow1Placeholder
                  : activeFlow === "flow2"
                  ? t.flow2Placeholder
                  : t.flow3Placeholder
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
          className={`lg:col-span-7 min-w-0 min-h-[520px] lg:h-[calc(100dvh-100px)] ${
            mobileView === "chat" ? "hidden lg:block" : "block"
          }`}
        >
          <WorkspacePanel
            activeTab={workspaceTab}
            onSelectTab={setWorkspaceTab}
            onNavigateFlow={(flow) => {
              setActiveFlow(flow);
              setWorkspaceTab(flow);
            }}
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
