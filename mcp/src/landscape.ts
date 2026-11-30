import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { z } from "zod";

export const FEATURE_LABELS: Record<string, string> = {
  lifecycle: "Lifecycle VM",
  screen: "Screenshot",
  mouse: "Mouse",
  keyboard: "Keyboard",
  guestExec: "Guest exec",
  ssh: "SSH",
  winrm: "WinRM",
  serial: "Serial console",
  snapshot: "Snapshot",
  network: "Network",
  forensics: "Forensik",
  multiHypervisor: "Multi-hypervisor",
  readOnlyMode: "Mode read-only",
  toolAnnotations: "Annotasi tool",
};

const nullableCount = z.number().int().min(0).nullable().optional();

const ServerSchema = z
  .object({
    id: z.string().min(1),
    name: z.string().min(1),
    repo: z.string().min(1),
    url: z.string().url().optional(),
    description: z.string().min(1),
    stars: nullableCount,
    forks: nullableCount,
    contributors: nullableCount,
    commits90d: nullableCount,
    releases: nullableCount,
    pushedAt: z.string().nullable().optional(),
    language: z.string().optional(),
    license: z.string().nullable().optional(),
    runtime: z.string().optional(),
    transport: z.array(z.string()).optional(),
    os: z.array(z.string()).optional(),
    toolCount: nullableCount,
    features: z.record(z.string(), z.boolean()),
    clients: z.array(z.string()).optional(),
    blindspots: z.array(z.string()).default([]),
    bestFor: z.string().optional(),
    lastChecked: z.string().min(1),
  })
  .passthrough();

const LandscapeSchema = z
  .object({
    generatedAt: z.string().min(1),
    note: z.string().optional(),
    servers: z.array(ServerSchema).min(1),
    deadOrRenamed: z
      .array(
        z
          .object({
            repo: z.string(),
            listedBy: z.string().optional(),
            status: z.string().optional(),
            lesson: z.string().optional(),
          })
          .passthrough(),
      )
      .optional(),
    crossEcosystemBlindspots: z.array(z.string()).default([]),
    sources: z.record(z.string(), z.string()).optional(),
  })
  .passthrough();

export type ServerEntry = z.infer<typeof ServerSchema>;
export type Landscape = z.infer<typeof LandscapeSchema>;

export function defaultDataPath(): string {
  return fileURLToPath(new URL("../../data/servers.json", import.meta.url));
}

export async function loadLandscape(
  filePath: string | undefined = process.env.AWESOME_VBOX_DATA ?? defaultDataPath(),
): Promise<Landscape> {
  const raw = await readFile(filePath, "utf8");
  return LandscapeSchema.parse(JSON.parse(raw));
}

const norm = (value: string): string => value.toLowerCase();

function dash(value: unknown): string {
  return value === null || value === undefined || value === "" ? "—" : String(value);
}

function renderTable(headers: string[], rows: string[][]): string {
  const widths = headers.map((header, index) =>
    Math.max(header.length, ...rows.map((row) => (row[index] ?? "").length)),
  );
  const line = (cells: string[]): string =>
    cells.map((cell, index) => cell.padEnd(widths[index] ?? 0)).join("  ").trimEnd();
  return [
    line(headers),
    widths.map((width) => "-".repeat(width)).join("  "),
    ...rows.map((row) => line(row)),
  ].join("\n");
}

export function resolveServer(landscape: Landscape, reference: string): ServerEntry {
  const needle = norm(reference.trim());
  const exact =
    landscape.servers.find((server) => norm(server.id) === needle) ??
    landscape.servers.find((server) => norm(server.repo) === needle) ??
    landscape.servers.find((server) => norm(server.name) === needle);
  if (exact) return exact;

  const partial = landscape.servers.filter((server) =>
    [server.id, server.repo, server.name].some((value) => norm(value).includes(needle)),
  );
  if (partial.length === 1) return partial[0]!;
  if (partial.length > 1) {
    throw new Error(
      `Referensi "${reference}" ambigu: ${partial.map((server) => server.repo).join(", ")}`,
    );
  }
  throw new Error(
    `Server "${reference}" tidak ditemukan. Contoh: ${landscape.servers
      .slice(0, 3)
      .map((server) => server.id)
      .join(", ")}`,
  );
}

export interface ListOptions {
  format?: "text" | "json";
  limit?: number;
  need?: string;
}

export function listServers(landscape: Landscape, options: ListOptions = {}) {
  const limit = options.limit ?? 20;
  const tokens = (options.need ?? "")
    .toLowerCase()
    .split(/[^a-z0-9+#.-]+/)
    .map((token) => token.trim())
    .filter(Boolean);

  const matches = landscape.servers.filter((server) => {
    if (tokens.length === 0) return true;
    const haystack = [
      server.name,
      server.repo,
      server.description,
      server.bestFor ?? "",
      server.language ?? "",
      server.runtime ?? "",
      ...(server.clients ?? []),
      ...server.blindspots,
      ...Object.keys(server.features).filter((key) => server.features[key]),
    ]
      .join(" ")
      .toLowerCase();
    return tokens.every((token) => haystack.includes(token));
  });

  const servers = [...matches]
    .sort(
      (a, b) => (b.commits90d ?? 0) - (a.commits90d ?? 0) || (b.stars ?? 0) - (a.stars ?? 0),
    )
    .slice(0, limit);

  const text = [
    `Data as of ${landscape.generatedAt}. Menampilkan ${servers.length} dari ${landscape.servers.length} server.`,
    "",
    renderTable(
      ["ID", "Repo", "★", "Commit/90h", "Tools", "Push", "Cocok untuk"],
      servers.map((server) => [
        server.id,
        server.repo,
        dash(server.stars),
        dash(server.commits90d),
        dash(server.toolCount),
        dash(server.pushedAt),
        (server.bestFor ?? "").slice(0, 46),
      ]),
    ),
    "",
    `Catatan: ${landscape.note ?? "-"}`,
  ].join("\n");

  return {
    text,
    structured: {
      generatedAt: landscape.generatedAt,
      count: servers.length,
      total: landscape.servers.length,
      servers,
    },
  };
}

export interface CompareOptions {
  servers: string[];
  dimensions?: string[];
}

function metricValue(server: ServerEntry, dimension: string): string {
  switch (dimension) {
    case "stars":
      return dash(server.stars);
    case "forks":
      return dash(server.forks);
    case "contributors":
      return dash(server.contributors);
    case "commits90d":
      return dash(server.commits90d);
    case "releases":
      return dash(server.releases);
    case "pushedAt":
      return dash(server.pushedAt);
    case "toolCount":
      return dash(server.toolCount);
    case "language":
      return dash(server.language);
    case "license":
      return dash(server.license);
    case "runtime":
      return dash(server.runtime);
    case "transport":
      return (server.transport ?? []).join(", ") || "—";
    case "os":
      return (server.os ?? []).join(", ") || "—";
    case "clients":
      return (server.clients ?? []).join(", ") || "—";
    case "bestFor":
      return dash(server.bestFor);
    default:
      return server.features[dimension] ? "✅" : "—";
  }
}

const METRIC_LABELS: Record<string, string> = {
  stars: "Star",
  forks: "Fork",
  contributors: "Kontributor",
  commits90d: "Commit/90 hari",
  releases: "Release",
  pushedAt: "Push terakhir",
  toolCount: "Jumlah tool",
  language: "Bahasa",
  license: "Lisensi",
  runtime: "Runtime",
  transport: "Transport",
  os: "Sistem operasi",
  clients: "Client",
  bestFor: "Cocok untuk",
};

export function compareServers(landscape: Landscape, options: CompareOptions) {
  const picked = options.servers.map((reference) => resolveServer(landscape, reference));
  const requested = options.dimensions?.filter((dimension) => dimension.trim().length > 0) ?? [];
  const dimensions = requested.length
    ? requested
    : [
        "stars",
        "commits90d",
        "pushedAt",
        "toolCount",
        "runtime",
        "license",
        "clients",
        ...Object.keys(FEATURE_LABELS),
      ];

  const values = dimensions.map((dimension) => ({
    key: dimension,
    label: METRIC_LABELS[dimension] ?? FEATURE_LABELS[dimension] ?? dimension,
    values: Object.fromEntries(picked.map((server) => [server.id, metricValue(server, dimension)])),
  }));

  const text = [
    `Perbandingan ${picked.map((server) => server.repo).join(" vs ")} — data ${landscape.generatedAt}`,
    "",
    renderTable(
      ["Dimensi", ...picked.map((server) => server.name)],
      values.map((item) => [item.label, ...picked.map((server) => item.values[server.id] ?? "—")]),
    ),
  ].join("\n");

  return {
    text,
    structured: {
      generatedAt: landscape.generatedAt,
      dimensions: values,
      servers: picked,
    },
  };
}

export interface BlindspotOptions {
  server?: string;
}

export function getBlindspots(landscape: Landscape, options: BlindspotOptions = {}) {
  if (options.server) {
    const server = resolveServer(landscape, options.server);
    const items = server.blindspots.length ? server.blindspots : ["Belum ada blindspot tercatat."];
    return {
      text: [`Blindspot ${server.name} (${server.repo}):`, "", ...items.map((item) => `- ${item}`)].join(
        "\n",
      ),
      structured: {
        generatedAt: landscape.generatedAt,
        server,
        blindspots: server.blindspots,
      },
    };
  }

  const perServer = landscape.servers.map((server) => ({
    repo: server.repo,
    blindspots: server.blindspots,
  }));
  const sections = [
    "## Blindspot lintas ekosistem",
    ...(landscape.crossEcosystemBlindspots.length
      ? landscape.crossEcosystemBlindspots.map((item) => `- ${item}`)
      : ["- Belum ada data."]),
    "",
    "## Blindspot per server",
    ...landscape.servers.flatMap((server) => [
      `### ${server.name} (${server.repo})`,
      ...(server.blindspots.length ? server.blindspots.map((item) => `- ${item}`) : ["- Belum ada data."]),
      "",
    ]),
  ];

  return {
    text: sections.join("\n").trimEnd(),
    structured: {
      generatedAt: landscape.generatedAt,
      crossEcosystem: landscape.crossEcosystemBlindspots,
      perServer,
      deadOrRenamed: landscape.deadOrRenamed ?? [],
    },
  };
}

export interface RecommendOptions {
  client: string;
  need?: string;
  topK?: number;
}

const NEED_FEATURE_HINTS: Record<string, string[]> = {
  active: ["commits90d"],
  aktif: ["commits90d"],
  screen: ["screen"],
  screenshot: ["screen"],
  vision: ["screen", "mouse", "keyboard"],
  gui: ["screen", "mouse", "keyboard"],
  mouse: ["mouse"],
  klik: ["mouse"],
  click: ["mouse"],
  keyboard: ["keyboard"],
  ketik: ["keyboard"],
  type: ["keyboard"],
  exec: ["guestExec"],
  command: ["guestExec"],
  shell: ["guestExec"],
  guest: ["guestExec"],
  serial: ["serial"],
  snapshot: ["snapshot"],
  network: ["network"],
  jaringan: ["network"],
  hypervisor: ["multiHypervisor"],
  proxmox: ["multiHypervisor"],
  vmware: ["multiHypervisor"],
  libvirt: ["multiHypervisor"],
  docker: ["multiHypervisor"],
  forensik: ["forensics"],
  forensics: ["forensics"],
  pcap: ["forensics"],
  memory: ["forensics"],
  readonly: ["readOnlyMode"],
  aman: ["readOnlyMode", "toolAnnotations"],
  safe: ["readOnlyMode", "toolAnnotations"],
  annotations: ["toolAnnotations"],
};

export function recommendForClient(landscape: Landscape, options: RecommendOptions) {
  const client = norm(options.client.trim());
  const need = options.need?.trim() ?? "";
  const tokens = need
    .toLowerCase()
    .split(/[^a-z0-9+#.-]+/)
    .map((token) => token.trim())
    .filter(Boolean);

  const ranked = landscape.servers
    .map((server) => {
      let score = 0;
      const reasons: string[] = [];
      const clients = server.clients ?? [];

      if (clients.some((value) => norm(value) === client)) {
        score += 35;
        reasons.push(`${options.client} didukung eksplisit`);
      } else if (clients.some((value) => norm(value) === "any-mcp-client")) {
        score += 12;
        reasons.push("client generik didukung");
      }

      const activity = Math.min(12, Math.round((server.commits90d ?? 0) / 8));
      if (activity > 0) {
        score += activity;
        reasons.push(`${server.commits90d} commit/90 hari`);
      }
      if ((server.stars ?? 0) >= 5) score += 3;
      if (server.toolCount) score += Math.min(10, Math.round(server.toolCount / 6));
      if (server.features.readOnlyMode) {
        score += 8;
        reasons.push("mode read-only");
      }
      if (server.features.toolAnnotations) {
        score += 6;
        reasons.push("annotasi tool");
      }

      for (const token of tokens) {
        const hints = NEED_FEATURE_HINTS[token] ?? [];
        for (const key of hints) {
          if (server.features[key]) {
            score += 5;
            reasons.push(`fitur ${FEATURE_LABELS[key] ?? key}`);
          }
        }
        if ((token === "aktif" || token === "active") && (server.commits90d ?? 0) >= 20) score += 10;
        if (token === "vagrant" && server.repo.toLowerCase().includes("usemanusai")) {
          score += 20;
          reasons.push("berbasis Vagrant");
        }
        if ((token === "boot" || token === "scancode") && server.id.includes("fajaryoedha")) {
          score += 15;
          reasons.push("scancode saat boot");
        }
        if ((token === "browser" || token === "playwright") && server.id.includes("tcllm")) {
          score += 15;
          reasons.push("proxy Playwright");
        }
        if ((token === "token" || token === "hemat" || token === "registry") && (server.toolCount ?? 99) <= 12) {
          score += 15;
          reasons.push("schema ringan");
        }
      }

      return {
        server,
        score,
        reasons: [...new Set(reasons)].slice(0, 5),
      };
    })
    .sort((a, b) => b.score - a.score || (b.server.commits90d ?? 0) - (a.server.commits90d ?? 0))
    .slice(0, options.topK ?? 3);

  const text = [
    `Rekomendasi untuk client "${options.client}"${need ? ` dengan kebutuhan "${need}"` : ""} — data ${landscape.generatedAt}`,
    "",
    ...ranked.flatMap((item, index) => [
      `${index + 1}. ${item.server.name} (${item.server.repo}) — skor ${item.score}`,
      `   Cocok: ${item.server.bestFor ?? "-"}`,
      `   Alasan: ${item.reasons.join("; ") || "cocokan umum"}`,
      "",
    ]),
    "Skor adalah heuristik, bukan benchmark. Baca docs/verdicts.md sebelum memutuskan.",
  ].join("\n");

  return {
    text,
    structured: {
      generatedAt: landscape.generatedAt,
      client: options.client,
      need: need || null,
      recommendations: ranked,
    },
  };
}

export function status(landscape: Landscape) {
  const checkedDates = landscape.servers.map((server) => server.lastChecked).sort();
  const ageDays = Math.max(
    0,
    Math.floor((Date.now() - Date.parse(`${landscape.generatedAt}T00:00:00Z`)) / 86_400_000),
  );
  const structured = {
    generatedAt: landscape.generatedAt,
    dataAgeDays: Number.isFinite(ageDays) ? ageDays : null,
    serverCount: landscape.servers.length,
    oldestChecked: checkedDates[0] ?? null,
    newestChecked: checkedDates.at(-1) ?? null,
    deadOrRenamedCount: landscape.deadOrRenamed?.length ?? 0,
    readOnly: true,
    invokesVBoxManage: false,
    sources: landscape.sources ?? {},
  };
  const text = [
    `awesome-virtualbox-mcp — data as of ${landscape.generatedAt} (${structured.dataAgeDays} hari).`,
    `${structured.serverCount} server tercatat; ${structured.deadOrRenamedCount} entri mati/renamed.`,
    `Sumber: ${Object.entries(structured.sources).map(([key, value]) => `${key}=${value}`).join(", ") || "tidak tercantum"}.`,
    "Server discovery ini read-only dan tidak memanggil VBoxManage.",
  ].join("\n");
  return { text, structured };
}
