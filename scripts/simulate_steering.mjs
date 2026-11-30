#!/usr/bin/env node
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { appendFileSync, mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const ENTRY = path.join(ROOT, "mcp", "dist", "index.js");
const OUTPUT_DIR = process.env.SIM_OUTPUT_DIR ?? "/tmp/opencode/steering-sim";
const RESULTS = path.join(OUTPUT_DIR, "simulation-results.ndjson");
const RECORDS = path.join(OUTPUT_DIR, "simulation-records.txt");
const SUMMARY = path.join(OUTPUT_DIR, "simulation-summary.md");
const BASELINE = path.join(OUTPUT_DIR, "simulation-baseline.json");

mkdirSync(OUTPUT_DIR, { recursive: true });
for (const file of [RESULTS, RECORDS, SUMMARY, BASELINE]) writeFileSync(file, "");

const log = (entry) => appendFileSync(RESULTS, `${JSON.stringify({ ts: new Date().toISOString(), ...entry })}\n`);

class JsonRpcClient {
  constructor() {
    this.child = spawn(process.execPath, [ENTRY], {
      env: { ...process.env },
      stdio: ["pipe", "pipe", "pipe"],
    });
    this.buffer = "";
    this.pending = new Map();
    this.nextId = 1;
    this.child.stdout.on("data", (chunk) => {
      this.buffer += chunk.toString();
      let index;
      while ((index = this.buffer.indexOf("\n")) >= 0) {
        const line = this.buffer.slice(0, index).trim();
        this.buffer = this.buffer.slice(index + 1);
        if (!line) continue;
        let message;
        try {
          message = JSON.parse(line);
        } catch {
          continue;
        }
        log({ direction: "RECV", caseId: "transport", message });
        if (message.id !== undefined && this.pending.has(message.id)) {
          this.pending.get(message.id)(message);
          this.pending.delete(message.id);
        }
      }
    });
    this.child.stderr.on("data", (data) => {
      log({ direction: "STDERR", caseId: "transport", message: data.toString().trim() });
    });
  }

  send(method, params, caseId, notify = false) {
    const id = this.nextId++;
    const message = {
      jsonrpc: "2.0",
      method,
      ...(params === undefined ? {} : { params }),
      ...(notify ? {} : { id }),
    };
    log({ direction: "SEND", caseId, message });
    this.child.stdin.write(`${JSON.stringify(message)}\n`);
    return notify ? Promise.resolve(null) : new Promise((resolve) => this.pending.set(id, resolve));
  }

  close() {
    this.child.stdin.end();
    this.child.kill();
  }
}

const withTimeout = (promise, label) =>
  Promise.race([
    promise,
    new Promise((_, reject) => setTimeout(() => reject(new Error(`timeout: ${label}`)), 15000)),
  ]);

const VM_UUID = "79337b7d-b1eb-49c0-ab69-695c02def056";

function baseProfile(overrides = {}) {
  const workflow = { taskClass: "lifecycle", ...(overrides.workflow ?? {}) };
  const host = {
    os: "Windows 11",
    virtualboxVersion: "7.2.22",
    accessMode: "local-stdio",
    privileges: "standard-user",
    vboxwebsrvAllowed: false,
    ...(overrides.host ?? {}),
  };
  const guest = {
    os: "Windows 11",
    mode: "existing-vm",
    existingVmUuid: VM_UUID,
    ...(overrides.guest ?? {}),
  };
  if (workflow.taskClass === "disk_resize") {
    workflow.storageAction ??= "expanded_vhd";
    host.diskIdentifier ??= "LiberNT.vhd";
    host.snapshotPolicy ??= "preserve";
  }
  return {
    host,
    guest,
    workflow,
    client: {
      name: "opencode",
      protocolRevision: "2026-07-28",
      lazyToolLoading: true,
      ...(overrides.client ?? {}),
    },
    safety: {
      readOnlyRequired: false,
      allowGuestCredentials: true,
      ...(overrides.safety ?? {}),
    },
    constraints: {
      tokenBudget: 40,
      productionUse: false,
      ...(overrides.constraints ?? {}),
    },
    evidence: { requireE2e: false, ...(overrides.evidence ?? {}) },
  };
}

const TASKS = [
  "lifecycle",
  "iso_install",
  "gui_automation",
  "serial",
  "forensics",
  "vagrant",
  "inventory",
  "multi_hypervisor",
  "browser_orchestration",
];

const VARIATIONS = [
  {},
  { constraints: { tokenBudget: 10 } },
  { evidence: { requireE2e: true } },
  { safety: { allowGuestCredentials: false } },
  { host: { os: "Linux", vboxwebsrvAllowed: true } },
  { guest: { mode: "vagrant" } },
];

const CLIENTS = ["opencode", "antigravity", "claude-code", "codex", "gemini-cli", "pi", "cursor", "vscode"];
const PROTOCOLS = ["2026-07-28", "1.0"];
const REQUIRED_FIELDS = [
  "host.os",
  "host.virtualboxVersion",
  "host.accessMode",
  "host.privileges",
  "guest.os",
  "guest.mode",
  "workflow.taskClass",
  "client.name",
  "safety.readOnlyRequired",
  "safety.allowGuestCredentials",
  "constraints.tokenBudget",
];
const AUTO_OPTIONAL_FIELDS = [
  "client.protocolRevision",
  "client.lazyToolLoading",
  "host.vboxwebsrvAllowed",
  "constraints.productionUse",
  "evidence.requireE2e",
];

function deletePath(profile, dotted) {
  const parts = dotted.split(".");
  let current = profile;
  for (const part of parts.slice(0, -1)) current = current[part];
  delete current[parts.at(-1)];
}

function buildCases() {
  const cases = [];
  const add = (group, profile, note = "") => {
    cases.push({ id: `sim-${String(cases.length + 1).padStart(3, "0")}`, group, profile, note });
  };

  for (const taskClass of TASKS) {
    for (const variation of VARIATIONS) {
      add("workflow", baseProfile({ workflow: { taskClass }, ...variation }), `${taskClass} variation`);
    }
  }
  for (const client of CLIENTS) {
    for (const protocolRevision of PROTOCOLS) {
      add(
        "client_matrix",
        baseProfile({ client: { name: client, protocolRevision } }),
        `${client} / ${protocolRevision}`,
      );
    }
  }
  for (const field of REQUIRED_FIELDS.slice(0, 10)) {
    const profile = baseProfile();
    deletePath(profile, field);
    add("incomplete", profile, `missing ${field}`);
  }
  for (let index = 0; index < 10; index += 1) {
    const profile = baseProfile({ workflow: { taskClass: index % 2 ? "serial" : "forensics" } });
    deletePath(profile, AUTO_OPTIONAL_FIELDS[index % AUTO_OPTIONAL_FIELDS.length]);
    add("review", profile, `unconfirmed ${AUTO_OPTIONAL_FIELDS[index % AUTO_OPTIONAL_FIELDS.length]}`);
  }

  const edges = [
    { workflow: { taskClass: "gui_automation" }, host: { os: "Linux", vboxwebsrvAllowed: true } },
    { workflow: { taskClass: "vagrant" }, guest: { mode: "existing-vm" } },
    { workflow: { taskClass: "lifecycle" }, constraints: { tokenBudget: 5 } },
    { workflow: { taskClass: "inventory" }, safety: { readOnlyRequired: true, allowGuestCredentials: false } },
    { workflow: { taskClass: "gui_automation" }, evidence: { requireE2e: true } },
    {
      workflow: { taskClass: "lifecycle" },
      host: { vboxwebsrvAllowed: false },
      constraints: { tokenBudget: 40 },
    },
    {
      workflow: { taskClass: "disk_resize", storageAction: "expanded_vhd" },
      host: { diskIdentifier: "LiberNT.vhd", snapshotPolicy: "preserve" },
      guest: { os: "Windows 11", existingVmUuid: VM_UUID },
      evidence: { requireE2e: false },
    },
    {
      workflow: { taskClass: "disk_resize", storageAction: "new_vhd" },
      host: { os: "Linux", diskIdentifier: "/tmp/new.vhd", snapshotPolicy: "preserve" },
      guest: { os: "Ubuntu 24.04" },
      constraints: { tokenBudget: 20 },
    },
    {
      workflow: { taskClass: "disk_resize", storageAction: "new_vhd" },
      host: { diskIdentifier: "LiberNT.vhd", snapshotPolicy: "merge-allowed" },
      evidence: { requireE2e: true },
    },
    {
      workflow: { taskClass: "lifecycle" },
      constraints: { productionUse: true, tokenBudget: 60 },
      evidence: { requireE2e: false },
    },
  ];
  for (const [index, override] of edges.entries()) {
    add("edge_gate", baseProfile(override), `edge ${index + 1}`);
  }
  return cases;
}

const stable = (value) => {
  if (Array.isArray(value)) return `[${value.map(stable).join(",")}]`;
  if (value && typeof value === "object") {
    return `{${Object.keys(value)
      .sort()
      .map((key) => `${JSON.stringify(key)}:${stable(value[key])}`)
      .join(",")}}`;
  }
  return JSON.stringify(value);
};
const hash = (value) => createHash("sha256").update(stable(value)).digest("hex").slice(0, 16);

function decisionHash(assessment, recommendation) {
  return hash({
    route: assessment?.route,
    missing: assessment?.missing,
    pendingOptional: assessment?.pendingOptional,
    passedCount: recommendation?.passedCount,
    rejectedCount: recommendation?.rejectedCount,
    recommendations: (recommendation?.recommendations ?? []).map((item) => [item.server.repo, item.score]),
    rejected: (recommendation?.rejected ?? []).map((item) => [item.repo, item.gates.map((gate) => gate.id).sort()]),
  });
}

async function runPass(client, cases, passNumber) {
  const results = [];
  for (const entry of cases) {
    const assessmentResponse = await withTimeout(
      client.send(
        "tools/call",
        { name: "assess_environment", arguments: { profile: entry.profile } },
        `${entry.id}-p${passNumber}`,
      ),
      `${entry.id} assess`,
    );
    const recommendationResponse = await withTimeout(
      client.send(
        "tools/call",
        {
          name: "recommend_for_client",
          arguments: { profile: entry.profile, topK: 3 },
        },
        `${entry.id}-p${passNumber}`,
      ),
      `${entry.id} recommend`,
    );
    results.push({
      ...entry,
      assessment: assessmentResponse.result?.structuredContent ?? {},
      recommendation: recommendationResponse.result?.structuredContent ?? {},
    });
  }
  return results;
}

function countBy(items, keyFn) {
  const counts = new Map();
  for (const item of items) counts.set(keyFn(item), (counts.get(keyFn(item)) ?? 0) + 1);
  return [...counts.entries()].sort((a, b) => b[1] - a[1] || String(a[0]).localeCompare(String(b[0])));
}

function table(headers, rows) {
  const lines = [`| ${headers.join(" | ")} |`, `|${headers.map(() => "---").join("|")}|`];
  for (const row of rows) lines.push(`| ${row.join(" | ")} |`);
  return lines.join("\n");
}

async function main() {
  const cases = buildCases();
  if (cases.length !== 100) throw new Error(`expected 100 cases, got ${cases.length}`);

  const client = new JsonRpcClient();
  try {
    const init = await withTimeout(
      client.send(
        "initialize",
        {
          protocolVersion: "2025-11-25",
          capabilities: {},
          clientInfo: { name: "steering-simulation", version: "1.0.0" },
        },
        "init",
      ),
      "initialize",
    );
    const negotiation = init.result?.protocolVersion;
    await client.send("notifications/initialized", {}, "init", true);

    const first = await runPass(client, cases, 1);
    const second = await runPass(client, cases, 2);

    const lines = [];
    const baselineCases = {};
    let deterministicCount = 0;
    const validation = {
      no_auto_from_incomplete: true,
      no_assumptions_in_auto: true,
      recommendations_not_rejected: true,
      rejected_have_gates: true,
      deterministic: true,
    };

    for (const [index, entry] of first.entries()) {
      const assessment = entry.assessment;
      const recommendation = entry.recommendation;
      const profileHash = hash(entry.profile);
      const decision = decisionHash(assessment, recommendation);
      const repeat = decisionHash(second[index].assessment, second[index].recommendation);
      if (decision === repeat) deterministicCount += 1;
      else validation.deterministic = false;

      const top = recommendation.recommendations?.[0];
      const topRepo = top?.server?.repo ?? "BLOCKED";
      const rejectedRepos = new Set((recommendation.rejected ?? []).map((item) => item.repo));
      const gatesHit = (recommendation.rejected ?? []).flatMap((item) => item.gates ?? []);

      if (entry.group === "incomplete" && (assessment.route !== "needs_input" || recommendation.route !== "needs_input")) {
        validation.no_auto_from_incomplete = false;
      }
      if (recommendation.route === "auto" && (recommendation.assumptions ?? []).length > 0) {
        validation.no_assumptions_in_auto = false;
      }
      for (const item of recommendation.recommendations ?? []) {
        if (rejectedRepos.has(item.server.repo)) validation.recommendations_not_rejected = false;
      }
      for (const item of recommendation.rejected ?? []) {
        if (!Array.isArray(item.gates) || item.gates.length === 0 || item.gates.some((gate) => !gate.id || !gate.reason)) {
          validation.rejected_have_gates = false;
        }
      }

      const record =
        `${entry.id} | group=${entry.group} | taskClass=${entry.profile.workflow.taskClass ?? "-"} ` +
        `| route=${recommendation.route ?? assessment.route} | top=${topRepo} | score=${top?.score ?? "-"} ` +
        `| passed=${recommendation.passedCount ?? 0} rejected=${recommendation.rejectedCount ?? 0} ` +
        `| gates_hit=${gatesHit.length} | assumptions=${(recommendation.assumptions ?? []).length} ` +
        `| tool_calls=assess_environment,recommend_for_client`;
      lines.push(record);
      appendFileSync(RECORDS, `${record}\n`);

      baselineCases[entry.id] = {
        group: entry.group,
        note: entry.note,
        profileHash,
        decisionHash: decision,
        route: recommendation.route ?? assessment.route,
        top: topRepo,
      };
    }

    writeFileSync(
      BASELINE,
      `${JSON.stringify(
        {
          generatedAt: new Date().toISOString(),
          dataSnapshot: "2026-11-30",
          steeringVersion: "1.0.0",
          negotiatedProtocol: negotiation,
          caseCount: cases.length,
          validation,
          cases: baselineCases,
        },
        null,
        2,
      )}\n`,
    );

    const routes = countBy(first, (entry) => entry.recommendation.route ?? entry.assessment.route);
    const tops = countBy(first, (entry) => entry.recommendation.recommendations?.[0]?.server?.repo ?? "BLOCKED");
    const gates = countBy(
      first.flatMap((entry) => (entry.recommendation.rejected ?? []).flatMap((item) => item.gates ?? [])),
      (gate) => gate.id,
    );
    const groups = countBy(first, (entry) => entry.group);
    const blocked = first.filter((entry) => (entry.recommendation.recommendations ?? []).length === 0);
    const blockedReasons = countBy(blocked, (entry) => {
      if (entry.recommendation.route === "needs_input") return "needs_input";
      if (entry.recommendation.route === "review") return "review";
      return "all_candidates_gated";
    });

    const summary = [
      "# Steering simulation results",
      "",
      `Generated: ${new Date().toISOString()}`,
      `Negotiated MCP protocol: ${negotiation}`,
      `Cases: ${cases.length} (two passes, ${cases.length * 4} tool calls)`,
      `Raw evidence: ${RESULTS}`,
      `Per-case records: ${RECORDS}`,
      `Baseline: ${BASELINE}`,
      "",
      "## Validation",
      "",
      table(
        ["Assertion", "Result"],
        Object.entries(validation).map(([key, value]) => [key, value ? "PASS" : "FAIL"]),
      ),
      `Deterministic decisions: ${deterministicCount}/${cases.length}`,
      "",
      "## Routes",
      "",
      table(["Route", "Count"], routes),
      "",
      "## Which MCP gets hit (top recommendation)",
      "",
      table(["Repository", "Count"], tops),
      "",
      "## Gate hits across rejected candidates",
      "",
      table(["Gate", "Count"], gates),
      "",
      "## Groups",
      "",
      table(["Group", "Count"], groups),
      "",
      "## Blocked reasons",
      "",
      table(["Reason", "Count"], blockedReasons),
      "",
      "## Sample records",
      "",
      "```text",
      ...lines.slice(0, 12),
      "...",
      ...lines.slice(-5),
      "```",
      "",
      "Selection only: no MCP was installed and no VM command was executed.",
      "",
    ].join("\n");
    writeFileSync(SUMMARY, summary);

    console.log(summary);
    if (Object.values(validation).some((value) => !value)) process.exitCode = 1;
  } finally {
    client.close();
  }
}

await main();
