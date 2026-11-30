#!/usr/bin/env node
/** Read-only smoke test for an installed MCP server entry. */

import { spawn } from "node:child_process";
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import path from "node:path";
import os from "node:os";
import { buildFeedback } from "./lib/verify-feedback.mjs";

const CONFIG = process.env.OPENCODE_CONFIG ?? path.join(os.homedir(), ".config", "opencode", "opencode.json");
const serverName = process.argv[2] ?? process.env.AWESOME_VBOX_VERIFY_SERVER;
if (!serverName) {
  console.error("usage: node scripts/verify_install.mjs <server-name> [--out PATH] [--feedback PATH]");
  process.exit(2);
}
const outIndex = process.argv.indexOf("--out");
const OUT = outIndex >= 0
  ? process.argv[outIndex + 1]
  : path.join(os.tmpdir(), "opencode", `verify-${serverName}.json`);
const feedbackIndex = process.argv.indexOf("--feedback");
const FEEDBACK = feedbackIndex >= 0
  ? process.argv[feedbackIndex + 1]
  : OUT.endsWith(".json")
    ? OUT.replace(/\.json$/, "-feedback.json")
    : `${OUT}.feedback.json`;

const config = JSON.parse(readFileSync(CONFIG, "utf8"));
const entry = config?.mcp?.servers?.[serverName];
if (!entry) {
  console.error(`server ${serverName} is not present in ${CONFIG}`);
  process.exit(2);
}
if (!Array.isArray(entry.command) || entry.command.length === 0) {
  console.error(`server ${serverName} has no command array`);
  process.exit(2);
}

const log = [];
const child = spawn(entry.command[0], entry.command.slice(1), {
  env: { ...process.env, ...(entry.environment ?? {}) },
  stdio: ["pipe", "pipe", "pipe"],
});
let buffer = "";
const pending = new Map();
let nextId = 1;
const timeout = (promise, label) =>
  Promise.race([
    promise,
    new Promise((_, reject) => setTimeout(() => reject(new Error(`timeout: ${label}`)), 15000)),
  ]);

child.stdout.on("data", (chunk) => {
  buffer += chunk.toString();
  let index;
  while ((index = buffer.indexOf("\n")) >= 0) {
    const line = buffer.slice(0, index).trim();
    buffer = buffer.slice(index + 1);
    if (!line) continue;
    let message;
    try {
      message = JSON.parse(line);
    } catch {
      continue;
    }
    log.push({ direction: "RECV", message });
    if (message.id !== undefined && pending.has(message.id)) {
      pending.get(message.id)(message);
      pending.delete(message.id);
    }
  }
});
child.stderr.on("data", (data) => log.push({ direction: "STDERR", text: data.toString().trim() }));

function send(method, params, notify = false) {
  const id = nextId++;
  const message = {
    jsonrpc: "2.0",
    method,
    ...(params === undefined ? {} : { params }),
    ...(notify ? {} : { id }),
  };
  log.push({ direction: "SEND", message });
  child.stdin.write(`${JSON.stringify(message)}\n`);
  return notify ? Promise.resolve(null) : new Promise((resolve) => pending.set(id, resolve));
}

const report = {
  verifiedAt: new Date().toISOString(),
  server: serverName,
  configPath: CONFIG,
  command: entry.command,
  environmentKeys: Object.keys(entry.environment ?? {}),
  configuredProtocol: entry.protocol ?? "auto",
  negotiatedProtocol: null,
  tools: [],
  status: null,
  errors: [],
  verdict: "fail",
};

try {
  const init = await timeout(
    send("initialize", {
      protocolVersion: "2025-11-25",
      capabilities: {},
      clientInfo: { name: "awesome-vbox-verifier", version: "1.0.0" },
    }),
    "initialize",
  );
  report.negotiatedProtocol = init.result?.protocolVersion ?? null;
  await send("notifications/initialized", {}, true);

  const tools = await timeout(send("tools/list", {}), "tools/list");
  report.tools = (tools.result?.tools ?? []).map((tool) => tool.name);
  if (report.tools.includes("status")) {
    const status = await timeout(
      send("tools/call", { name: "status", arguments: {} }),
      "status",
    );
    report.status = status.result?.structuredContent ?? status.result ?? null;
  }

  const readOnly = report.status?.readOnly;
  const invokes = report.status?.invokesVBoxManage;
  if (report.tools.length === 0) report.errors.push("no tools advertised");
  if (readOnly === false) report.errors.push("server does not report readOnly");
  if (invokes === true) report.errors.push("server reports VBoxManage invocation");
  report.verdict = report.errors.length === 0 ? "pass" : "fail";
} catch (error) {
  report.errors.push(String(error));
} finally {
  child.stdin.end();
  child.kill();
}

mkdirSync(path.dirname(OUT), { recursive: true });
mkdirSync(path.dirname(FEEDBACK), { recursive: true });
writeFileSync(OUT, JSON.stringify({ report, transcript: log }, null, 2) + "\n", "utf8");
const feedback = buildFeedback(report, OUT);
writeFileSync(FEEDBACK, JSON.stringify(feedback, null, 2) + "\n", "utf8");
console.log(JSON.stringify(report, null, 2));
console.log(`Evidence: ${OUT}`);
console.log(`Feedback: ${FEEDBACK}`);
if (report.verdict !== "pass") process.exitCode = 1;
