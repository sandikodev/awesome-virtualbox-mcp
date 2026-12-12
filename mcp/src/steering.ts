import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { z } from "zod";
import { FEATURE_LABELS, type Landscape, type ServerEntry } from "./landscape.js";
import { localDecision } from "./decision-adapter.js";

const SteeringSchema = z
  .object({
    version: z.string().min(1),
    asOf: z.string().min(1),
    pattern: z.string().optional(),
    enginePolicy: z.record(z.string(), z.unknown()).optional(),
    requiredProfileFields: z.array(z.string()).min(1),
    optionalProfileFields: z.array(z.string()).default([]),
    autoRequiredOptional: z.array(z.string()).default([]),
    taskRequiredFields: z.record(z.string(), z.array(z.string())).default({}),
    questions: z.record(z.string(), z.unknown()).default({}),
    hardGates: z
      .array(
        z.object({
          id: z.string(),
          when: z.string(),
          action: z.string(),
          reason: z.string(),
        }),
      )
      .default([]),
    compositeScoring: z
      .object({
        weights: z.record(z.string(), z.number()).default({}),
        tieBreak: z.array(z.string()).optional(),
      })
      .passthrough()
      .optional(),
    routes: z.record(z.string(), z.string()).default({}),
    thresholds: z.record(z.string(), z.unknown()).default({}),
    sources: z.record(z.string(), z.string()).optional(),
  })
  .passthrough();

export type Steering = z.infer<typeof SteeringSchema>;
export type Route = "needs_input" | "review" | "auto";

const OptionalText = z.string().min(1).optional();

export const ProfileInputSchema = z
  .object({
    host: z
      .object({
        os: OptionalText,
        virtualboxVersion: OptionalText,
        accessMode: OptionalText,
        privileges: OptionalText,
        vboxwebsrvAllowed: z.boolean().optional(),
        networkPolicy: OptionalText,
        diskIdentifier: OptionalText,
        snapshotPolicy: OptionalText,
        displayMode: z.enum(["headless", "gui", "hybrid"]).optional(),
      })
      .partial()
      .default({}),
    guest: z
      .object({
        os: OptionalText,
        mode: OptionalText,
        existingVmUuid: OptionalText,
        installFromIso: z.boolean().optional(),
      })
      .partial()
      .default({}),
    workflow: z
      .object({
        taskClass: OptionalText,
        labType: z.enum(["personal_lab", "gns3", "enterprise", "sandbox"]).optional(),
        needsSerial: z.boolean().optional(),
        needsVisionLoop: z.boolean().optional(),
        needsForensics: z.boolean().optional(),
        storageAction: OptionalText,
      })
      .partial()
      .default({}),
    client: z
      .object({
        name: OptionalText,
        protocolRevision: OptionalText,
        lazyToolLoading: z.boolean().optional(),
      })
      .partial()
      .default({}),
    safety: z
      .object({
        readOnlyRequired: z.boolean().optional(),
        allowGuestCredentials: z.boolean().optional(),
      })
      .partial()
      .default({}),
    constraints: z
      .object({
        tokenBudget: z.number().int().min(1).max(500).optional(),
        productionUse: z.boolean().optional(),
        maxBusFactor: z.number().int().min(1).optional(),
      })
      .partial()
      .default({}),
    evidence: z
      .object({
        requireE2e: z.boolean().optional(),
      })
      .partial()
      .default({}),
  })
  .passthrough();

export type Profile = z.infer<typeof ProfileInputSchema>;

export function defaultSteeringPath(): string {
  return fileURLToPath(new URL("../../data/steering.json", import.meta.url));
}

export async function loadSteering(
  filePath: string | undefined = process.env.AWESOME_VBOX_STEERING ?? defaultSteeringPath(),
): Promise<Steering> {
  const raw = await readFile(filePath, "utf8");
  return SteeringSchema.parse(JSON.parse(raw));
}

const norm = (value: string): string => value.toLowerCase().trim();

function getPath(input: unknown, path: string): unknown {
  return path.split(".").reduce<unknown>((current, key) => {
    if (current && typeof current === "object") {
      return (current as Record<string, unknown>)[key];
    }
    return undefined;
  }, input);
}

function present(value: unknown): boolean {
  return value !== undefined && value !== null && value !== "";
}

const QUESTIONS: Record<string, string> = {
  "host.os": "Which operating system runs the VirtualBox host?",
  "host.virtualboxVersion": "Which VirtualBox version is installed on the host?",
  "host.accessMode": "Will the MCP server run locally over stdio or remotely over HTTP?",
  "host.privileges": "What privileges does the agent process have on the host?",
  "host.vboxwebsrvAllowed": "Is anonymous vboxwebsrv on port 18083 allowed by your network policy?",
  "host.diskIdentifier": "Which virtual disk is involved? Give its path, name, or UUID.",
  "host.snapshotPolicy": "What is the snapshot policy for this VM: none, preserve existing snapshots, or merge allowed?",
  "host.displayMode": "Will VMs run headless, GUI, or hybrid?",
  "guest.os": "Which operating system runs in the guest VM?",
  "guest.mode": "Is the VM existing, created from ISO, or Vagrant-managed?",
  "guest.existingVmUuid": "Which VM UUID should be changed?",
  "workflow.taskClass": "Which workflow class matches your task? ",
  "workflow.labType": "Which lab environment are you managing (personal_lab, gns3, enterprise, sandbox)?",
  "workflow.storageAction": "Did you attach a new VHD or expand an existing virtual disk?",
  "client.name": "Which MCP client will call this server?",
  "client.protocolRevision": "Which MCP protocol revision does your client use?",
  "client.lazyToolLoading": "Does your client support lazy or deferred tool loading?",
  "safety.readOnlyRequired": "Is read-only operation mandatory?",
  "safety.allowGuestCredentials": "May guest credentials be passed to commands?",
  "constraints.tokenBudget": "What is the maximum tool-schema budget?",
  "constraints.productionUse": "Is this for production or for a lab?",
  "evidence.requireE2e": "Do you require CI/e2e evidence before adoption?",
};

const questionFor = (path: string): string => QUESTIONS[path] ?? `Please confirm ${path}.`;

function criteriaFor(steering: Steering, id: string): string[] {
  const question = steering.questions[id];
  if (!question || typeof question !== "object") return [];
  const criteria = (question as Record<string, unknown>).criteria;
  if (Array.isArray(criteria)) return criteria.map(String);
  if (criteria && typeof criteria === "object") return Object.keys(criteria as Record<string, unknown>);
  return [];
}

export function assessEnvironment(steering: Steering, profile: Profile) {
  const taskClass = getPath(profile, "workflow.taskClass");
  const conditionalFields = taskClass ? steering.taskRequiredFields[String(taskClass)] ?? [] : [];
  const requiredPaths = [...new Set([...steering.requiredProfileFields, ...conditionalFields])];
  const missing = requiredPaths.filter((path) => !present(getPath(profile, path)));
  const pendingOptional = steering.autoRequiredOptional.filter((path) => !present(getPath(profile, path)));

  const route: Route = missing.length ? "needs_input" : pendingOptional.length ? "review" : "auto";
  const readiness = missing.length ? "missing" : pendingOptional.length ? "partial" : "complete";
  const nextQuestions = [...missing, ...pendingOptional].map(questionFor);

  const structured = {
    status: route,
    route,
    environment_readiness: {
      type: "score",
      value: readiness,
      criteria: criteriaFor(steering, "environment_readiness"),
    },
    task_class: present(taskClass)
      ? { type: "choice", value: String(taskClass), criteria: criteriaFor(steering, "task_class") }
      : null,
    missing,
    pendingOptional,
    assumptions: [] as string[],
    nextQuestions,
    gates: steering.hardGates.map((gate) => ({ ...gate, applied: false })),
    decisionModel: {
      pattern: steering.pattern ?? "JEV/Laya-shaped typed decisions",
      version: steering.version,
      asOf: steering.asOf,
      gateOn: "route",
    },
  };

  const lines = [
    `Environment assessment: ${route} (${readiness}).`,
    missing.length ? `Missing required fields: ${missing.join(", ")}` : "All required fields are confirmed.",
    pendingOptional.length ? `Pending confirmations: ${pendingOptional.join(", ")}` : "No pending confirmations.",
    nextQuestions.length ? "" : "Profile is complete; recommendations may proceed.",
    ...nextQuestions.map((question, index) => `${index + 1}. ${question}`),
    "No values were inferred. Hard gates are enforced in code.",
  ];

  return { text: lines.filter(Boolean).join("\n"), structured };
}

const OS_FAMILY_MAP: Array<[RegExp, string]> = [
  [/^(win|windows|win10|win11|server)/, "windows"],
  [/^(linux|ubuntu|debian|kali|fedora|arch|rhel|centos|rocky|alma|alpine|suse|opensuse|mint|pop|manjaro|wsl)/, "linux"],
  [/^(mac|macos|osx|darwin)/, "macos"],
];

export function normalizeOsFamily(osInput: string): string {
  const cleaned = norm(osInput).split(/[^a-z0-9]+/)[0] ?? "";
  for (const [pattern, family] of OS_FAMILY_MAP) {
    if (pattern.test(cleaned)) return family;
  }
  return cleaned;
}

const CLIENT_ALIAS_MAP: Record<string, string> = {
  claude: "claude-code",
  "claude code": "claude-code",
  "claude desktop": "claude-desktop",
  "vs code": "vscode",
  "vs-code": "vscode",
  "gemini cli": "gemini-cli",
  gemini: "gemini-cli",
  "antigravity-cli": "antigravity",
  "antigravity-ide": "antigravity",
  "pi-coding-agent": "pi",
};

export function normalizeClientName(clientInput: string): string {
  const cleaned = norm(clientInput);
  return CLIENT_ALIAS_MAP[cleaned] ?? cleaned;
}

function osSupported(server: ServerEntry, osInput: string): boolean {
  const wanted = normalizeOsFamily(osInput);
  if (!wanted) return false;
  return (server.os ?? []).some((value) => {
    const candidate = normalizeOsFamily(value);
    return candidate === wanted || candidate.includes(wanted) || wanted.includes(candidate);
  });
}

function clientSupported(server: ServerEntry, clientInput: string): boolean {
  const wanted = normalizeClientName(clientInput);
  const clients = (server.clients ?? []).map(normalizeClientName);
  return clients.includes(wanted) || clients.includes("any-mcp-client");
}

function explicitClientSupported(server: ServerEntry, clientInput: string): boolean {
  const wanted = normalizeClientName(clientInput);
  return (server.clients ?? []).some((value) => normalizeClientName(value) === wanted);
}

function evidenceText(server: ServerEntry): string {
  return `${server.description} ${server.blindspots.join(" ")}`.toLowerCase();
}

function hasE2eEvidence(server: ServerEntry): boolean {
  const text = evidenceText(server);
  const negative =
    text.includes("no public ci/e2e evidence") ||
    text.includes("no ci/e2e evidence") ||
    text.includes("no e2e");
  return text.includes("e2e") && !negative;
}

type GateResult = { id: string; reason: string } | null;

function applyGate(gateId: string, server: ServerEntry, profile: Profile): GateResult {
  const text = evidenceText(server);
  const budget = Number(getPath(profile, "constraints.tokenBudget") ?? 0);
  const taskClass = norm(String(getPath(profile, "workflow.taskClass") ?? ""));

  switch (gateId) {
    case "host_os":
      return osSupported(server, String(getPath(profile, "host.os") ?? ""))
        ? null
        : { id: gateId, reason: "The stated host OS is not supported." };
    case "client_support":
      return clientSupported(server, String(getPath(profile, "client.name") ?? ""))
        ? null
        : { id: gateId, reason: "The stated MCP client is not documented for this candidate." };
    case "protocol_revision":
      return norm(String(getPath(profile, "client.protocolRevision") ?? "")) === "2026-07-28" &&
        text.includes("mcp 1.x")
        ? { id: gateId, reason: "The candidate does not support the client's protocol revision." }
        : null;
    case "license":
      return getPath(profile, "constraints.productionUse") === true &&
        (!server.license || norm(server.license) === "noassertion")
        ? { id: gateId, reason: "License is not clear enough for production use." }
        : null;
    case "read_only":
      return getPath(profile, "safety.readOnlyRequired") === true &&
        !server.features.readOnlyMode &&
        !server.features.toolAnnotations
        ? { id: gateId, reason: "The candidate cannot satisfy the required read-only policy." }
        : null;
    case "guest_credentials": {
      const explicitExposure =
        text.includes("credential") &&
        (text.includes("argument") || text.includes("log") || text.includes("guestcontrol"));
      return getPath(profile, "safety.allowGuestCredentials") === false &&
        server.features.guestExec &&
        explicitExposure &&
        !text.includes("redaction")
        ? { id: gateId, reason: "Credential exposure is prohibited by the stated policy." }
        : null;
    }
    case "vboxwebsrv_auth":
      return getPath(profile, "host.vboxwebsrvAllowed") === false && text.includes("vboxwebsrv")
        ? { id: gateId, reason: "Anonymous vboxwebsrv is prohibited by the stated network policy." }
        : null;
    case "token_budget":
      return server.toolCount !== null && server.toolCount !== undefined && server.toolCount > budget
        ? { id: gateId, reason: "The candidate exceeds the stated tool-schema budget." }
        : null;
    case "required_evidence":
      return getPath(profile, "evidence.requireE2e") === true && !hasE2eEvidence(server)
        ? { id: gateId, reason: "The stated policy requires e2e evidence." }
        : null;
    case "vagrant_requirement":
      return taskClass !== "vagrant" && norm(server.repo).includes("usemanusai")
        ? { id: gateId, reason: "The candidate requires Vagrant-managed VMs." }
        : null;
    case "guest_command_channel":
      return taskClass === "disk_resize" && !server.features.ssh && !server.features.winrm
        ? {
            id: gateId,
            reason: "Disk expansion requires a guest command channel for partition and filesystem work.",
          }
        : null;
    case "workflow_fit":
      return workflowFit(server, profile).score === 0
        ? {
            id: gateId,
            reason: "The candidate provides none of the capabilities required by the stated task class.",
          }
        : null;
    default:
      return null;
  }
}

const FEATURE_SETS: Record<string, string[]> = {
  lifecycle: ["lifecycle", "snapshot"],
  iso_install: ["screen", "mouse", "keyboard"],
  gui_automation: ["screen", "mouse", "keyboard"],
  serial: ["serial"],
  forensics: ["forensics", "screen"],
  multi_hypervisor: ["multiHypervisor"],
};

function workflowFit(server: ServerEntry, profile: Profile): { score: number; reasons: string[] } {
  const task = norm(String(getPath(profile, "workflow.taskClass") ?? ""));
  if (task === "vagrant") {
    return norm(server.repo).includes("usemanusai")
      ? { score: 1, reasons: ["Vagrant-based"] }
      : { score: 0, reasons: [] };
  }
  if (task === "inventory") {
    return evidenceText(server).includes("inventory")
      ? { score: 1, reasons: ["VM inventory"] }
      : { score: 0, reasons: [] };
  }
  if (task === "browser_orchestration") {
    return norm(server.repo).includes("tcllm")
      ? { score: 1, reasons: ["Playwright proxy"] }
      : { score: 0, reasons: [] };
  }
  if (task === "gns3_lab") {
    const reasons: string[] = [];
    let score = 0;
    if (server.features.serial) {
      score += 0.35;
      reasons.push(`${FEATURE_LABELS.serial} feature`);
    }
    if (server.features.network) {
      score += 0.3;
      reasons.push(`${FEATURE_LABELS.network} feature`);
    }
    if (server.features.lifecycle) {
      score += 0.2;
      reasons.push(`${FEATURE_LABELS.lifecycle} feature`);
    }
    if (server.features.snapshot) {
      score += 0.15;
      reasons.push(`${FEATURE_LABELS.snapshot} feature`);
    }
    return { score: Number(score.toFixed(3)), reasons };
  }
  if (task === "headless_lab") {
    const reasons: string[] = [];
    let score = 0;
    if (server.features.lifecycle) {
      score += 0.3;
      reasons.push(`${FEATURE_LABELS.lifecycle} feature`);
    }
    if (server.features.snapshot) {
      score += 0.2;
      reasons.push(`${FEATURE_LABELS.snapshot} feature`);
    }
    if (server.features.network) {
      score += 0.2;
      reasons.push(`${FEATURE_LABELS.network} feature`);
    }
    if (server.features.guestExec) {
      score += 0.15;
      reasons.push(`${FEATURE_LABELS.guestExec} feature`);
    }
    if (server.features.ssh || server.features.winrm || server.features.serial) {
      score += 0.15;
      const channel = server.features.serial ? "serial" : server.features.ssh ? "ssh" : "winrm";
      reasons.push(`${FEATURE_LABELS[channel]} feature`);
    }
    return { score: Number(score.toFixed(3)), reasons };
  }
  if (task === "personal_lab") {
    const reasons: string[] = [];
    let score = 0;
    if (server.features.lifecycle) {
      score += 0.25;
      reasons.push(`${FEATURE_LABELS.lifecycle} feature`);
    }
    if (server.features.snapshot) {
      score += 0.2;
      reasons.push(`${FEATURE_LABELS.snapshot} feature`);
    }
    if (server.features.network) {
      score += 0.2;
      reasons.push(`${FEATURE_LABELS.network} feature`);
    }
    if (server.features.guestExec) {
      score += 0.2;
      reasons.push(`${FEATURE_LABELS.guestExec} feature`);
    }
    const displayMode = norm(String(getPath(profile, "host.displayMode") ?? ""));
    if (displayMode === "gui" && server.features.screen && (server.features.mouse || server.features.keyboard)) {
      score += 0.15;
      reasons.push("GUI control");
    } else if (server.features.ssh || server.features.winrm || server.features.serial || server.features.screen) {
      score += 0.15;
      reasons.push("remote/headless channel");
    }
    return { score: Number(score.toFixed(3)), reasons };
  }
  if (task === "disk_resize") {
    const reasons: string[] = [];
    let score = 0;
    if (server.features.guestExec) {
      score += 0.5;
      reasons.push(`${FEATURE_LABELS.guestExec} feature`);
    }
    if (server.features.winrm || server.features.ssh) {
      score += 0.3;
      reasons.push(`${FEATURE_LABELS[server.features.winrm ? "winrm" : "ssh"]} feature`);
    }
    if (server.features.snapshot) {
      score += 0.2;
      reasons.push(`${FEATURE_LABELS.snapshot} feature`);
    }
    return { score, reasons };
  }

  const required = FEATURE_SETS[task] ?? [];
  if (required.length === 0) return { score: 0.5, reasons: ["general match"] };
  const matched = required.filter((key) => server.features[key]);
  return {
    score: matched.length / required.length,
    reasons: matched.map((key) => `${FEATURE_LABELS[key] ?? key} feature`),
  };
}

function scoresFor(server: ServerEntry, profile: Profile) {
  const fit = workflowFit(server, profile);
  const budget = Number(getPath(profile, "constraints.tokenBudget") ?? 0);
  const signal = {
    workflowFit: fit.score,
    evidenceStrength: hasE2eEvidence(server) ? 1 : 0.5,
    safety: server.features.toolAnnotations && server.features.readOnlyMode
      ? 1
      : server.features.toolAnnotations || server.features.readOnlyMode
        ? 0.8
        : 0.3,
    activity: Math.min(1, (server.commits90d ?? 0) / 20),
    tokenFit: server.toolCount === null || server.toolCount === undefined ? 0.7 : server.toolCount <= budget ? 1 : 0,
    portability: Math.min(1, (server.os?.length ?? 0) / 3),
    docs: Math.min(1, (server.clients?.length ?? 0) / 8),
  };
  return { signal, reasons: fit.reasons };
}

export interface SteeringRecommendOptions {
  profile: Profile;
  topK?: number;
}

export function recommendWithSteering(
  landscape: Landscape,
  steering: Steering,
  options: SteeringRecommendOptions,
) {
  const profile = options.profile;
  const assessment = assessEnvironment(steering, profile);
  const topK = options.topK ?? 3;

  if (assessment.structured.route !== "auto") {
    const lines = [
      `Recommendation blocked: ${assessment.structured.route}.`,
      ...(assessment.structured.nextQuestions.length
        ? ["", ...assessment.structured.nextQuestions.map((question, index) => `${index + 1}. ${question}`)]
        : []),
      "",
      "No server was ranked and no value was inferred.",
    ];
    return {
      text: lines.join("\n"),
      structured: {
        generatedAt: landscape.generatedAt,
        ...assessment.structured,
        recommendations: [],
        rejected: [],
      },
    };
  }

  const rejected: Array<{ server: string; repo: string; gates: NonNullable<GateResult>[] }> = [];
  const passed: ServerEntry[] = [];

  for (const server of landscape.servers) {
    const failures = steering.hardGates
      .map((gate) => applyGate(gate.id, server, profile))
      .filter((item): item is NonNullable<GateResult> => item !== null);
    if (failures.length) {
      rejected.push({ server: server.name, repo: server.repo, gates: failures });
    } else {
      passed.push(server);
    }
  }

  const weights = steering.compositeScoring?.weights ?? {};
  const weightEntries = Object.entries(weights);
  const weightTotal = weightEntries.reduce((sum, [, weight]) => sum + weight, 0) || 1;

  const ranked = passed
    .map((server) => {
      const { signal, reasons } = scoresFor(server, profile);
      const score =
        weightEntries.reduce((sum, [key, weight]) => sum + (signal[key as keyof typeof signal] ?? 0) * weight, 0) /
        weightTotal;
      const why = [...new Set(reasons)];
      if (explicitClientSupported(server, String(getPath(profile, "client.name") ?? ""))) {
        why.push(`${getPath(profile, "client.name")} explicitly supported`);
      }
      if (hasE2eEvidence(server)) why.push("CI/e2e evidence");
      if (server.features.toolAnnotations) why.push("tool annotations");
      return {
        server,
        score: Number(score.toFixed(3)),
        signal,
        why: [...new Set(why)].slice(0, 6),
        evidence: {
          data: "data/servers.json",
          repo: server.url ?? server.repo,
          asOf: landscape.generatedAt,
        },
      };
    })
    .sort(
      (a, b) =>
        b.score - a.score ||
        String(b.server.lastChecked).localeCompare(String(a.server.lastChecked)) ||
        (b.server.stars ?? 0) - (a.server.stars ?? 0) ||
        a.server.repo.localeCompare(b.server.repo),
    )
    .slice(0, topK);

  const nextChecks = [
    `Confirm VirtualBox ${String(getPath(profile, "host.virtualboxVersion"))} on the host before installing.`,
    `Run a smoke test with ${String(getPath(profile, "client.name"))} using a disposable VM.`,
    "Verify that no guest credentials appear in process arguments or logs.",
  ];

  const lines = [
    `Environment profile confirmed. ${passed.length} of ${landscape.servers.length} servers passed ${steering.hardGates.length} hard gates.`,
    `Data as of ${landscape.generatedAt}. Route: auto. Assumptions: none.`,
    "",
    ...ranked.flatMap((item, index) => [
      `${index + 1}. ${item.server.name} (${item.server.repo}) — fit ${item.score}`,
      `   Why: ${item.why.join("; ") || "general match"}`,
      `   Best for: ${item.server.bestFor ?? "-"}`,
      `   Evidence: ${item.evidence.data}; ${item.evidence.repo}`,
      "",
    ]),
    ...(rejected.length
      ? [
          "Rejected by hard gates:",
          ...rejected.slice(0, 8).map((item) => `- ${item.repo}: ${item.gates.map((gate) => gate.reason).join("; ")}`),
          "",
        ]
      : []),
    "Next checks:",
    ...nextChecks.map((check) => `- ${check}`),
    "",
    "Scores are composite heuristics, not a benchmark. Read docs/verdicts.md and docs/steering.md before deciding.",
  ];

  return {
    text: lines.join("\n").trimEnd(),
    structured: {
      generatedAt: landscape.generatedAt,
      status: "auto",
      route: "auto",
      assumptions: [] as string[],
      decisionModel: assessment.structured.decisionModel,
      decisionAdapter: localDecision(ranked[0]?.signal ?? {}),
      profile,
      environment_readiness: assessment.structured.environment_readiness,
      task_class: assessment.structured.task_class,
      gates: steering.hardGates,
      passedCount: passed.length,
      rejectedCount: rejected.length,
      rejected,
      recommendations: ranked,
      nextChecks,
    },
  };
}
