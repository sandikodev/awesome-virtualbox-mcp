import assert from "node:assert/strict";
import test from "node:test";
import { loadLandscape } from "../dist/landscape.js";
import { mapLabCapabilities, planProvisioning } from "../dist/orchestrator.js";

const landscape = await loadLandscape();

test("mapLabCapabilities builds a GNS3 stack with serial primary and forensics companion", () => {
  const result = mapLabCapabilities(landscape, {
    scenario: "gns3_lab",
    displayMode: "headless",
    hostOs: "Ubuntu 24.04",
    client: "antigravity",
  });
  assert.equal(result.structured.displayMode, "headless");
  assert.equal(result.structured.primaryServer, "Rishaad-AWN/mcp-virtualbox");
  assert.ok(result.structured.recommendedStack.some((item) => item.repo === "Rishaad-AWN/mcp-virtualbox"));
  assert.ok(result.structured.recommendedStack.some((item) => item.repo === "danielharderpi-png/mcp-virtualbox"));
  assert.ok(result.structured.warnings.some((warning) => /54 tools/.test(warning)));
  assert.match(result.structured.provisionCommand, /plan-stack/);
});

test("mapLabCapabilities handles headless personal lab on Linux without vboxwebsrv", () => {
  const result = mapLabCapabilities(landscape, {
    scenario: "headless_lab",
    displayMode: "headless",
    hostOs: "Debian 12",
    client: "opencode",
    allowVboxwebsrv: false,
  });
  assert.ok(result.structured.primaryServer);
  assert.ok(!result.structured.recommendedStack.some((item) => item.repo === "mb85/mcp-virtualbox"));
});

test("mapLabCapabilities handles GUI ISO install", () => {
  const result = mapLabCapabilities(landscape, {
    scenario: "iso_install",
    displayMode: "gui",
    hostOs: "Windows 11",
    client: "claude-code",
  });
  assert.equal(result.structured.primaryServer, "chryaner/mcp-virtualbox");
});

test("planProvisioning formats configs for Antigravity, OpenCode, VS Code, and Codex", () => {
  const agy = planProvisioning(landscape, {
    repos: ["Rishaad-AWN/mcp-virtualbox", "chryaner/mcp-virtualbox"],
    client: "antigravity",
  });
  assert.equal(agy.structured.readOnly, true);
  assert.equal(agy.structured.executed, false);
  assert.equal(agy.structured.plans.length, 2);
  assert.equal(agy.structured.plans[0].runtime, "go");
  assert.equal(agy.structured.plans[0].clientConfig.configKey, "mcpServers");
  assert.equal(agy.structured.plans[0].clientConfig.snippet.mcpServers["rishaad-awn-mcp-virtualbox"].env.VBOX_READONLY, "1");
  assert.equal(agy.structured.plans[1].runtime, "node");

  const vscode = planProvisioning(landscape, {
    repos: ["chryaner/mcp-virtualbox"],
    client: "vscode",
  });
  assert.equal(vscode.structured.plans[0].clientConfig.configKey, "servers");
  assert.equal(vscode.structured.plans[0].clientConfig.snippet.servers["chryaner-mcp-virtualbox"].type, "stdio");

  const codex = planProvisioning(landscape, {
    repos: ["chryaner/mcp-virtualbox"],
    client: "codex",
  });
  assert.match(codex.structured.plans[0].clientConfig.snippet, /\[mcp_servers\.chryaner-mcp-virtualbox\]/);
});
