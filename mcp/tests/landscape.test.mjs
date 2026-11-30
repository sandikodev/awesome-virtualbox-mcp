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

test("status melaporkan snapshot dan sifat read-only", () => {
  const output = status(landscape);
  assert.equal(output.structured.serverCount, landscape.servers.length);
  assert.equal(output.structured.readOnly, true);
  assert.equal(output.structured.invokesVBoxManage, false);
  assert.match(output.text, /data as of 2026-11-30/);
});

test("filter list menemukan server dengan serial console", () => {
  const output = listServers(landscape, { need: "serial", limit: 10 });
  assert.equal(output.structured.count, 1);
  assert.equal(output.structured.servers[0].repo, "Rishaad-AWN/mcp-virtualbox");
});

test("compare menerima id dan repo secara campur", () => {
  const output = compareServers(landscape, {
    servers: ["chryaner-mcp-virtualbox", "Rishaad-AWN/mcp-virtualbox"],
    dimensions: ["stars", "toolCount", "serial"],
  });
  assert.equal(output.structured.servers.length, 2);
  assert.equal(output.structured.dimensions.length, 3);
  assert.match(output.text, /Serial console/);
});

test("compare menolak referensi yang tidak dikenal", () => {
  assert.throws(
    () => compareServers(landscape, { servers: ["chryaner-mcp-virtualbox", "tidak-ada"] }),
    /tidak ditemukan/,
  );
});

test("blindspot mencakup lintas ekosistem dan per server", () => {
  const all = getBlindspots(landscape);
  assert.ok(all.structured.crossEcosystem.length >= 5);
  assert.equal(all.structured.perServer.length, landscape.servers.length);
  const one = getBlindspots(landscape, { server: "danielharderpi-mcp-virtualbox" });
  assert.match(one.text, /annotasi tool/);
});

test("rekomendasi Antigravity + serial memilih Rishaad-AWN", () => {
  const output = recommendForClient(landscape, {
    client: "antigravity",
    need: "serial console read-only",
    topK: 3,
  });
  assert.equal(output.structured.recommendations[0].server.repo, "Rishaad-AWN/mcp-virtualbox");
  assert.match(output.text, /Heuristik|heuristik/);
});
