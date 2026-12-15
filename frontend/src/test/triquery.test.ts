import { describe, expect, it } from "vitest";

import { compareIntents } from "@/lib/sampleData";
import { detectStyle, parityOf } from "@/lib/triquery";

describe("style detection", () => {
  it("recognises the three styles of the same question", () => {
    expect(detectStyle("How do I reset a user's password?")).toBe("en");
    expect(detectStyle("यूज़र का पासवर्ड कैसे रीसेट करूँ?")).toBe("hi");
    expect(detectStyle("user ka password reset kaise karu?")).toBe("hing");
  });

  it("does not call plain English Hinglish because of one shared word", () => {
    expect(detectStyle("Show me the storage docs")).toBe("en");
  });
});

describe("parity", () => {
  it("holds when every style has the gold section in its top-5", () => {
    const result = parityOf("g", { en: ["g", "a"], hi: ["a", "g"], hing: ["b", "g"] });
    expect(result.ok).toBe(true);
    expect(result.label).toBe("Parity ✓");
  });

  it("fails and names the style that missed", () => {
    const result = parityOf("g", { en: ["g"], hi: ["a", "g"], hing: ["a", "b"] });
    expect(result.ok).toBe(false);
    expect(result.label).toBe("Parity failure — Hinglish missed");
  });

  it("the sample set has three intents, exactly one a parity failure", () => {
    const failures = compareIntents.filter((c) => !parityOf(c.intent.gold, c.top5).ok);
    expect(compareIntents).toHaveLength(3);
    expect(failures).toHaveLength(1);
  });
});
