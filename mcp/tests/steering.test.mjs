import assert from "node:assert/strict";
import test from "node:test";
import { loadLandscape } from "../dist/landscape.js";
import {
  assessEnvironment,
  loadSteering,
  recommendWithSteering,
} from "../dist/steering.js";

const landscape = await loadLandscape();
const steering = await loadSteering();

function profile(overrides = {}) {
  return {
    host: {
      os: "Windows 11",
      virtualboxVersion: "7.2.22",
      accessMode: "local-stdio",
      privileges: "standard-user",
      vboxwebsrvAllowed: false,
      ...(overrides.host ?? {}),
    },
    guest: {
      os: "Windows 11",
      mode: "existing-vm",
      ...(overrides.guest ?? {}),
    },
    workflow: {
      taskClass: "gui_automation",
      needsVisionLoop: true,
      ...(overrides.workflow ?? {}),
    },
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
    evidence: {
      requireE2e: true,
      ...(overrides.evidence ?? {}),
    },
  };
}

test("assessment blocks an empty profile with needs_input", () => {
  const output = assessEnvironment(steering, {});
  assert.equal(output.structured.route, "needs_input");
  assert.ok(output.structured.missing.includes("host.os"));
  assert.ok(output.structured.missing.includes("client.name"));
  assert.deepEqual(output.structured.assumptions, []);
  assert.match(output.text, /No values were inferred/);
});

test("assessment moves to review when optional gate facts are absent", () => {
  const partial = profile();
  delete partial.client.protocolRevision;
  delete partial.evidence.requireE2e;
  const output = assessEnvironment(steering, partial);
  assert.equal(output.structured.route, "review");
  assert.ok(output.structured.pendingOptional.includes("client.protocolRevision"));
  assert.match(output.text, /Pending confirmations/);
});

test("recommendation is gated for an incomplete profile", () => {
  const output = recommendWithSteering(landscape, steering, { profile: {} });
  assert.equal(output.structured.route, "needs_input");
  assert.deepEqual(output.structured.recommendations, []);
  assert.match(output.text, /Recommendation blocked/);
});

test("Windows GUI workflow with e2e evidence selects chryaner", () => {
  const output = recommendWithSteering(landscape, steering, {
    profile: profile(),
    topK: 3,
  });
  assert.equal(output.structured.route, "auto");
  assert.deepEqual(output.structured.assumptions, []);
  assert.ok(output.structured.recommendations.length > 0);
  const top = output.structured.recommendations[0];
  assert.equal(top.server.repo, "chryaner/mcp-virtualbox");
  assert.ok(top.why.some((reason) => /CI\/e2e evidence/.test(reason)));
  assert.ok(output.structured.rejected.some((item) => item.repo === "Rishaad-AWN/mcp-virtualbox"));
});

test("guest-exec alone does not trigger the credential gate", () => {
  const output = recommendWithSteering(landscape, steering, {
    profile: profile({
      safety: { readOnlyRequired: false, allowGuestCredentials: false },
      evidence: { requireE2e: false },
    }),
    topK: 11,
  });
  assert.equal(output.structured.route, "auto");
  const chryaner = output.structured.recommendations.find(
    (item) => item.server.repo === "chryaner/mcp-virtualbox",
  );
  assert.ok(chryaner, "chryaner should pass when no credential-argument evidence exists");
  assert.ok(
    !output.structured.rejected.some((item) =>
      item.gates.some((gate) => gate.id === "guest_credentials"),
    ),
  );
});

test("disk_resize requires storage facts before ranking", () => {
  const output = recommendWithSteering(landscape, steering, {
    profile: profile({ workflow: { taskClass: "disk_resize" } }),
  });
  assert.equal(output.structured.route, "needs_input");
  assert.ok(output.structured.missing.includes("workflow.storageAction"));
  assert.ok(output.structured.missing.includes("host.diskIdentifier"));
  assert.ok(output.structured.missing.includes("host.snapshotPolicy"));
  assert.ok(output.structured.missing.includes("guest.existingVmUuid"));
  assert.deepEqual(output.structured.recommendations, []);
});

test("disk_resize routes to guest-exec servers with a command channel", () => {
  const output = recommendWithSteering(landscape, steering, {
    profile: profile({
      host: { diskIdentifier: "LiberNT.vhd", snapshotPolicy: "preserve" },
      guest: { existingVmUuid: "79337b7d-b1eb-49c0-ab69-695c02def056" },
      workflow: { taskClass: "disk_resize", storageAction: "expanded_vhd", needsVisionLoop: false },
      safety: { readOnlyRequired: false, allowGuestCredentials: false },
      evidence: { requireE2e: false },
    }),
    topK: 5,
  });
  assert.equal(output.structured.route, "auto");
  assert.ok(output.structured.recommendations.length > 0);
  for (const item of output.structured.recommendations) {
    assert.ok(item.server.features.guestExec);
    assert.ok(item.server.features.ssh || item.server.features.winrm);
    assert.ok(item.why.some((reason) => /Guest exec feature$/.test(reason)));
  }
});

test("zero workflow fit is rejected instead of being ranked", () => {
  const output = recommendWithSteering(landscape, steering, {
    profile: profile({
      workflow: { taskClass: "vagrant" },
      constraints: { tokenBudget: 10 },
      evidence: { requireE2e: false },
    }),
    topK: 5,
  });
  assert.equal(output.structured.route, "auto");
  assert.deepEqual(output.structured.recommendations, []);
  const inventory = output.structured.rejected.find(
    (item) => item.repo === "carterlasalle/system_information_mcp",
  );
  assert.ok(inventory);
  assert.ok(inventory.gates.some((gate) => gate.id === "workflow_fit"));
});

test("read-only requirement excludes servers without safety features", () => {
  const output = recommendWithSteering(landscape, steering, {
    profile: profile({
      workflow: { taskClass: "inventory", needsVisionLoop: false },
      client: { name: "cursor", protocolRevision: "1.0", lazyToolLoading: false },
      safety: { readOnlyRequired: true, allowGuestCredentials: false },
      constraints: { tokenBudget: 40, productionUse: false },
      evidence: { requireE2e: false },
    }),
    topK: 11,
  });
  assert.equal(output.structured.route, "auto");
  assert.ok(output.structured.recommendations.length > 0);
  for (const item of output.structured.recommendations) {
    assert.ok(item.server.features.readOnlyMode || item.server.features.toolAnnotations);
  }
  assert.ok(
    output.structured.rejected.some((item) =>
      item.gates.some((gate) => gate.id === "read_only"),
    ),
  );
});

test("Linux host disqualifies the Windows-only all-in-one server", () => {
  const output = recommendWithSteering(landscape, steering, {
    profile: profile({
      host: { os: "Linux", vboxwebsrvAllowed: true },
      workflow: { taskClass: "browser_orchestration", needsVisionLoop: false },
      client: { name: "codex", protocolRevision: "1.0", lazyToolLoading: true },
      constraints: { tokenBudget: 10, productionUse: false },
      evidence: { requireE2e: false },
      safety: { readOnlyRequired: false, allowGuestCredentials: true },
    }),
    topK: 5,
  });
  assert.equal(output.structured.route, "auto");
  const tc = output.structured.rejected.find((item) => item.repo === "nonoskygt/TCLLM");
  assert.ok(tc, "TCLLM should be rejected on a Linux host");
  assert.ok(tc.gates.some((gate) => gate.id === "host_os"));
});

test("OS family normalization accepts Ubuntu 24.04 and client aliases like VS Code", () => {
  const output = recommendWithSteering(landscape, steering, {
    profile: profile({
      host: { os: "Ubuntu 24.04", displayMode: "headless" },
      workflow: { taskClass: "gns3_lab", labType: "gns3", needsVisionLoop: false, needsSerial: true },
      client: { name: "VS Code", protocolRevision: "2025-11-25", lazyToolLoading: true },
      constraints: { tokenBudget: 60, productionUse: false },
      evidence: { requireE2e: false },
    }),
    topK: 3,
  });
  assert.equal(output.structured.route, "auto");
  assert.equal(output.structured.recommendations[0].server.repo, "Rishaad-AWN/mcp-virtualbox");
});

test("headless_lab and personal_lab profiles rank valid non-GUI VirtualBox servers", () => {
  const output = recommendWithSteering(landscape, steering, {
    profile: profile({
      host: { os: "Debian 12", displayMode: "headless" },
      workflow: { taskClass: "headless_lab", labType: "personal_lab", needsVisionLoop: false },
      client: { name: "antigravity-cli", protocolRevision: "2025-11-25", lazyToolLoading: true },
      safety: { readOnlyRequired: false, allowGuestCredentials: false },
      constraints: { tokenBudget: 40, productionUse: true },
      evidence: { requireE2e: false },
    }),
    topK: 5,
  });
  assert.equal(output.structured.route, "auto");
  assert.ok(output.structured.recommendations.length > 0);
});
