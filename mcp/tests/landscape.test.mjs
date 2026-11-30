import assert from "node:assert/strict";
import test from "node:test";
import {
  compareServers,
  getBlindspots,
  listServers,
  loadLandscape,
  recommendForClient,
  status,
} from "../dist/landscape.js";

const landscape = await loadLandscape();

test("status reports the snapshot and read-only nature", () => {
  const output = status(landscape);
  assert.equal(output.structured.serverCount, landscape.servers.length);
  assert.equal(output.structured.readOnly, true);
  assert.equal(output.structured.invokesVBoxManage, false);
  assert.match(output.text, /data as of 2026-11-30/);
  assert.match(output.text, /days/);
  assert.match(output.text, /read-only and never invokes VBoxManage/);
});

test("list filter finds servers with a serial console", () => {
  const output = listServers(landscape, { need: "serial", limit: 10 });
  assert.equal(output.structured.count, 1);
  assert.equal(output.structured.servers[0].repo, "Rishaad-AWN/mcp-virtualbox");
  assert.match(output.text, /Showing 1 of \d+ servers/);
});

test("compare accepts a mix of ids and repos", () => {
  const output = compareServers(landscape, {
    servers: ["chryaner-mcp-virtualbox", "Rishaad-AWN/mcp-virtualbox"],
    dimensions: ["stars", "toolCount", "serial"],
  });
  assert.equal(output.structured.servers.length, 2);
  assert.equal(output.structured.dimensions.length, 3);
  assert.match(output.text, /^Comparison of /);
  assert.match(output.text, /^Dimension/m);
  assert.match(output.text, /Serial console/);
});

test("compare rejects unknown references", () => {
  assert.throws(
    () => compareServers(landscape, { servers: ["chryaner-mcp-virtualbox", "does-not-exist"] }),
    /not found/,
  );
});

test("blind spots cover cross-ecosystem and per-server findings", () => {
  const all = getBlindspots(landscape);
  assert.ok(all.structured.crossEcosystem.length >= 5);
  assert.equal(all.structured.perServer.length, landscape.servers.length);
  assert.match(all.text, /^## Cross-ecosystem blind spots$/m);
  assert.match(all.text, /^## Blind spots by server$/m);
  const one = getBlindspots(landscape, { server: "danielharderpi-mcp-virtualbox" });
  assert.match(one.text, /^Blind spots for /m);
  assert.match(one.text, /tool annotations/);
});

test("Antigravity plus serial recommendation selects Rishaad-AWN", () => {
  const output = recommendForClient(landscape, {
    client: "antigravity",
    need: "serial console read-only",
    topK: 3,
  });
  assert.equal(output.structured.recommendations[0].server.repo, "Rishaad-AWN/mcp-virtualbox");
  assert.match(output.text, /^Recommendations for client "antigravity" with need "serial console read-only"/);
  assert.match(output.text, /Best for:/);
  assert.match(output.text, /Reasons:/);
  assert.match(output.text, /Scores are heuristic, not a benchmark\./);
});

test("recommendations use English need aliases and English-only output", () => {
  const output = recommendForClient(landscape, {
    client: "opencode",
    need: "active type token-efficient registry",
    topK: 5,
  });
  assert.equal(output.structured.need, "active type token-efficient registry");
  assert.match(output.text, /with need "active type token-efficient registry"/);
  assert.match(output.text, /Best for:/);
  assert.match(output.text, /Reasons:/);
  assert.ok(
    output.structured.recommendations.some((item) =>
      item.reasons.some((reason) => /commits\/90 days|feature|lightweight schema/.test(reason)),
    ),
  );
});
