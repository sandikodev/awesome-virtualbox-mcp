import assert from "node:assert/strict";
import { createServer } from "node:http";
import test from "node:test";
import {
  decorateWithRemoteDecision,
  localDecision,
  remoteDecision,
} from "../dist/decision-adapter.js";
import { loadLandscape } from "../dist/landscape.js";
import { loadSteering, recommendWithSteering } from "../dist/steering.js";

async function withServer(handler, run) {
  const server = createServer(handler);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const address = server.address();
  const url = `http://127.0.0.1:${address.port}/decide`;
  try {
    return await run(url);
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
}

test("local adapter returns a typed judgment for soft signals", () => {
  const decision = localDecision({ workflowFit: 1, evidenceStrength: 1, safety: 0.8 });
  assert.equal(decision.abstain, false);
  assert.equal(decision.route, "use");
  assert.equal(decision.choice, "strong_fit");
  assert.ok(decision.score > 0.8 && decision.score <= 1);
  assert.ok(Math.abs(decision.noul - (1 - decision.score)) < 0.002);
  assert.match(decision.source, /^local-/);
});

test("local adapter abstains when no soft signals exist", () => {
  const decision = localDecision({});
  assert.equal(decision.abstain, true);
  assert.equal(decision.route, "abstain");
  assert.equal(decision.choice, "abstain");
});

test("remote adapter accepts a valid typed decision", async () => {
  await withServer(
    (request, response) => {
      let body = "";
      request.on("data", (chunk) => (body += chunk));
      request.on("end", () => {
        const parsed = JSON.parse(body);
        assert.equal(parsed.contract, "awesome-virtualbox-mcp/soft-signals-v1");
        response.writeHead(200, { "content-type": "application/json" });
        response.end(
          JSON.stringify({
            choice: "strong_fit",
            score: 0.95,
            noul: 0.05,
            probability: 0.95,
            abstain: false,
            route: "use",
            source: "test-model",
          }),
        );
      });
    },
    async (url) => {
      const decision = await remoteDecision({ workflowFit: 1 }, url);
      assert.equal(decision.abstain, false);
      assert.equal(decision.choice, "strong_fit");
      assert.match(decision.source, /^remote:/);
    },
  );
});

test("remote adapter abstains on invalid or unreachable responses", async () => {
  const invalid = await remoteDecision({ workflowFit: 1 }, "http://127.0.0.1:1/decide", 500);
  assert.equal(invalid.abstain, true);
  assert.equal(invalid.route, "abstain");
  assert.equal(invalid.remoteAbstain, true);

  await withServer(
    (_request, response) => {
      response.writeHead(200, { "content-type": "application/json" });
      response.end(JSON.stringify({ score: 900 }));
    },
    async (url) => {
      const decision = await remoteDecision({ workflowFit: 1 }, url);
      assert.equal(decision.abstain, true);
      assert.match(decision.reason, /invalid decision shape/);
    },
  );
});

test("remote adapter cannot override a hard gate", async () => {
  const landscape = await loadLandscape();
  const steering = await loadSteering();
  const gated = recommendWithSteering(landscape, steering, { profile: {} });
  assert.deepEqual(gated.structured.recommendations, []);

  await withServer(
    (_request, response) => {
      response.writeHead(200, { "content-type": "application/json" });
      response.end(
        JSON.stringify({
          choice: "strong_fit",
          score: 1,
          noul: 0,
          probability: 1,
          abstain: false,
          route: "use",
          source: "over-eager-model",
        }),
      );
    },
    async (url) => {
      const decorated = await decorateWithRemoteDecision(gated, url);
      assert.deepEqual(decorated.structured.recommendations, []);
      assert.equal(decorated.structured.route, "needs_input");
      assert.equal(decorated.structured.decisionAdapter.source, `remote:${url}`);
    },
  );
});

test("remote abstention falls back to the local judgment", async () => {
  const landscape = await loadLandscape();
  const steering = await loadSteering();
  const output = recommendWithSteering(landscape, steering, {
    profile: {
      host: {
        os: "Windows 11",
        virtualboxVersion: "7.2.22",
        accessMode: "local-stdio",
        privileges: "standard-user",
        vboxwebsrvAllowed: false,
      },
      guest: { os: "Windows 11", mode: "existing-vm" },
      workflow: { taskClass: "lifecycle" },
      client: { name: "opencode", protocolRevision: "2026-07-28", lazyToolLoading: true },
      safety: { readOnlyRequired: false, allowGuestCredentials: true },
      constraints: { tokenBudget: 40, productionUse: false },
      evidence: { requireE2e: false },
    },
  });
  const decorated = await decorateWithRemoteDecision(
    output,
    "http://127.0.0.1:1/decide",
  );
  assert.equal(decorated.structured.decisionAdapter.abstain, false);
  assert.equal(decorated.structured.decisionAdapter.remoteAbstain, true);
  assert.ok((decorated.structured.recommendations ?? []).length > 0);
});
