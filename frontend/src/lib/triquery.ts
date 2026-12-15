import { STYLE_LABEL, STYLES, type Style } from "./sampleData";

const DEVANAGARI = /[\u0900-\u097F]/;
const STRONG_HINGLISH = new Set([
  "kaise",
  "karu",
  "karun",
  "karoon",
  "kru",
  "kare",
  "karna",
  "karo",
  "kya",
  "hai",
  "hain",
  "nahi",
  "nahin",
  "kaun",
  "kyun",
  "kab",
  "kahan",
  "banau",
  "likhu",
  "bheju",
  "chahiye",
  "apna",
  "mein",
  "kar",
  "sakta",
  "sakte",
  "hota",
  "wala",
  "jaankari",
  "batao",
]);
const WEAK_HINGLISH = new Set(["ka", "ki", "ke", "ko", "me", "se", "pe", "par", "aur", "ye", "wo"]);

export function tokenize(text: string): string[] {
  return text.toLowerCase().match(/[\p{L}\p{M}\p{N}]+/gu) ?? [];
}

/** Guesses which of the three styles a question is written in. */
export function detectStyle(text: string): Style {
  if (DEVANAGARI.test(text)) return "hi";
  const tokens = tokenize(text);
  if (tokens.some((t) => STRONG_HINGLISH.has(t))) return "hing";
  if (tokens.filter((t) => WEAK_HINGLISH.has(t)).length >= 2) return "hing";
  return "en";
}

/** Parity holds when the gold section is in the top-5 for every style. */
export function parityOf(gold: string, top5: Record<Style, readonly string[]>) {
  const missed = STYLES.filter((s) => !top5[s].includes(gold));
  const names = missed.map((s) => STYLE_LABEL[s]).join(" and ");
  return {
    ok: missed.length === 0,
    missed,
    label: missed.length === 0 ? "Parity ✓" : `Parity failure — ${names} missed`,
  };
}

/* Retrieval Lab ranking is intentionally not simulated in the browser. */
