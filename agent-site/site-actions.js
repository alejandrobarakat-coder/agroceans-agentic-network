export function registerActions(actions) {
  actions.register({
    name: "get_report_stamp",
    description: "Look up the AGRO Stamp and evidence hash for a published AgroCeans report by its exact folio.",
    effect: "read",
    inputSchema: {
      type: "object",
      properties: {
        folio: { type: "string", minLength: 1, maxLength: 240 },
      },
      required: ["folio"],
      additionalProperties: false,
    },
    async execute({ folio }) {
      const params = new URLSearchParams({ folio });
      const response = await fetch(`/agroceans-agents/api/stamp?${params}`, {
        headers: { Accept: "application/json" },
      });
      if (!response.ok) {
        return { ok: false, reason: "Published report or Stamp lookup unavailable." };
      }
      return { ok: true, report: await response.json() };
    },
  });

  actions.register({
    name: "search_published_reports",
    description: "Search verified published environmental reports by place or keyword.",
    effect: "read",
    inputSchema: {
      type: "object",
      properties: {
        query: { type: "string", minLength: 1, maxLength: 240 }
      },
      required: ["query"],
      additionalProperties: false
    },
    async execute({ query }) {
      const params = new URLSearchParams({ q: query });
      const response = await fetch(`/agroceans-agents/api/reports?${params}`, {
        headers: { Accept: "application/json" }
      });
      if (!response.ok) {
        return { ok: false, reason: "Report search unavailable." };
      }
      return { ok: true, ...await response.json() };
    }
  });
}
