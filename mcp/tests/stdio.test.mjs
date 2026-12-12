import assert from "node:assert/strict";
import test from "node:test";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";

const entry = new URL("../dist/index.js", import.meta.url).pathname;
const cleanEnv = Object.fromEntries(Object.entries(process.env).filter(([, value]) => value !== undefined));

test("stdio server exposes eight read-only tools", async (t) => {
  const client = new Client({ name: "awesome-virtualbox-mcp-test", version: "1.0.0" });
  const transport = new StdioClientTransport({
    command: process.execPath,
    args: [entry],
    env: cleanEnv,
  });
  await client.connect(transport);
  t.after(() => client.close());

  const { tools } = await client.listTools();
  assert.deepEqual(
    tools.map((tool) => tool.name).sort(),
    [
      "assess_environment",
      "compare_servers",
      "get_blindspots",
      "list_virtualbox_mcp_servers",
      "map_lab_capabilities",
      "plan_provisioning",
      "recommend_for_client",
      "status",
    ].sort(),
  );
  assert.ok(tools.every((tool) => tool.annotations?.readOnlyHint === true));

  const response = await client.callTool({ name: "status", arguments: {} });
  assert.equal(response.isError, undefined);
  assert.match(response.content[0].text, /awesome-virtualbox-mcp/);
  assert.equal(response.structuredContent.serverCount, 11);

  const gated = await client.callTool({
    name: "recommend_for_client",
    arguments: { profile: {} },
  });
  assert.equal(gated.isError, undefined);
  assert.equal(gated.structuredContent.route, "needs_input");
  assert.deepEqual(gated.structuredContent.recommendations, []);

  const mapped = await client.callTool({
    name: "map_lab_capabilities",
    arguments: { scenario: "gns3_lab", displayMode: "headless", hostOs: "Ubuntu 24.04", client: "antigravity" },
  });
  assert.equal(mapped.isError, undefined);
  assert.equal(mapped.structuredContent.primaryServer, "Rishaad-AWN/mcp-virtualbox");

  const planned = await client.callTool({
    name: "plan_provisioning",
    arguments: { repos: ["Rishaad-AWN/mcp-virtualbox"], client: "antigravity" },
  });
  assert.equal(planned.isError, undefined);
  assert.equal(planned.structuredContent.readOnly, true);
  assert.equal(planned.structuredContent.executed, false);
});
