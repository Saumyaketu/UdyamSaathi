export type SupportedLang = "hi" | "ta" | "mr" | "bn" | "te" | "en";

export interface UiStrings {
  // Header & navigation
  headerSubtitle: string;
  backendOffline: string;
  geminiLiveBadge: string;
  demoModeBadge: string;
  mobileChatBtn: string;
  mobileWorkspaceBtn: string;
  chatSimulatorTitle: string;
  chatOnline: string;
  chatRecording: string;
  chatTyping: string;
  zeroUiMode: string;

  // Welcome message
  welcomeText: string;
  welcomeEnglish: string;

  // Chat bubble labels, transparency & retry
  heardLabel: string;
  voiceReplyLabel: string;
  englishSummaryLabel: string;
  mudraPdfBtn: string;
  bilingualFormBtn: string;
  modeGeminiLive: string;
  modeDemoFallback: string;
  cachedBadge: string;
  fallbackBadgeTitle: string;
  retryBtn: string;
  retryLiveAiBtn: string;
  analyzingText: string;
  nonAdvisoryDisclaimer: string;

  // Quick-try presets
  tryLabel: string;
  preset1Label: string;
  preset1Prompt: string;
  preset2Label: string;
  preset3Label: string;
  preset3Note: string;

  // Flow tabs & tab hints
  flow1Tab: string;
  flow2Tab: string;
  flow3Tab: string;
  flow1Hint: string;
  flow2Hint: string;
  flow3Hint: string;
  flow1Placeholder: string;
  flow2Placeholder: string;
  flow3Placeholder: string;
  voiceRecordedChip: string;
  limitNote: string;

  // Flow 2 form labels
  gstBusinessTypeLabel: string;
  goodsOptionLabel: string;
  servicesOptionLabel: string;
  turnoverLabel: string;
  loanAmountLabel: string;
  stateLabel: string;
  idConsentText: string;
  consentRequiredError: string;
  emptyIdeaError: string;
  micUnavailableError: string;
  imageSizeLimitError: (maxMb: number, actualMb: string) => string;
  invalidImageTypeError: string;
  audioDurationLimitError: (maxSec: number) => string;
  audioSizeLimitError: (maxMb: number) => string;

  // Workspace tabs & Flow 1
  wsTabFlow1: string;
  wsTabFlow2: string;
  wsTabFlow3: string;
  wsHeaderLabel: string;
  wsFlow1EmptyTitle: string;
  wsFlow1EmptyDesc: string;
  capitalLabel: string;
  sellingPerUnitLabel: string;
  directCostPerUnitLabel: string;
  breakEvenPerMoLabel: string;
  estMonthlyProfitLabel: string;
  unitsSuffix: string;
  noMarginLabel: string;
  whatIfTitle: string;
  resetAiValuesBtn: string;
  monthlyFixedOverheadLabel: string;
  targetUnitsMoLabel: string;
  startupCapitalLabel: string;
  whatIfChatTip: string;
  costBreakdownTitle: string;
  contributionMarginLabel: string;
  riskWatchlistTitle: string;
  recommendedCreditTitle: string;
  limitLabel: string;
  zeroCollateralLabel: string;
  nextStepToFlow2: string;

  // Workspace Flow 2
  wsFlow2EmptyTitle: string;
  wsFlow2EmptyDesc: string;
  piiProtectionActive: string;
  piiProtectionSub: string;
  ocrBoxesBadge: string;
  autoBandBadge: string;
  extractedMaskedTitle: string;
  applicantLabel: string;
  documentLabel: string;
  maskedIdLabel: string;
  locationLabel: string;
  activityLabel: string;
  syntheticIdNotice: string;
  groundedEligibilityTitle: string;
  gstBasisLabel: string;
  gstThresholdCheckTitle: string;
  collateralFreeNote: string;
  localizedChecklistTitle: string;
  docsReadyTitle: string;
  bankStepsTitle: string;
  downloadPdfBtn: string;
  openPrintableBtn: string;
  groundingSourcesLabel: string;
  nextStepToFlow3: string;

  // Workspace Flow 3
  wsFlow3EmptyTitle: string;
  wsFlow3EmptyDesc: string;
  totalSalesLabel: string;
  totalExpensesLabel: string;
  netCashflowLabel: string;
  exportCsvBtn: string;
  resetAllBtn: string;
  colItem: string;
  colType: string;
  colQty: string;
  colAmount: string;
  colEdit: string;
  catalogCardsTitle: string;
  copyWhatsappBtn: string;
  copiedLabel: string;
  downloadCardPngBtn: string;
  generateCardPngBtn: string;
  messageDraftsTitle: string;
  draftCustomerFollowup: string;
  draftSupplierNegotiation: string;
  draftPaymentReminder: string;
  draftPlaceholder: string;
  draftBtn: string;
  englishTranslationLabel: string;
  copyDraftBtn: string;
  copiedDraftLabel: string;
}

const EN_STRINGS: UiStrings = {
  headerSubtitle: "Voice-First Vernacular AI Co-Founder for Micro-Entrepreneurs",
  backendOffline: "Backend Offline (Start FastAPI :8000)",
  geminiLiveBadge: "Gemini Live + Edge TTS",
  demoModeBadge: "Grounded Demo Mode + Edge TTS",
  mobileChatBtn: "WhatsApp Voice Chat",
  mobileWorkspaceBtn: "Founder Workspace",
  chatSimulatorTitle: "UdyamSaathi AI",
  chatOnline: "WhatsApp Voice Simulator • Online",
  chatRecording: "Recording voice note",
  chatTyping: "Typing & generating regional voice...",
  zeroUiMode: "Zero-UI Mode",

  welcomeText:
    "Namaste! I am UdyamSaathi — your voice-first AI co-founder. Tell me your business idea by voice or text, upload a sample ID for Udyam/Mudra forms, or snap a handwritten khata page.",
  welcomeEnglish:
    "Namaste! I am UdyamSaathi — your voice-first AI co-founder. Tell me your business idea by voice/text, upload a sample ID for Mudra/Udyam forms, or snap a khata page.",

  heardLabel: "Heard:",
  voiceReplyLabel: "Regional Voice Reply (Edge Neural TTS)",
  englishSummaryLabel: "English Summary (For Judges / Mentors)",
  mudraPdfBtn: "Mudra/Udyam PDF",
  bilingualFormBtn: "Bilingual Form",
  modeGeminiLive: "Gemini Live",
  modeDemoFallback: "Grounded Fallback",
  cachedBadge: "Cached preset",
  fallbackBadgeTitle: "Fallback Reason",
  retryBtn: "Retry",
  retryLiveAiBtn: "Retry Live AI",
  analyzingText: "Analyzing & synthesizing regional voice note...",
  nonAdvisoryDisclaimer:
    "Non-advisory guidance only — not official financial, legal, or tax advice. Verify final eligibility on udyamregistration.gov.in, jansamarth.in, and gst.gov.in.",

  tryLabel: "Try:",
  preset1Label: "🎙️ Pickle ₹15k (Jaipur)",
  preset1Prompt: "I want to start a homemade pickle business in Jaipur with ₹15,000",
  preset2Label: "🪪 Mock ID → Mudra PDF",
  preset3Label: "📒 Khata Snap → Catalog",
  preset3Note: "14 mango pickle jars sold ₹1960, mustard oil & spices ₹760, 40 glass jars stock",

  flow1Tab: "1. Voice Idea",
  flow2Tab: "2. ID → Mudra PDF",
  flow3Tab: "3. Khata → Catalog",
  flow1Hint: "Hint: Speak or type your business idea, then adjust costs or price in follow-ups.",
  flow2Hint: "Hint: Choose Goods/Services, check consent for mock ID upload, or click Mock ID preset.",
  flow3Hint: "Hint: Snap a handwritten khata/product photo or type today's sales & expenses.",
  flow1Placeholder: "Speak or type idea in Hindi/Tamil/English...",
  flow2Placeholder: "Optional note + click Send to pre-fill form...",
  flow3Placeholder: "Optional khata note or attach ledger photo...",
  voiceRecordedChip: "🎙️ Voice note recorded — click Send to analyze",
  limitNote: "Limits: Max 60s voice (4 MB) • Max 5 MB image",

  gstBusinessTypeLabel: "Business Type (GST):",
  goodsOptionLabel: "Goods (₹40L)",
  servicesOptionLabel: "Services (₹20L)",
  turnoverLabel: "Turnover (₹/yr)",
  loanAmountLabel: "Mudra Loan (₹)",
  stateLabel: "State",
  idConsentText:
    "I consent to in-memory OCR & automatic PII masking before display/PDF. Raw ID images are never stored (use synthetic mock IDs for demos).",
  consentRequiredError:
    "Please check the privacy consent box before uploading an ID image (use a synthetic mock ID for demos).",
  emptyIdeaError: "Speak a voice note or type your micro-business idea first.",
  micUnavailableError:
    "Microphone access unavailable. You can type your idea or use the 1-click sample presets below.",
  imageSizeLimitError: (maxMb, actualMb) =>
    `Image is ${actualMb} MB, exceeding the ${maxMb} MB limit. Please choose a smaller image.`,
  invalidImageTypeError: "Please attach a valid image file (PNG, JPG, or WEBP).",
  audioDurationLimitError: (maxSec) =>
    `Voice recording stopped at the ${maxSec}s free-tier limit. Click Send to analyze.`,
  audioSizeLimitError: (maxMb) =>
    `Voice recording exceeds the ${maxMb} MB limit. Please record a shorter clip.`,

  wsTabFlow1: "Unit Economics",
  wsTabFlow2: "Mudra & Udyam",
  wsTabFlow3: "Khata & Catalog",
  wsHeaderLabel: "Live Founder Workspace",
  wsFlow1EmptyTitle: "Voice Idea Validation & Unit Economics",
  wsFlow1EmptyDesc:
    "Record a regional voice note or try the sample Jaipur Pickle preset in the WhatsApp chat to generate live break-even math, interactive price/cost sliders, and risk alerts.",
  capitalLabel: "Capital",
  sellingPerUnitLabel: "Selling",
  directCostPerUnitLabel: "Direct Cost / Unit",
  breakEvenPerMoLabel: "Break-Even / Mo",
  estMonthlyProfitLabel: "Est. Monthly Profit",
  unitsSuffix: "units",
  noMarginLabel: "No margin",
  whatIfTitle: "Live What-If Controls (Synced with Chat)",
  resetAiValuesBtn: "Reset to AI Values",
  monthlyFixedOverheadLabel: "Monthly Fixed Overhead",
  targetUnitsMoLabel: "Target Units / Month",
  startupCapitalLabel: "Startup Capital (₹):",
  whatIfChatTip: 'Tip: You can also say "jar cost is ₹18, not ₹20" in chat!',
  costBreakdownTitle: "Per-Unit Cost Breakdown",
  contributionMarginLabel: "Contribution Margin / Unit",
  riskWatchlistTitle: "Local Risk Watchlist",
  recommendedCreditTitle: "Recommended Credit Fit",
  limitLabel: "Limit",
  zeroCollateralLabel: "Zero collateral",
  nextStepToFlow2: "Next Step: Check Udyam & PM Mudra Eligibility →",

  wsFlow2EmptyTitle: "PII-Masked OCR → Udyam & PM Mudra Pre-Fill",
  wsFlow2EmptyDesc:
    "Choose Goods or Services, check consent before uploading a synthetic ID card (or click the Flow 2 preset), and see OCR-guided PII redaction, GST thresholds, and your localized checklist.",
  piiProtectionActive: "PII Protection Active",
  piiProtectionSub: "Raw ID upload processed in-memory only; digits masked before display & PDF export.",
  ocrBoxesBadge: "OCR Boxes",
  autoBandBadge: "Auto-Band Blur Fallback",
  extractedMaskedTitle: "Extracted & Masked Fields",
  applicantLabel: "Applicant",
  documentLabel: "Document",
  maskedIdLabel: "Masked ID",
  locationLabel: "Location",
  activityLabel: "Activity",
  syntheticIdNotice: "Synthetic mock ID fields extracted cleanly without storing raw documents.",
  groundedEligibilityTitle: "Grounded Scheme Eligibility (Verified Rules)",
  gstBasisLabel: "GST Basis",
  gstThresholdCheckTitle: "GST Threshold Check",
  collateralFreeNote: "No collateral required.",
  localizedChecklistTitle: "Localized Mudra / Udyam Next-Step Checklist",
  docsReadyTitle: "Documents Ready",
  bankStepsTitle: "Bank / JanSamarth Steps",
  downloadPdfBtn: "Download Bilingual Mudra/Udyam PDF",
  openPrintableBtn: "Open Printable Bilingual Summary",
  groundingSourcesLabel: "Grounding Sources:",
  nextStepToFlow3: "Next Step: Digitize Daily Khata & WhatsApp Catalog →",

  wsFlow3EmptyTitle: "Digital Khata & WhatsApp Catalog",
  wsFlow3EmptyDesc:
    "Snap or upload a handwritten ledger note (or click the Flow 3 preset in chat) to digitize sales, expenses, stock, edit OCR misreads inline, export CSV, and generate a downloadable WhatsApp catalog card PNG.",
  totalSalesLabel: "Total Sales",
  totalExpensesLabel: "Total Expenses",
  netCashflowLabel: "Net Cashflow",
  exportCsvBtn: "Export CSV",
  resetAllBtn: "Reset All",
  colItem: "Item",
  colType: "Type",
  colQty: "Qty",
  colAmount: "Amount",
  colEdit: "Edit",
  catalogCardsTitle: "Shareable WhatsApp Catalog Cards (Text + PNG)",
  copyWhatsappBtn: "Copy WhatsApp Text",
  copiedLabel: "Copied!",
  downloadCardPngBtn: "Download Card PNG",
  generateCardPngBtn: "Generate Card PNG",
  messageDraftsTitle: "WhatsApp Business Message Drafts",
  draftCustomerFollowup: "Customer Follow-Up",
  draftSupplierNegotiation: "Supplier Negotiation",
  draftPaymentReminder: "Polite Payment Reminder",
  draftPlaceholder: "Optional detail (e.g. 50 glass jars bulk order, ₹450 pending)...",
  draftBtn: "Draft",
  englishTranslationLabel: "English translation",
  copyDraftBtn: "Copy Draft for WhatsApp",
  copiedDraftLabel: "Copied draft!",
};

const HI_STRINGS: UiStrings = {
  ...EN_STRINGS,
  headerSubtitle: "सूक्ष्म उद्यमियों के लिए वॉयस-फर्स्ट क्षेत्रीय AI सह-संस्थापक",
  backendOffline: "बैकएंड ऑफलाइन (FastAPI :8000 चालू करें)",
  geminiLiveBadge: "Gemini Live + Edge TTS",
  demoModeBadge: "ग्राउंडेड डेमो मोड + Edge TTS",
  mobileChatBtn: "व्हाट्सएप वॉयस चैट",
  mobileWorkspaceBtn: "फाउंडर वर्कस्पेस",
  chatSimulatorTitle: "उद्यमसाथी AI",
  chatOnline: "व्हाट्सएप वॉयस सिम्युलेटर • ऑनलाइन",
  chatRecording: "वॉयस नोट रिकॉर्ड हो रहा है",
  chatTyping: "क्षेत्रीय उत्तर और आवाज़ तैयार हो रही है...",
  zeroUiMode: "ज़ीरो-UI मोड",

  welcomeText:
    "नमस्ते! मैं उद्यमसाथी हूँ — आपका वॉयस-फर्स्ट AI सह-संस्थापक। अपना बिज़नेस आइडिया बोलकर या लिखकर बताएं, ID से मुद्रा/उद्यम फॉर्म बनवाएं, या खाते की फोटो भेजें।",
  welcomeEnglish: EN_STRINGS.welcomeEnglish,

  heardLabel: "सुना गया:",
  voiceReplyLabel: "क्षेत्रीय आवाज़ उत्तर (Edge Neural TTS)",
  englishSummaryLabel: "अंग्रेजी सारांश (जज / मेंटर के लिए)",
  mudraPdfBtn: "मुद्रा/उद्यम PDF",
  bilingualFormBtn: "द्विभाषी फॉर्म",
  modeGeminiLive: "Gemini Live",
  modeDemoFallback: "ग्राउंडेड फॉलबैक",
  cachedBadge: "कैश्ड प्रीसेट",
  fallbackBadgeTitle: "फॉलबैक कारण",
  retryBtn: "पुनः प्रयास करें",
  retryLiveAiBtn: "Live AI पुनः प्रयास",
  analyzingText: "विश्लेषण और क्षेत्रीय आवाज़ तैयार की जा रही है...",
  nonAdvisoryDisclaimer:
    "केवल मार्गदर्शन हेतु — यह आधिकारिक वित्तीय, कानूनी या कर सलाह नहीं है। अंतिम पात्रता की पुष्टि udyamregistration.gov.in, jansamarth.in और gst.gov.in पर करें।",

  tryLabel: "आज़माएं:",
  preset1Label: "🎙️ अचार ₹15k (जयपुर)",
  preset1Prompt: "मैं जयपुर में ₹15,000 से घर का बना अचार का बिज़नेस शुरू करना चाहती हूँ।",
  preset2Label: "🪪 सैंपल ID → मुद्रा PDF",
  preset3Label: "📒 खाता फोटो → कैटलॉग",
  preset3Note: "14 आम अचार जार बिक्री ₹1960, सरसों तेल व मसाले ₹760, 40 कांच की बोतलें स्टॉक",

  flow1Tab: "1. आवाज़ आइडिया",
  flow2Tab: "2. ID → मुद्रा PDF",
  flow3Tab: "3. खाता → कैटलॉग",
  flow1Hint: "संकेत: अपना बिज़नेस आइडिया बोलें या लिखें, फिर फॉलो-अप में कीमत या लागत बदलकर देखें।",
  flow2Hint: "संकेत: माल/सेवा चुनें, मॉक ID के लिए सहमति दें, या सैंपल ID प्रीसेट दबाएं।",
  flow3Hint: "संकेत: हाथ से लिखे खाते/उत्पाद की फोटो भेजें या आज की बिक्री और खर्च लिखें।",
  flow1Placeholder: "हिन्दी/तमिल/अंग्रेजी में आइडिया बोलें या लिखें...",
  flow2Placeholder: "वैकल्पिक नोट लिखें + फॉर्म बनाने के लिए भेजें...",
  flow3Placeholder: "खाते का नोट लिखें या पेज की फोटो लगाएं...",
  voiceRecordedChip: "🎙️ वॉयस नोट रिकॉर्ड हो गया — भेजें पर क्लिक करें",
  limitNote: "सीमा: अधिकतम 60 सेकंड आवाज़ (4 MB) • अधिकतम 5 MB फोटो",

  gstBusinessTypeLabel: "व्यवसाय प्रकार (GST):",
  goodsOptionLabel: "माल / Goods (₹40L)",
  servicesOptionLabel: "सेवाएं / Services (₹20L)",
  turnoverLabel: "वार्षिक टर्नओवर (₹)",
  loanAmountLabel: "मुद्रा ऋण (₹)",
  stateLabel: "राज्य",
  idConsentText:
    "मैं इन-मेमोरी OCR और PDF/प्रदर्शन से पहले स्वचालित PII मास्किंग की सहमति देता/देती हूँ। मूल ID फोटो कभी सेव नहीं होती (डेमो हेतु सैंपल ID उपयोग करें)।",
  consentRequiredError: "कृपया ID अपलोड करने से पहले गोपनीयता सहमति बॉक्स पर टिक करें।",
  emptyIdeaError: "पहले अपना बिज़नेस आइडिया बोलें या लिखें।",
  micUnavailableError: "माइक्रोफ़ोन उपलब्ध नहीं है। आप टाइप कर सकते हैं या नीचे प्रीसेट बटन दबा सकते हैं।",
  imageSizeLimitError: (maxMb, actualMb) =>
    `फोटो का आकार ${actualMb} MB है जो ${maxMb} MB सीमा से अधिक है। कृपया छोटी फोटो चुनें।`,
  invalidImageTypeError: "कृपया मान्य फोटो फ़ाइल (PNG, JPG या WEBP) चुनें।",
  audioDurationLimitError: (maxSec) =>
    `वॉयस रिकॉर्डिंग ${maxSec} सेकंड की सीमा पर रुक गई। विश्लेषण के लिए भेजें दबाएं।`,
  audioSizeLimitError: (maxMb) =>
    `वॉयस रिकॉर्डिंग ${maxMb} MB सीमा से बड़ी है। कृपया छोटा संदेश रिकॉर्ड करें।`,

  wsTabFlow1: "यूनिट इकोनॉमिक्स",
  wsTabFlow2: "मुद्रा और उद्यम",
  wsTabFlow3: "खाता और कैटलॉग",
  wsHeaderLabel: "लाइव फाउंडर वर्कस्पेस",
  wsFlow1EmptyTitle: "वॉयस आइडिया जांच और यूनिट इकोनॉमिक्स",
  wsFlow1EmptyDesc:
    "चैट में क्षेत्रीय वॉयस नोट रिकॉर्ड करें या जयपुर अचार प्रीसेट आज़माएं — तुरंत ब्रेक-ईवन गणित, प्राइस/कॉस्ट स्लाइडर और जोखिम अलर्ट देखें।",
  capitalLabel: "पूंजी",
  sellingPerUnitLabel: "बिक्री मूल्य",
  directCostPerUnitLabel: "प्रत्यक्ष लागत / यूनिट",
  breakEvenPerMoLabel: "ब्रेक-ईवन / माह",
  estMonthlyProfitLabel: "अनुमानित मासिक मुनाफा",
  unitsSuffix: "यूनिट",
  noMarginLabel: "कोई मार्जिन नहीं",
  whatIfTitle: "लाइव What-If नियंत्रण (चैट से सिंक्ड)",
  resetAiValuesBtn: "AI मान रीसेट करें",
  monthlyFixedOverheadLabel: "मासिक निश्चित खर्च",
  targetUnitsMoLabel: "लक्ष्य यूनिट / माह",
  startupCapitalLabel: "शुरुआती पूंजी (₹):",
  whatIfChatTip: 'सुझाव: आप चैट में "जार की कीमत ₹18 है" भी लिख सकते हैं!',
  costBreakdownTitle: "प्रति-यूनिट लागत विवरण",
  contributionMarginLabel: "प्रति यूनिट मार्जिन",
  riskWatchlistTitle: "स्थानीय जोखिम चेतावनी",
  recommendedCreditTitle: "सुझाया गया ऋण विकल्प",
  limitLabel: "सीमा",
  zeroCollateralLabel: "बिना गारंटी (Zero collateral)",
  nextStepToFlow2: "अगला कदम: उद्यम और पीएम मुद्रा पात्रता जांचें →",

  wsFlow2EmptyTitle: "PII-मास्क OCR → उद्यम एवं पीएम मुद्रा फॉर्म",
  wsFlow2EmptyDesc:
    "माल या सेवा चुनें, सहमति बॉक्स टिक करें और सैंपल ID अपलोड करें (या प्रीसेट दबाएं) — OCR आधारित PII मास्किंग, GST सीमा और क्षेत्रीय चेकलिस्ट देखें।",
  piiProtectionActive: "PII सुरक्षा सक्रिय",
  piiProtectionSub: "मूल ID केवल मेमोरी में प्रोसेस होती है; प्रदर्शन और PDF से पहले अंक मास्क किए जाते हैं।",
  ocrBoxesBadge: "OCR बॉक्स",
  autoBandBadge: "ऑटो-बैंड ब्लर फॉलबैक",
  extractedMaskedTitle: "निकाले गए और मास्क किए गए विवरण",
  applicantLabel: "आवेदक",
  documentLabel: "दस्तावेज़",
  maskedIdLabel: "मास्क ID",
  locationLabel: "स्थान",
  activityLabel: "व्यवसाय",
  syntheticIdNotice: "मूल दस्तावेज़ सेव किए बिना सैंपल ID विवरण सुरक्षित रूप से निकाला गया।",
  groundedEligibilityTitle: "सत्यापित योजना पात्रता (Grounded Rules)",
  gstBasisLabel: "GST आधार",
  gstThresholdCheckTitle: "GST सीमा जांच",
  collateralFreeNote: "बिना किसी गारंटी के।",
  localizedChecklistTitle: "अगले कदम: मुद्रा / उद्यम चेकलिस्ट",
  docsReadyTitle: "ज़रूरी दस्तावेज़",
  bankStepsTitle: "बैंक / JanSamarth कदम",
  downloadPdfBtn: "द्विभाषी मुद्रा/उद्यम PDF डाउनलोड करें",
  openPrintableBtn: "प्रिंट करने योग्य द्विभाषी सारांश खोलें",
  groundingSourcesLabel: "आधिकारिक स्रोत:",
  nextStepToFlow3: "अगला कदम: डिजिटल खाता और व्हाट्सएप कैटलॉग शुरू करें →",

  wsFlow3EmptyTitle: "डिजिटल खाता और व्हाट्सएप कैटलॉग",
  wsFlow3EmptyDesc:
    "हाथ से लिखे खाते की फोटो भेजें (या प्रीसेट दबाएं) — बिक्री, खर्च, स्टॉक जोड़ें, इनलाइन सुधार करें, CSV डाउनलोड करें और व्हाट्सएप कैटलॉग PNG कार्ड बनाएं।",
  totalSalesLabel: "कुल बिक्री",
  totalExpensesLabel: "कुल खर्च",
  netCashflowLabel: "शुद्ध नकद प्रवाह",
  exportCsvBtn: "CSV डाउनलोड",
  resetAllBtn: "सब साफ़ करें",
  colItem: "मद (Item)",
  colType: "प्रकार",
  colQty: "मात्रा",
  colAmount: "राशि",
  colEdit: "संपादित",
  catalogCardsTitle: "शेयर करने योग्य व्हाट्सएप कैटलॉग कार्ड (टेक्स्ट + PNG)",
  copyWhatsappBtn: "व्हाट्सएप टेक्स्ट कॉपी करें",
  copiedLabel: "कॉपी हो गया!",
  downloadCardPngBtn: "कार्ड PNG डाउनलोड करें",
  generateCardPngBtn: "कार्ड PNG बनाएं",
  messageDraftsTitle: "व्हाट्सएप बिज़नेस संदेश ड्राफ्ट",
  draftCustomerFollowup: "ग्राहक फॉलो-अप",
  draftSupplierNegotiation: "सप्लायर मोलभाव",
  draftPaymentReminder: "विनम्र बकाया रिमाइंडर",
  draftPlaceholder: "वैकल्पिक विवरण (जैसे 50 जार थोक ऑर्डर, ₹450 बाकी)...",
  draftBtn: "ड्राफ्ट बनाएं",
  englishTranslationLabel: "अंग्रेजी अनुवाद",
  copyDraftBtn: "व्हाट्सएप के लिए ड्राफ्ट कॉपी करें",
  copiedDraftLabel: "ड्राफ्ट कॉपी हो गया!",
};

const TA_STRINGS: UiStrings = {
  ...EN_STRINGS,
  headerSubtitle: "சிறு தொழில்முனைவோருக்கான குரல்-முதல் AI இணை நிறுவனர்",
  backendOffline: "பின்தளம் ஆஃப்லைன் (FastAPI :8000 தொடங்கவும்)",
  demoModeBadge: "அடிப்படை டெமோ முறை + Edge TTS",
  mobileChatBtn: "வாட்ஸ்அப் குரல் அரட்டை",
  mobileWorkspaceBtn: "நிறுவனர் பணியிடம்",
  chatSimulatorTitle: "உத்யம்சாத்தி AI",
  chatOnline: "வாட்ஸ்அப் குரல் சிமுலேட்டர் • ஆன்லைன்",
  chatRecording: "குரல் குறிப்பு பதிவு ஆகிறது",
  chatTyping: "பிராந்திய பதில் மற்றும் குரல் தயாராகிறது...",
  zeroUiMode: "ஜீரோ-UI முறை",

  welcomeText:
    "வணக்கம்! நான் உத்யம்சாத்தி — உங்கள் குரல்-முதல் AI இணை நிறுவனர். உங்கள் தொழில் யோசனையை பேசி அல்லது எழுதிச் சொல்லுங்கள், ID மூலம் முத்ரா/உத்யம் படிவம் பெறுங்கள், அல்லது கணக்குப் பக்கத்தை புகைப்படம் அனுப்புங்கள்.",
  welcomeEnglish: EN_STRINGS.welcomeEnglish,

  heardLabel: "கேட்டது:",
  voiceReplyLabel: "தமிழ் குரல் பதில் (Edge Neural TTS)",
  englishSummaryLabel: "ஆங்கில சுருக்கம் (நடுவர்கள் / வழிகாட்டிகளுக்கு)",
  mudraPdfBtn: "முத்ரா/உத்யம் PDF",
  bilingualFormBtn: "இருமொழி படிவம்",
  modeDemoFallback: "அடிப்படை பின்னடைவு",
  cachedBadge: "கேச் முன்னமைப்பு",
  fallbackBadgeTitle: "பின்னடைவு காரணம்",
  retryBtn: "மீண்டும் முயற்சி",
  retryLiveAiBtn: "Live AI மீண்டும் முயற்சி",
  analyzingText: "பகுப்பாய்வு செய்து தமிழ் குரல் பதில் தயாரிக்கிறது...",
  nonAdvisoryDisclaimer:
    "வழிகாட்டுதலுக்கு மட்டுமே — இது அதிகாரப்பூர்வ நிதி, சட்ட அல்லது வரி ஆலோசனை அல்ல. இறுதி தகுதியை udyamregistration.gov.in, jansamarth.in, gst.gov.in தளங்களில் சரிபார்க்கவும்.",

  tryLabel: "முயற்சிக்க:",
  preset1Label: "🎙️ ஊறுகாய் ₹15k (ஜெய்ப்பூர்)",
  preset1Prompt: "நான் ஜெய்ப்பூரில் ₹15,000 முதலீட்டில் வீட்டு ஊறுகாய் தொழில் தொடங்க விரும்புகிறேன்.",
  preset2Label: "🪪 மாதிரி ID → முத்ரா PDF",
  preset3Label: "📒 கணக்கு புகைப்படம் → பட்டியல்",

  flow1Tab: "1. குரல் யோசனை",
  flow2Tab: "2. ID → முத்ரா PDF",
  flow3Tab: "3. கணக்கு → பட்டியல்",
  flow1Hint: "குறிப்பு: உங்கள் தொழில் யோசனையை பேசி அல்லது எழுதிச் சொல்லுங்கள்; பின்னர் விலை/செலவை மாற்றிக் கேட்கலாம்.",
  flow2Hint: "குறிப்பு: சரக்கு/சேவை தேர்வு செய்து ஒப்புதல் அளிக்கவும், அல்லது மாதிரி ID பட்டனை அழுத்தவும்.",
  flow3Hint: "குறிப்பு: கையெழுத்து கணக்குப் புகைப்படம் அனுப்பவும் அல்லது இன்றைய விற்பனை/செலவை எழுதவும்.",
  flow1Placeholder: "தமிழ்/ஹிந்தி/ஆங்கிலத்தில் யோசனையை பேசுங்கள் அல்லது எழுதுங்கள்...",
  flow2Placeholder: "விருப்பக் குறிப்பு + படிவம் உருவாக்க அனுப்பவும்...",
  flow3Placeholder: "கணக்குக் குறிப்பு எழுதவும் அல்லது படம் இணைக்கவும்...",
  voiceRecordedChip: "🎙️ குரல் குறிப்பு பதிவானது — அனுப்ப கிளிக் செய்க",
  limitNote: "வரம்பு: அதிகபட்சம் 60 வினாடி குரல் (4 MB) • 5 MB படம்",

  gstBusinessTypeLabel: "வணிக வகை (GST):",
  goodsOptionLabel: "சரக்கு / Goods (₹40L)",
  servicesOptionLabel: "சேவைகள் / Services (₹20L)",
  turnoverLabel: "ஆண்டு வருவாய் (₹)",
  loanAmountLabel: "முத்ரா கடன் (₹)",
  stateLabel: "மாநிலம்",
  idConsentText:
    "காட்சி/PDF முன் நினைவகத்தில் OCR மற்றும் தானியங்கி PII மறைப்பிற்கு ஒப்புக்கொள்கிறேன். அசல் ID படங்கள் சேமிக்கப்படாது.",
  consentRequiredError: "ID படம் பதிவேற்றும் முன் தனியுரிமை ஒப்புதல் பெட்டியைத் தேர்ந்தெடுக்கவும்.",
  emptyIdeaError: "முதலில் உங்கள் தொழில் யோசனையைப் பேசுங்கள் அல்லது எழுதுங்கள்.",
  micUnavailableError: "மைக்ரோஃபோன் கிடைக்கவில்லை. கீழே உள்ள மாதிரி பட்டன்களைப் பயன்படுத்தலாம்.",

  wsTabFlow1: "யூனிட் எகனாமிக்ஸ்",
  wsTabFlow2: "முத்ரா & உத்யம்",
  wsTabFlow3: "கணக்கு & பட்டியல்",
  wsHeaderLabel: "நேரடி நிறுவனர் பணியிடம்",
  wsFlow1EmptyTitle: "குரல் யோசனை சரிபார்ப்பு & லாபக் கணக்கு",
  wsFlow1EmptyDesc:
    "அரட்டையில் தமிழ் குரல் குறிப்பு பதிவு செய்யுங்கள் அல்லது ஜெய்ப்பூர் ஊறுகாய் மாதிரியை அழுத்துங்கள் — சமநிலை புள்ளி மற்றும் விலை/செலவு கட்டுப்பாடுகளைக் காண்க.",
  capitalLabel: "முதலீடு",
  sellingPerUnitLabel: "விற்பனை விலை",
  directCostPerUnitLabel: "நேரடி செலவு / யூனிட்",
  breakEvenPerMoLabel: "சமநிலை / மாதம்",
  estMonthlyProfitLabel: "மதிப்பிடப்பட்ட மாத லாபம்",
  unitsSuffix: "யூனிட்கள்",
  noMarginLabel: "லாபம் இல்லை",
  whatIfTitle: "நேரடி What-If கட்டுப்பாடுகள்",
  resetAiValuesBtn: "AI மதிப்புகளை மீட்டமை",
  monthlyFixedOverheadLabel: "மாத நிலையான செலவு",
  targetUnitsMoLabel: "மாத இலக்கு யூனிட்கள்",
  startupCapitalLabel: "தொடக்க முதலீடு (₹):",
  whatIfChatTip: 'குறிப்பு: அரட்டையிலும் "ஜாடி விலை ₹18" என மாற்றிக் கேட்கலாம்!',
  costBreakdownTitle: "யூனிட் செலவு விவரம்",
  contributionMarginLabel: "ஒரு யூனிட் லாப வரம்பு",
  riskWatchlistTitle: "உள்ளூர் அபாய எச்சரிக்கை",
  recommendedCreditTitle: "பரிந்துரைக்கப்பட்ட கடன் பொருத்தம்",
  limitLabel: "வரம்பு",
  zeroCollateralLabel: "பிணையம் தேவையில்லை",
  nextStepToFlow2: "அடுத்த படி: உத்யம் & பிஎம் முத்ரா தகுதியை சரிபார்க்கவும் →",

  wsFlow2EmptyTitle: "PII-மறைக்கப்பட்ட OCR → உத்யம் & முத்ரா படிவம்",
  wsFlow2EmptyDesc:
    "சரக்கு அல்லது சேவையைத் தேர்ந்தெடுத்து மாதிரி ID பதிவேற்றவும் — OCR PII மறைப்பு, GST வரம்பு மற்றும் தமிழ் சரிபார்ப்புப் பட்டியலைப் பாருங்கள்.",
  piiProtectionActive: "PII பாதுகாப்பு செயலில்",
  piiProtectionSub: "அசல் ID நினைவகத்தில் மட்டுமே செயலாக்கப்படும்; PDF முன் எண்கள் மறைக்கப்படும்.",
  extractedMaskedTitle: "பிரித்தெடுக்கப்பட்ட & மறைக்கப்பட்ட விவரங்கள்",
  applicantLabel: "விண்ணப்பதாரர்",
  documentLabel: "ஆவணம்",
  maskedIdLabel: "மறைக்கப்பட்ட ID",
  locationLabel: "இடம்",
  activityLabel: "தொழில்",
  groundedEligibilityTitle: "அதிகாரப்பூர்வ திட்ட தகுதி (Verified Rules)",
  gstThresholdCheckTitle: "GST வரம்பு சோதனை",
  collateralFreeNote: "பிணையம் தேவையில்லை.",
  localizedChecklistTitle: "அடுத்த படிகள்: முத்ரா / உத்யம் பட்டியல்",
  docsReadyTitle: "தேவையான ஆவணங்கள்",
  bankStepsTitle: "வங்கி / JanSamarth படிகள்",
  downloadPdfBtn: "இருமொழி முத்ரா/உத்யம் PDF பதிவிறக்கவும்",
  openPrintableBtn: "அச்சிடக்கூடிய இருமொழி சுருக்கம்",
  groundingSourcesLabel: "ஆதாரங்கள்:",
  nextStepToFlow3: "அடுத்த படி: டிஜிட்டல் கணக்கு & வாட்ஸ்அப் பட்டியல் தொடங்குக →",

  wsFlow3EmptyTitle: "டிஜிட்டல் கணக்கு & வாட்ஸ்அப் பட்டியல்",
  wsFlow3EmptyDesc:
    "கையெழுத்து கணக்குப் புகைப்படத்தை பதிவேற்றவும் — விற்பனை, செலவு, இருப்பு பதிவு செய்யவும், CSV ஏற்றுமதி & வாட்ஸ்அப் கார்டு PNG பெறவும்.",
  totalSalesLabel: "மொத்த விற்பனை",
  totalExpensesLabel: "மொத்த செலவு",
  netCashflowLabel: "நிகர பணப்புழக்கம்",
  exportCsvBtn: "CSV ஏற்றுமதி",
  resetAllBtn: "அனைத்தையும் அழி",
  colItem: "பொருள்",
  colType: "வகை",
  colQty: "அளவு",
  colAmount: "தொகை",
  colEdit: "திருத்து",
  catalogCardsTitle: "பகிரக்கூடிய வாட்ஸ்அப் கார்டுகள் (உரை + PNG)",
  copyWhatsappBtn: "வாட்ஸ்அப் உரை நகலெடு",
  copiedLabel: "நகலெடுக்கப்பட்டது!",
  downloadCardPngBtn: "கார்டு PNG பதிவிறக்கு",
  generateCardPngBtn: "கார்டு PNG உருவாக்கு",
  messageDraftsTitle: "வாட்ஸ்அப் வணிக செய்தி வரைவுகள்",
  draftCustomerFollowup: "வாடிக்கையாளர் தொடர்பு",
  draftSupplierNegotiation: "சப்ளையர் விலை பேச்சு",
  draftPaymentReminder: "அன்பான கட்டண நினைவூட்டல்",
  draftPlaceholder: "கூடுதல் விவரம் (எ.கா. 50 ஜாடிகள் ஆர்டர், ₹450 நிலுவை)...",
  draftBtn: "உருவாக்கு",
  englishTranslationLabel: "ஆங்கில மொழிபெயர்ப்பு",
  copyDraftBtn: "வாட்ஸ்அப்பிற்கு நகலெடு",
  copiedDraftLabel: "நகலெடுக்கப்பட்டது!",
};

const MR_STRINGS: UiStrings = {
  ...EN_STRINGS,
  headerSubtitle: "सूक्ष्म उद्योजकांसाठी व्हॉइस-फर्स्ट प्रादेशिक AI सह-संस्थापक",
  backendOffline: "बॅकएंड ऑफलाइन (FastAPI :8000 सुरू करा)",
  demoModeBadge: "ग्राउंडेड डेमो मोड + Edge TTS",
  mobileChatBtn: "व्हॉट्सअॅप व्हॉइस चॅट",
  mobileWorkspaceBtn: "फाउंडर वर्कस्पेस",
  chatSimulatorTitle: "उद्यमसाथी AI",
  chatOnline: "व्हॉट्सअॅप व्हॉइस सिम्युलेटर • ऑनलाइन",
  chatRecording: "व्हॉइस नोट रेकॉर्ड होत आहे",
  chatTyping: "मराठी उत्तर आणि आवाज तयार होत आहे...",
  zeroUiMode: "झिरो-UI मोड",

  welcomeText:
    "नमस्कार! मी उद्यमसाथी — तुमचा व्हॉइस-फर्स्ट AI सह-संस्थापक. तुमची व्यवसायाची कल्पना बोलून किंवा लिहून सांगा, ID वरून मुद्रा/उद्यम फॉर्म मिळवा, किंवा खात्याचा फोटो पाठवा.",
  welcomeEnglish: EN_STRINGS.welcomeEnglish,

  heardLabel: "ऐकलेले:",
  voiceReplyLabel: "मराठी आवाज उत्तर (Edge Neural TTS)",
  englishSummaryLabel: "इंग्रजी सारांश (परीक्षक / मार्गदर्शकांसाठी)",
  mudraPdfBtn: "मुद्रा/उद्यम PDF",
  bilingualFormBtn: "द्विभाषिक फॉर्म",
  modeDemoFallback: "ग्राउंडेड फॉलबॅक",
  cachedBadge: "कॅश्ड प्रीसेट",
  fallbackBadgeTitle: "फॉलबॅक कारण",
  retryBtn: "पुन्हा प्रयत्न करा",
  retryLiveAiBtn: "Live AI पुन्हा प्रयत्न",
  analyzingText: "विश्लेषण आणि प्रादेशिक आवाज तयार होत आहे...",
  nonAdvisoryDisclaimer:
    "फक्त मार्गदर्शनासाठी — हा अधिकृत आर्थिक, कायदेशीर किंवा कर सल्ला नाही. अंतिम पात्रता udyamregistration.gov.in, jansamarth.in आणि gst.gov.in वर तपासा.",

  tryLabel: "करून पहा:",
  preset1Label: "🎙️ लोणचे ₹15k (जयपूर)",
  preset1Prompt: "मला जयपूरमध्ये ₹15,000 भांडवलात घरगुती लोणचे व्यवसाय सुरू करायचा आहे.",
  preset2Label: "🪪 नमुना ID → मुद्रा PDF",
  preset3Label: "📒 खाते फोटो → कॅटलॉग",

  flow1Tab: "1. आवाज कल्पना",
  flow2Tab: "2. ID → मुद्रा PDF",
  flow3Tab: "3. खाते → कॅटलॉग",
  flow1Hint: "टीप: व्यवसायाची कल्पना बोला किंवा लिहा, नंतर किंमत/खर्च बदलून तपासा.",
  flow2Hint: "टीप: माल/सेवा निवडा, नमुना ID साठी संमती द्या, किंवा प्रीसेट क्लिक करा.",
  flow3Hint: "टीप: हाताने लिहिलेल्या खात्याचा फोटो जोडा किंवा आजची विक्री/खर्च लिहा.",
  flow1Placeholder: "मराठी/हिंदी/इंग्रजीत कल्पना बोला किंवा लिहा...",
  flow2Placeholder: "पर्यायी नोंद + फॉर्म तयार करण्यासाठी पाठवा...",
  flow3Placeholder: "खाते नोंद लिहा किंवा फोटो जोडा...",
  voiceRecordedChip: "🎙️ व्हॉइस नोट रेकॉर्ड झाली — पाठवा क्लिक करा",
  limitNote: "मर्यादा: कमाल 60 सेकंद आवाज (4 MB) • कमाल 5 MB फोटो",

  gstBusinessTypeLabel: "व्यवसाय प्रकार (GST):",
  goodsOptionLabel: "माल / Goods (₹40L)",
  servicesOptionLabel: "सेवा / Services (₹20L)",
  turnoverLabel: "वार्षिक उलाढाल (₹)",
  loanAmountLabel: "मुद्रा कर्ज (₹)",
  stateLabel: "राज्य",
  idConsentText:
    "प्रदर्शन/PDF आधी इन-मेमरी OCR आणि स्वयंचलित PII मास्किंगसाठी माझी संमती आहे. मूळ ID फोटो कधीही जतन केला जात नाही.",
  consentRequiredError: "कृपया ID फोटो अपलोड करण्यापूर्वी गोपनीयता संमती बॉक्स टिक करा.",
  emptyIdeaError: "कृपया आधी तुमची व्यवसायाची कल्पना बोला किंवा लिहा.",

  wsTabFlow1: "युनिट इकॉनॉमिक्स",
  wsTabFlow2: "मुद्रा आणि उद्यम",
  wsTabFlow3: "खाते आणि कॅटलॉग",
  wsHeaderLabel: "लाइव्ह फाउंडर वर्कस्पेस",
  wsFlow1EmptyTitle: "व्हॉइस कल्पना तपासणी आणि नफा गणित",
  wsFlow1EmptyDesc:
    "चॅटमध्ये मराठी व्हॉइस नोट रेकॉर्ड करा किंवा जयपूर लोणचे प्रीसेट वापरा — ब्रेक-ईवन गणित आणि किंमत/खर्च स्लायडर पहा.",
  capitalLabel: "भांडवल",
  sellingPerUnitLabel: "विक्री किंमत",
  directCostPerUnitLabel: "थेट खर्च / युनिट",
  breakEvenPerMoLabel: "ब्रेक-ईवन / महिना",
  estMonthlyProfitLabel: "अंदाजे मासिक नफा",
  unitsSuffix: "युनिट्स",
  noMarginLabel: "नफा नाही",
  whatIfTitle: "लाइव्ह What-If नियंत्रणे",
  resetAiValuesBtn: "AI मूल्ये रीसेट करा",
  monthlyFixedOverheadLabel: "मासिक निश्चित खर्च",
  targetUnitsMoLabel: "लक्ष्य युनिट्स / महिना",
  startupCapitalLabel: "सुरुवातीचे भांडवल (₹):",
  whatIfChatTip: 'टीप: चॅटमध्ये "बरणी खर्च ₹18 आहे" असेही सांगू शकता!',
  costBreakdownTitle: "प्रति-युनिट खर्च तपशील",
  contributionMarginLabel: "प्रति युनिट नफा मार्जिन",
  riskWatchlistTitle: "स्थानिक जोखीम सूचना",
  recommendedCreditTitle: "शिफारस केलेले कर्ज पर्याय",
  limitLabel: "मर्यादा",
  zeroCollateralLabel: "तारणमुक्त (Zero collateral)",
  nextStepToFlow2: "पुढील पायरी: उद्यम आणि पीएम मुद्रा पात्रता तपासा →",

  wsFlow2EmptyTitle: "PII-मास्क OCR → उद्यम व पीएम मुद्रा फॉर्म",
  wsFlow2EmptyDesc:
    "माल किंवा सेवा निवडा, संमती द्या आणि नमुना ID अपलोड करा — PII मास्किंग, GST मर्यादा आणि मराठी चेकलिस्ट पहा.",
  piiProtectionActive: "PII संरक्षण सक्रिय",
  piiProtectionSub: "मूळ ID फक्त मेमरीत प्रक्रिया होते; प्रदर्शन आणि PDF आधी अंक मास्क केले जातात.",
  extractedMaskedTitle: "काढलेला व मास्क केलेला तपशील",
  applicantLabel: "अर्जदार",
  documentLabel: "दस्तऐवज",
  maskedIdLabel: "मास्क ID",
  locationLabel: "ठिकाण",
  activityLabel: "व्यवसाय",
  groundedEligibilityTitle: "प्रमाणित योजना पात्रता (Verified Rules)",
  gstThresholdCheckTitle: "GST मर्यादा तपासणी",
  collateralFreeNote: "तारण आवश्यक नाही.",
  localizedChecklistTitle: "पुढील पायऱ्या: मुद्रा / उद्यम चेकलिस्ट",
  docsReadyTitle: "आवश्यक कागदपत्रे",
  bankStepsTitle: "बँक / JanSamarth टप्पे",
  downloadPdfBtn: "द्विभाषिक मुद्रा/उद्यम PDF डाउनलोड करा",
  openPrintableBtn: "प्रिंट करण्यायोग्य सारांश उघडा",
  groundingSourcesLabel: "अधिकृत स्रोत:",
  nextStepToFlow3: "पुढील पायरी: डिजिटल खाते आणि व्हॉट्सअॅप कॅटलॉग सुरू करा →",

  wsFlow3EmptyTitle: "डिजिटल खाते आणि व्हॉट्सअॅप कॅटलॉग",
  wsFlow3EmptyDesc:
    "हाताने लिहिलेल्या खात्याचा फोटो पाठवा — विक्री, खर्च, साठा नोंदवा, दुरुस्ती करा, CSV व व्हॉट्सअॅप कार्ड PNG मिळवा.",
  totalSalesLabel: "एकूण विक्री",
  totalExpensesLabel: "एकूण खर्च",
  netCashflowLabel: "निव्वळ रोकड प्रवाह",
  exportCsvBtn: "CSV निर्यात",
  resetAllBtn: "सर्व पुसा",
  colItem: "वस्तू",
  colType: "प्रकार",
  colQty: "प्रमाण",
  colAmount: "रक्कम",
  colEdit: "बदला",
  catalogCardsTitle: "शेअर करण्यायोग्य व्हॉट्सअॅप कार्ड्स (मजकूर + PNG)",
  copyWhatsappBtn: "व्हॉट्सअॅप मजकूर कॉपी करा",
  copiedLabel: "कॉपी झाले!",
  downloadCardPngBtn: "कार्ड PNG डाउनलोड करा",
  generateCardPngBtn: "कार्ड PNG तयार करा",
  messageDraftsTitle: "व्हॉट्सअॅप व्यवसाय संदेश मसुदे",
  draftCustomerFollowup: "ग्राहक फॉलो-अप",
  draftSupplierNegotiation: "पुरवठादार दर चर्चा",
  draftPaymentReminder: "नम्र बाकी आठवण",
  draftPlaceholder: "पर्यायी तपशील (उदा. 50 बरण्या ऑर्डर, ₹450 बाकी)...",
  draftBtn: "मसुदा तयार करा",
  englishTranslationLabel: "इंग्रजी भाषांतर",
  copyDraftBtn: "व्हॉट्सअॅपसाठी कॉपी करा",
  copiedDraftLabel: "मसुदा कॉपी झाला!",
};

const BN_STRINGS: UiStrings = {
  ...EN_STRINGS,
  headerSubtitle: "ক্ষুদ্র উদ্যোক্তাদের জন্য ভয়েস-ফার্স্ট আঞ্চলিক AI সহ-প্রতিষ্ঠাতা",
  backendOffline: "ব্যাকএন্ড অফলাইন (FastAPI :8000 চালু করুন)",
  demoModeBadge: "গ্রাউন্ডেড ডেমো মোড + Edge TTS",
  mobileChatBtn: "হোয়াটসঅ্যাপ ভয়েস চ্যাট",
  mobileWorkspaceBtn: "ফাউন্ডার ওয়ার্কস্পেস",
  chatSimulatorTitle: "উদ্যমসাথী AI",
  chatOnline: "হোয়াটসঅ্যাপ ভয়েস সিমুলেটর • অনলাইন",
  chatRecording: "ভয়েস নোট রেকর্ড হচ্ছে",
  chatTyping: "বাংলা উত্তর ও ভয়েস তৈরি হচ্ছে...",
  zeroUiMode: "জিরো-UI মোড",

  welcomeText:
    "নমস্কার! আমি উদ্যমসাথী — আপনার ভয়েস-ফার্স্ট AI সহ-প্রতিষ্ঠাতা। আপনার ব্যবসার ধারণা বলে বা লিখে জানান, ID থেকে মুদ্রা/উদ্যম ফর্ম তৈরি করুন, অথবা খাতার ছবি পাঠান।",
  welcomeEnglish: EN_STRINGS.welcomeEnglish,

  heardLabel: "শোনা হয়েছে:",
  voiceReplyLabel: "বাংলা ভয়েস উত্তর (Edge Neural TTS)",
  englishSummaryLabel: "ইংরেজি সারাংশ (বিচারক / মেন্টরদের জন্য)",
  mudraPdfBtn: "মুদ্রা/উদ্যম PDF",
  bilingualFormBtn: "দ্বিভাষিক ফর্ম",
  modeDemoFallback: "গ্রাউন্ডেড ফলব্যাক",
  cachedBadge: "ক্যাশড প্রিসেট",
  fallbackBadgeTitle: "ফলব্যাকের কারণ",
  retryBtn: "আবার চেষ্টা করুন",
  retryLiveAiBtn: "Live AI পুনরায় চেষ্টা",
  analyzingText: "বিশ্লেষণ ও আঞ্চলিক ভয়েস নোট তৈরি হচ্ছে...",
  nonAdvisoryDisclaimer:
    "শুধুমাত্র নির্দেশনার জন্য — এটি কোনো সরকারি আর্থিক, আইনি বা কর পরামর্শ নয়। চূড়ান্ত যোগ্যতা udyamregistration.gov.in, jansamarth.in এবং gst.gov.in-এ যাচাই করুন।",

  tryLabel: "চেষ্টা করুন:",
  preset1Label: "🎙️ আচার ₹15k (জয়পুর)",
  preset1Prompt: "আমি জয়পুরে ₹15,000 পুঁজিতে ঘরে তৈরি আচারের ব্যবসা শুরু করতে চাই।",
  preset2Label: "🪪 নমুনা ID → মুদ্রা PDF",
  preset3Label: "📒 খাতার ছবি → ক্যাটালগ",

  flow1Tab: "1. ভয়েস আইডিয়া",
  flow2Tab: "2. ID → মুদ্রা PDF",
  flow3Tab: "3. খাতা → ক্যাটালগ",
  flow1Hint: "ইঙ্গিত: আপনার ব্যবসার আইডিয়া বলুন বা লিখুন, তারপর ফলো-আপে দাম বা খরচ বদলে দেখুন।",
  flow2Hint: "ইঙ্গিত: পণ্য/সেবা বেছে নিন, নমুনা ID-র জন্য সম্মতি দিন বা প্রিসেট ক্লিক করুন।",
  flow3Hint: "ইঙ্গিত: হাতে লেখা খাতার ছবি দিন বা আজকের বিক্রি ও খরচ লিখুন।",
  flow1Placeholder: "বাংলা/হিন্দি/ইংরেজিতে আইডিয়া বলুন বা লিখুন...",
  flow2Placeholder: "ঐচ্ছিক নোট + ফর্ম তৈরি করতে পাঠান...",
  flow3Placeholder: "খাতার নোট লিখুন বা ছবি যোগ করুন...",
  voiceRecordedChip: "🎙️ ভয়েস নোট রেকর্ড হয়েছে — পাঠান ক্লিক করুন",
  limitNote: "সীমা: সর্বোচ্চ ৬০ সেকেন্ড অডিও (4 MB) • সর্বোচ্চ 5 MB ছবি",

  gstBusinessTypeLabel: "ব্যবসার ধরন (GST):",
  goodsOptionLabel: "পণ্য / Goods (₹40L)",
  servicesOptionLabel: "সেবা / Services (₹20L)",
  turnoverLabel: "বার্ষিক টার্নওভার (₹)",
  loanAmountLabel: "মুদ্রা ঋণ (₹)",
  stateLabel: "রাজ্য",
  idConsentText:
    "প্রদর্শন/PDF-এর আগে ইন-মেমরি OCR এবং স্বয়ংক্রিয় PII মাস্কিংয়ে সম্মতি দিচ্ছি। আসল ID ছবি কখনো সংরক্ষণ করা হয় না।",
  consentRequiredError: "ID ছবি আপলোড করার আগে গোপনীয়তা সম্মতি বক্সে টিক দিন।",
  emptyIdeaError: "প্রথমে আপনার ব্যবসার ধারণা বলুন বা লিখুন।",

  wsTabFlow1: "ইউনিট ইকোনমিক্স",
  wsTabFlow2: "মুদ্রা ও উদ্যম",
  wsTabFlow3: "খাতা ও ক্যাটালগ",
  wsHeaderLabel: "লাইভ ফাউন্ডার ওয়ার্কস্পেস",
  wsFlow1EmptyTitle: "ভয়েস আইডিয়া যাচাই ও লাভের হিসাব",
  wsFlow1EmptyDesc:
    "চ্যাটে বাংলা ভয়েস নোট রেকর্ড করুন বা জয়পুর আচার প্রিসেট ক্লিক করুন — ব্রেক-ইভেন হিসাব ও দাম/খরচ স্লাইডার দেখুন।",
  capitalLabel: "পুঁজি",
  sellingPerUnitLabel: "বিক্রয় মূল্য",
  directCostPerUnitLabel: "প্রত্যক্ষ খরচ / ইউনিট",
  breakEvenPerMoLabel: "ব্রেক-ইভেন / মাস",
  estMonthlyProfitLabel: "আনুমানিক মাসিক লাভ",
  unitsSuffix: "ইউনিট",
  noMarginLabel: "কোনো মার্জিন নেই",
  whatIfTitle: "লাইভ What-If নিয়ন্ত্রণ",
  resetAiValuesBtn: "AI মান রিসেট",
  monthlyFixedOverheadLabel: "মাসিক স্থায়ী খরচ",
  targetUnitsMoLabel: "মাসিক লক্ষ্য ইউনিট",
  startupCapitalLabel: "প্রাথমিক পুঁজি (₹):",
  whatIfChatTip: 'টিপ: চ্যাটেও "জারের দাম ₹18" লিখে আপডেট করতে পারেন!',
  costBreakdownTitle: "প্রতি-ইউনিট খরচ বিবরণ",
  contributionMarginLabel: "প্রতি ইউনিট লাভ মার্জিন",
  riskWatchlistTitle: "স্থানীয় ঝুঁকি সতর্কতা",
  recommendedCreditTitle: "প্রস্তাবিত ঋণ উপযুক্ততা",
  limitLabel: "সীমা",
  zeroCollateralLabel: "জামানতবিহীন",
  nextStepToFlow2: "পরবর্তী ধাপ: উদ্যম ও পিএম মুদ্রা যোগ্যতা যাচাই করুন →",

  wsFlow2EmptyTitle: "PII-মাস্কড OCR → উদ্যম ও মুদ্রা ফর্ম",
  wsFlow2EmptyDesc:
    "পণ্য বা সেবা বেছে নিয়ে নমুনা ID আপলোড করুন — PII মাস্কিং, GST সীমা এবং বাংলা চেকলিস্ট দেখুন।",
  piiProtectionActive: "PII সুরক্ষা সক্রিয়",
  piiProtectionSub: "আসল ID শুধু মেমরিতে প্রসেস হয়; প্রদর্শন ও PDF-এর আগে নম্বর মাস্ক করা হয়।",
  extractedMaskedTitle: "সংগৃহীত ও মাস্ক করা তথ্য",
  applicantLabel: "আবেদনকারী",
  documentLabel: "নথি",
  maskedIdLabel: "মাস্কড ID",
  locationLabel: "স্থান",
  activityLabel: "ব্যবসা",
  groundedEligibilityTitle: "যাচাইকৃত প্রকল্প যোগ্যতা (Verified Rules)",
  gstThresholdCheckTitle: "GST সীমা যাচাই",
  collateralFreeNote: "কোনো জামানত প্রয়োজন নেই।",
  localizedChecklistTitle: "পরবর্তী ধাপ: মুদ্রা / উদ্যম চেকলিস্ট",
  docsReadyTitle: "প্রয়োজনীয় নথিপত্র",
  bankStepsTitle: "ব্যাংক / JanSamarth ধাপ",
  downloadPdfBtn: "দ্বিভাষিক মুদ্রা/উদ্যম PDF ডাউনলোড করুন",
  openPrintableBtn: "প্রিন্টযোগ্য দ্বিভাষিক সারাংশ খুলুন",
  groundingSourcesLabel: "তথ্যসূত্র:",
  nextStepToFlow3: "পরবর্তী ধাপ: ডিজিটাল খাতা ও হোয়াটসঅ্যাপ ক্যাটালগ শুরু করুন →",

  wsFlow3EmptyTitle: "ডিজিটাল খাতা ও হোয়াটসঅ্যাপ ক্যাটালগ",
  wsFlow3EmptyDesc:
    "হাতে লেখা খাতার ছবি দিন — বিক্রি, খরচ ও স্টক যুক্ত করুন, সংশোধন করুন, CSV ও হোয়াটসঅ্যাপ কার্ড PNG ডাউনলোড করুন।",
  totalSalesLabel: "মোট বিক্রি",
  totalExpensesLabel: "মোট খরচ",
  netCashflowLabel: "নিট নগদ প্রবাহ",
  exportCsvBtn: "CSV ডাউনলোড",
  resetAllBtn: "সব মুছুন",
  colItem: "পণ্য",
  colType: "ধরন",
  colQty: "পরিমাণ",
  colAmount: "টাকা",
  colEdit: "সম্পাদনা",
  catalogCardsTitle: "শেয়ারযোগ্য হোয়াটসঅ্যাপ কার্ড (টেক্সট + PNG)",
  copyWhatsappBtn: "হোয়াটসঅ্যাপ টেক্সট কপি",
  copiedLabel: "কপি হয়েছে!",
  downloadCardPngBtn: "কার্ড PNG ডাউনলোড",
  generateCardPngBtn: "কার্ড PNG তৈরি করুন",
  messageDraftsTitle: "হোয়াটসঅ্যাপ ব্যবসায়িক বার্তা ড্রাফট",
  draftCustomerFollowup: "গ্রাহক ফলো-আপ",
  draftSupplierNegotiation: "সরবরাহকারী দরদাম",
  draftPaymentReminder: "ভদ্র বকেয়া রিমাইন্ডার",
  draftPlaceholder: "ঐচ্ছিক তথ্য (যেমন ৫০ জার অর্ডার, ₹450 বাকি)...",
  draftBtn: "ড্রাফট তৈরি",
  englishTranslationLabel: "ইংরেজি অনুবাদ",
  copyDraftBtn: "হোয়াটসঅ্যাপের জন্য কপি করুন",
  copiedDraftLabel: "ড্রাফট কপি হয়েছে!",
};

const TE_STRINGS: UiStrings = {
  ...EN_STRINGS,
  headerSubtitle: "చిరు వ్యాపారుల కోసం వాయిస్-ఫస్ట్ ప్రాంతీయ AI సహ-వ్యవస్థాపకుడు",
  backendOffline: "బ్యాకెండ్ ఆఫ్‌లైన్ (FastAPI :8000 ప్రారంభించండి)",
  demoModeBadge: "గ్రౌండెడ్ డెమో మోడ్ + Edge TTS",
  mobileChatBtn: "వాట్సాప్ వాయిస్ చాట్",
  mobileWorkspaceBtn: "ఫౌండర్ వర్క్‌స్పేస్",
  chatSimulatorTitle: "ఉద్యమ్‌సాథీ AI",
  chatOnline: "వాట్సాప్ వాయిస్ సిమ్యులేటర్ • ఆన్‌లైన్",
  chatRecording: "వాయిస్ నోట్ రికార్డ్ అవుతోంది",
  chatTyping: "తెలుగు సమాధానం & వాయిస్ సిద్ధమవుతోంది...",
  zeroUiMode: "జీరో-UI మోడ్",

  welcomeText:
    "నమస్కారం! నేను उद्यमसाथी (ఉద్యమ్‌సాథీ) — మీ వాయిస్-ఫస్ట్ AI సహ-వ్యవస్థాపకుడిని. మీ వ్యాపార ఆలోచనను మాట్లాడి లేదా టైప్ చేసి చెప్పండి, ID తో ముద్రా/ఉద్యమ్ ఫారం పొందండి, లేదా ఖాతా ఫోటో పంపండి.",
  welcomeEnglish: EN_STRINGS.welcomeEnglish,

  heardLabel: "వినబడింది:",
  voiceReplyLabel: "తెలుగు వాయిస్ సమాధానం (Edge Neural TTS)",
  englishSummaryLabel: "ఆంగ్ల సారాంశం (న్యాయనిర్ణేతలు / మెంటార్ల కోసం)",
  mudraPdfBtn: "ముద్రా/ఉద్యమ్ PDF",
  bilingualFormBtn: "ద్విభాషా ఫారం",
  modeDemoFallback: "గ్రౌండెడ్ ఫాల్‌బ్యాక్",
  cachedBadge: "క్యాష్ ప్రీసెట్",
  fallbackBadgeTitle: "ఫాల్‌బ్యాక్ కారణం",
  retryBtn: "మళ్ళీ ప్రయత్నించండి",
  retryLiveAiBtn: "Live AI మళ్ళీ ప్రయత్నించండి",
  analyzingText: "విశ్లేషించి తెలుగు వాయిస్ నోట్ సిద్ధం చేస్తోంది...",
  nonAdvisoryDisclaimer:
    "మార్గదర్శనం కోసం మాత్రమే — ఇది అధికారిక ఆర్థిక, చట్టపరమైన లేదా పన్ను సలహా కాదు. తుది అర్హతను udyamregistration.gov.in, jansamarth.in, gst.gov.in లో నిర్ధారించుకోండి.",

  tryLabel: "ప్రయత్నించండి:",
  preset1Label: "🎙️ ఊరగాయ ₹15k (జైపూర్)",
  preset1Prompt: "నేను జైపూర్‌లో ₹15,000 పెట్టుబడితో ఇంట్లో తయారుచేసే ఊరగాయల వ్యాపారం ప్రారంభించాలనుకుంటున్నాను.",
  preset2Label: "🪪 నమూనా ID → ముద్రా PDF",
  preset3Label: "📒 ఖాతా ఫోటో → క్యాటలాగ్",

  flow1Tab: "1. వాయిస్ ఆలోచన",
  flow2Tab: "2. ID → ముద్రా PDF",
  flow3Tab: "3. ఖాతా → క్యాటలాగ్",
  flow1Hint: "సూచన: మీ వ్యాపార ఆలోచనను మాట్లాడండి లేదా టైప్ చేయండి; తర్వాత ధర లేదా ఖర్చు మార్చి అడగండి.",
  flow2Hint: "సూచన: సరుకు/సేవ ఎంచుకోండి, నమూనా ID కోసం అంగీకారం ఇవ్వండి లేదా ప్రీసెట్ నొక్కండి.",
  flow3Hint: "సూచన: చేతివ్రాత ఖాతా ఫోటో పంపండి లేదా ఈరోజు అమ్మకాలు & ఖర్చులు రాయండి.",
  flow1Placeholder: "తెలుగు/హిందీ/ఇంగ్లీష్‌లో ఆలోచన చెప్పండి లేదా టైప్ చేయండి...",
  flow2Placeholder: "ఐచ్ఛిక గమనిక + ఫారం కోసం పంపండి...",
  flow3Placeholder: "ఖాతా గమనిక రాయండి లేదా ఫోటో జతచేయండి...",
  voiceRecordedChip: "🎙️ వాయిస్ నోట్ రికార్డ్ అయింది — పంపండి క్లిక్ చేయండి",
  limitNote: "పరిమితి: గరిష్టం 60 సెకన్లు ఆడియో (4 MB) • గరిష్టం 5 MB చిత్రం",

  gstBusinessTypeLabel: "వ్యాపార రకం (GST):",
  goodsOptionLabel: "సరుకులు / Goods (₹40L)",
  servicesOptionLabel: "సేవలు / Services (₹20L)",
  turnoverLabel: "వార్షిక టర్నోవర్ (₹)",
  loanAmountLabel: "ముద్రా రుణం (₹)",
  stateLabel: "రాష్ట్రం",
  idConsentText:
    "ప్రదర్శన/PDF ముందు ఇన్-మెమరీ OCR మరియు ఆటోమేటిక్ PII మాస్కింగ్‌కు నేను అంగీకరిస్తున్నాను. అసలు ID చిత్రాలు ఎప్పటికీ సేవ్ చేయబడవు.",
  consentRequiredError: "ID చిత్రాన్ని అప్‌లోడ్ చేసే ముందు గోప్యతా అంగీకార బాక్స్‌ను టిక్ చేయండి.",
  emptyIdeaError: "దయచేసి ముందుగా మీ వ్యాపార ఆలోచనను మాట్లాడండి లేదా టైప్ చేయండి.",

  wsTabFlow1: "యూనిట్ ఎకనామిక్స్",
  wsTabFlow2: "ముద్రా & ఉద్యమ్",
  wsTabFlow3: "ఖాతా & క్యాటలాగ్",
  wsHeaderLabel: "లైవ్ ఫౌండర్ వర్క్‌స్పేస్",
  wsFlow1EmptyTitle: "వాయిస్ ఆలోచన పరిశీలన & లాభాల లెక్క",
  wsFlow1EmptyDesc:
    "చాట్‌లో తెలుగు వాయిస్ నోట్ రికార్డ్ చేయండి లేదా జైపూర్ ఊరగాయ ప్రీసెట్ ప్రయత్నించండి — బ్రేక్-ఈవెన్ మరియు ధర/ఖర్చు స్లైడర్లు చూడండి.",
  capitalLabel: "పెట్టుబడి",
  sellingPerUnitLabel: "అమ్మకపు ధర",
  directCostPerUnitLabel: "ప్రత్యక్ష ఖర్చు / యూనిట్",
  breakEvenPerMoLabel: "బ్రేక్-ఈవెన్ / నెల",
  estMonthlyProfitLabel: "అంచనా నెలవారీ లాభం",
  unitsSuffix: "యూనిట్లు",
  noMarginLabel: "లాభం లేదు",
  whatIfTitle: "లైవ్ What-If నియంత్రణలు",
  resetAiValuesBtn: "AI విలువలకు రీసెట్",
  monthlyFixedOverheadLabel: "నెలవారీ స్థిర ఖర్చు",
  targetUnitsMoLabel: "నెలవారీ లక్ష్య యూనిట్లు",
  startupCapitalLabel: "ప్రారంభ పెట్టుబడి (₹):",
  whatIfChatTip: 'చిట్కా: చాట్‌లో కూడా "జార్ ఖర్చు ₹18" అని మార్చవచ్చు!',
  costBreakdownTitle: "ఒక్కో యూనిట్ ఖర్చు వివరాలు",
  contributionMarginLabel: "యూనిట్ లాభ మార్జిన్",
  riskWatchlistTitle: "స్థానిక రిస్క్ హెచ్చరికలు",
  recommendedCreditTitle: "సిఫార్సు చేసిన రుణ అర్హత",
  limitLabel: "పరిమితి",
  zeroCollateralLabel: "హామీ అవసరం లేదు",
  nextStepToFlow2: "తదుపరి దశ: ఉద్యమ్ & పిఎం ముద్రా అర్హత తనిఖీ చేయండి →",

  wsFlow2EmptyTitle: "PII-మాస్క్ OCR → ఉద్యమ్ & ముద్రా ఫారం",
  wsFlow2EmptyDesc:
    "సరుకులు లేదా సేవలు ఎంచుకొని నమూనా ID అప్‌లోడ్ చేయండి — PII మాస్కింగ్, GST పరిమితులు మరియు తెలుగు చెక్‌లిస్ట్ చూడండి.",
  piiProtectionActive: "PII రక్షణ అమలులో ఉంది",
  piiProtectionSub: "అసలు ID మెమరీలో మాత్రమే ప్రాసెస్ అవుతుంది; PDF ముందు సంఖ్యలు మాస్క్ చేయబడతాయి.",
  extractedMaskedTitle: "సేకరించిన & మాస్క్ చేసిన వివరాలు",
  applicantLabel: "దరఖాస్తుదారు",
  documentLabel: "పత్రం",
  maskedIdLabel: "మాస్క్ ID",
  locationLabel: "ప్రాంతం",
  activityLabel: "వ్యాపారం",
  groundedEligibilityTitle: "ధృవీకరించిన పథకం అర్హత (Verified Rules)",
  gstThresholdCheckTitle: "GST పరిమితి తనిఖీ",
  collateralFreeNote: "ఎలాంటి హామీ అవసరం లేదు.",
  localizedChecklistTitle: "తదుపరి దశలు: ముద్రా / ఉద్యమ్ జాబితా",
  docsReadyTitle: "అవసరమైన పత్రాలు",
  bankStepsTitle: "బ్యాంకు / JanSamarth దశలు",
  downloadPdfBtn: "ద్విభాషా ముద్రా/ఉద్యమ్ PDF డౌన్‌లోడ్",
  openPrintableBtn: "ప్రింట్ చేయగల సారాంశం తెరవండి",
  groundingSourcesLabel: "అధికారిక ఆధారాలు:",
  nextStepToFlow3: "తదుపరి దశ: డిజిటల్ ఖాతా & వాట్సాప్ క్యాటలాగ్ ప్రారంభించండి →",

  wsFlow3EmptyTitle: "డిజిటల్ ఖాతా & వాట్సాప్ క్యాటలాగ్",
  wsFlow3EmptyDesc:
    "చేతివ్రాత ఖాతా ఫోటో పంపండి — అమ్మకాలు, ఖర్చులు నమోదు చేయండి, సవరించండి, CSV & వాట్సాప్ కార్డ్ PNG పొందండి.",
  totalSalesLabel: "మొత్తం అమ్మకాలు",
  totalExpensesLabel: "మొత్తం ఖర్చులు",
  netCashflowLabel: "నికర నగదు ప్రవాహం",
  exportCsvBtn: "CSV ఎగుమతి",
  resetAllBtn: "అన్నీ క్లియర్",
  colItem: "వస్తువు",
  colType: "రకం",
  colQty: "పరిమాణం",
  colAmount: "మొత్తం",
  colEdit: "మార్చు",
  catalogCardsTitle: "షేర్ చేయగల వాట్సాప్ కార్డులు (టెక్స్ట్ + PNG)",
  copyWhatsappBtn: "వాట్సాప్ టెక్స్ట్ కాపీ",
  copiedLabel: "కాపీ అయింది!",
  downloadCardPngBtn: "కార్డ్ PNG డౌన్‌లోడ్",
  generateCardPngBtn: "కార్డ్ PNG సృష్టించు",
  messageDraftsTitle: "వాట్సాప్ వ్యాపార సందేశ డ్రాఫ్ట్‌లు",
  draftCustomerFollowup: "కస్టమర్ ఫాలో-అప్",
  draftSupplierNegotiation: "సప్లయర్ ధర చర్చ",
  draftPaymentReminder: "వినయపూర్వక చెల్లింపు గుర్తు",
  draftPlaceholder: "ఐచ్ఛిక వివరం (ఉదా. 50 జార్ల ఆర్డర్, ₹450 బాకీ)...",
  draftBtn: "డ్రాఫ్ట్",
  englishTranslationLabel: "ఆంగ్ల అనువాదం",
  copyDraftBtn: "వాట్సాప్ కోసం కాపీ చేయండి",
  copiedDraftLabel: "డ్రాఫ్ట్ కాపీ అయింది!",
};

export const UI_TRANSLATIONS: Record<SupportedLang, UiStrings> = {
  hi: HI_STRINGS,
  ta: TA_STRINGS,
  mr: MR_STRINGS,
  bn: BN_STRINGS,
  te: TE_STRINGS,
  en: EN_STRINGS,
};

export function getUiStrings(code: string): UiStrings {
  const norm = (code || "hi").trim().toLowerCase() as SupportedLang;
  return UI_TRANSLATIONS[norm] || UI_TRANSLATIONS.hi;
}
