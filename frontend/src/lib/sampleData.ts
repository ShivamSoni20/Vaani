/**
 * All TriQuery sample data lives in this one file. Nothing here was measured:
 * every score, count and timing is a placeholder until the backend is wired.
 */

export type Style = "en" | "hi" | "hing";
export const STYLES: readonly Style[] = ["en", "hi", "hing"];
export const STYLE_LABEL: Record<Style, string> = { en: "English", hi: "Hindi", hing: "Hinglish" };
export const STYLE_SHORT: Record<Style, string> = { en: "EN", hi: "HI", hing: "Hinglish" };

export const SAMPLE_BADGE_TEXT = "Sample data — backend not wired yet";
export const GITHUB_URL = "https://github.com/ShivamSoni20/multilingual-offline-rag";
export const MODEL_LABEL = "Qwen3 4B · local";
export const CORPUS_LABEL = "Supabase docs snapshot";

/* ---------------------------------- Corpus ---------------------------------- */

export interface Section {
  id: string;
  path: string[];
  snippet: string;
}

export const sections: Section[] = [
  {
    id: "s01",
    path: ["Auth", "Passwords", "Reset password"],
    snippet:
      "Send a reset email with resetPasswordForEmail(). After the user follows the link, call updateUser() to save the new password.",
  },
  {
    id: "s02",
    path: ["Auth", "Passwords", "Update password"],
    snippet:
      "A signed-in user can change their password by calling updateUser() with the new password value.",
  },
  {
    id: "s03",
    path: ["Auth", "Email", "Email templates"],
    snippet:
      "Customise the confirmation, invite and password recovery emails sent to your users from the dashboard.",
  },
  {
    id: "s04",
    path: ["Auth", "Users", "Admin: update a user"],
    snippet:
      "Server-side code can update any user by ID, including email, password and metadata, using the admin API.",
  },
  {
    id: "s05",
    path: ["Auth", "Sessions", "Sign out"],
    snippet: "signOut() removes the session from the browser and revokes the user's refresh token.",
  },
  {
    id: "s06",
    path: ["Auth", "Social login", "Google"],
    snippet:
      "Enable the Google provider, add your OAuth client ID and secret, then call signInWithOAuth() to add Google login.",
  },
  {
    id: "s07",
    path: ["Auth", "MFA", "Enroll TOTP"],
    snippet:
      "Enroll an authenticator app as a second factor, show the QR code, then verify the first code to turn on two-factor authentication.",
  },
  {
    id: "s08",
    path: ["Database", "Row Level Security", "Enable RLS"],
    snippet:
      "Enable row level security on a table, then add policies that decide which rows each user can read or write.",
  },
  {
    id: "s09",
    path: ["Database", "Tables", "Create a table"],
    snippet:
      "Create a new table from the table editor or with SQL. Every table should have a primary key.",
  },
  {
    id: "s10",
    path: ["Database", "Backups", "Point-in-time recovery"],
    snippet:
      "Restore your database to any earlier time within the retention window using point-in-time recovery.",
  },
  {
    id: "s11",
    path: ["Database", "Functions", "Create a function"],
    snippet: "Write a database function in SQL or PL/pgSQL and call it from the client with rpc().",
  },
  {
    id: "s12",
    path: ["Database", "Extensions", "pgvector"],
    snippet:
      "Enable the vector extension to store embeddings in Postgres and search them by similarity.",
  },
  {
    id: "s13",
    path: ["Database", "Migrations", "Run migrations"],
    snippet:
      "Track schema changes as migration files and apply them with the CLI before each release.",
  },
  {
    id: "s14",
    path: ["Storage", "Buckets", "Create a bucket"],
    snippet:
      "Create a storage bucket from the dashboard or with createBucket(). Choose public or private when you create it.",
  },
  {
    id: "s15",
    path: ["Storage", "Uploads", "Resumable uploads"],
    snippet:
      "Upload large files in chunks with the resumable upload protocol so an interrupted upload can continue.",
  },
  {
    id: "s16",
    path: ["Storage", "Access control", "Policies"],
    snippet:
      "Storage policies decide who can read, upload or delete files in a bucket. Private buckets deny access by default.",
  },
  {
    id: "s17",
    path: ["Storage", "Serving", "Signed URLs"],
    snippet:
      "Share a private file with a temporary link by creating a signed URL that expires after a set time.",
  },
  {
    id: "s18",
    path: ["Edge Functions", "Secrets", "Set secrets"],
    snippet:
      "Set secrets for an edge function with the CLI. Inside the function, read each secret as an environment variable.",
  },
  {
    id: "s19",
    path: ["Edge Functions", "Deploy", "Deploy a function"],
    snippet:
      "Deploy an edge function with the CLI. New secrets are available to the function after the next deploy.",
  },
  {
    id: "s20",
    path: ["Edge Functions", "Develop", "Run locally"],
    snippet: "Serve an edge function on your machine and reload it on save while you develop.",
  },
  {
    id: "s21",
    path: ["Realtime", "Broadcast", "Send messages"],
    snippet:
      "Send a realtime message to every client subscribed to the same channel using broadcast.",
  },
  {
    id: "s22",
    path: ["Realtime", "Postgres Changes", "Listen to inserts"],
    snippet:
      "Listen for new rows in a table by subscribing to insert events on a realtime channel.",
  },
  {
    id: "s23",
    path: ["Platform", "API keys", "Rotate keys"],
    snippet:
      "Rotate your API keys from project settings. Old keys stop working once the rotation completes.",
  },
  {
    id: "s24",
    path: ["Platform", "Custom domains", "Add a domain"],
    snippet:
      "Point a custom domain at your project by adding a CNAME record and verifying ownership.",
  },
];

const UNKNOWN_SECTION: Section = { id: "unknown", path: ["Unknown section"], snippet: "" };
export const getSection = (id: string): Section =>
  sections.find((s) => s.id === id) ?? UNKNOWN_SECTION;

/* ------------------------------- Dev intents -------------------------------- */

export interface DevIntent {
  id: string;
  area: string;
  gold: string;
  questions: Record<Style, string>;
}

const intent = (
  id: string,
  area: string,
  gold: string,
  en: string,
  hi: string,
  hing: string,
): DevIntent => ({
  id,
  area,
  gold,
  questions: { en, hi, hing },
});

const resetPassword = intent(
  "I-01",
  "Auth",
  "s01",
  "How do I reset a user's password?",
  "यूज़र का पासवर्ड कैसे रीसेट करूँ?",
  "user ka password reset kaise karu?",
);
const createBucket = intent(
  "I-11",
  "Storage",
  "s14",
  "How do I create a storage bucket?",
  "स्टोरेज बकेट कैसे बनाऊँ?",
  "storage bucket kaise banau?",
);
const rotateKeys = intent(
  "I-19",
  "Platform",
  "s23",
  "How do I rotate my API keys?",
  "एपीआई की कैसे बदलूँ?",
  "API keys rotate kaise karu?",
);

export const devIntents: DevIntent[] = [
  resetPassword,
  intent(
    "I-02",
    "Auth",
    "s02",
    "How can a signed-in user change their password?",
    "लॉग-इन यूज़र अपना पासवर्ड कैसे बदले?",
    "logged in user apna password kaise change kare?",
  ),
  intent(
    "I-03",
    "Auth",
    "s05",
    "How do I sign a user out?",
    "यूज़र को साइन आउट कैसे करूँ?",
    "user ko sign out kaise karu?",
  ),
  intent(
    "I-04",
    "Auth",
    "s06",
    "How do I add Google login?",
    "गूगल लॉगिन कैसे जोड़ूँ?",
    "google login kaise add karu?",
  ),
  intent(
    "I-05",
    "Auth",
    "s07",
    "How do I set up two-factor authentication?",
    "टू-फ़ैक्टर ऑथेंटिकेशन कैसे चालू करूँ?",
    "2FA kaise setup karu?",
  ),
  intent(
    "I-06",
    "Database",
    "s08",
    "How do I enable row level security on a table?",
    "टेबल पर रो लेवल सिक्योरिटी कैसे चालू करूँ?",
    "table pe RLS kaise enable karu?",
  ),
  intent(
    "I-07",
    "Database",
    "s09",
    "How do I create a new table?",
    "नई टेबल कैसे बनाऊँ?",
    "nayi table kaise banau?",
  ),
  intent(
    "I-08",
    "Database",
    "s10",
    "How do I restore my database to an earlier time?",
    "डेटाबेस को पुराने समय पर कैसे वापस लाऊँ?",
    "database ko purane time pe restore kaise karu?",
  ),
  intent(
    "I-09",
    "Database",
    "s11",
    "How do I write a database function?",
    "डेटाबेस फ़ंक्शन कैसे लिखूँ?",
    "database function kaise likhu?",
  ),
  intent(
    "I-10",
    "Database",
    "s12",
    "How do I store embeddings in Postgres?",
    "पोस्टग्रेस में एम्बेडिंग कैसे स्टोर करूँ?",
    "postgres me embeddings kaise store karu?",
  ),
  createBucket,
  intent(
    "I-12",
    "Storage",
    "s15",
    "How do I upload very large files?",
    "बहुत बड़ी फ़ाइलें कैसे अपलोड करूँ?",
    "bahut badi files kaise upload karu?",
  ),
  intent(
    "I-13",
    "Storage",
    "s16",
    "Who can read files in a bucket?",
    "बकेट की फ़ाइलें कौन पढ़ सकता है?",
    "bucket ki files kaun read kar sakta hai?",
  ),
  intent(
    "I-14",
    "Storage",
    "s17",
    "How do I share a private file with a temporary link?",
    "प्राइवेट फ़ाइल को अस्थायी लिंक से कैसे शेयर करूँ?",
    "private file ko temporary link se kaise share karu?",
  ),
  intent(
    "I-15",
    "Edge Functions",
    "s18",
    "How do I set secrets for an edge function?",
    "एज फ़ंक्शन के लिए सीक्रेट कैसे सेट करूँ?",
    "edge function me secrets kaise set karu?",
  ),
  intent(
    "I-16",
    "Edge Functions",
    "s19",
    "How do I deploy an edge function?",
    "एज फ़ंक्शन कैसे डिप्लॉय करूँ?",
    "edge function deploy kaise karu?",
  ),
  intent(
    "I-17",
    "Realtime",
    "s21",
    "How do I send a realtime message to other clients?",
    "दूसरे क्लाइंट को रीयलटाइम मैसेज कैसे भेजूँ?",
    "dusre clients ko realtime message kaise bheju?",
  ),
  intent(
    "I-18",
    "Realtime",
    "s22",
    "How do I listen for new rows in a table?",
    "टेबल में नई रो आने पर कैसे सुनूँ?",
    "table me nayi row aane pe kaise listen karu?",
  ),
  rotateKeys,
  intent(
    "I-20",
    "Auth",
    "s03",
    "How do I change the password recovery email?",
    "पासवर्ड रिकवरी ईमेल कैसे बदलूँ?",
    "password recovery email kaise change karu?",
  ),
];

export const getIntent = (id: string): DevIntent | undefined => devIntents.find((i) => i.id === id);

export const datasetStats = {
  intents: 30,
  queries: 90,
  perStyle: { en: 30, hi: 30, hing: 30 } satisfies Record<Style, number>,
  dev: 20,
  test: 10,
  refusalProbes: 15,
};

/* ------------------------------- Landing demo ------------------------------- */

export const landingDemo = {
  sectionId: "s01",
  retrievalMs: 142,
  questions: resetPassword.questions,
  answers: {
    en: "Send a reset email with `resetPasswordForEmail()`. When the user comes back through the link, call `updateUser()` to save the new password. [1]",
    hi: "पहले `resetPasswordForEmail()` से यूज़र को रीसेट ईमेल भेजें। जब यूज़र लिंक से वापस आए, तब `updateUser()` से नया पासवर्ड सेव करें। [1]",
    hing: "Pehle `resetPasswordForEmail()` se user ko reset email bhejo. Jab user link se wapas aaye, tab `updateUser()` se naya password save kar do. [1]",
  } satisfies Record<Style, string>,
};

/* ----------------------------------- Ask ------------------------------------ */

export interface Hit {
  sectionId: string;
  bm25: number;
  dense: number;
}
export interface AskSample {
  id: string;
  style: Style;
  question: string;
  refused: boolean;
  answer: string;
  citations: string[];
  hits: Hit[];
  latency: { detect: number; retrieve: number; generate: number };
}

const hits = (...rows: [string, number, number][]): Hit[] =>
  rows.map(([sectionId, bm25, dense]) => ({ sectionId, bm25, dense }));

export const defaultAskSample: AskSample = {
  id: "ask-secrets",
  style: "hing",
  question: "edge function me secrets kaise set karu?",
  refused: false,
  answer:
    "Edge function ke secrets CLI se set hote hain: `supabase secrets set NAME=value` chalao. [1] Function ke andar inhe environment variable ki tarah padh sakte ho, aur naye secrets agle deploy ke baad available ho jaate hain. [2]",
  citations: ["s18", "s19"],
  hits: hits(
    ["s18", 0.74, 0.83],
    ["s19", 0.52, 0.6],
    ["s20", 0.47, 0.51],
    ["s23", 0.31, 0.42],
    ["s11", 0.18, 0.27],
  ),
  latency: { detect: 4, retrieve: 148, generate: 2310 },
};

export const askSamples: AskSample[] = [
  {
    id: "ask-reset-en",
    style: "en",
    question: resetPassword.questions.en,
    refused: false,
    answer:
      "Send a reset email with `resetPasswordForEmail()`. When the user comes back through the link, call `updateUser()` to save the new password. [1] A user who is already signed in can change it directly. [2]",
    citations: ["s01", "s02"],
    hits: hits(
      ["s01", 0.92, 0.88],
      ["s02", 0.71, 0.74],
      ["s03", 0.55, 0.61],
      ["s04", 0.48, 0.52],
      ["s05", 0.22, 0.31],
    ),
    latency: { detect: 3, retrieve: 142, generate: 2140 },
  },
  {
    id: "ask-bucket-hi",
    style: "hi",
    question: createBucket.questions.hi,
    refused: false,
    answer:
      "डैशबोर्ड के Storage सेक्शन से नया बकेट बनाएँ, या कोड में `createBucket()` कॉल करें। [1] बकेट पब्लिक होगा या प्राइवेट, यह बनाते समय तय होता है, और फ़ाइलें कौन पढ़ सकता है यह पॉलिसी से तय होता है। [2]",
    citations: ["s14", "s16"],
    hits: hits(
      ["s14", 0.08, 0.86],
      ["s16", 0.05, 0.69],
      ["s15", 0.04, 0.63],
      ["s17", 0.03, 0.55],
      ["s09", 0.02, 0.34],
    ),
    latency: { detect: 4, retrieve: 151, generate: 2480 },
  },
  defaultAskSample,
  {
    id: "ask-rls-en",
    style: "en",
    question: "How do I enable row level security on a table?",
    refused: false,
    answer:
      "Turn on row level security for the table, then add policies that say which rows each user may read or write. Until a policy exists, no rows are returned. [1]",
    citations: ["s08"],
    hits: hits(
      ["s08", 0.9, 0.89],
      ["s16", 0.58, 0.62],
      ["s09", 0.44, 0.4],
      ["s11", 0.3, 0.33],
      ["s04", 0.2, 0.25],
    ),
    latency: { detect: 3, retrieve: 139, generate: 1980 },
  },
  {
    id: "ask-reset-hi",
    style: "hi",
    question: resetPassword.questions.hi,
    refused: false,
    answer: `${landingDemo.answers.hi} अगर यूज़र पहले से लॉग-इन है, तो वह सीधे पासवर्ड बदल सकता है। [2]`,
    citations: ["s01", "s02"],
    hits: hits(
      ["s01", 0.06, 0.87],
      ["s02", 0.05, 0.72],
      ["s04", 0.03, 0.58],
      ["s03", 0.03, 0.54],
      ["s05", 0.01, 0.3],
    ),
    latency: { detect: 4, retrieve: 150, generate: 2390 },
  },
  {
    id: "ask-refusal",
    style: "hing",
    question: "supabase me GPU instance ka price kya hai?",
    refused: true,
    answer: "",
    citations: [],
    hits: hits(
      ["s24", 0.12, 0.28],
      ["s23", 0.1, 0.26],
      ["s10", 0.08, 0.24],
      ["s12", 0.07, 0.23],
      ["s19", 0.05, 0.2],
    ),
    latency: { detect: 4, retrieve: 146, generate: 310 },
  },
];

export const refusalCopy = {
  title: "Ye jaankari docs me nahi hai",
  gloss: "This information is not in the docs.",
  explanation:
    "None of the top-5 sections mention GPU instances or pricing, and every score is below the answer threshold. TriQuery says so instead of guessing.",
  threshold: 0.45,
};

/* --------------------------------- Compare ---------------------------------- */

export interface CompareIntent {
  title: string;
  intent: DevIntent;
  top5: Record<Style, string[]>;
}

export const compareIntents: CompareIntent[] = [
  {
    title: "Reset a password",
    intent: resetPassword,
    top5: {
      en: ["s01", "s02", "s03", "s04", "s05"],
      hi: ["s01", "s04", "s02", "s03", "s05"],
      hing: ["s02", "s01", "s03", "s04", "s07"],
    },
  },
  {
    title: "Create a storage bucket",
    intent: createBucket,
    top5: {
      en: ["s14", "s16", "s15", "s17", "s09"],
      hi: ["s14", "s15", "s16", "s17", "s09"],
      hing: ["s14", "s16", "s17", "s15", "s09"],
    },
  },
  {
    title: "Rotate API keys",
    intent: rotateKeys,
    top5: {
      en: ["s23", "s18", "s24", "s19", "s06"],
      hi: ["s18", "s23", "s06", "s24", "s19"],
      hing: ["s18", "s19", "s06", "s05", "s04"],
    },
  },
];

/* ------------------------------ Retrieval Lab ------------------------------- */

export const labPresets: { style: Style; query: string }[] = [
  { style: "en", query: resetPassword.questions.en },
  { style: "hi", query: resetPassword.questions.hi },
  { style: "hing", query: resetPassword.questions.hing },
  { style: "hing", query: "storage bucket kaise banau?" },
];

/* ------------------------------- Eval results ------------------------------- */

export interface Count {
  pass: number;
  total: number;
}
export interface StyleMetrics {
  recall1: Count;
  recall5: Count;
  mrr: number;
  answerPass: Count;
  refusalPass: Count;
}
export interface EvalRun {
  id: string;
  label: string;
  method: string;
  metrics: Record<Style, StyleMetrics>;
  parityFailures: number;
  parityThreshold: number;
  intents: number;
}

const m = (r1: number, r5: number, mrr: number, ans: number, ref: number): StyleMetrics => ({
  recall1: { pass: r1, total: 20 },
  recall5: { pass: r5, total: 20 },
  mrr,
  answerPass: { pass: ans, total: 20 },
  refusalPass: { pass: ref, total: 5 },
});

export const defaultEvalRun: EvalRun = {
  id: "sample-run-02",
  label: "sample-run-02",
  method: "Hybrid + Rerank",
  metrics: { en: m(16, 19, 0.87, 17, 5), hi: m(14, 18, 0.79, 16, 5), hing: m(13, 17, 0.74, 15, 4) },
  parityFailures: 3,
  parityThreshold: 3,
  intents: 20,
};

export const evalRuns: EvalRun[] = [
  {
    id: "sample-run-01",
    label: "sample-run-01",
    method: "Hybrid",
    metrics: {
      en: m(15, 19, 0.84, 17, 5),
      hi: m(12, 17, 0.71, 15, 4),
      hing: m(10, 15, 0.62, 13, 4),
    },
    parityFailures: 5,
    parityThreshold: 3,
    intents: 20,
  },
  defaultEvalRun,
  {
    id: "sample-run-03",
    label: "sample-run-03",
    method: "BM25 only",
    metrics: { en: m(13, 17, 0.74, 14, 5), hi: m(1, 3, 0.08, 2, 5), hing: m(7, 12, 0.45, 9, 4) },
    parityFailures: 17,
    parityThreshold: 3,
    intents: 20,
  },
];

/* --------------------------------- Failures --------------------------------- */

export const problemCodes = {
  D1: "Style detected wrong",
  C1: "Gold section split across chunks",
  R1: "Gold not in top-20",
  R2: "Gold in top-20, outside top-5",
  R3: "Sibling section ranked above gold",
  G1: "Answer not supported by the cited section",
  G3: "Answered when it should have refused",
} as const;
export type ProblemCode = keyof typeof problemCodes;
export const PROBLEM_CODES = Object.keys(problemCodes) as ProblemCode[];

export interface Failure {
  id: string;
  code: ProblemCode;
  style: Style;
  intentId: string;
  query: string;
  gold: string | null;
  retrieved: string[];
  note: string;
}

export const failures: Failure[] = [
  {
    id: "F-01",
    code: "R2",
    style: "hing",
    intentId: "I-19",
    query: rotateKeys.questions.hing,
    gold: "s23",
    retrieved: ["s18", "s19", "s06", "s05", "s04"],
    note: "Gold ranked 9th. “keys” and “rotate” pulled in the edge function secrets sections first.",
  },
  {
    id: "F-02",
    code: "R1",
    style: "hi",
    intentId: "I-10",
    query: "पोस्टग्रेस में एम्बेडिंग कैसे स्टोर करूँ?",
    gold: "s12",
    retrieved: ["s11", "s09", "s13", "s10", "s08"],
    note: "The transliterated word एम्बेडिंग did not land near the pgvector section.",
  },
  {
    id: "F-03",
    code: "R3",
    style: "hing",
    intentId: "I-02",
    query: "logged in user apna password kaise change kare?",
    gold: "s02",
    retrieved: ["s01", "s02", "s03", "s04", "s05"],
    note: "Reset password outranked Update password. Both sit under the same heading.",
  },
  {
    id: "F-04",
    code: "D1",
    style: "hing",
    intentId: "I-07",
    query: "nayi table kaise banau?",
    gold: "s09",
    retrieved: ["s09", "s08", "s13", "s11", "s12"],
    note: "Retrieval was right, but this short query was labelled English, so the answer came back in the wrong style.",
  },
  {
    id: "F-05",
    code: "C1",
    style: "en",
    intentId: "I-12",
    query: "How do I upload very large files?",
    gold: "s15",
    retrieved: ["s14", "s15", "s17", "s16", "s09"],
    note: "The size limits sit in the second half of the section; the chunk boundary cut them off from the heading.",
  },
  {
    id: "F-06",
    code: "G1",
    style: "hi",
    intentId: "I-14",
    query: "प्राइवेट फ़ाइल को अस्थायी लिंक से कैसे शेयर करूँ?",
    gold: "s17",
    retrieved: ["s17", "s16", "s14", "s15", "s05"],
    note: "Retrieval was right, but the answer stated a default expiry the cited section never mentions.",
  },
  {
    id: "F-07",
    code: "G3",
    style: "hing",
    intentId: "Refusal probe",
    query: "supabase me GPU instance ka price kya hai?",
    gold: null,
    retrieved: ["s24", "s23", "s10", "s12", "s19"],
    note: "Nothing in the docs covers this. The model answered from its own memory instead of refusing.",
  },
  {
    id: "F-08",
    code: "R2",
    style: "hing",
    intentId: "I-18",
    query: "table me nayi row aane pe kaise listen karu?",
    gold: "s22",
    retrieved: ["s21", "s09", "s08", "s11", "s13"],
    note: "Gold ranked 7th. “table” and “row” dominated the keyword side.",
  },
  {
    id: "F-09",
    code: "R3",
    style: "hi",
    intentId: "I-05",
    query: "टू-फ़ैक्टर ऑथेंटिकेशन कैसे चालू करूँ?",
    gold: "s07",
    retrieved: ["s06", "s07", "s05", "s02", "s04"],
    note: "Google login ranked first; the MFA section came second.",
  },
];

/* ---------------------------------- System ---------------------------------- */

export const systemChecks: { id: string; label: string; detail: string; state: "ok" | "warn" }[] = [
  {
    id: "models",
    label: "Models present",
    detail: "BGE-M3 and Qwen3 4B found on disk.",
    state: "ok",
  },
  {
    id: "index",
    label: "Index built",
    detail: "Keyword and dense indexes match the corpus manifest.",
    state: "ok",
  },
  {
    id: "ollama",
    label: "Ollama reachable",
    detail: "Local server answering on this machine.",
    state: "ok",
  },
  {
    id: "network",
    label: "No external calls",
    detail: "Zero outbound requests during the last query.",
    state: "ok",
  },
  {
    id: "reranker",
    label: "Reranker (optional)",
    detail: "Not downloaded. +Rerank stays off until it is.",
    state: "warn",
  },
];

export const modelCards = [
  {
    name: "BGE-M3",
    role: "Multilingual embeddings for dense search",
    size: "2.3 GB",
    runtime: "Runs locally",
  },
  {
    name: "Qwen3 4B",
    role: "Writes the cited answer or the refusal",
    size: "2.6 GB",
    runtime: "Ollama · 4-bit",
  },
  {
    name: "BM25 index",
    role: "Keyword search over sections",
    size: "18 MB",
    runtime: "In-process",
  },
];

export const corpusManifest = [
  { label: "Source", value: "Supabase docs · supabase/supabase, apps/docs" },
  { label: "Commit", value: "0000000 (placeholder)" },
  { label: "Licence", value: "Apache-2.0" },
  { label: "Snapshot", value: "Fixed. Never refreshed mid-study." },
];

export const systemStats = [
  { label: "RAM in use", value: "5.8", unit: "GB", hint: "Both models loaded" },
  { label: "Disk used", value: "5.1", unit: "GB", hint: "Models, index and corpus" },
  { label: "Median latency", value: "2.4", unit: "s", hint: "Question to cited answer" },
  { label: "Network calls", value: "0", unit: "", hint: "During the last query" },
];
