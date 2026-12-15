/** Per-page title and share text. Every route passes its own. */
export function pageHead(title: string, description: string) {
  const full = `${title} · TriQuery`;
  return {
    meta: [
      { title: full },
      { name: "description", content: description },
      { property: "og:title", content: full },
      { property: "og:description", content: description },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  };
}
